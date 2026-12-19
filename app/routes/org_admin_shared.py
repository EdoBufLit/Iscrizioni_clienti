# Extracted from app.routes.org_admin during Phase 5; behavior and route order are unchanged.
import logging
from app.config import settings
from app.models import Organization
from app.services.email_sender import resolve_email_sender
from app.services.org_admin_sessions import get_current_org_admin_from_request
from app.services.whatsapp_provider import whatsapp_feature_enabled
from fastapi import HTTPException, Request
from pydantic import EmailStr, TypeAdapter
from sqlalchemy.orm import Session
from typing import Optional

logger = logging.getLogger("app.routes.org_admin")

_EMAIL_STR_ADAPTER = TypeAdapter(EmailStr)

def _get_current_org_admin(request: Request, db: Session):
    """Resolve the Org Admin session independently of any Super Admin login."""
    return get_current_org_admin_from_request(request, db)

def _normalize_tag_culture(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    return value.replace("T.A.G.", "TAG")

def _normalize_optional_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None

def _validate_optional_email(value: Optional[str], *, field_name: str) -> Optional[str]:
    normalized = _normalize_optional_text(value)
    if normalized is None:
        return None
    try:
        return str(_EMAIL_STR_ADAPTER.validate_python(normalized))
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"{field_name} non valida.",
        ) from exc

def _serialize_communications_sender(sender) -> dict[str, object]:
    return {
        "from_name": sender.from_name,
        "from_email": sender.from_email,
        "from_header": sender.from_header,
        "reply_to": sender.reply_to,
        "selected_mode": sender.selected_mode,
        "fallback_used": sender.fallback_used,
    }

def _serialize_org_admin_communications_settings(
    org: Organization,
) -> dict[str, object]:
    system_sender = resolve_email_sender(mode="system")
    association_sender = resolve_email_sender(mode="association", association=org)
    whatsapp_enabled = whatsapp_feature_enabled()
    return {
        "communications_enabled": bool(org.communications_enabled),
        "whatsapp_enabled": whatsapp_enabled,
        "whatsapp_provider": settings.WHATSAPP_PROVIDER,
        "whatsapp_evolution_enabled": whatsapp_enabled,
        "sender_email_local_part": org.sender_email_local_part,
        "email_from_name_override": org.email_from_name_override,
        "reply_to_email": org.reply_to_email,
        "booking_whatsapp_reminder_enabled": bool(getattr(org, "booking_whatsapp_reminder_enabled", False)),
        "booking_whatsapp_reminder_hours_before": int(
            getattr(org, "booking_whatsapp_reminder_hours_before", 24) or 24
        ),
        "booking_whatsapp_reminder_template": getattr(org, "booking_whatsapp_reminder_template", None),
        "mail_from_domain": (settings.MAIL_FROM_DOMAIN or "").strip().lower() or None,
        "system_email_sender": _serialize_communications_sender(system_sender),
        "association_email_sender": _serialize_communications_sender(association_sender),
    }
