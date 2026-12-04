from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models_affiliation import AffiliationApplication


def require_no_pending_affiliation_access(db: Session, org_id: int | None) -> None:
    if org_id is None:
        return
    pending = db.query(AffiliationApplication.id).filter(
        AffiliationApplication.approved_org_id == org_id,
        AffiliationApplication.pending_org_admin_id.isnot(None),
    ).first()
    if pending is not None:
        raise HTTPException(
            status_code=409,
            detail="L’accesso è in sospeso. Gestisci l’attivazione dalla pratica di affiliazione.",
        )
