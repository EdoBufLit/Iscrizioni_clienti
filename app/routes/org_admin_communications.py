from app.time_utils import utcnow_naive
from app.response_contracts import CommunicationSettings, CommunicationUsage, read_responses
# Extracted from app.routes.org_admin during Phase 5; behavior and route order are unchanged.
import os
from app import audit
from app.db import get_db
from app.middleware import get_client_ip
from app.models import AdminUser, Form as AssociationForm, EmailBuilderAsset, EmailCampaign, EmailCampaignRecipient, EmailTemplate, Member, Organization, WhatsAppAutomation
from app.services.card_identity import card_namespace, card_number_label
from app.services.communications_email_usage import calculate_org_monthly_email_usage
from app.services.email_builder_assets import enforce_email_builder_asset_request_size_from_headers, save_email_builder_asset_file
from app.services.email_campaigns import ALLOWED_AUDIENCE_TYPES, RECIPIENT_MODE_ALL_MEMBERS, RECIPIENT_MODE_SELECTED_MEMBERS, RECIPIENT_STATUS_FAILED, RECIPIENT_STATUS_PROCESSING, RECIPIENT_STATUS_QUEUED, RECIPIENT_STATUS_SENT, campaign_status_counts, communication_purpose_for_template_type, create_campaign_draft, deserialize_selected_member_ids, normalize_recipient_mode, resolve_audience_recipients, send_campaign, send_test_email_now, update_campaign_draft
from app.services.email_sender import resolve_email_sender, sanitize_email_local_part
from app.services.email_templates import AVAILABLE_TEMPLATE_VARIABLES, EMAIL_EDITOR_STATUS_DRAFT, EMAIL_TEMPLATE_CHANNEL, EMAIL_TEMPLATE_TYPE_GENERIC_NOTICE, build_linked_form_url, build_template_context, decorate_rendered_email, normalize_email_design, normalize_email_editor_status, normalize_email_template_type, normalize_template_bodies, normalize_template_channel, normalize_template_scope, render_template_content
from app.services.file_deletion import enqueue_file_deletion
from app.services.member_activity import get_member_lifecycle_status, is_member_active
from app.services.whatsapp_automations import ALLOWED_WHATSAPP_PHONE_SOURCES, ALLOWED_WHATSAPP_RECIPIENTS, ALLOWED_WHATSAPP_SOURCES, ALLOWED_WHATSAPP_TRIGGERS, apply_whatsapp_automation_updates, serialize_whatsapp_automation
from app.utils import PermanentEmailDeliveryError, RetryableEmailDeliveryError, send_email_via_transport_low_level
from datetime import datetime
from fastapi import Depends, File, Form, HTTPException, Query, Request, UploadFile, APIRouter
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import String, cast, func, or_
from sqlalchemy.orm import Session, defer, joinedload
from typing import Optional
from app.routes.org_admin_shared import _get_current_org_admin, _normalize_optional_text, _normalize_tag_culture, _serialize_communications_sender, _serialize_org_admin_communications_settings, _validate_optional_email

router = APIRouter()

def _normalize_org_communications_update(
    update_data: dict[str, object],
) -> dict[str, object]:
    normalized = dict(update_data)

    if "sender_email_local_part" in normalized:
        raw_local_part = _normalize_optional_text(
            normalized.get("sender_email_local_part")  # type: ignore[arg-type]
        )
        normalized["sender_email_local_part"] = (
            sanitize_email_local_part(raw_local_part) if raw_local_part else None
        )

    if "email_from_name_override" in normalized:
        raw_override = _normalize_optional_text(
            normalized.get("email_from_name_override")  # type: ignore[arg-type]
        )
        normalized["email_from_name_override"] = (
            _normalize_tag_culture(raw_override) if raw_override else None
        )

    if "reply_to_email" in normalized:
        normalized["reply_to_email"] = _validate_optional_email(
            normalized.get("reply_to_email"),  # type: ignore[arg-type]
            field_name="reply_to_email",
        )

    if "booking_whatsapp_reminder_hours_before" in normalized:
        try:
            hours_before = int(normalized.get("booking_whatsapp_reminder_hours_before") or 24)
        except Exception:
            hours_before = 24
        normalized["booking_whatsapp_reminder_hours_before"] = min(max(hours_before, 1), 336)

    if "booking_whatsapp_reminder_template" in normalized:
        normalized["booking_whatsapp_reminder_template"] = _normalize_optional_text(
            normalized.get("booking_whatsapp_reminder_template")  # type: ignore[arg-type]
        )

    return normalized

COMMUNICATIONS_MODULE_LOCKED_MESSAGE = (
    "Modulo Comunicazioni non attivo. Contatta ASSONAM per abilitarlo."
)

def _require_active_communications_module(org: Organization) -> None:
    if not bool(org.communications_enabled):
        raise HTTPException(
            status_code=403,
            detail=COMMUNICATIONS_MODULE_LOCKED_MESSAGE,
        )

def _campaign_recipient_stats(
    db: Session,
    association_id: int,
    campaign_ids: list[int],
) -> dict[int, tuple[int, dict[str, int]]]:
    """Aggregate recipient totals and delivery states without loading rows."""
    empty_counts = {
        RECIPIENT_STATUS_QUEUED: 0,
        RECIPIENT_STATUS_PROCESSING: 0,
        RECIPIENT_STATUS_SENT: 0,
        RECIPIENT_STATUS_FAILED: 0,
    }
    result = {campaign_id: [0, dict(empty_counts)] for campaign_id in campaign_ids}
    if not campaign_ids:
        return {}
    rows = (
        db.query(
            EmailCampaignRecipient.campaign_id,
            EmailCampaignRecipient.delivery_status,
            func.count(EmailCampaignRecipient.id),
        )
        .filter(
            EmailCampaignRecipient.association_id == association_id,
            EmailCampaignRecipient.campaign_id.in_(campaign_ids),
        )
        .group_by(EmailCampaignRecipient.campaign_id, EmailCampaignRecipient.delivery_status)
        .all()
    )
    for campaign_id, delivery_status, count in rows:
        total_and_counts = result.get(campaign_id)
        if total_and_counts is None:
            continue
        total_and_counts[0] += int(count or 0)
        normalized = (delivery_status or "").strip().lower()
        if normalized in total_and_counts[1]:
            total_and_counts[1][normalized] += int(count or 0)
    return {
        campaign_id: (total_and_counts[0], total_and_counts[1])
        for campaign_id, total_and_counts in result.items()
    }

