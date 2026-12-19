from fastapi import HTTPException
from sqlalchemy import and_, func

from app.models_modulistica import Document, Favorite, Template, Version

from .schemas import Spec
from .scope import record, visible


def payment_receipt_id(db):
    # Identify the seeded receipt by its immutable first revision, even after a rename.
    return (
        db.query(func.min(Version.template_id))
        .join(Template, Template.id == Version.template_id)
        .filter(Template.org_id.is_(None), Version.revision == 1,
                Version.spec["name"].as_string() == "Ricevuta di pagamento")
        .scalar()
    )


def catalog(db, org_id, history=None):
    receipt_id = payment_receipt_id(db)
    join = Version.template_id == Template.id
    if not history:
        join = and_(join, Version.revision == Template.revision)
    q = db.query(Template, Version).join(Version, join).filter(visible(org_id))
    if history:
        q = q.filter(Template.id == history)
    favorites = set()
    counts = {}
    if org_id:
        favorites = {
            i for (i,) in db.query(Favorite.template_id).filter_by(org_id=org_id)
        }
        counts = dict(
            db.query(Version.template_id, func.count(Document.id))
            .join(Document, Document.version_id == Version.id)
            .filter(Document.org_id == org_id, Document.storage_key.isnot(None))
            .group_by(Version.template_id)
            .all()
        )
    return [
        {
            "id": t.id,
            "revision": v.revision,
            "spec": Spec.model_validate(v.spec),
            "global_model": t.org_id is None,
            "payment_receipt": t.id == receipt_id,
            "available": t.available,
            "favorite": t.id in favorites,
            "uses": counts.get(t.id, 0),
            "created_at": v.created_at.isoformat() + "Z",
        }
        for t, v in q.order_by(Template.id, Version.revision.desc())
    ]


def write(db, admin, spec, model=None, expected=None, action="create"):
    if model is None:
        model = Template(org_id=admin.org_id, available=admin.org_id is not None)
        db.add(model)
        db.flush()
    else:
        if model.revision != expected:
            raise HTTPException(
                409,
                "Modello aggiornato da un altro amministratore. Ricarica la pagina.",
            )
        model.revision += 1
    db.add(
        Version(
            template_id=model.id,
            revision=model.revision,
            author_id=admin.id,
            spec=spec.model_dump(),
        )
    )
    record(db, admin, "template." + action, model.id, revision=model.revision)
    db.commit()
    return {"id": model.id, "revision": model.revision}
