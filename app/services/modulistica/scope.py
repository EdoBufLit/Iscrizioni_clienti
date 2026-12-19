from fastapi import Depends, HTTPException, Request
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app import audit
from app.db import get_db
from app.models import AdminRole, Organization
from app.models_modulistica import Template, Version
from app.services.org_admin_sessions import get_current_org_admin_from_request

session = Depends(get_db)


def org_admin(request: Request, db: Session = session):
    admin = get_current_org_admin_from_request(request, db)
    if not admin or admin.role != AdminRole.ORG_ADMIN or not admin.org_id:
        raise HTTPException(401, "Sessione non valida")
    organization(db, admin.org_id)
    return admin


def organization(db, org_id, lock=False):
    q = db.query(Organization).filter_by(id=org_id, is_active=True, deleted_at=None)
    org = (q.with_for_update() if lock else q).first()
    if not org:
        raise HTTPException(403, "Associazione non attiva")
    return org


def visible(org_id):
    if org_id is None:
        return Template.org_id.is_(None)
    return or_(
        Template.org_id == org_id,
        Template.org_id.is_(None) & Template.available.is_(True),
    )


def template(db, org_id, key, *, edit=False, active=False):
    q = db.query(Template).filter(Template.id == key, visible(org_id))
    if edit:
        q = q.filter_by(org_id=org_id).with_for_update()
    if active:
        q = q.filter_by(available=True)
    return require(q.first())


def require(row):
    if row is None:
        raise HTTPException(404, "Risorsa non disponibile")
    return row


def version(db, model, revision=None):
    return require(
        db.query(Version)
        .filter_by(template_id=model.id, revision=revision or model.revision)
        .first()
    )


def current(db, admin, selection):
    model = template(db, admin.org_id, selection.template_id, active=True)
    if model.revision != selection.revision:
        raise HTTPException(
            409, "Modello aggiornato. Ricarica e ricontrolla l’anteprima."
        )
    return version(db, model)


def record(db, admin, action, key, **metadata):
    audit.log_operation(
        db,
        "modulistica." + action,
        "modulistica_" + action.split(".")[0],
        entity_id=key,
        actor_admin_id=admin.id,
        org_id=admin.org_id,
        actor_role=admin.role.value,
        metadata=metadata or None,
    )