def _serialize_email_campaign(
    campaign: EmailCampaign,
    *,
    include_body: bool = False,
    recipient_count: int | None = None,
    recipient_status_counts: dict[str, int] | None = None,
) -> dict[str, object]:
    if recipient_count is None or recipient_status_counts is None:
        recipients = list(campaign.recipients or [])
        if recipient_count is None:
            recipient_count = len(recipients)
        if recipient_status_counts is None:
            recipient_status_counts = campaign_status_counts(recipients)
    recipient_mode = normalize_recipient_mode(
        getattr(campaign, "recipient_mode", None) or RECIPIENT_MODE_ALL_MEMBERS
    )
    selected_member_ids = deserialize_selected_member_ids(
        getattr(campaign, "selected_member_ids_json", None)
    )
    selected_member_count = len(selected_member_ids)
    target_summary = (
        f"{selected_member_count} socio selezionato"
        if selected_member_count == 1
        else f"{selected_member_count} soci selezionati"
    ) if recipient_mode == RECIPIENT_MODE_SELECTED_MEMBERS else (
        "Tutti i soci"
    )
    payload = {
        "id": campaign.id,
        "association_id": campaign.association_id,
        "name": campaign.name,
        "source_template_id": getattr(campaign, "source_template_id", None),
        "template_type": normalize_email_template_type(
            getattr(campaign, "template_type", None)
            or getattr(getattr(campaign, "source_template", None), "template_type", None)
            or EMAIL_TEMPLATE_TYPE_GENERIC_NOTICE
        ),
        "communication_purpose": communication_purpose_for_template_type(
            getattr(campaign, "template_type", None)
            or getattr(getattr(campaign, "source_template", None), "template_type", None)
            or EMAIL_TEMPLATE_TYPE_GENERIC_NOTICE
        ),
        "subject": campaign.subject,
        "audience_type": campaign.audience_type,
        "recipient_mode": recipient_mode,
        "selected_member_ids": selected_member_ids,
        "selected_member_count": selected_member_count,
        "target_summary": target_summary,
        "status": campaign.status,
        "editor_status": normalize_email_editor_status(
            getattr(campaign, "editor_status", None) or EMAIL_EDITOR_STATUS_DRAFT
        ),
        "created_at": campaign.created_at.isoformat() if campaign.created_at else None,
        "scheduled_at": campaign.scheduled_at.isoformat() if campaign.scheduled_at else None,
        "sent_at": campaign.sent_at.isoformat() if campaign.sent_at else None,
        "recipient_count": recipient_count,
        "planned_recipient_count": recipient_count or selected_member_count,
        "recipient_status_counts": recipient_status_counts,
        "design": normalize_email_design(getattr(campaign, "design_json", None)),
        "linked_form_id": getattr(campaign, "linked_form_id", None),
        "linked_form": _serialize_form_summary(getattr(campaign, "linked_form", None)),
        "source_template": _serialize_email_template(getattr(campaign, "source_template", None))
        if getattr(campaign, "source_template", None) is not None
        else None,
        "created_by": (
            {
                "id": campaign.created_by_user.id,
                "email": campaign.created_by_user.email,
            }
            if campaign.created_by_user is not None
            else None
        ),
    }
    if include_body:
        payload["body_html"] = campaign.body_html
        payload["body_text"] = campaign.body_text
        payload["grapesjs_project_json"] = getattr(campaign, "grapesjs_project_json", None)
        payload["mjml_source"] = getattr(campaign, "mjml_source", None)
        payload["compiled_html"] = getattr(campaign, "compiled_html", None)
    return payload

def _serialize_email_campaign_recipient(
    recipient: EmailCampaignRecipient,
) -> dict[str, object]:
    return {
        "id": recipient.id,
        "campaign_id": recipient.campaign_id,
        "association_id": recipient.association_id,
        "user_id": recipient.user_id,
        "recipient_email": recipient.recipient_email,
        "recipient_name": recipient.recipient_name,
        "provider_message_id": recipient.provider_message_id,
        "delivery_status": recipient.delivery_status,
        "error_message": recipient.error_message,
        "created_at": recipient.created_at.isoformat() if recipient.created_at else None,
        "sent_at": recipient.sent_at.isoformat() if recipient.sent_at else None,
    }

def _serialize_email_template(
    template: EmailTemplate | None,
    *,
    include_body: bool = False,
) -> dict[str, object] | None:
    if template is None:
        return None
    payload = {
        "id": template.id,
        "association_id": template.association_id,
        "is_system": bool(template.is_system),
        "name": template.name,
        "category": template.category,
        "template_type": normalize_email_template_type(
            getattr(template, "template_type", None)
            or getattr(template, "category", None)
            or EMAIL_TEMPLATE_TYPE_GENERIC_NOTICE
        ),
        "subject": template.subject,
        "channel": template.channel,
        "is_active": bool(template.is_active),
        "editor_status": normalize_email_editor_status(
            getattr(template, "editor_status", None) or EMAIL_EDITOR_STATUS_DRAFT
        ),
        "created_by_user_id": template.created_by_user_id,
        "created_at": template.created_at.isoformat() if template.created_at else None,
        "updated_at": template.updated_at.isoformat() if template.updated_at else None,
        "is_editable": not bool(template.is_system),
        "is_duplicable": True,
        "scope": "system" if template.is_system else "association",
        "design": normalize_email_design(getattr(template, "design_json", None)),
        "linked_form_id": getattr(template, "linked_form_id", None),
        "linked_form": _serialize_form_summary(getattr(template, "linked_form", None)),
    }
    if include_body:
        payload["body_html"] = template.body_html
        payload["body_text"] = template.body_text
        payload["grapesjs_project_json"] = getattr(template, "grapesjs_project_json", None)
        payload["mjml_source"] = getattr(template, "mjml_source", None)
        payload["compiled_html"] = getattr(template, "compiled_html", None)
    return payload

def _serialize_email_builder_asset(asset: EmailBuilderAsset) -> dict[str, object]:
    return {
        "id": asset.id,
        "association_id": asset.association_id,
        "created_by_user_id": asset.created_by_user_id,
        "name": asset.name,
        "file_name": asset.file_name,
        "mime_type": asset.mime_type,
        "size_bytes": asset.size_bytes,
        "storage_path": asset.storage_path,
        "public_url": asset.public_url,
        "created_at": asset.created_at.isoformat() if asset.created_at else None,
        "updated_at": asset.updated_at.isoformat() if asset.updated_at else None,
    }

