# Extracted from app.routes.super_admin during Phase 5; behavior and route order are unchanged.
import logging
from app.db import get_db
from app.models import AdminUser, Organization
from app.services.numbering_scopes import get_numbering_mode
from app.services.super_admin_auth import require_recent_step_up, resolve_super_admin_session
from fastapi import Depends, Request
from sqlalchemy.orm import Session
from typing import Optional

logger = logging.getLogger("app.routes.super_admin")

def _require_super_admin(request: Request, db: Session) -> AdminUser:
    return resolve_super_admin_session(request, db).admin

def _require_recent_super_admin_step_up(
    request: Request,
    db: Session = Depends(get_db),
) -> AdminUser:
    return require_recent_step_up(request, db).admin

def _serialize_organization_row(
    org: Organization,
    *,
    card_min: Optional[int],
    card_max: Optional[int],
    affiliation_application_id: Optional[int] = None,
    affiliation_status: Optional[str] = None,
    affiliation_activation_pending: bool = False,
):
    numbering_scope = getattr(org, "numbering_scope", None)
    return {
        "id": org.id,
        "name": org.name,
        "slug": org.slug,
        "email": org.email,
        "phone": org.phone,
        "whatsapp_e164": org.whatsapp_e164,
        "club_display_name": org.club_display_name,
        "card_email_subject": org.card_email_subject,
        "card_logo_url": org.card_logo_url,
        "description": org.description,
        "is_active": bool(org.is_active),
        "is_archived": org.deleted_at is not None,
        "last_low_cards_alert_at": org.last_low_cards_alert_at.isoformat()
        if org.last_low_cards_alert_at
        else None,
        "deleted_at": org.deleted_at,
        "created_at": org.created_at,
        "city": org.city,
        "province": org.province,
        "auto_approve_signup": bool(org.auto_approve_signup),
        "require_membership_document": bool(
            getattr(org, "require_membership_document", False)
        ),
        "adults_only_banner_enabled": bool(
            getattr(org, "adults_only_banner_enabled", False)
        ),
        "custom_membership_types_enabled": bool(
            getattr(org, "custom_membership_types_enabled", False)
        ),
        "accounting_enabled": bool(org.accounting_enabled),
        "communications_enabled": bool(org.communications_enabled),
        "card_min": card_min,
        "card_max": card_max,
        "numbering_mode": get_numbering_mode(org),
        "numbering_scope_id": getattr(org, "numbering_scope_id", None),
        "numbering_scope_name": getattr(numbering_scope, "name", None),
        "numbering_scope_type": getattr(numbering_scope, "scope_type", None),
        "affiliation_application_id": affiliation_application_id,
        "affiliation_status": affiliation_status,
        "affiliation_activation_pending": affiliation_activation_pending,
    }

def _normalize_tag_culture(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    return value.replace("T.A.G.", "TAG")
