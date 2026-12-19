# Extracted from app.routes.org_admin during Phase 5; behavior and route order are unchanged.
from app.time_utils import utcnow_naive
from app import audit
from app.db import get_db
from app.middleware import get_client_ip
from app.models import AdminRole, Form as AssociationForm, Booking, FormField, FormSubmission
from app.services.booking_rooms import BOOKING_OCCUPANCY_ACTIVE_STATUSES
from app.services.bookings import serialize_booking, update_booking_status
from app.services.form_statistics import survey_statistics
from app.services.forms import ALLOWED_FORM_FIELD_TYPES, ALLOWED_FORM_VISIBILITY, FORM_SUBMISSION_STATUS_PENDING, FORM_SUBMISSION_STATUS_REJECTED, apply_form_field_updates, apply_form_updates, build_unique_form_slug, ensure_forms_module_enabled, export_submissions_csv, get_form_for_org_admin, load_form_counts, normalize_form_slug, normalize_form_whatsapp_template, normalize_submission_status, serialize_form, serialize_form_field, serialize_form_summary, serialize_submission
from app.services.org_capacity import check_booking_capacity
from app.services.whatsapp_automation import maybe_send_form_submission_decision_whatsapp_automations
from datetime import date, datetime
from fastapi import Depends, HTTPException, Query, Request, APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session, joinedload, selectinload
from typing import Optional
from app.routes.org_admin_shared import _get_current_org_admin, _normalize_optional_text, logger

router = APIRouter()