def _resolve_email_builder_bodies(
    *,
    body_html: str | None,
    body_text: str | None,
    compiled_html: str | None,
) -> tuple[str | None, str | None, str | None]:
    normalized_compiled = (compiled_html or "").strip() or None
    normalized_html = normalized_compiled or body_html
    resolved_html, resolved_text = normalize_template_bodies(
        body_html=normalized_html,
        body_text=body_text,
    )
    return resolved_html, resolved_text, normalized_compiled or resolved_html

def _serialize_form_summary(form: AssociationForm | None) -> dict[str, object] | None:
    if form is None:
        return None
    public_path = (
        f"/forms/{form.organization.slug}/{form.public_slug}"
        if form.organization is not None and getattr(form.organization, "slug", None)
        else f"/forms/{form.public_slug}"
    )
    return {
        "id": form.id,
        "title": form.title,
        "public_slug": form.public_slug,
        "public_path": public_path,
        "public_url": build_linked_form_url(
            association=form.organization,
            linked_form=form,
        ),
    }

def _get_email_template_for_admin(
    db: Session,
    *,
    admin: AdminUser,
    template_id: int,
) -> EmailTemplate:
    template = (
        db.query(EmailTemplate)
        .filter(
            EmailTemplate.id == template_id,
            or_(
                EmailTemplate.is_system.is_(True),
                EmailTemplate.association_id == admin.org_id,
            ),
            EmailTemplate.channel == EMAIL_TEMPLATE_CHANNEL,
        )
        .first()
    )
    if template is None:
        raise HTTPException(status_code=404, detail="Template non trovato.")
    return template

def _normalize_template_name(value: str | None) -> str:
    normalized = _normalize_optional_text(value)
    if normalized is None:
        raise HTTPException(status_code=422, detail="Nome template obbligatorio.")
    return normalized

def _normalize_template_subject(value: str | None) -> str:
    normalized = _normalize_optional_text(value)
    if normalized is None:
        raise HTTPException(status_code=422, detail="Oggetto template obbligatorio.")
    return normalized

def _resolve_optional_linked_form_for_admin(
    db: Session,
    *,
    admin: AdminUser,
    form_id: int | None,
) -> AssociationForm | None:
    if form_id in (None, 0):
        return None
    form = (
        db.query(AssociationForm)
        .options(joinedload(AssociationForm.organization))
        .filter(
            AssociationForm.id == int(form_id),
            AssociationForm.association_id == admin.org_id,
        )
        .first()
    )
    if form is None:
        raise HTTPException(status_code=422, detail="Form collegato non trovato.")
    return form

def _resolve_optional_source_template_for_admin(
    db: Session,
    *,
    admin: AdminUser,
    template_id: int | None,
) -> EmailTemplate | None:
    if template_id in (None, 0):
        return None
    return _get_email_template_for_admin(db, admin=admin, template_id=int(template_id))

class PutOrgCommunicationSettings(BaseModel):
    sender_email_local_part: Optional[str] = None
    email_from_name_override: Optional[str] = None
    reply_to_email: Optional[str] = None
    booking_whatsapp_reminder_enabled: Optional[bool] = None
    booking_whatsapp_reminder_hours_before: Optional[int] = Field(default=None, ge=1, le=336)
    booking_whatsapp_reminder_template: Optional[str] = Field(default=None, max_length=4000)

class SendOrgCommunicationTestEmailBody(BaseModel):
    to_email: EmailStr

class CreateEmailCampaignBody(BaseModel):
    name: Optional[str] = Field(default=None, max_length=160)
    subject: str = Field(min_length=1, max_length=255)
    body_html: Optional[str] = None
    body_text: Optional[str] = None
    compiled_html: Optional[str] = None
    mjml_source: Optional[str] = None
    grapesjs_project_json: Optional[dict[str, object]] = None
    audience_type: str
    recipient_mode: str = Field(default=RECIPIENT_MODE_ALL_MEMBERS, max_length=40)
    member_ids: list[int] = Field(default_factory=list)
    scheduled_at: Optional[datetime] = None
    design: Optional[dict[str, object]] = None
    linked_form_id: Optional[int] = None
    source_template_id: Optional[int] = None
    template_type: Optional[str] = Field(default=None, max_length=80)
    editor_status: Optional[str] = Field(default=None, max_length=40)

