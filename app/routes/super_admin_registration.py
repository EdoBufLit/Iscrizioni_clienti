import re
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app import audit
from app.db import get_db
from app.middleware import get_client_ip
from app.models import Organization
from app.routes.super_admin_shared import (
    _normalize_tag_culture,
    _require_recent_super_admin_step_up,
    _require_super_admin,
    _serialize_organization_row,
)
from app.services.numbering_scopes import (
    NUMBERING_MODE_SHARED_ASSONAM,
    get_target_scope_for_mode,
)
from app.services.org_branding import sanitize_card_email_subject_template

router = APIRouter()


class CreateOrganization(BaseModel):
    name: str
    slug: Optional[str] = None
    club_display_name: Optional[str] = None
    card_email_subject: Optional[str] = None
    card_logo_url: Optional[str] = None
    description: Optional[str] = None
    description_short: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    province: Optional[str] = None
    postal_code: Optional[str] = None
    country: str = "Italy"
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    whatsapp_e164: Optional[str] = None
    website: Optional[str] = None
    is_active: bool = True
    auto_approve_signup: bool = False
    require_membership_document: bool = False
    adults_only_banner_enabled: bool = False
    accounting_enabled: bool = False
    custom_membership_types_enabled: bool = False
    numbering_mode: Optional[Literal["shared_assonam", "dedicated"]] = None


@router.post("/organizations", dependencies=[Depends(_require_recent_super_admin_step_up)])
def create_organization(
    request: Request,
    body: CreateOrganization,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)

    # Slug Logic
    slug = body.slug
    if not slug:
        slug = re.sub(r"[^a-z0-9]+", "-", body.name.lower()).strip("-")

    # Unique check
    if db.query(Organization).filter(Organization.slug == slug).first():
        raise HTTPException(status_code=409, detail="Slug already exists")

    description = body.description
    if not description and body.description_short:
        description = body.description_short

    normalized_name = _normalize_tag_culture(body.name) or body.name
    normalized_club_display_name = _normalize_tag_culture(body.club_display_name)
    normalized_card_email_subject = sanitize_card_email_subject_template(
        _normalize_tag_culture(body.card_email_subject)
    )

    org = Organization(
        name=normalized_name,
        slug=slug,
        club_display_name=normalized_club_display_name,
        card_email_subject=normalized_card_email_subject,
        card_logo_url=body.card_logo_url,
        description=description,
        address_line1=body.address_line1,
        address_line2=body.address_line2,
        city=body.city,
        province=body.province,
        postal_code=body.postal_code,
        country=body.country,
        email=body.email,
        phone=body.phone,
        whatsapp_e164=body.whatsapp_e164,
        website=body.website,
        is_active=body.is_active,
        auto_approve_signup=body.auto_approve_signup,
        require_membership_document=body.require_membership_document,
        adults_only_banner_enabled=body.adults_only_banner_enabled,
        accounting_enabled=body.accounting_enabled,
        custom_membership_types_enabled=body.custom_membership_types_enabled,
        created_by_admin_id=admin.id,
    )
    db.add(org)
    db.flush()
    target_scope = get_target_scope_for_mode(
        db,
        org=org,
        numbering_mode=body.numbering_mode or NUMBERING_MODE_SHARED_ASSONAM,
    )
    org.numbering_scope_id = target_scope.id
    db.commit()
    db.refresh(org)

    audit.log_operation(
        db,
        action="org.create",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="super_admin",
        metadata=body.model_dump(exclude_unset=True),
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(org)

    return _serialize_organization_row(
        org,
        card_min=None,
        card_max=None,
    )
