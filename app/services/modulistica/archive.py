from fastapi import HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import defer

from app.config import settings
from app.models import AdminUser, Member
from app.models_modulistica import Document, Job, Subject, Version
from app.services.file_deletion import enqueue_file_deletion

from .schemas import Inputs, Spec
from .scope import record, require, template, version
from .selection import by_ids
from .storage import path, relative
from .variables import allocations, validate_inputs


def get(db, org_id, key, lock=False):
    query = db.query(Document).filter_by(id=key, org_id=org_id)
    return require((query.with_for_update() if lock else query).first())


def listing(db, org_id, *, search, category, status, member_id, order, offset, limit, allocation_id=None):
    all_docs = db.query(Document).filter_by(org_id=org_id)
    q = all_docs.filter(Document.archived == (status == "archived"))
    if allocation_id:
        q = all_docs.filter(Document.allocation_id == allocation_id, Document.storage_key.isnot(None))
    if status in ("draft", "final"):
        q = q.filter(
            Document.storage_key.is_(None)
            if status == "draft"
            else Document.storage_key.isnot(None)
        )
    if member_id:
        q = q.filter(
            Document.id.in_(
                db.query(Subject.document_id).filter_by(member_id=member_id)
            )
        )
    if category:
        q = q.filter(Document.category == category)
    if search:
        matched = (
            db.query(Subject.document_id)
            .join(Member, Member.id == Subject.member_id)
            .filter(
                Member.org_id == org_id,
                (
                    func.coalesce(Member.first_name, "")
                    + " "
                    + func.coalesce(Member.last_name, "")
                ).icontains(search, autoescape=True),
            )
        )
        q = q.filter(
            or_(
                Document.title.icontains(search, autoescape=True),
                Document.number.icontains(search, autoescape=True),
                Document.id.in_(matched),
            )
        )
    sort = {
        "recent": Document.created_at.desc(),
        "old": Document.created_at,
        "title": Document.title,
        "size": Document.size.desc().nullslast(),
    }
    total = q.count()
    rows = (
        q.with_entities(Document, Version, AdminUser.email, Job.total)
        .options(defer(Document.snapshot))
        .join(Version, Document.version_id == Version.id)
        .outerjoin(Job, (Job.id == Document.job_id) & (Job.org_id == org_id))
        .outerjoin(
            AdminUser,
            (AdminUser.id == Document.author_id) & (AdminUser.org_id == org_id),
        )
        .order_by(sort[order], Document.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    subjects = {d.id: [] for d, _, _, _ in rows}
    if rows:
        for doc, key, first, last in (
            db.query(
                Subject.document_id, Member.id, Member.first_name, Member.last_name
            )
            .join(Member, Member.id == Subject.member_id)
            .filter(Subject.document_id.in_(subjects), Member.org_id == org_id)
            .order_by(Subject.position)
        ):
            subjects[doc].append(
                {"id": key, "name": " ".join(filter(None, [first, last]))}
            )
    return {
        "total": total,
        "generated": all_docs.filter(Document.storage_key.isnot(None)).count(),
        "categories": [
            c
            for (c,) in all_docs.with_entities(Document.category)
            .distinct()
            .order_by(Document.category)
        ],
        "items": [
            {
                "id": d.id,
                "title": d.title,
                "number": d.number,
                "category": d.category,
                "author": author,
                "job_id": d.job_id if job_total and job_total > 1 else None,
                "individual": v.spec["subject"] == "member",
                "template_id": v.template_id,
                "revision": v.revision,
                "name": v.spec["name"],
                "size": d.size,
                "archived": d.archived,
                "status": "final" if d.storage_key else "draft",
                "subjects": subjects[d.id],
                "created_at": d.created_at.isoformat() + "Z",
            }
            for d, v, author, job_total in rows
        ],
    }


def draft(db, admin, v, inputs, existing=None):
    spec = Spec.model_validate(v.spec)
    validate_inputs(spec, inputs, settings.DOCUMENT_MAX_MEMBERS, draft=True)
    by_ids(db, admin.org_id, inputs.member_ids)
    if inputs.allocation_id:
        from app.models import AccountingAllocation

        require(
            allocations(db, admin.org_id, inputs.member_ids)
            .filter(AccountingAllocation.id == inputs.allocation_id)
            .first()
        )
    doc = existing or Document(org_id=admin.org_id)
    if doc.storage_key or doc.archived:
        raise HTTPException(409, "Solo le bozze attive sono modificabili")
    fill_draft(db, doc, admin, v, spec, inputs)
    record(db, admin, "document.draft", doc.id)
    db.commit()
    return {"id": doc.id}


def fill_draft(db, doc, admin, v, spec, inputs):
    if doc.id:
        db.query(Subject).filter_by(document_id=doc.id).delete()
    doc.title = inputs.title or spec.name
    doc.author_id = admin.id
    doc.version_id = v.id
    doc.category = spec.category
    doc.number = inputs.values.get("documento.numero")
    doc.snapshot = inputs.model_dump(
        include=set(Inputs.model_fields), exclude={"member_ids"}
    )
    db.add(doc)
    db.flush()
    db.add_all(
        Subject(document_id=doc.id, position=i, member_id=k)
        for i, k in enumerate(inputs.member_ids)
    )


def draft_inputs(db, doc):
    if doc.storage_key:
        raise HTTPException(404, "Bozza non disponibile")
    v = db.get(Version, doc.version_id)
    model = template(db, doc.org_id, v.template_id, active=True)
    ids = [
        key
        for (key,) in db.query(Subject.member_id)
        .filter_by(document_id=doc.id)
        .order_by(Subject.position)
        if key
    ]
    return dict(
        **doc.snapshot, member_ids=ids, template_id=model.id, revision=v.revision
    )


def duplicate(db, admin, doc):
    v = db.get(Version, doc.version_id)
    model = template(db, admin.org_id, v.template_id, active=True)
    latest = version(db, model)
    fields = {"campo." + f["key"] for f in latest.spec.get("fields", [])}
    values = {
        k: t
        for k, t in doc.snapshot.get("inputs", doc.snapshot).get("values", {}).items()
        if k in fields or k in ("documento.oggetto", "documento.luogo")
    }
    ids = [
        key
        for (key,) in db.query(Subject.member_id)
        .filter_by(document_id=doc.id)
        .order_by(Subject.position)
        if key
    ]
    return draft(
        db, admin, latest, Inputs(title=doc.title, values=values, member_ids=ids,
                                 allocation_id=doc.allocation_id or doc.snapshot.get("allocation_id"))
    )


def remove(db, admin, doc):
    if doc.storage_key:
        from app.models_modulistica import Publication
        if db.query(Publication.id).filter_by(document_id=doc.id).first():
            raise HTTPException(409, "Conserva il documento con lo storico di pubblicazione in archivio")
        if not doc.archived:
            raise HTTPException(409, "Archivia il documento prima di eliminarlo")
        enqueue_file_deletion(db, relative(doc.org_id, doc.storage_key))
    record(db, admin, "document.delete", doc.id)
    db.query(Subject).filter_by(document_id=doc.id).delete()
    db.delete(doc)
    db.commit()


def files(db, admin, ids):
    rows = dict(
        db.query(Document.id, Document.storage_key)
        .filter(Document.org_id == admin.org_id, Document.id.in_(ids))
        .all()
    )
    if len(rows) != len(ids):
        raise HTTPException(404, "Documenti non disponibili")
    result = [(i, path(admin.org_id, rows[i])) for i in ids]
    if not result or any(not p.is_file() for _, p in result):
        raise HTTPException(404, "PDF non disponibile")
    record(db, admin, "document.download", ids[0], count=len(ids))
    db.commit()
    return result