class CreateEmailTemplateBody(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    category: Optional[str] = Field(default=None, max_length=80)
    template_type: Optional[str] = Field(default=None, max_length=80)
    subject: str = Field(min_length=1, max_length=255)
    body_html: Optional[str] = None
    body_text: Optional[str] = None
    compiled_html: Optional[str] = None
    mjml_source: Optional[str] = None
    grapesjs_project_json: Optional[dict[str, object]] = None
    channel: str = Field(default=EMAIL_TEMPLATE_CHANNEL, max_length=40)
    editor_status: Optional[str] = Field(default=None, max_length=40)
    design: Optional[dict[str, object]] = None
    linked_form_id: Optional[int] = None

class UpdateEmailTemplateBody(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    category: Optional[str] = Field(default=None, max_length=80)
    template_type: Optional[str] = Field(default=None, max_length=80)
    subject: str = Field(min_length=1, max_length=255)
    body_html: Optional[str] = None
    body_text: Optional[str] = None
    compiled_html: Optional[str] = None
    mjml_source: Optional[str] = None
    grapesjs_project_json: Optional[dict[str, object]] = None
    channel: str = Field(default=EMAIL_TEMPLATE_CHANNEL, max_length=40)
    is_active: Optional[bool] = None
    editor_status: Optional[str] = Field(default=None, max_length=40)
    design: Optional[dict[str, object]] = None
    linked_form_id: Optional[int] = None

class DuplicateEmailTemplateBody(BaseModel):
    name: Optional[str] = Field(default=None, max_length=160)

class RenderEmailTemplatePreviewBody(BaseModel):
    template_id: Optional[int] = None
    subject: Optional[str] = None
    body_html: Optional[str] = None
    body_text: Optional[str] = None
    compiled_html: Optional[str] = None
    mjml_source: Optional[str] = None
    grapesjs_project_json: Optional[dict[str, object]] = None
    design: Optional[dict[str, object]] = None
    linked_form_id: Optional[int] = None

class SendCommunicationBuilderTestBody(BaseModel):
    to_email: EmailStr
    subject: str = Field(min_length=1, max_length=255)
    body_html: Optional[str] = None
    body_text: Optional[str] = None
    compiled_html: Optional[str] = None
    design: Optional[dict[str, object]] = None
    linked_form_id: Optional[int] = None
    message_name: Optional[str] = Field(default=None, max_length=160)

class CreateCampaignFromTemplateBody(BaseModel):
    template_id: int = Field(ge=1)
    name: Optional[str] = Field(default=None, max_length=160)
    subject: Optional[str] = Field(default=None, max_length=255)
    linked_form_id: Optional[int] = None
    audience_type: str
    recipient_mode: str = Field(default=RECIPIENT_MODE_ALL_MEMBERS, max_length=40)
    member_ids: list[int] = Field(default_factory=list)
    scheduled_at: Optional[datetime] = None
    design: Optional[dict[str, object]] = None

class UpsertWhatsAppAutomationBody(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    form_id: Optional[int] = Field(default=None, ge=1)
    source_type: str = Field(default="public_form", max_length=40)
    trigger_event: str = Field(default="form_submitted", max_length=40)
    recipient_type: str = Field(default="submitter", max_length=40)
    phone_source: str = Field(default="form_field", max_length=40)
    phone_field_key: Optional[str] = Field(default=None, max_length=64)
    custom_phone: Optional[str] = Field(default=None, max_length=40)
    template_name: str = Field(min_length=1, max_length=160)
    template_body: str = Field(min_length=1, max_length=4000)
    is_active: bool = True

@router.get("/communications/settings", responses=read_responses(CommunicationSettings, 401))
def get_communications_settings(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return _serialize_org_admin_communications_settings(admin.organization)

@router.get("/communications/usage", responses=read_responses(CommunicationUsage, 401, 403))
def get_communications_usage(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    return calculate_org_monthly_email_usage(db, org_id=admin.org_id)

@router.put("/communications/settings")
def put_communications_settings(
    request: Request,
    body: PutOrgCommunicationSettings,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org = admin.organization
    _require_active_communications_module(org)
    update_data = _normalize_org_communications_update(body.model_dump(exclude_unset=True))

    for key, value in update_data.items():
        setattr(org, key, value)

    db.commit()
    db.refresh(org)

    audit.log_operation(
        db,
        action="org.communications_settings.update",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="org_admin",
        metadata=update_data,
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "ok": True,
        "settings": _serialize_org_admin_communications_settings(org),
    }

@router.post("/communications/test-email")
def send_communications_test_email(
    request: Request,
    body: SendOrgCommunicationTestEmailBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    org = admin.organization
    _require_active_communications_module(org)
    try:
        provider_message_id = send_test_email_now(
            organization=org,
            to_email=str(body.to_email),
            requested_by_user_id=admin.id,
        )
    except PermanentEmailDeliveryError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except RetryableEmailDeliveryError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    sender = resolve_email_sender(mode="association", association=org)
    return {
        "ok": True,
        "provider_message_id": provider_message_id,
        "sender": _serialize_communications_sender(sender),
        "message": "Email di test inviata correttamente.",
    }

@router.get("/communications/templates")
def list_communication_templates(
    request: Request,
    scope: str = Query(default="all"),
    include_inactive: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    normalized_scope = normalize_template_scope(scope)
    query = (
        db.query(EmailTemplate)
        .options(
            joinedload(EmailTemplate.linked_form).joinedload(AssociationForm.organization),
        )
        .filter(EmailTemplate.channel == EMAIL_TEMPLATE_CHANNEL)
        .order_by(
            EmailTemplate.is_system.desc(),
            EmailTemplate.name.asc(),
            EmailTemplate.id.desc(),
        )
    )
    if normalized_scope == "system":
        query = query.filter(EmailTemplate.is_system.is_(True))
    elif normalized_scope == "association":
        query = query.filter(
            EmailTemplate.is_system.is_(False),
            EmailTemplate.association_id == admin.org_id,
        )
    else:
        query = query.filter(
            or_(
                EmailTemplate.is_system.is_(True),
                EmailTemplate.association_id == admin.org_id,
            )
        )
    if not include_inactive:
        query = query.filter(EmailTemplate.is_active.is_(True))

    items = query.all()
    return {
        "items": [_serialize_email_template(item) for item in items],
        "total": len(items),
        "scope": normalized_scope,
    }

@router.post("/communications/templates", status_code=201)
def create_communication_template(
    request: Request,
    body: CreateEmailTemplateBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    body_html, body_text, compiled_html = _resolve_email_builder_bodies(
        body_html=body.body_html,
        body_text=body.body_text,
        compiled_html=body.compiled_html,
    )
    template = EmailTemplate(
        association_id=admin.org_id,
        is_system=False,
        name=_normalize_template_name(body.name),
        category=_normalize_optional_text(body.category),
        template_type=normalize_email_template_type(body.template_type or body.category),
        subject=_normalize_template_subject(body.subject),
        body_html=body_html,
        body_text=body_text,
        editor_status=normalize_email_editor_status(body.editor_status or EMAIL_EDITOR_STATUS_DRAFT),
        design_json=normalize_email_design(body.design),
        grapesjs_project_json=body.grapesjs_project_json,
        mjml_source=_normalize_optional_text(body.mjml_source),
        compiled_html=compiled_html,
        linked_form_id=(
            _resolve_optional_linked_form_for_admin(db, admin=admin, form_id=body.linked_form_id).id
            if body.linked_form_id
            else None
        ),
        channel=normalize_template_channel(body.channel),
        is_active=True,
        created_by_user_id=admin.id,
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return {
        "ok": True,
        "template": _serialize_email_template(template, include_body=True),
    }

@router.get("/communications/templates/variables")
def get_communication_template_variables(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    fake_context = build_template_context(association=admin.organization, fake=True)
    return {
        "items": AVAILABLE_TEMPLATE_VARIABLES,
        "fake_context": fake_context,
    }

@router.post("/communications/templates/preview")
def preview_communication_template(
    request: Request,
    body: RenderEmailTemplatePreviewBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    template = None
    if body.template_id is not None:
        template = _get_email_template_for_admin(db, admin=admin, template_id=body.template_id)

    subject = _normalize_optional_text(body.subject) or (template.subject if template else None)
    body_html = _normalize_optional_text(body.body_html) if body.body_html is not None else (
        template.body_html if template else None
    )
    body_text = _normalize_optional_text(body.body_text) if body.body_text is not None else (
        template.body_text if template else None
    )
    compiled_html = _normalize_optional_text(body.compiled_html) if body.compiled_html is not None else (
        getattr(template, "compiled_html", None) if template else None
    )
    if subject is None:
        raise HTTPException(status_code=422, detail="Oggetto template obbligatorio.")
    linked_form = (
        _resolve_optional_linked_form_for_admin(db, admin=admin, form_id=body.linked_form_id)
        if body.linked_form_id is not None
        else getattr(template, "linked_form", None)
    )
    design = normalize_email_design(body.design if body.design is not None else getattr(template, "design_json", None))
    body_html, body_text, compiled_html = _resolve_email_builder_bodies(
        body_html=body_html,
        body_text=body_text,
        compiled_html=compiled_html,
    )
    rendered = render_template_content(
        subject=subject,
        body_html=compiled_html or body_html,
        body_text=body_text,
        association=admin.organization,
        fake=True,
        extra_context={
            "titolo_form": linked_form.title if linked_form is not None else "",
            "link_form_collegato": build_linked_form_url(
                association=admin.organization,
                linked_form=linked_form,
            ) or "",
        },
    )
    rendered = decorate_rendered_email(
        rendered,
        association=admin.organization,
        design=design,
        linked_form=linked_form,
    )
    return {
        "preview": {
            "subject": rendered.subject,
            "body_html": rendered.body_html,
            "body_text": rendered.body_text,
            "compiled_html": compiled_html,
        },
        "fake_context": rendered.context,
    }

@router.get("/communications/templates/{template_id}")
def get_communication_template_detail(
    template_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    template = _get_email_template_for_admin(db, admin=admin, template_id=template_id)
    return {
        "template": _serialize_email_template(template, include_body=True),
    }

@router.put("/communications/templates/{template_id}")
def update_communication_template(
    template_id: int,
    request: Request,
    body: UpdateEmailTemplateBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    template = _get_email_template_for_admin(db, admin=admin, template_id=template_id)
    if template.is_system:
        raise HTTPException(
            status_code=409,
            detail="I template di sistema non possono essere modificati direttamente.",
        )
    if template.association_id != admin.org_id:
        raise HTTPException(status_code=404, detail="Template non trovato.")

    body_html, body_text, compiled_html = _resolve_email_builder_bodies(
        body_html=body.body_html,
        body_text=body.body_text,
        compiled_html=body.compiled_html,
    )
    template.name = _normalize_template_name(body.name)
    template.category = _normalize_optional_text(body.category)
    template.template_type = normalize_email_template_type(body.template_type or body.category or template.category)
    template.subject = _normalize_template_subject(body.subject)
    template.body_html = body_html
    template.body_text = body_text
    template.editor_status = normalize_email_editor_status(body.editor_status or getattr(template, "editor_status", None))
    template.design_json = normalize_email_design(body.design)
    template.grapesjs_project_json = body.grapesjs_project_json
    template.mjml_source = _normalize_optional_text(body.mjml_source)
    template.compiled_html = compiled_html
    template.linked_form_id = (
        _resolve_optional_linked_form_for_admin(db, admin=admin, form_id=body.linked_form_id).id
        if body.linked_form_id
        else None
    )
    template.channel = normalize_template_channel(body.channel)
    if body.is_active is not None:
        template.is_active = bool(body.is_active)
    db.commit()
    db.refresh(template)
    return {
        "ok": True,
        "template": _serialize_email_template(template, include_body=True),
    }

@router.post("/communications/templates/{template_id}/duplicate", status_code=201)
def duplicate_communication_template(
    template_id: int,
    request: Request,
    body: DuplicateEmailTemplateBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    template = _get_email_template_for_admin(db, admin=admin, template_id=template_id)
    duplicate = EmailTemplate(
        association_id=admin.org_id,
        is_system=False,
        name=_normalize_template_name(body.name or f"{template.name} (copia)"),
        category=template.category,
        template_type=getattr(template, "template_type", None) or normalize_email_template_type(template.category),
        subject=template.subject,
        body_html=template.body_html,
        body_text=template.body_text,
        editor_status=getattr(template, "editor_status", None) or EMAIL_EDITOR_STATUS_DRAFT,
        design_json=normalize_email_design(getattr(template, "design_json", None)),
        grapesjs_project_json=getattr(template, "grapesjs_project_json", None),
        mjml_source=getattr(template, "mjml_source", None),
        compiled_html=getattr(template, "compiled_html", None),
        linked_form_id=getattr(template, "linked_form_id", None),
        channel=template.channel,
        is_active=True,
        created_by_user_id=admin.id,
    )
    db.add(duplicate)
    db.commit()
    db.refresh(duplicate)
    return {
        "ok": True,
        "template": _serialize_email_template(duplicate, include_body=True),
    }

@router.post("/communications/templates/{template_id}/archive")
def archive_communication_template(
    template_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    template = _get_email_template_for_admin(db, admin=admin, template_id=template_id)
    if template.is_system:
        raise HTTPException(
            status_code=409,
            detail="I template di sistema non possono essere archiviati.",
        )
    if template.association_id != admin.org_id:
        raise HTTPException(status_code=404, detail="Template non trovato.")

    template.is_active = False
    db.commit()
    db.refresh(template)
    return {
        "ok": True,
        "template": _serialize_email_template(template, include_body=True),
    }

@router.delete("/communications/templates/{template_id}")
def delete_communication_template(
    template_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    template = _get_email_template_for_admin(db, admin=admin, template_id=template_id)
    if template.is_system:
        raise HTTPException(
            status_code=409,
            detail="I template di sistema non possono essere eliminati.",
        )
    if template.association_id != admin.org_id:
        raise HTTPException(status_code=404, detail="Template non trovato.")

    db.delete(template)
    db.commit()
    return {"ok": True}

@router.get("/communications/assets")
def list_communication_assets(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    items = (
        db.query(EmailBuilderAsset)
        .filter(EmailBuilderAsset.association_id == admin.org_id)
        .order_by(EmailBuilderAsset.created_at.desc(), EmailBuilderAsset.id.desc())
        .all()
    )
    return {
        "items": [_serialize_email_builder_asset(item) for item in items],
        "total": len(items),
    }

@router.post("/communications/assets", status_code=201)
async def upload_communication_asset(
    request: Request,
    file: UploadFile = File(...),
    name: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    enforce_email_builder_asset_request_size_from_headers(request.headers)
    rel_path, size_bytes, _sha = await save_email_builder_asset_file(file, org_id=admin.org_id)
    public_url = f"/uploads/{rel_path.replace(os.sep, '/')}"
    asset = EmailBuilderAsset(
        association_id=admin.org_id,
        created_by_user_id=admin.id,
        name=(name or file.filename or "Asset builder").strip()[:160] or "Asset builder",
        file_name=(file.filename or "asset").strip()[:255] or "asset",
        mime_type=file.content_type or "application/octet-stream",
        size_bytes=size_bytes,
        storage_path=rel_path.replace(os.sep, "/"),
        public_url=public_url,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return {"ok": True, "asset": _serialize_email_builder_asset(asset)}

@router.delete("/communications/assets/{asset_id}")
def delete_communication_asset(
    asset_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    asset = (
        db.query(EmailBuilderAsset)
        .filter(
            EmailBuilderAsset.id == asset_id,
            EmailBuilderAsset.association_id == admin.org_id,
        )
        .first()
    )
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset non trovato.")

    enqueue_file_deletion(db, asset.storage_path)
    db.delete(asset)
    db.commit()
    return {"ok": True, "deleted_asset_id": asset_id}

@router.get("/communications/whatsapp/automations")
def list_whatsapp_automations(
    request: Request,
    form_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    automations_query = (
        db.query(WhatsAppAutomation)
        .options(
            joinedload(WhatsAppAutomation.form).joinedload(AssociationForm.organization),
        )
        .filter(WhatsAppAutomation.association_id == admin.org_id)
        .order_by(
            WhatsAppAutomation.is_active.desc(),
            WhatsAppAutomation.updated_at.desc(),
            WhatsAppAutomation.id.desc(),
        )
    )
    if form_id is not None:
        automations_query = automations_query.filter(WhatsAppAutomation.form_id == form_id)
    items = automations_query.all()
    return {
        "items": [serialize_whatsapp_automation(item) for item in items],
        "total": len(items),
        "phone_source_options": sorted(ALLOWED_WHATSAPP_PHONE_SOURCES),
        "recipient_options": sorted(ALLOWED_WHATSAPP_RECIPIENTS),
        "source_options": sorted(ALLOWED_WHATSAPP_SOURCES),
        "trigger_options": sorted(ALLOWED_WHATSAPP_TRIGGERS),
    }

@router.post("/communications/whatsapp/automations", status_code=201)
def create_whatsapp_automation(
    request: Request,
    body: UpsertWhatsAppAutomationBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    form = _resolve_optional_linked_form_for_admin(db, admin=admin, form_id=body.form_id)
    automation = WhatsAppAutomation(
        association_id=admin.org_id,
        created_by_user_id=admin.id,
    )
    apply_whatsapp_automation_updates(
        automation,
        form=form,
        name=body.name,
        source_type=body.source_type,
        trigger_event=body.trigger_event,
        recipient_type=body.recipient_type,
        phone_source=body.phone_source,
        phone_field_key=body.phone_field_key,
        custom_phone=body.custom_phone,
        template_name=body.template_name,
        template_body=body.template_body,
        is_active=body.is_active,
    )
    db.add(automation)
    db.commit()
    db.refresh(automation)
    return {"ok": True, "automation": serialize_whatsapp_automation(automation)}

@router.put("/communications/whatsapp/automations/{automation_id}")
def update_whatsapp_automation(
    automation_id: int,
    request: Request,
    body: UpsertWhatsAppAutomationBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    automation = (
        db.query(WhatsAppAutomation)
        .options(
            joinedload(WhatsAppAutomation.form).joinedload(AssociationForm.organization),
        )
        .filter(
            WhatsAppAutomation.id == automation_id,
            WhatsAppAutomation.association_id == admin.org_id,
        )
        .first()
    )
    if automation is None:
        raise HTTPException(status_code=404, detail="Automazione WhatsApp non trovata.")
    form = _resolve_optional_linked_form_for_admin(db, admin=admin, form_id=body.form_id)
    apply_whatsapp_automation_updates(
        automation,
        form=form,
        name=body.name,
        source_type=body.source_type,
        trigger_event=body.trigger_event,
        recipient_type=body.recipient_type,
        phone_source=body.phone_source,
        phone_field_key=body.phone_field_key,
        custom_phone=body.custom_phone,
        template_name=body.template_name,
        template_body=body.template_body,
        is_active=body.is_active,
    )
    db.commit()
    db.refresh(automation)
    return {"ok": True, "automation": serialize_whatsapp_automation(automation)}

@router.delete("/communications/whatsapp/automations/{automation_id}")
def delete_whatsapp_automation(
    automation_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    automation = (
        db.query(WhatsAppAutomation)
        .filter(
            WhatsAppAutomation.id == automation_id,
            WhatsAppAutomation.association_id == admin.org_id,
        )
        .first()
    )
    if automation is None:
        raise HTTPException(status_code=404, detail="Automazione WhatsApp non trovata.")

    db.delete(automation)
    db.commit()
    return {"ok": True, "deleted_automation_id": automation_id}

@router.get("/communications/audience-estimate")
def get_communications_audience_estimate(
    request: Request,
    audience_type: str = Query(...),
    template_type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    normalized_audience = (audience_type or "").strip()
    # Calls from older clients did not include a campaign type and historically
    # received the marketing-consented estimate.  New clients pass the already
    # selected type, so service-message estimates include all eligible members.
    normalized_template_type = normalize_email_template_type(
        template_type or "newsletter"
    )
    communication_purpose = communication_purpose_for_template_type(
        normalized_template_type
    )
    recipients = resolve_audience_recipients(
        db,
        association_id=admin.org_id,
        audience_type=normalized_audience,
        require_marketing_consent=communication_purpose == "promotional",
    )
    return {
        "audience_type": normalized_audience,
        "count": len(recipients),
        "template_type": normalized_template_type,
        "communication_purpose": communication_purpose,
        "available_audiences": sorted(ALLOWED_AUDIENCE_TYPES),
    }

@router.get("/communications/member-search")
def search_communications_members(
    request: Request,
    q: Optional[str] = Query(default=None),
    limit: int = Query(default=10, ge=1, le=25),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    query = (
        db.query(Member)
        .filter(
            Member.org_id == admin.org_id,
            Member.deleted_at.is_(None),
        )
        .order_by(Member.last_name.asc(), Member.first_name.asc(), Member.id.desc())
    )
    normalized_query = (q or "").strip()
    if normalized_query:
        pattern = f"%{normalized_query}%"
        query = query.filter(
            or_(
                Member.first_name.ilike(pattern),
                Member.last_name.ilike(pattern),
                Member.email.ilike(pattern),
                cast(Member.card_no, String).ilike(pattern),
            )
        )

    members = query.limit(limit).all()
    current_time = utcnow_naive()
    return {
        "items": [
            {
                "id": member.id,
                "name": f"{member.first_name} {member.last_name}".strip() or member.email or f"Socio #{member.id}",
                "email": member.email,
                "card_no": member.card_no,
                "card_number": member.card_no,
                "card_namespace": card_namespace(member),
                "card_number_label": card_number_label(member),
                "status": get_member_lifecycle_status(member, now=current_time),
                "is_active": is_member_active(member, now=current_time),
            }
            for member in members
        ],
        "total": len(members),
        "query": normalized_query,
    }

@router.post("/communications/campaigns/from-template", status_code=201)
def create_communications_campaign_from_template(
    request: Request,
    body: CreateCampaignFromTemplateBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    template = _resolve_optional_source_template_for_admin(
        db,
        admin=admin,
        template_id=body.template_id,
    )
    if template is None:
        raise HTTPException(status_code=422, detail="Template sorgente obbligatorio.")
    campaign = create_campaign_draft(
        db,
        organization=admin.organization,
        created_by_user_id=admin.id,
        name=body.name or f"{template.name} - campagna",
        subject=body.subject or template.subject,
        body_html=template.body_html,
        body_text=template.body_text,
        audience_type=body.audience_type,
        recipient_mode=body.recipient_mode,
        selected_member_ids=body.member_ids,
        scheduled_at=body.scheduled_at,
        design=body.design or normalize_email_design(getattr(template, "design_json", None)),
        linked_form=_resolve_optional_linked_form_for_admin(
            db,
            admin=admin,
            form_id=body.linked_form_id if body.linked_form_id is not None else template.linked_form_id,
        ),
        source_template_id=template.id,
        template_type=getattr(template, "template_type", None),
        editor_status=EMAIL_EDITOR_STATUS_DRAFT,
        grapesjs_project_json=getattr(template, "grapesjs_project_json", None),
        mjml_source=getattr(template, "mjml_source", None),
        compiled_html=getattr(template, "compiled_html", None),
    )
    db.commit()
    campaign = (
        db.query(EmailCampaign)
        .options(
            joinedload(EmailCampaign.recipients),
            joinedload(EmailCampaign.created_by_user),
            joinedload(EmailCampaign.linked_form).joinedload(AssociationForm.organization),
            joinedload(EmailCampaign.source_template),
        )
        .filter(EmailCampaign.id == campaign.id)
        .first()
    )
    return {"ok": True, "campaign": _serialize_email_campaign(campaign, include_body=True)}

@router.post("/communications/campaigns/test-send")
def send_communications_builder_test(
    request: Request,
    body: SendCommunicationBuilderTestBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    linked_form = _resolve_optional_linked_form_for_admin(
        db,
        admin=admin,
        form_id=body.linked_form_id,
    )
    body_html, body_text, compiled_html = _resolve_email_builder_bodies(
        body_html=body.body_html,
        body_text=body.body_text,
        compiled_html=body.compiled_html,
    )
    rendered = render_template_content(
        subject=_normalize_template_subject(body.subject),
        body_html=compiled_html or body_html,
        body_text=body_text,
        association=admin.organization,
        fake=True,
        extra_context={
            "titolo_form": linked_form.title if linked_form is not None else "",
            "link_form_collegato": build_linked_form_url(
                association=admin.organization,
                linked_form=linked_form,
            ) or "",
            "nome_evento": body.message_name or "",
        },
    )
    rendered = decorate_rendered_email(
        rendered,
        association=admin.organization,
        design=normalize_email_design(body.design),
        linked_form=linked_form,
    )
    try:
        provider_message_id = send_email_via_transport_low_level(
            to_email=str(body.to_email),
            subject=rendered.subject,
            text_body=rendered.body_text or "",
            html_body=rendered.body_html,
            mode="association",
            association=admin.organization,
        )
    except PermanentEmailDeliveryError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except RetryableEmailDeliveryError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    sender = resolve_email_sender(mode="association", association=admin.organization)
    return {
        "ok": True,
        "provider_message_id": provider_message_id,
        "message": "Email di test builder inviata correttamente.",
        "preview": {
            "subject": rendered.subject,
            "body_html": rendered.body_html,
            "body_text": rendered.body_text,
        },
        "sender": _serialize_communications_sender(sender),
    }

@router.get("/communications/campaigns")
def list_communications_campaigns(
    request: Request,
    limit: int | None = Query(default=None, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    base_query = (
        db.query(EmailCampaign)
        .options(
            defer(EmailCampaign.body_html),
            defer(EmailCampaign.body_text),
            defer(EmailCampaign.compiled_html),
            defer(EmailCampaign.mjml_source),
            defer(EmailCampaign.grapesjs_project_json),
            joinedload(EmailCampaign.created_by_user),
            joinedload(EmailCampaign.linked_form).joinedload(AssociationForm.organization),
            joinedload(EmailCampaign.source_template).options(
                defer(EmailTemplate.body_html),
                defer(EmailTemplate.body_text),
                defer(EmailTemplate.compiled_html),
                defer(EmailTemplate.mjml_source),
                defer(EmailTemplate.grapesjs_project_json),
            ),
        )
        .filter(EmailCampaign.association_id == admin.org_id)
    )
    ordered_query = base_query.order_by(
        EmailCampaign.created_at.desc(), EmailCampaign.id.desc()
    )
    if limit is None and offset == 0:
        campaigns = ordered_query.all()
        total = len(campaigns)
    else:
        total = base_query.order_by(None).count()
        campaigns = (
            ordered_query.offset(offset).limit(limit)
            if limit is not None
            else ordered_query.offset(offset)
        ).all()
    recipient_stats = _campaign_recipient_stats(
        db, admin.org_id, [campaign.id for campaign in campaigns]
    )
    items = []
    for campaign in campaigns:
        recipient_count, status_counts = recipient_stats.get(
            campaign.id, (0, campaign_status_counts([]))
        )
        items.append(
            _serialize_email_campaign(
                campaign,
                recipient_count=recipient_count,
                recipient_status_counts=status_counts,
            )
        )
    return {
        "items": items,
        "total": total,
    }

@router.post("/communications/campaigns", status_code=201)
def create_communications_campaign(
    request: Request,
    body: CreateEmailCampaignBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    campaign = create_campaign_draft(
        db,
        organization=admin.organization,
        created_by_user_id=admin.id,
        name=body.name,
        subject=body.subject,
        body_html=body.body_html,
        body_text=body.body_text,
        audience_type=body.audience_type,
        recipient_mode=body.recipient_mode,
        selected_member_ids=body.member_ids,
        scheduled_at=body.scheduled_at,
        design=body.design,
        linked_form=_resolve_optional_linked_form_for_admin(
            db,
            admin=admin,
            form_id=body.linked_form_id,
        ),
        source_template_id=(
            _resolve_optional_source_template_for_admin(
                db,
                admin=admin,
                template_id=body.source_template_id,
            ).id
            if body.source_template_id
            else None
        ),
        template_type=body.template_type,
        editor_status=body.editor_status,
        grapesjs_project_json=body.grapesjs_project_json,
        mjml_source=body.mjml_source,
        compiled_html=body.compiled_html,
    )
    db.commit()
    campaign = (
        db.query(EmailCampaign)
        .options(
            joinedload(EmailCampaign.recipients),
            joinedload(EmailCampaign.created_by_user),
            joinedload(EmailCampaign.linked_form).joinedload(AssociationForm.organization),
            joinedload(EmailCampaign.source_template),
        )
        .filter(EmailCampaign.id == campaign.id)
        .first()
    )
    return {
        "ok": True,
        "campaign": _serialize_email_campaign(campaign, include_body=True),
    }

@router.get("/communications/campaigns/{campaign_id}")
def get_communications_campaign_detail(
    request: Request,
    campaign_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    campaign = (
        db.query(EmailCampaign)
        .options(
            joinedload(EmailCampaign.recipients),
            joinedload(EmailCampaign.created_by_user),
            joinedload(EmailCampaign.linked_form).joinedload(AssociationForm.organization),
            joinedload(EmailCampaign.source_template),
        )
        .filter(
            EmailCampaign.id == campaign_id,
            EmailCampaign.association_id == admin.org_id,
        )
        .first()
    )
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campagna non trovata.")

    return {
        "campaign": _serialize_email_campaign(campaign, include_body=True),
    }

@router.put("/communications/campaigns/{campaign_id}")
def update_communications_campaign(
    request: Request,
    campaign_id: int,
    body: CreateEmailCampaignBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    campaign = (
        db.query(EmailCampaign)
        .filter(
            EmailCampaign.id == campaign_id,
            EmailCampaign.association_id == admin.org_id,
        )
        .first()
    )
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campagna non trovata.")

    campaign = update_campaign_draft(
        db,
        campaign=campaign,
        organization=admin.organization,
        name=body.name,
        subject=body.subject,
        body_html=body.body_html,
        body_text=body.body_text,
        audience_type=body.audience_type,
        recipient_mode=body.recipient_mode,
        selected_member_ids=body.member_ids,
        scheduled_at=body.scheduled_at,
        design=body.design,
        linked_form=_resolve_optional_linked_form_for_admin(
            db,
            admin=admin,
            form_id=body.linked_form_id,
        ),
        source_template_id=(
            _resolve_optional_source_template_for_admin(
                db,
                admin=admin,
                template_id=body.source_template_id,
            ).id
            if body.source_template_id
            else None
        ),
        template_type=body.template_type,
        editor_status=body.editor_status,
        grapesjs_project_json=body.grapesjs_project_json,
        mjml_source=body.mjml_source,
        compiled_html=body.compiled_html,
    )
    db.commit()
    campaign = (
        db.query(EmailCampaign)
        .options(
            joinedload(EmailCampaign.recipients),
            joinedload(EmailCampaign.created_by_user),
            joinedload(EmailCampaign.linked_form).joinedload(AssociationForm.organization),
            joinedload(EmailCampaign.source_template),
        )
        .filter(EmailCampaign.id == campaign.id)
        .first()
    )
    return {
        "ok": True,
        "campaign": _serialize_email_campaign(campaign, include_body=True),
    }

@router.delete("/communications/campaigns/{campaign_id}")
def delete_communications_campaign(
    request: Request,
    campaign_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    campaign = (
        db.query(EmailCampaign)
        .filter(
            EmailCampaign.id == campaign_id,
            EmailCampaign.association_id == admin.org_id,
        )
        .first()
    )
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campagna non trovata.")

    db.delete(campaign)
    db.commit()
    return {"ok": True}

@router.get("/communications/campaigns/{campaign_id}/recipients")
def get_communications_campaign_recipients(
    request: Request,
    campaign_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    campaign = (
        db.query(EmailCampaign)
        .filter(
            EmailCampaign.id == campaign_id,
            EmailCampaign.association_id == admin.org_id,
        )
        .first()
    )
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campagna non trovata.")

    recipients = (
        db.query(EmailCampaignRecipient)
        .filter(
            EmailCampaignRecipient.campaign_id == campaign_id,
            EmailCampaignRecipient.association_id == admin.org_id,
        )
        .order_by(
            EmailCampaignRecipient.created_at.desc(),
            EmailCampaignRecipient.id.desc(),
        )
        .all()
    )
    return {
        "items": [_serialize_email_campaign_recipient(recipient) for recipient in recipients],
        "total": len(recipients),
    }

@router.post("/communications/campaigns/{campaign_id}/send")
def send_communications_campaign(
    request: Request,
    campaign_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    _require_active_communications_module(admin.organization)
    campaign = (
        db.query(EmailCampaign)
        .filter(
            EmailCampaign.id == campaign_id,
            EmailCampaign.association_id == admin.org_id,
        )
        .first()
    )
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campagna non trovata.")

    campaign, recipient_count = send_campaign(
        db,
        campaign=campaign,
        organization=admin.organization,
    )
    db.commit()
    campaign = (
        db.query(EmailCampaign)
        .options(
            joinedload(EmailCampaign.recipients),
            joinedload(EmailCampaign.created_by_user),
            joinedload(EmailCampaign.linked_form).joinedload(AssociationForm.organization),
            joinedload(EmailCampaign.source_template),
        )
        .filter(EmailCampaign.id == campaign.id)
        .first()
    )
    return {
        "ok": True,
        "campaign": _serialize_email_campaign(campaign, include_body=True),
        "recipient_count": recipient_count,
        "message": "Campagna accodata correttamente per l'invio.",
    }
