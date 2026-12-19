from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import case, func, or_

from app.db import get_db
from app.models import Member
from app.models_modulistica import Document, Publication as P, PublicationBatch, Version
from app.routes.member import get_authenticated_member
from app.routes.modulistica_catalog import private
from app.services.member_sessions import ACCOUNT_ID_SESSION_KEY
from app.services.modulistica import archive, jobs, publications as delivery, storage
from app.services.modulistica.scope import org_admin, organization, require
from app.services.modulistica.selection import name
from app.services.modulistica.templates import payment_receipt_id
from app.time_utils import utcnow_naive

router = APIRouter(dependencies=[Depends(private)], tags=["Consegna documenti"])
ADMIN = "/api/org-admin/modulistica"
MEMBER = "/api/member/publications"
actor = Depends(org_admin)
session = Depends(get_db)


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["publish", "revoke", "notify", "email"]
    required: bool = False
    publication_id: int | None = None


class Confirmation(BaseModel):
    token: str
    required: bool = False


@router.get(ADMIN + "/documents/{key}/publication")
def status(key: int, admin=actor, db=session):
    doc = archive.get(db, admin.org_id, key)
    p = delivery.latest(db, doc)
    return delivery.summary(p) if p else None


@router.post(ADMIN + "/documents/{key}/publication")
def change(key: int, body: Action, admin=actor, db=session):
    doc = archive.get(db, admin.org_id, key, True)
    p = delivery.latest(db, doc)
    if body.publication_id != (p.id if p else None):
        raise HTTPException(409, "Pubblicazione modificata. Riapri il documento.")
    active = p and not p.revoked_at
    if body.action == "revoke" and active:
        delivery.revoke_active(db, admin, doc)
    else:
        _, member = require(delivery.recipients(db, admin.org_id).filter(Document.id == key).first())
        if body.action == "publish" and not active:
            p = delivery.publish(db, admin, doc, member, body.required)
        elif body.action in ("email", "notify") and active and p.member_id == member.id:
            delivery.notify(db, admin, member, p, body.action == "email")
        else:
            raise HTTPException(409, "Operazione non disponibile")
    result = delivery.summary(p)
    db.commit()
    return result


@router.get(ADMIN + "/jobs/{key}/recipients")
def recipients(key: int, offset: int = Query(0, ge=0), admin=actor, db=session):
    job = jobs.find(db, admin.org_id, key)
    query, pairs, token = delivery.roster(db, job)
    batch = db.get(PublicationBatch, job.id)
    live = query.filter(P.revoked_at.is_(None), P.id.isnot(None))
    required = live.filter(P.required.is_(True))
    return dict(token=token, eligible=len(pairs), total=query.count(),
                published=live.count(), required=required.count(),
                confirmed=required.filter(P.confirmed_at.isnot(None)).count(),
                batch=dict(done=batch.done, succeeded=batch.succeeded, skipped=batch.skipped) if batch else None,
                items=[dict(document_id=doc.id, member_id=m.id, name=name(m),
                            publication=delivery.summary(p) if p else None)
                       for doc, m, p in query.add_entity(P).offset(offset).limit(12)])


@router.post(ADMIN + "/jobs/{key}/publish")
def publish_batch(key: int, body: Confirmation, admin=actor, db=session):
    job = jobs.find(db, admin.org_id, key, True)
    batch = db.get(PublicationBatch, job.id)
    _, pairs, token = delivery.roster(db, job)
    if job.state in jobs.ACTIVE or not pairs or token != body.token or (batch and not batch.done):
        raise HTTPException(409, "Destinatari cambiati o pubblicazione in corso. Aggiorna l’anteprima.")
    if not batch:
        batch = PublicationBatch(job_id=key)
        db.add(batch)
    batch.author_id, batch.required, batch.pending = admin.id, body.required, pairs
    batch.done, batch.succeeded, batch.skipped = False, 0, 0
    db.commit()
    jobs.wake.set()
    return {"queued": len(pairs)}


def owner(request: Request, db=session):
    member = get_authenticated_member(request, db)
    if not member or member.purged_at:
        raise HTTPException(401, "Accedi all’area socio")
    return member, organization(db, member.org_id)


def visible(db, member):
    return (delivery.recipients(db, member.org_id)
            .join(P, P.document_id == Document.id)
            .filter(P.org_id == member.org_id, P.member_id == member.id,
                    P.revoked_at.is_(None), P.version_id == Document.version_id,
                    Member.id == member.id))


@router.get(MEMBER)
def mine(q: str = Query("", max_length=120), category: str = Query("", max_length=80),
         pending: bool = False, publication: int | None = None, offset: int = Query(0, ge=0),
         user=Depends(owner), db=session):
    member, org = user
    base = visible(db, member)
    template_name = func.lower(Version.spec["name"].as_string())
    section = case(
        (or_(template_name.like("ricevuta%"), Version.template_id == payment_receipt_id(db)), "Ricevute"),
        (or_(template_name.like("attest%"), template_name.like("certificat%")), "Attestazioni e certificati"),
        (Document.category == "Soci e tesseramento", "Moduli personali"),
        (func.lower(Document.category).like("comunic%"), "Comunicazioni e documenti condivisi"),
        else_=Document.category,
    )
    query = base
    if q.strip():
        query = query.filter(func.lower(Document.title).contains(q.strip().lower(), autoescape=True))
    if category:
        query = query.filter(section == category)
    if pending:
        query = query.filter(P.required.is_(True), P.confirmed_at.is_(None))
    if publication:
        query = query.filter(P.id == publication)
    return dict(organization=org.name, total=query.count(),
                categories=[c for c, in base.with_entities(section).distinct().order_by(section)],
                items=[dict(**delivery.summary(p), title=d.title, category=label, year=d.membership_year)
                       for d, p, label in query.with_entities(Document, P, section).order_by(P.id.desc()).offset(offset).limit(10)])


@router.post(MEMBER + "/{key}/{action}")
def consult(key: int, action: Literal["preview", "download", "confirm"], request: Request,
            user=Depends(owner), db=session):
    member, _ = user
    doc, p = require(visible(db, member).filter(P.id == key).with_entities(Document, P)
                     .with_for_update(of=P).first())
    if delivery.fingerprint(doc) != p.digest:
        raise HTTPException(409, "Contenuto non disponibile. Contatta l’associazione.")
    now = utcnow_naive()
    if action == "confirm":
        if not p.required or not (p.viewed_at or p.downloaded_at):
            raise HTTPException(409, "Apri prima il documento da confermare.")
        if not p.confirmed_at:
            account = request.session.get(ACCOUNT_ID_SESSION_KEY)
            p.confirmed_at = now
            p.confirmed_by = f"account:{account}" if account else f"member:{member.id}"
        result = delivery.summary(p)
        db.commit()
        return result
    if action == "preview":
        p.viewed_at = p.viewed_at or now
    else:
        p.downloaded_at = p.downloaded_at or now
    path = storage.path(doc.org_id, doc.storage_key)
    db.commit()
    return FileResponse(path, media_type="application/pdf", filename=f"documento-{key}.pdf",
                        content_disposition_type="inline" if action == "preview" else "attachment",
                        headers=storage.HEADERS)