class CreateAssociationFormBody(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: Optional[str] = None
    accent_color: Optional[str] = Field(default=None, max_length=16)
    submit_button_text: Optional[str] = Field(default=None, max_length=120)
    show_logo: bool = True
    cover_image_url: Optional[str] = None
    page_style: Optional[str] = Field(default="editorial", max_length=40)
    font_preset: Optional[str] = Field(default="classic", max_length=40)
    public_slug: Optional[str] = Field(default=None, max_length=120)
    is_active: bool = False
    visibility: str = Field(default="public", max_length=40)
    success_message: Optional[str] = None
    notification_email: Optional[EmailStr] = None
    allow_multiple_submissions: bool = True
    form_type: str = Field(default="generic", max_length=40)
    member_booking_visibility: Optional[str] = Field(default="hidden", max_length=16)
    member_booking_visible_until: Optional[date] = None
    booking_enabled: bool = False
    booking_requires_manual_confirmation: bool = True
    booking_success_message_override: Optional[str] = None
    booking_notification_enabled: bool = True
    booking_admin_confirmation_email_enabled: bool = True
    booking_admin_confirmation_email_subject: Optional[str] = Field(default=None, max_length=240)
    booking_admin_confirmation_email_body: Optional[str] = None
    booking_auto_assign_enabled: bool = False
    booking_field_mapping: dict[str, str] = Field(default_factory=dict)
    booking_event_date: Optional[date] = None
    booking_event_time: Optional[str] = Field(default=None, max_length=16)
    booking_event_details: Optional[str] = None
    booking_dynamic_events_enabled: bool = False
    booking_availability_mode: str = Field(default="all", max_length=20)
    booking_event_series_ids: list[int] = Field(default_factory=list)
    survey_post_event_enabled: bool = False
    survey_post_event_delay_hours: int = Field(default=2, ge=0, le=336)
    survey_post_event_message_template: Optional[str] = None
    notify_admin_on_submit: bool = True
    send_user_confirmation: bool = True
    whatsapp_auto_reply_enabled: bool = False
    whatsapp_auto_reply_template: Optional[str] = None
    whatsapp_confirmation_template: Optional[str] = None
    whatsapp_rejection_template: Optional[str] = None
    admin_notification_template_id: Optional[int] = None
    user_confirmation_template_id: Optional[int] = None
    create_internal_request: bool = False
    create_booking: bool = False

class UpdateAssociationFormBody(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: Optional[str] = None
    accent_color: Optional[str] = Field(default=None, max_length=16)
    submit_button_text: Optional[str] = Field(default=None, max_length=120)
    show_logo: bool = True
    cover_image_url: Optional[str] = None
    page_style: Optional[str] = Field(default="editorial", max_length=40)
    font_preset: Optional[str] = Field(default="classic", max_length=40)
    public_slug: Optional[str] = Field(default=None, max_length=120)
    is_active: bool = False
    visibility: str = Field(default="public", max_length=40)
    success_message: Optional[str] = None
    notification_email: Optional[EmailStr] = None
    allow_multiple_submissions: bool = True
    form_type: str = Field(default="generic", max_length=40)
    member_booking_visibility: Optional[str] = Field(default=None, max_length=16)
    member_booking_visible_until: Optional[date] = None
    booking_enabled: bool = False
    booking_requires_manual_confirmation: bool = True
    booking_success_message_override: Optional[str] = None
    booking_notification_enabled: bool = True
    booking_admin_confirmation_email_enabled: bool = True
    booking_admin_confirmation_email_subject: Optional[str] = Field(default=None, max_length=240)
    booking_admin_confirmation_email_body: Optional[str] = None
    booking_auto_assign_enabled: bool = False
    booking_field_mapping: dict[str, str] = Field(default_factory=dict)
    booking_event_date: Optional[date] = None
    booking_event_time: Optional[str] = Field(default=None, max_length=16)
    booking_event_details: Optional[str] = None
    booking_dynamic_events_enabled: bool = False
    booking_availability_mode: str = Field(default="all", max_length=20)
    booking_event_series_ids: list[int] = Field(default_factory=list)
    survey_post_event_enabled: bool = False
    survey_post_event_delay_hours: int = Field(default=2, ge=0, le=336)
    survey_post_event_message_template: Optional[str] = None
    notify_admin_on_submit: bool = True
    send_user_confirmation: bool = True
    whatsapp_auto_reply_enabled: bool = False
    whatsapp_auto_reply_template: Optional[str] = None
    whatsapp_confirmation_template: Optional[str] = None
    whatsapp_rejection_template: Optional[str] = None
    admin_notification_template_id: Optional[int] = None
    user_confirmation_template_id: Optional[int] = None
    create_internal_request: bool = False
    create_booking: bool = False

class DuplicateAssociationFormBody(BaseModel):
    title: Optional[str] = Field(default=None, max_length=160)
    public_slug: Optional[str] = Field(default=None, max_length=120)

class UpsertAssociationFormFieldBody(BaseModel):
    field_key: Optional[str] = Field(default=None, max_length=64)
    field_type: str = Field(min_length=1, max_length=40)
    label: str = Field(min_length=1, max_length=160)
    placeholder: Optional[str] = None
    help_text: Optional[str] = None
    is_required: bool = False
    sort_order: int = 0
    options: Optional[list[str] | str] = None

class UpdateFormSubmissionStatusBody(BaseModel):
    status: str = Field(min_length=1, max_length=40)
    reason: Optional[str] = None
    whatsapp_message: Optional[str] = None

@router.get("/forms/summary")
def list_association_form_summaries(request: Request, db: Session = Depends(get_db)):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    forms = db.query(AssociationForm).options(joinedload(AssociationForm.organization)).filter(
        AssociationForm.association_id == admin.org_id
    ).order_by(AssociationForm.updated_at.desc(), AssociationForm.id.desc()).all()
    counts = load_form_counts(db, [form.id for form in forms])
    return {"items": [serialize_form_summary(form, counts[form.id]) for form in forms], "total": len(forms),
            "field_types": sorted(ALLOWED_FORM_FIELD_TYPES), "visibility_options": sorted(ALLOWED_FORM_VISIBILITY)}

@router.get("/forms")
def list_association_forms(
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)

    forms = (
        db.query(AssociationForm)
        .options(
            selectinload(AssociationForm.fields),
            selectinload(AssociationForm.whatsapp_automations),
            joinedload(AssociationForm.organization),
            joinedload(AssociationForm.admin_notification_template),
            joinedload(AssociationForm.user_confirmation_template),
        )
        .filter(AssociationForm.association_id == admin.org_id)
        .order_by(AssociationForm.updated_at.desc(), AssociationForm.id.desc())
        .all()
    )
    counts = load_form_counts(db, [form.id for form in forms])
    return {
        "items": [serialize_form(form, counts=counts[form.id]) for form in forms],
        "total": len(forms),
        "field_types": sorted(ALLOWED_FORM_FIELD_TYPES),
        "visibility_options": sorted(ALLOWED_FORM_VISIBILITY),
    }

@router.post("/forms", status_code=201)
def create_association_form(
    body: CreateAssociationFormBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)

    form = AssociationForm(
        association_id=admin.org_id,
        created_by_user_id=admin.id,
    )
    requested_slug = body.public_slug or body.title
    form.public_slug = build_unique_form_slug(db, base_slug=requested_slug)
    apply_form_updates(
        db,
        form=form,
        title=body.title,
        description=body.description,
        accent_color=body.accent_color,
        submit_button_text=body.submit_button_text,
        show_logo=body.show_logo,
        cover_image_url=body.cover_image_url,
        page_style=body.page_style,
        font_preset=body.font_preset,
        public_slug=form.public_slug,
        is_active=body.is_active,
        visibility=body.visibility,
        success_message=body.success_message,
        notification_email=body.notification_email,
        allow_multiple_submissions=body.allow_multiple_submissions,
        form_type=body.form_type,
        member_booking_visibility=body.member_booking_visibility,
        member_booking_visible_until=body.member_booking_visible_until,
        booking_enabled=body.booking_enabled,
        booking_requires_manual_confirmation=body.booking_requires_manual_confirmation,
        booking_success_message_override=body.booking_success_message_override,
        booking_notification_enabled=body.booking_notification_enabled,
        booking_admin_confirmation_email_enabled=body.booking_admin_confirmation_email_enabled,
        booking_admin_confirmation_email_subject=body.booking_admin_confirmation_email_subject,
        booking_admin_confirmation_email_body=body.booking_admin_confirmation_email_body,
        booking_auto_assign_enabled=body.booking_auto_assign_enabled,
        booking_field_mapping=body.booking_field_mapping,
        booking_event_date=body.booking_event_date,
        booking_event_time=body.booking_event_time,
        booking_event_details=body.booking_event_details,
        booking_dynamic_events_enabled=body.booking_dynamic_events_enabled,
        booking_availability_mode=body.booking_availability_mode,
        booking_event_series_ids=body.booking_event_series_ids,
        survey_post_event_enabled=body.survey_post_event_enabled,
        survey_post_event_delay_hours=body.survey_post_event_delay_hours,
        survey_post_event_message_template=body.survey_post_event_message_template,
        notify_admin_on_submit=body.notify_admin_on_submit,
        send_user_confirmation=body.send_user_confirmation,
        whatsapp_auto_reply_enabled=body.whatsapp_auto_reply_enabled,
        whatsapp_auto_reply_template=body.whatsapp_auto_reply_template,
        whatsapp_confirmation_template=body.whatsapp_confirmation_template,
        whatsapp_rejection_template=body.whatsapp_rejection_template,
        admin_notification_template_id=body.admin_notification_template_id,
        user_confirmation_template_id=body.user_confirmation_template_id,
        create_internal_request=body.create_internal_request,
        create_booking=body.create_booking,
    )
    db.add(form)
    db.commit()
    db.refresh(form)
    return {"form": serialize_form(get_form_for_org_admin(db, association_id=admin.org_id, form_id=form.id))}

@router.get("/forms/{form_id}")
def get_association_form_detail(
    form_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    return {"form": serialize_form(form)}

@router.put("/forms/{form_id}")
def update_association_form(
    form_id: int,
    body: UpdateAssociationFormBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    apply_form_updates(
        db,
        form=form,
        title=body.title,
        description=body.description,
        accent_color=body.accent_color,
        submit_button_text=body.submit_button_text,
        show_logo=body.show_logo,
        cover_image_url=body.cover_image_url,
        page_style=body.page_style,
        font_preset=body.font_preset,
        public_slug=body.public_slug or body.title,
        is_active=body.is_active,
        visibility=body.visibility,
        success_message=body.success_message,
        notification_email=body.notification_email,
        allow_multiple_submissions=body.allow_multiple_submissions,
        form_type=body.form_type,
        member_booking_visibility=body.member_booking_visibility,
        member_booking_visible_until=body.member_booking_visible_until,
        booking_enabled=body.booking_enabled,
        booking_requires_manual_confirmation=body.booking_requires_manual_confirmation,
        booking_success_message_override=body.booking_success_message_override,
        booking_notification_enabled=body.booking_notification_enabled,
        booking_admin_confirmation_email_enabled=body.booking_admin_confirmation_email_enabled,
        booking_admin_confirmation_email_subject=body.booking_admin_confirmation_email_subject,
        booking_admin_confirmation_email_body=body.booking_admin_confirmation_email_body,
        booking_auto_assign_enabled=body.booking_auto_assign_enabled,
        booking_field_mapping=body.booking_field_mapping,
        booking_event_date=body.booking_event_date,
        booking_event_time=body.booking_event_time,
        booking_event_details=body.booking_event_details,
        booking_dynamic_events_enabled=body.booking_dynamic_events_enabled,
        booking_availability_mode=body.booking_availability_mode,
        booking_event_series_ids=body.booking_event_series_ids,
        survey_post_event_enabled=body.survey_post_event_enabled,
        survey_post_event_delay_hours=body.survey_post_event_delay_hours,
        survey_post_event_message_template=body.survey_post_event_message_template,
        notify_admin_on_submit=body.notify_admin_on_submit,
        send_user_confirmation=body.send_user_confirmation,
        whatsapp_auto_reply_enabled=body.whatsapp_auto_reply_enabled,
        whatsapp_auto_reply_template=body.whatsapp_auto_reply_template,
        whatsapp_confirmation_template=body.whatsapp_confirmation_template,
        whatsapp_rejection_template=body.whatsapp_rejection_template,
        admin_notification_template_id=body.admin_notification_template_id,
        user_confirmation_template_id=body.user_confirmation_template_id,
        create_internal_request=body.create_internal_request,
        create_booking=body.create_booking,
    )
    db.commit()
    db.refresh(form)
    return {"form": serialize_form(get_form_for_org_admin(db, association_id=admin.org_id, form_id=form.id))}

@router.delete("/forms/{form_id}")
def delete_association_form(
    form_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    db.delete(form)
    db.commit()
    return {"ok": True}

@router.post("/forms/{form_id}/duplicate", status_code=201)
def duplicate_association_form(
    form_id: int,
    body: DuplicateAssociationFormBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    source_form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    duplicate_title = (body.title or f"{source_form.title} copia").strip()
    duplicate_slug = build_unique_form_slug(
        db,
        base_slug=body.public_slug or f"{source_form.public_slug}-copy",
    )
    cloned_form = AssociationForm(
        association_id=admin.org_id,
        title=duplicate_title,
        description=source_form.description,
        accent_color=source_form.accent_color,
        submit_button_text=source_form.submit_button_text,
        show_logo=bool(source_form.show_logo),
        cover_image_url=source_form.cover_image_url,
        page_style=source_form.page_style,
        font_preset=getattr(source_form, "font_preset", "classic"),
        public_slug=duplicate_slug,
        is_active=False,
        visibility=source_form.visibility,
        success_message=source_form.success_message,
        notification_email=source_form.notification_email,
        allow_multiple_submissions=bool(source_form.allow_multiple_submissions),
        form_type=getattr(source_form, "form_type", "generic"),
        booking_enabled=bool(getattr(source_form, "booking_enabled", False) or source_form.create_booking),
        booking_requires_manual_confirmation=bool(
            getattr(source_form, "booking_requires_manual_confirmation", True)
        ),
        booking_success_message_override=getattr(source_form, "booking_success_message_override", None),
        booking_notification_enabled=bool(getattr(source_form, "booking_notification_enabled", True)),
        booking_admin_confirmation_email_enabled=bool(
            getattr(source_form, "booking_admin_confirmation_email_enabled", True)
        ),
        booking_admin_confirmation_email_subject=getattr(
            source_form, "booking_admin_confirmation_email_subject", None
        ),
        booking_admin_confirmation_email_body=getattr(
            source_form, "booking_admin_confirmation_email_body", None
        ),
        booking_field_mapping=getattr(source_form, "booking_field_mapping", None) or {},
        booking_event_date=getattr(source_form, "booking_event_date", None),
        booking_event_time=getattr(source_form, "booking_event_time", None),
        booking_event_details=getattr(source_form, "booking_event_details", None),
        booking_dynamic_events_enabled=bool(getattr(source_form, "booking_dynamic_events_enabled", False)),
        booking_availability_mode=getattr(source_form, "booking_availability_mode", "all"),
        booking_event_series_ids=getattr(source_form, "booking_event_series_ids", None) or [],
        notify_admin_on_submit=bool(source_form.notify_admin_on_submit),
        send_user_confirmation=bool(source_form.send_user_confirmation),
        whatsapp_auto_reply_enabled=bool(getattr(source_form, "whatsapp_auto_reply_enabled", False)),
        whatsapp_auto_reply_template=getattr(source_form, "whatsapp_auto_reply_template", None),
        whatsapp_confirmation_template=getattr(source_form, "whatsapp_confirmation_template", None),
        whatsapp_rejection_template=getattr(source_form, "whatsapp_rejection_template", None),
        admin_notification_template_id=source_form.admin_notification_template_id,
        user_confirmation_template_id=source_form.user_confirmation_template_id,
        create_internal_request=bool(source_form.create_internal_request),
        create_booking=bool(source_form.create_booking),
        created_by_user_id=admin.id,
    )
    db.add(cloned_form)
    db.flush()
    for source_field in sorted(
        list(source_form.fields or []),
        key=lambda item: (int(item.sort_order or 0), int(item.id or 0)),
    ):
        cloned_field = FormField(form_id=cloned_form.id)
        apply_form_field_updates(
            cloned_field,
            field_key=source_field.field_key,
            field_type=source_field.field_type,
            label=source_field.label,
            placeholder=source_field.placeholder,
            help_text=source_field.help_text,
            is_required=bool(source_field.is_required),
            sort_order=int(source_field.sort_order or 0),
            options=list(source_field.options_json or []),
        )
        db.add(cloned_field)
    db.commit()
    return {
        "form": serialize_form(
            get_form_for_org_admin(db, association_id=admin.org_id, form_id=cloned_form.id)
        )
    }

@router.post("/forms/{form_id}/activate")
def activate_association_form(
    form_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    form.is_active = True
    db.commit()
    db.refresh(form)
    return {"form": serialize_form(get_form_for_org_admin(db, association_id=admin.org_id, form_id=form.id))}

@router.post("/forms/{form_id}/deactivate")
def deactivate_association_form(
    form_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    form.is_active = False
    db.commit()
    db.refresh(form)
    return {"form": serialize_form(get_form_for_org_admin(db, association_id=admin.org_id, form_id=form.id))}

@router.post("/forms/{form_id}/fields", status_code=201)
def create_association_form_field(
    form_id: int,
    body: UpsertAssociationFormFieldBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    field = FormField(form_id=form.id)
    apply_form_field_updates(
        field,
        field_key=body.field_key,
        field_type=body.field_type,
        label=body.label,
        placeholder=body.placeholder,
        help_text=body.help_text,
        is_required=body.is_required,
        sort_order=body.sort_order,
        options=body.options,
    )
    db.add(field)
    db.commit()
    db.refresh(field)
    return {"field": serialize_form_field(field)}

@router.put("/forms/{form_id}/fields/{field_id}")
def update_association_form_field(
    form_id: int,
    field_id: int,
    body: UpsertAssociationFormFieldBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    field = (
        db.query(FormField)
        .filter(FormField.id == field_id, FormField.form_id == form_id)
        .first()
    )
    if field is None:
        raise HTTPException(status_code=404, detail="Campo non trovato.")
    apply_form_field_updates(
        field,
        field_key=body.field_key,
        field_type=body.field_type,
        label=body.label,
        placeholder=body.placeholder,
        help_text=body.help_text,
        is_required=body.is_required,
        sort_order=body.sort_order,
        options=body.options,
    )
    db.commit()
    db.refresh(field)
    return {"field": serialize_form_field(field)}

@router.delete("/forms/{form_id}/fields/{field_id}")
def delete_association_form_field(
    form_id: int,
    field_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    field = (
        db.query(FormField)
        .filter(FormField.id == field_id, FormField.form_id == form_id)
        .first()
    )
    if field is None:
        raise HTTPException(status_code=404, detail="Campo non trovato.")
    db.delete(field)
    db.commit()
    return {"ok": True}

@router.get("/forms/{form_id}/submissions")
def list_association_form_submissions(
    form_id: int,
    request: Request,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    query = db.query(FormSubmission).filter(FormSubmission.form_id == form_id)
    if status:
        normalized = normalize_submission_status(status)
        query = query.filter(FormSubmission.status.in_(["new", "pending"]) if normalized == "pending"
                             else FormSubmission.status == normalized)
    total = query.count()
    query = query.options(joinedload(FormSubmission.member), joinedload(FormSubmission.reviewed_by_admin),
                          selectinload(FormSubmission.bookings)).order_by(
                              FormSubmission.submitted_at.desc(), FormSubmission.id.desc()).offset(offset)
    if limit is not None:
        query = query.limit(limit)
    submissions = query.all()
    counts = load_form_counts(db, [form_id])[form_id]
    return {
        "form": serialize_form(form, counts=counts),
        "items": [serialize_submission(item) for item in submissions],
        "total": total,
        "summary": {**counts["statuses"], "booking": counts["booking_submissions"]},
    }

@router.get("/forms/{form_id}/statistics")
def association_form_statistics(form_id: int, request: Request, db: Session = Depends(get_db)):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    return survey_statistics(db, form)

@router.get("/forms/{form_id}/submissions/export.csv")
def export_association_form_submissions_csv(
    form_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    form = (
        db.query(AssociationForm)
        .options(
            selectinload(AssociationForm.fields),
            selectinload(AssociationForm.submissions),
            joinedload(AssociationForm.admin_notification_template),
            joinedload(AssociationForm.user_confirmation_template),
            selectinload(AssociationForm.bookings),
        )
        .filter(AssociationForm.id == form_id, AssociationForm.association_id == admin.org_id)
        .first()
    )
    if form is None:
        raise HTTPException(status_code=404, detail="Form non trovato.")
    csv_buffer = export_submissions_csv(form)
    filename = f"{normalize_form_slug(form.public_slug)}-submissions.csv"
    return StreamingResponse(
        csv_buffer,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )

@router.get("/forms/{form_id}/submissions/{submission_id}")
def get_association_form_submission_detail(
    form_id: int,
    submission_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    get_form_for_org_admin(db, association_id=admin.org_id, form_id=form_id)
    submission = (
        db.query(FormSubmission)
        .options(
            joinedload(FormSubmission.member),
            joinedload(FormSubmission.bookings),
            joinedload(FormSubmission.reviewed_by_admin),
        )
        .filter(
            FormSubmission.id == submission_id,
            FormSubmission.form_id == form_id,
            FormSubmission.association_id == admin.org_id,
        )
        .first()
    )
    if submission is None:
        raise HTTPException(status_code=404, detail="Risposta non trovata.")
    return {"submission": serialize_submission(submission)}

@router.patch("/forms/{form_id}/submissions/{submission_id}/status")
def update_association_form_submission_status(
    form_id: int,
    submission_id: int,
    body: UpdateFormSubmissionStatusBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)

    form = (
        db.query(AssociationForm)
        .options(joinedload(AssociationForm.organization))
        .filter(AssociationForm.id == form_id, AssociationForm.association_id == admin.org_id)
        .first()
    )
    if form is None:
        raise HTTPException(status_code=404, detail="Form non trovato.")

    submission = (
        db.query(FormSubmission)
        .options(
            joinedload(FormSubmission.member),
            joinedload(FormSubmission.reviewed_by_admin),
            joinedload(FormSubmission.bookings).joinedload(Booking.form),
            joinedload(FormSubmission.bookings).joinedload(Booking.submission).joinedload(FormSubmission.reviewed_by_admin),
            joinedload(FormSubmission.bookings).joinedload(Booking.room),
            joinedload(FormSubmission.bookings).joinedload(Booking.table),
            joinedload(FormSubmission.bookings).joinedload(Booking.events),
        )
        .filter(
            FormSubmission.id == submission_id,
            FormSubmission.form_id == form_id,
            FormSubmission.association_id == admin.org_id,
        )
        .first()
    )
    if submission is None:
        raise HTTPException(status_code=404, detail="Risposta non trovata.")

    next_status = normalize_submission_status(body.status)
    previous_status = normalize_submission_status(submission.status)
    status_changed = next_status != previous_status
    normalized_reason = _normalize_optional_text(body.reason)
    normalized_whatsapp_message = normalize_form_whatsapp_template(body.whatsapp_message)

    now = utcnow_naive()
    submission.status = next_status
    if next_status == FORM_SUBMISSION_STATUS_PENDING:
        submission.reviewed_at = None
        submission.reviewed_by_admin_id = None
        submission.review_reason = None
    else:
        submission.reviewed_at = now
        submission.reviewed_by_admin_id = admin.id
        submission.review_reason = (
            normalized_reason if next_status == FORM_SUBMISSION_STATUS_REJECTED else None
        )

    booking = next(iter(submission.bookings or []), None)
    previous_booking_status = booking.status if booking is not None else None
    if booking is not None:
        target_booking_status = None
        if next_status == "confirmed":
            target_booking_status = "confirmed"
        elif next_status == FORM_SUBMISSION_STATUS_REJECTED:
            target_booking_status = "cancelled"
        elif next_status == FORM_SUBMISSION_STATUS_PENDING:
            target_booking_status = "pending"
        if target_booking_status:
            update_booking_status(
                db,
                booking=booking,
                next_status=target_booking_status,
                created_by_user_id=admin.id,
                room_id=booking.room_id,
                table_id=booking.table_id,
                notes=booking.notes,
                check_capacity=False,
            )

    whatsapp_result: dict[str, object] = {"sent": False, "reason": "unchanged"}
    if status_changed and next_status in {"confirmed", FORM_SUBMISSION_STATUS_REJECTED}:
        try:
            whatsapp_result = maybe_send_form_submission_decision_whatsapp_automations(
                db,
                form=form,
                submission=submission,
                member=submission.member,
                booking=booking,
                decision_status=next_status,
                review_reason=submission.review_reason,
            )
        except Exception as exc:
            logger.exception(
                "submission_review_whatsapp_failed form_id=%s submission_id=%s status=%s",
                form_id,
                submission_id,
                next_status,
            )
            whatsapp_result = {"sent": False, "reason": "exception", "error": str(exc)}
        else:
            sent_count = int(whatsapp_result.get("sent", 0) or 0)
            whatsapp_result = {
                **whatsapp_result,
                "sent_count": sent_count,
                "sent": sent_count > 0,
            }

    audit.log_operation(
        db,
        action="form_submission.reviewed",
        entity_type="form_submission",
        entity_id=submission.id,
        actor_admin_id=admin.id,
        actor_role=admin.role.value if isinstance(admin.role, AdminRole) else str(admin.role),
        metadata={
            "form_id": form.id,
            "from_status": previous_status,
            "to_status": next_status,
            "reason": submission.review_reason,
            "whatsapp_message_override": bool(normalized_whatsapp_message),
            "booking_id": booking.id if booking is not None else None,
            "whatsapp_result": whatsapp_result,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )

    if booking is not None and previous_booking_status not in BOOKING_OCCUPANCY_ACTIVE_STATUSES:
        check_booking_capacity(db, booking)
    db.commit()
    db.refresh(submission)
    if booking is not None:
        db.refresh(booking)

    return {
        "submission": serialize_submission(submission),
        "booking": serialize_booking(booking, include_events=True) if booking is not None else None,
        "whatsapp_result": whatsapp_result,
    }
