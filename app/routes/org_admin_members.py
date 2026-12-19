from app.time_utils import utcnow_naive
from app.response_contracts import MembersPage, read_responses
from app.routes.org_admin_shared import (
    _get_current_org_admin,
    _normalize_optional_text,
    _validate_optional_email,
    logger,
)
import os
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from fastapi.responses import FileResponse, Response
from sqlalchemy import func, or_, case, and_, select
from sqlalchemy.orm import Session, joinedload
from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.db import get_db
from app.services.member_membership_correction import (
    MembershipTypeCorrectionBody,
    can_correct_membership_type,
    correct_temporary_membership_to_annual,
)
from app.models import (
    AdminUser,
    AdminRole,
    Member,
    MemberStatus,
    PaymentMethod,
    Organization,
    MemberDocument,
    MembershipPayment,
    MembershipPaymentSource,
    DocStatus,
    MemberPayment,
    OperationLog,
    Token,
    TokenType,
    SignupSource,
)
from app.services.email_outbox import build_email_payload, enqueue_email
from app.services.member_access_email import build_member_access_email_html
from app.services.member_search import normalize_member_search, search_member_page
from app.services.email_sender import build_sender_payload
from app.services.member_sessions import issue_member_auth_token, replace_member_password
from app.services.card_allocation import release_card_number
from app.services.card_design import organization_card_style, resolve_card_design_variant
from app.services.sqlite_card_allocation_guard import sqlite_card_allocation_request_guard
from app.services.card_identity import (
    card_namespace,
    card_number_label,
    card_number_for_render,
)
from app.services.card_pdf import generate_card_pdf_bytes
from app.services.card_verification import build_card_verification_token
from app.services.fiscal_code import validate_fiscal_code
from app.services.municipalities import get_municipality_by_code, normalize_municipality_text
from app.services.member_activity import get_member_lifecycle_status, is_member_active
from app.services.member_membership import (
    membership_datetime_iso,
    MEMBERSHIP_TYPE_ANNUAL,
    MEMBERSHIP_TYPE_TEMPORARY,
    apply_membership_defaults,
    membership_amount_to_float,
    membership_type_label,
    normalize_membership_type,
    organization_allows_custom_membership_types,
    organization_membership_fee_amount,
    resolve_member_membership_type,
    resolve_member_valid_from,
    resolve_member_valid_until,
    quantize_membership_amount,
)
from app.services.member_card_delivery import (
    maybe_send_member_card_ready_email,
    queue_member_card_email,
)
from app.services.membership_payments import (
    PAID_MEMBERSHIP_STATUSES,
    apply_manual_membership_payment,
    create_legacy_manual_member_payment,
    maybe_fulfill_member_card,
    normalize_membership_payment_reason,
    organization_requires_membership_payment,
    payment_status_is_paid,
)
from app.services.org_branding import resolve_card_logo_disk_path, resolve_club_display_name
from app.config import settings
from app.log_redaction import redact_url
from app.middleware import get_client_ip
from app import audit

router = APIRouter()


ACCESS_EMAIL_THROTTLE_MINUTES = 10


_ALLOWED_MEMBER_PAYMENT_METHODS = {
    PaymentMethod.CASH.value,
    PaymentMethod.BONIFICO.value,
}


def _parse_optional_birth_date(value: Optional[str | date]) -> Optional[date]:
    if value is None or isinstance(value, date):
        return value
    cleaned = value.strip()
    if not cleaned:
        return None
    try:
        return date.fromisoformat(cleaned)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail="Data di nascita non valida.",
        ) from exc


def _normalize_member_identity_document_fields(
    *, birth_place: Optional[str], birth_place_code: Optional[str]
) -> tuple[Optional[str], Optional[str]]:
    normalized_name = normalize_municipality_text(birth_place)
    normalized_code = (birth_place_code or "").strip().upper() or None

    if normalized_name is None and normalized_code is None:
        return None, None
    if normalized_name is None or normalized_code is None:
        raise HTTPException(
            status_code=422,
            detail="Comune di nascita non valido. Seleziona un comune valido dall'elenco.",
        )

    municipality = get_municipality_by_code(normalized_code)
    if municipality is None:
        raise HTTPException(
            status_code=422,
            detail="Comune di nascita non valido. Seleziona un comune valido dall'elenco.",
        )
    if normalize_municipality_text(municipality["name"]) != normalized_name:
        raise HTTPException(
            status_code=422,
            detail="Comune di nascita non valido. Seleziona un comune valido dall'elenco.",
        )

    return municipality["name"], municipality["code"]


def _resolve_org_logo_disk_path(org: Organization | None) -> str | None:
    return resolve_card_logo_disk_path(org)


def _resolve_assonam_disk_path() -> str | None:
    static_dir = (settings.FRONTEND_STATIC_DIR or "").strip()
    if static_dir:
        candidate = os.path.join(static_dir, "logo-transparent.png")
        return candidate if os.path.exists(candidate) else None
    candidate = os.path.normpath(
        os.path.join(
            os.path.dirname(__file__),
            "..",
            "..",
            "frontend",
            "public",
            "logo-transparent.png",
        )
    )
    return candidate if os.path.exists(candidate) else None


def _member_card_pdf_bytes(member: Member, request: Request) -> bytes:
    if member.card_no is None or member.card_year is None:
        raise HTTPException(
            status_code=409,
            detail="Tessera non disponibile per questo socio.",
        )

    token = build_card_verification_token(
        member_id=member.id,
        org_id=member.org_id,
        card_number=member.card_no,
        card_year=member.card_year,
        card_namespace=card_namespace(member),
    )
    backend_base = (settings.BASE_URL or "").strip().rstrip("/") or str(request.base_url).rstrip("/")
    verification_url = f"{backend_base}/api/cards/verify/{token}"
    organization = member.organization
    if organization is None:
        raise HTTPException(status_code=404, detail="Associazione non trovata.")

    try:
        return generate_card_pdf_bytes(
            member_full_name=f"{(member.first_name or '').strip()} {(member.last_name or '').strip()}".strip() or "Socio",
            organization_name=organization.name or "ASSONAM",
            club_display_name=resolve_club_display_name(organization) or organization.name or "ASSONAM",
            organization_slug=organization.slug,
            card_number=card_number_for_render(member),
            card_year=member.card_year,
            card_status="attiva" if is_member_active(member, now=utcnow_naive()) else "non_attiva",
            verification_url=verification_url,
            org_logo_path=_resolve_org_logo_disk_path(organization),
            assonam_logo_path=_resolve_assonam_disk_path(),
            membership_type_label=membership_type_label(
                resolve_member_membership_type(member)
            ),
            valid_until_text=(
                resolve_member_valid_until(member).strftime("%d/%m/%Y %H:%M")
                if resolve_member_valid_until(member)
                else None
            ),
            card_style=organization_card_style(organization),
            design_variant=resolve_card_design_variant(member, organization),
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Member card PDF generation failed for member_id=%s", member.id)
        raise HTTPException(
            status_code=500,
            detail="Errore generazione PDF tessera.",
        ) from exc


def _normalize_member_payment_method(
    raw_value: Optional[str], required: bool = False
) -> Optional[str]:
    if raw_value is None:
        if required:
            raise HTTPException(
                status_code=400,
                detail="Modalità di pagamento obbligatoria. Seleziona CASH o BONIFICO.",
            )
        return None

    normalized = raw_value.strip().upper()
    if normalized == "":
        if required:
            raise HTTPException(
                status_code=400,
                detail="Modalità di pagamento obbligatoria. Seleziona CASH o BONIFICO.",
            )
        return None

    if normalized not in _ALLOWED_MEMBER_PAYMENT_METHODS:
        raise HTTPException(
            status_code=400,
            detail="Modalità di pagamento non valida. Valori ammessi: CASH, BONIFICO.",
        )
    return normalized


def _serialize_member_payment_method(value: Optional[object]) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, PaymentMethod):
        return value.value
    text = str(value).strip()
    if text == "":
        return None
    upper = text.upper()
    return upper if upper in _ALLOWED_MEMBER_PAYMENT_METHODS else text


def _get_last_access_email_token(db: Session, member_id: int) -> Optional[Token]:
    return (
        db.query(Token)
        .filter(
            Token.member_id == member_id,
            Token.purpose == TokenType.LOGIN_MAGIC_LINK,
        )
        .order_by(Token.created_at.desc())
        .first()
    )


def _document_status_from_statuses(statuses: list[Optional[str]]) -> str:
    normalized = [s for s in statuses if s]
    if not normalized:
        return "not_provided"
    if DocStatus.REJECTED.value in normalized:
        return DocStatus.REJECTED.value
    if any(
        s in {DocStatus.PENDING.value, DocStatus.UPLOADED.value} for s in normalized
    ):
        return DocStatus.PENDING.value
    if all(s == DocStatus.APPROVED.value for s in normalized):
        return DocStatus.APPROVED.value
    return DocStatus.PENDING.value


def _send_member_magic_link(
    db: Session,
    request: Request,
    member: Member,
) -> tuple[str, datetime]:
    if not is_member_active(member, now=utcnow_naive()):
        raise HTTPException(status_code=403, detail="account non attivo")

    token_str, token = issue_member_auth_token(
        db,
        member=member,
        purpose=TokenType.LOGIN_MAGIC_LINK,
        expires_at=utcnow_naive()
        + timedelta(minutes=settings.LOGIN_TOKEN_EXPIRE_MINUTES),
    )
    db.flush()

    frontend_base = settings.FRONTEND_URL.rstrip("/")
    if not frontend_base:
        frontend_base = str(request.base_url).rstrip("/")

    link = f"{frontend_base}/auth/verify?token={token_str}&role=member"
    logger.info("Generated member magic link: %s", redact_url(link))

    outbox_id = enqueue_email(
        db,
        email_type="member_magic_link",
        to_email=member.email,
        subject="Accesso Area Riservata - ASSO.N.A.M.",
        payload=build_email_payload(
            text_body=(
                "Sei stato registrato come socio. "
                f"Clicca qui per accedere alla tua area riservata: {link}\n\n"
                f"Il link scade tra {settings.LOGIN_TOKEN_EXPIRE_MINUTES} minuti."
            ),
            html_body=build_member_access_email_html(member, link, registered=True),
            sender=build_sender_payload(
                mode="association",
                association=member.organization,
            ),
            meta={
                "member_id": member.id,
                "token_purpose": TokenType.LOGIN_MAGIC_LINK.value,
            },
        ),
        priority=1,
    )
    return outbox_id, token.created_at or utcnow_naive()


class CreateMemberBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    fiscal_code: Optional[str] = None
    payment_method: Optional[str] = None
    joined_at: Optional[date] = None
    member_type: Optional[str] = None
    membership_type: Optional[Literal["annual", "temporary"]] = None
    membership_fee_snapshot: Optional[float] = Field(default=None, gt=0)
    internal_notes: Optional[str] = None
    is_manual: bool = True
    send_access_email: bool = False


class UpdateMemberProfileBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    email: Optional[str] = None
    phone: Optional[str] = None
    birth_date: Optional[date] = None
    birth_place: Optional[str] = None
    birth_place_code: Optional[str] = None
    fiscal_code: Optional[str] = None
    membership_type: Optional[Literal["annual", "temporary"]] = None
    membership_fee_snapshot: Optional[float] = Field(default=None, gt=0)
    internal_notes: Optional[str] = None


def _get_org_admin_member_or_404(
    *,
    db: Session,
    admin: AdminUser,
    member_id: int,
    include_deleted: bool = True,
) -> Member:
    query = db.query(Member).options(joinedload(Member.organization)).filter(
        Member.id == member_id,
        Member.org_id == admin.org_id,
    )
    if not include_deleted:
        query = query.filter(Member.deleted_at.is_(None))
    member = query.first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


def _build_org_member_detail_payload(
    *,
    db: Session,
    admin: AdminUser,
    member: Member,
    request: Request,
) -> dict:
    current_time = utcnow_naive()
    last_token = _get_last_access_email_token(db, member.id)
    last_access_email_at = (
        last_token.created_at.isoformat()
        if last_token and last_token.created_at
        else None
    )
    payments = (
        db.query(MemberPayment)
        .filter(MemberPayment.member_id == member.id)
        .order_by(MemberPayment.paid_at.desc(), MemberPayment.id.desc())
        .limit(5)
        .all()
    )
    membership_payments = (
        db.query(MembershipPayment)
        .filter(MembershipPayment.socio_id == member.id)
        .order_by(MembershipPayment.created_at.desc(), MembershipPayment.id.desc())
        .limit(10)
        .all()
    )
    doc_ids_sub = select(MemberDocument.id).where(MemberDocument.member_id == member.id)
    payment_ids_sub = select(MemberPayment.id).where(
        MemberPayment.member_id == member.id
    )
    membership_payment_ids_sub = select(MembershipPayment.id).where(
        MembershipPayment.socio_id == member.id
    )

    activities = (
        db.query(OperationLog)
        .filter(
            or_(
                and_(
                    OperationLog.entity_type == "member",
                    OperationLog.entity_id == member.id,
                ),
                and_(
                    OperationLog.entity_type == "member_document",
                    OperationLog.entity_id.in_(doc_ids_sub),
                ),
                and_(
                    OperationLog.entity_type == "member_payment",
                    OperationLog.entity_id.in_(payment_ids_sub),
                ),
                and_(
                    OperationLog.entity_type == "membership_payment",
                    OperationLog.entity_id.in_(membership_payment_ids_sub),
                ),
            )
        )
        .order_by(OperationLog.created_at.desc())
        .limit(20)
        .all()
    )
    admin_ids = {a.actor_admin_id for a in activities if a.actor_admin_id}
    admin_emails = {}
    if admin_ids:
        admin_rows = (
            db.query(AdminUser.id, AdminUser.email)
            .filter(
                AdminUser.id.in_(admin_ids),
                or_(
                    AdminUser.org_id == admin.org_id,
                    AdminUser.role == AdminRole.SUPER_ADMIN,
                ),
            )
            .all()
        )
        admin_emails = {row[0]: row[1] for row in admin_rows}
    document_status = _document_status_from_statuses(
        [d.status for d in member.documents]
    )

    card_token = None
    card_verification_url = None
    if member.card_no is not None and member.card_year is not None:
        card_token = build_card_verification_token(
            member_id=member.id,
            org_id=member.org_id,
            card_number=member.card_no,
            card_year=member.card_year,
            card_namespace=card_namespace(member),
        )
        backend_base = (settings.BASE_URL or "").strip().rstrip("/") or str(request.base_url).rstrip("/")
        card_verification_url = f"{backend_base}/api/cards/verify/{card_token}"

    return {
        "id": member.id,
        "first_name": member.first_name,
        "last_name": member.last_name,
        "email": member.email,
        "phone": member.phone,
        "birth_date": member.birth_date.isoformat() if member.birth_date else None,
        "birth_place": member.birth_place,
        "birth_place_code": member.birth_place_code,
        "fiscal_code": member.fiscal_code,
        "payment_method": _serialize_member_payment_method(member.payment_method),
        "payment_required": bool(member.payment_required),
        "payment_status": member.payment_status,
        "payment_completed_at": member.payment_completed_at.isoformat()
        if member.payment_completed_at
        else None,
        "card_is_paid": bool(member.card_is_paid),
        "card_paid_at": member.card_paid_at.isoformat() if member.card_paid_at else None,
        "card_payment_status": member.card_payment_status,
        "status": get_member_lifecycle_status(member, now=current_time),
        "workflow_status": member.status.value if member.status else None,
        "is_active": is_member_active(member, now=current_time),
        "deleted_at": member.deleted_at.isoformat() if member.deleted_at else None,
        "card_no": member.card_no,
        "card_number": member.card_no,
        "card_namespace": card_namespace(member),
        "card_number_label": card_number_label(member),
        "card_year": member.card_year,
        "card_design_variant": resolve_card_design_variant(member, member.organization),
        "membership_type": resolve_member_membership_type(member),
        "can_correct_membership_type": can_correct_membership_type(member),
        "membership_type_label": membership_type_label(
            resolve_member_membership_type(member)
        ),
        "valid_from": (
            membership_datetime_iso(resolve_member_valid_from(member))
            if resolve_member_valid_from(member)
            else None
        ),
        "valid_until": (
            membership_datetime_iso(resolve_member_valid_until(member))
            if resolve_member_valid_until(member)
            else None
        ),
        "membership_fee_snapshot": membership_amount_to_float(
            getattr(member, "membership_fee_snapshot", None)
        ),
        "card_token": card_token,
        "card_verification_url": card_verification_url,
        "joined_at": member.joined_at.isoformat() if member.joined_at else None,
        "member_type": member.member_type,
        "internal_notes": member.internal_notes,
        "decision_notes": member.decision_notes,
        "decision_at": member.decision_at.isoformat() if member.decision_at else None,
        "decision_by_admin_id": member.decision_by_admin_id,
        "signup_source": member.signup_source,
        "is_manual": member.is_manual,
        "has_access": bool(member.password_hash),
        "last_access_email_at": last_access_email_at,
        "document_status": document_status,
        "documents": [
            {
                "id": d.id,
                "type": d.doc_type,
                "filename": d.original_filename,
                "mime_type": d.mime_type,
                "size_bytes": d.size_bytes,
                "rel_path": d.rel_path,
                "download_url": f"/api/org-admin/members/{member.id}/documents/{d.id}",
                "uploaded_at": d.uploaded_at.isoformat(),
                "status": d.status,
                "review_notes": d.review_notes,
                "rejection_note": d.rejection_note,
                "reviewed_at": d.reviewed_at.isoformat() if d.reviewed_at else None,
                "reviewed_by_admin_id": d.reviewed_by_admin_id or d.reviewed_by,
                "replaces_document_id": d.replaces_document_id,
            }
            for d in member.documents
        ],
        "payments": [
            {
                "id": p.id,
                "amount_cents": p.amount_cents,
                "amount": round(p.amount_cents / 100, 2),
                "method": p.method,
                "paid_at": p.paid_at.isoformat() if p.paid_at else None,
                "notes": p.notes,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in payments
        ],
        "membership_payments": [
            {
                "id": p.id,
                "provider": p.provider,
                "source": p.source,
                "status": p.status,
                "payment_reason": p.payment_reason,
                "amount": float(p.amount) if p.amount is not None else None,
                "currency": p.currency,
                "checkout_reference": p.checkout_reference,
                "sumup_checkout_id": p.sumup_checkout_id,
                "hosted_checkout_url": p.hosted_checkout_url,
                "confirmed_at": p.confirmed_at.isoformat() if p.confirmed_at else None,
                "created_at": p.created_at.isoformat() if p.created_at else None,
                "updated_at": p.updated_at.isoformat() if p.updated_at else None,
                "notes": p.notes,
            }
            for p in membership_payments
        ],
        "activities": [
            {
                "id": a.id,
                "action": a.action,
                "created_at": a.created_at.isoformat() if a.created_at else None,
                "actor_admin_id": a.actor_admin_id,
                "actor_admin_email": admin_emails.get(a.actor_admin_id)
                if a.actor_admin_id
                else None,
                "actor_member_id": a.actor_member_id,
                "actor_member_name": f"{member.first_name} {member.last_name}"
                if a.actor_member_id == member.id
                else None,
                "actor_role": a.actor_role,
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "metadata": a.metadata_json,
            }
            for a in activities
        ],
    }


@router.get("/members", responses=read_responses(MembersPage, 401, 422))
def list_org_members(
    request: Request,
    q: Optional[str] = None,
    status: Optional[str] = None,
    access: Optional[str] = None,
    source: Optional[str] = None,
    docs: Optional[str] = None,
    order: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    include_summary: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    """Return a paginated list of members scoped to the org admin's organization."""
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    from app.services.member_filters import build_org_member_query

    current_time = utcnow_naive()
    query = build_org_member_query(
        db, org_id=admin.org_id, status=status, access=access, source=source,
        docs=docs, order=order, now=current_time,
    )

    normalized_query = normalize_member_search(q)
    members, total, similar_member_ids = search_member_page(
        query,
        normalized_query,
        limit=max(1, min(limit, 100)),
        offset=max(0, offset),
    )

    # Aggregate document counts and precedence flags in one query.
    member_ids = [m.id for m in members]
    docs_counts = {}
    docs_statuses = {}
    if member_ids:
        nonempty_status = and_(
            MemberDocument.status.isnot(None),
            MemberDocument.status != "",
        )
        doc_rows = (
            db.query(
                MemberDocument.member_id,
                func.count(MemberDocument.id),
                func.sum(case((MemberDocument.status == DocStatus.REJECTED.value, 1), else_=0)),
                func.sum(
                    case(
                        (
                            MemberDocument.status.in_(
                                [DocStatus.PENDING.value, DocStatus.UPLOADED.value]
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                func.sum(case((nonempty_status, 1), else_=0)),
                func.sum(
                    case(
                        (and_(nonempty_status, MemberDocument.status != DocStatus.APPROVED.value), 1),
                        else_=0,
                    )
                ),
            )
            .filter(MemberDocument.member_id.in_(member_ids))
            .group_by(MemberDocument.member_id)
            .all()
        )
        for member_id, doc_count, rejected_count, pending_count, nonempty_count, non_approved_count in doc_rows:
            docs_counts[member_id] = int(doc_count or 0)
            if not nonempty_count:
                document_status = "not_provided"
            elif rejected_count:
                document_status = DocStatus.REJECTED.value
            elif pending_count:
                document_status = DocStatus.PENDING.value
            elif not non_approved_count:
                document_status = DocStatus.APPROVED.value
            else:
                document_status = DocStatus.PENDING.value
            docs_statuses[member_id] = document_status

    payments_latest = {}
    if member_ids:
        pay_rows = (
            db.query(MemberPayment.member_id, func.max(MemberPayment.paid_at))
            .filter(MemberPayment.member_id.in_(member_ids), MemberPayment.amount_cents > 0)
            .group_by(MemberPayment.member_id)
            .all()
        )
        payments_latest = {r[0]: r[1] for r in pay_rows}
    membership_latest = {}
    if member_ids:
        membership_rows = (
            db.query(MembershipPayment.socio_id, func.max(MembershipPayment.confirmed_at))
            .filter(
                MembershipPayment.socio_id.in_(member_ids),
                MembershipPayment.status.in_(list(PAID_MEMBERSHIP_STATUSES)),
            )
            .group_by(MembershipPayment.socio_id)
            .all()
        )
        membership_latest = {r[0]: r[1] for r in membership_rows}

    response = {
        "items": [
            {
                "id": m.id,
                "name": f"{m.first_name} {m.last_name}",
                "email": m.email,
                **({"search_match": "similar" if m.id in similar_member_ids else "exact"} if normalized_query else {}),
                "status": get_member_lifecycle_status(m, now=current_time),
                "workflow_status": m.status.value if m.status else None,
                "is_active": is_member_active(m, now=current_time),
                "deleted_at": m.deleted_at.isoformat() if m.deleted_at else None,
                "card_no": m.card_no,
                "card_number": m.card_no,
                "card_namespace": card_namespace(m),
                "card_number_label": card_number_label(m),
                "card_year": m.card_year,
                "membership_type": resolve_member_membership_type(m),
                "membership_type_label": membership_type_label(
                    resolve_member_membership_type(m)
                ),
                "valid_from": (
                    membership_datetime_iso(resolve_member_valid_from(m))
                    if resolve_member_valid_from(m)
                    else None
                ),
                "valid_until": (
                    membership_datetime_iso(resolve_member_valid_until(m))
                    if resolve_member_valid_until(m)
                    else None
                ),
                "membership_fee_snapshot": membership_amount_to_float(
                    getattr(m, "membership_fee_snapshot", None)
                ),
                "joined_at": m.joined_at.isoformat() if m.joined_at else None,
                "created_at": m.joined_at.isoformat()
                if m.joined_at
                else None,  # fallback if no created_at
                "docs_count": docs_counts.get(m.id, 0),
                "document_status": docs_statuses.get(m.id, "not_provided"),
                "is_paid": bool(
                    payment_status_is_paid(m.payment_status) or (
                        m.id in payments_latest and m.payment_status not in {"manual_partial", "manual_reversed"}
                    )
                ),
                "last_payment_at": (
                    membership_latest.get(m.id)
                    or payments_latest.get(m.id)
                    or m.payment_completed_at
                ).isoformat()
                if (
                    membership_latest.get(m.id)
                    or payments_latest.get(m.id)
                    or m.payment_completed_at
                )
                else None,
                "has_access": bool(m.password_hash),
                "is_manual": bool(m.is_manual),
                "signup_source": m.signup_source,
                "external_customer_id": m.external_customer_id,
            }
            for m in members
        ],
        "total": total,
    }
    if include_summary:
        summary_row = (
            db.query(
                func.coalesce(
                    func.sum(
                        case(
                            (
                                Member.membership_type == MEMBERSHIP_TYPE_TEMPORARY,
                                organization_membership_fee_amount(
                                    admin.organization, MEMBERSHIP_TYPE_TEMPORARY
                                )
                                or Decimal("0.00"),
                            ),
                            else_=organization_membership_fee_amount(
                                admin.organization, MEMBERSHIP_TYPE_ANNUAL
                            )
                            or Decimal("0.00"),
                        )
                    ),
                    0,
                ),
                func.count(Member.id),
            )
            .filter(
                Member.org_id == admin.org_id,
                Member.deleted_at.is_(None),
                Member.card_no.isnot(None),
                Member.card_year.isnot(None),
            )
            .one()
        )
        response["summary"] = {
            "total_theoretical_membership_fees": membership_amount_to_float(summary_row[0])
            or 0.0,
            "issued_members_count": int(summary_row[1] or 0),
        }
    return response


@router.post("/members")
def create_org_member(
    request: Request,
    body: CreateMemberBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    first_name = body.first_name.strip()
    last_name = body.last_name.strip()
    if not first_name or not last_name:
        raise HTTPException(status_code=400, detail="Nome e cognome sono obbligatori.")

    email = body.email.strip() if body.email else None
    if email == "":
        email = None
    phone = body.phone.strip() if body.phone else None
    if phone == "":
        phone = None
    fiscal_code = body.fiscal_code.strip() if body.fiscal_code else None
    if fiscal_code == "":
        fiscal_code = None
    member_type = body.member_type.strip() if body.member_type else None
    if member_type == "":
        member_type = None
    membership_type = normalize_membership_type(body.membership_type)
    if (
        membership_type == "temporary"
        and not organization_allows_custom_membership_types(admin.organization)
    ):
        raise HTTPException(
            status_code=400,
            detail="La tessera temporanea non ? abilitata per la tua associazione.",
        )
    internal_notes = body.internal_notes.strip() if body.internal_notes else None
    if internal_notes == "":
        internal_notes = None
    payment_method = _normalize_member_payment_method(body.payment_method)

    if email:
        existing = (
            db.query(Member)
            .filter(
                func.lower(Member.email) == email.lower(),
                Member.org_id == admin.org_id,
                Member.deleted_at.is_(None),
                Member.status != MemberStatus.REJECTED,
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=400, detail="Esiste già un socio con questa email."
            )

    if body.send_access_email and not email:
        raise HTTPException(
            status_code=400, detail="L'email è obbligatoria per inviare l'accesso."
        )

    joined_at_date = body.joined_at or utcnow_naive().date()
    joined_at = datetime.combine(joined_at_date, datetime.min.time())

    member = Member(
        org_id=admin.org_id,
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone=phone,
        fiscal_code=fiscal_code,
        payment_method=payment_method,
        status=MemberStatus.PENDING_DOCS,
        joined_at=joined_at,
        access_email_requested=bool(body.send_access_email),
        member_type=member_type,
        internal_notes=internal_notes,
        is_manual=body.is_manual,
        signup_source=SignupSource.ADMIN.value,
        signup_ip=get_client_ip(request),
        signup_user_agent=request.headers.get("user-agent"),
    )

    db.add(member)
    db.flush()
    apply_membership_defaults(
        member=member,
        org=admin.organization,
        membership_type=membership_type,
        reference_time=joined_at,
        membership_fee_snapshot=body.membership_fee_snapshot,
    )

    email_sent = False
    email_status = "not_requested"
    registration_email_status = "not_requested"
    if body.send_access_email:
        from app.services.member_onboarding import queue_member_onboarding

        queue_member_onboarding(db, request, member)
        email_status = "queued"
        registration_email_status = "queued"
    access_email_sent_at = None
    audit.log_operation(
        db,
        action="member.manual_create",
        entity_type="member",
        entity_id=member.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "org_id": admin.org_id,
            "email_sent": email_sent,
            "email_status": email_status,
            "registration_email_status": registration_email_status,
            "is_manual": member.is_manual,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "id": member.id,
        "first_name": member.first_name,
        "last_name": member.last_name,
        "email": member.email,
        "phone": member.phone,
        "fiscal_code": member.fiscal_code,
        "payment_method": _serialize_member_payment_method(member.payment_method),
        "status": member.status.value if member.status else None,
        "joined_at": member.joined_at.isoformat() if member.joined_at else None,
        "member_type": member.member_type,
        "membership_type": resolve_member_membership_type(member),
        "membership_type_label": membership_type_label(
            resolve_member_membership_type(member)
        ),
        "valid_from": (
            membership_datetime_iso(resolve_member_valid_from(member))
            if resolve_member_valid_from(member)
            else None
        ),
        "valid_until": (
            membership_datetime_iso(resolve_member_valid_until(member))
            if resolve_member_valid_until(member)
            else None
        ),
        "membership_fee_snapshot": membership_amount_to_float(
            getattr(member, "membership_fee_snapshot", None)
        ),
        "internal_notes": member.internal_notes,
        "is_manual": member.is_manual,
        "email_sent": email_sent,
        "email_status": email_status,
        "registration_email_status": registration_email_status,
        "access_email_sent_at": access_email_sent_at.isoformat()
        if access_email_sent_at
        else None,
    }


@router.get("/members/{member_id}")
def get_member_detail(
    request: Request,
    member_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    member = _get_org_admin_member_or_404(
        db=db,
        admin=admin,
        member_id=member_id,
    )
    return _build_org_member_detail_payload(
        db=db,
        admin=admin,
        member=member,
        request=request,
    )


@router.patch("/members/{member_id}/membership-type")
def correct_member_membership_type(
    request: Request, member_id: int, body: MembershipTypeCorrectionBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(401, "Not authenticated")
    member = correct_temporary_membership_to_annual(db, member_id=member_id, actor=admin, request=request)
    db.commit()
    return _build_org_member_detail_payload(db=db, admin=admin, member=member, request=request)


@router.patch("/members/{member_id}/profile")
def update_member_profile(
    request: Request,
    member_id: int,
    body: UpdateMemberProfileBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    member = _get_org_admin_member_or_404(
        db=db,
        admin=admin,
        member_id=member_id,
        include_deleted=False,
    )

    first_name = body.first_name.strip()
    last_name = body.last_name.strip()
    if not first_name or not last_name:
        raise HTTPException(status_code=422, detail="Nome e cognome sono obbligatori.")

    email = _validate_optional_email(body.email, field_name="Email")
    phone = _normalize_optional_text(body.phone)
    fiscal_code = _normalize_optional_text(body.fiscal_code)
    if fiscal_code:
        fiscal_validation = validate_fiscal_code(fiscal_code=fiscal_code)
        if not fiscal_validation.is_formally_valid:
            raise HTTPException(
                status_code=422,
                detail="Codice fiscale non valido. Verifica formato e checksum.",
            )
        fiscal_code = fiscal_validation.normalized

    birth_date = _parse_optional_birth_date(body.birth_date)
    birth_place_unchanged = (
        normalize_municipality_text(body.birth_place)
        == normalize_municipality_text(member.birth_place)
        and (body.birth_place_code or "").strip().upper()
        == (member.birth_place_code or "").strip().upper()
    )
    if birth_place_unchanged:
        # Imported profiles may lack a municipality code. Unrelated edits must
        # preserve that historical pair rather than require a new selection.
        birth_place, birth_place_code = member.birth_place, member.birth_place_code
    else:
        birth_place, birth_place_code = _normalize_member_identity_document_fields(
            birth_place=body.birth_place,
            birth_place_code=body.birth_place_code,
        )
    internal_notes = _normalize_optional_text(body.internal_notes)
    membership_type = normalize_membership_type(body.membership_type)
    if (
        membership_type == "temporary"
        and not organization_allows_custom_membership_types(admin.organization)
    ):
        raise HTTPException(
            status_code=400,
            detail="La tessera temporanea non ? abilitata per la tua associazione.",
        )
    membership_fee_snapshot = (
        quantize_membership_amount(body.membership_fee_snapshot)
        if body.membership_fee_snapshot is not None
        else None
    )

    if email:
        existing = (
            db.query(Member)
            .filter(
                Member.id != member.id,
                func.lower(Member.email) == email.lower(),
                Member.org_id == admin.org_id,
                Member.deleted_at.is_(None),
                Member.status != MemberStatus.REJECTED,
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=409,
                detail="Esiste già un socio con questa email per la tua associazione.",
            )

    membership_type_corrected = (
        body.membership_type is not None
        and resolve_member_membership_type(member) == "temporary"
        and membership_type == "annual"
    )
    if membership_type_corrected:
        # Lock and validate the financial workflow before changing identity data.
        member = correct_temporary_membership_to_annual(db, member_id=member.id, actor=admin, request=request)

    changed_fields: list[str] = []

    def apply_change(field_name: str, new_value):
        current_value = getattr(member, field_name)
        if current_value != new_value:
            setattr(member, field_name, new_value)
            changed_fields.append(field_name)

    apply_change("first_name", first_name)
    apply_change("last_name", last_name)
    apply_change("email", email)
    apply_change("phone", phone)
    apply_change("birth_date", birth_date)
    apply_change("birth_place", birth_place)
    apply_change("birth_place_code", birth_place_code)
    apply_change("fiscal_code", fiscal_code)
    apply_change("internal_notes", internal_notes)

    current_membership_type = resolve_member_membership_type(member)
    if membership_type_corrected:
        changed_fields.extend(["membership_type", "valid_until"])
        if membership_fee_snapshot is not None:
            apply_change("membership_fee_snapshot", membership_fee_snapshot)
    elif body.membership_type is not None and current_membership_type != membership_type:
        from app.services.annual_memberships import cancel_current_annual_membership_term
        cancel_current_annual_membership_term(db, member, now=utcnow_naive())
        apply_membership_defaults(
            member=member, org=admin.organization, membership_type=membership_type,
            reference_time=member.joined_at or utcnow_naive(), membership_fee_snapshot=membership_fee_snapshot,
        )
        changed_fields.extend(["membership_type", "valid_from", "valid_until", "membership_fee_snapshot"])
    elif membership_fee_snapshot is not None and member.membership_fee_snapshot != membership_fee_snapshot:
        member.membership_fee_snapshot = membership_fee_snapshot
        changed_fields.append("membership_fee_snapshot")

    if not changed_fields:
        return _build_org_member_detail_payload(
            db=db,
            admin=admin,
            member=member,
            request=request,
        )

    db.flush()
    audit.log_operation(
        db,
        action="member.update",
        entity_type="member",
        entity_id=member.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "org_id": admin.org_id,
            "fields": changed_fields,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(member)

    return _build_org_member_detail_payload(
        db=db,
        admin=admin,
        member=member,
        request=request,
    )


@router.post("/members/{member_id}/card-email")
def send_member_card_email(
    request: Request,
    member_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    member = _get_org_admin_member_or_404(
        db=db,
        admin=admin,
        member_id=member_id,
        include_deleted=False,
    )
    result = queue_member_card_email(
        db,
        request,
        member.id,
        require_active=True,
        require_approved_document=False,
    )

    if not result.get("queued"):
        reason = result.get("reason")
        if reason == "member_email_missing":
            raise HTTPException(
                status_code=400,
                detail="Il socio non ha un'email valida salvata in anagrafica.",
            )
        if reason == "card_missing":
            raise HTTPException(
                status_code=409,
                detail="Tessera non disponibile per questo socio.",
            )
        if reason == "member_not_active":
            raise HTTPException(
                status_code=409,
                detail="La tessera può essere inviata solo a soci con tessera attiva.",
            )
        raise HTTPException(
            status_code=500,
            detail="Errore durante la preparazione dell'email tessera.",
        )

    audit.log_operation(
        db,
        action="member.card_email.manual",
        entity_type="member",
        entity_id=member.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "org_id": admin.org_id,
            "outbox_id": result.get("outbox_id"),
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "ok": True,
        "queued": True,
        "outbox_id": result.get("outbox_id"),
    }


@router.get("/members/{member_id}/card.pdf")
def download_member_card_pdf(
    request: Request,
    member_id: int,
    disposition: str = Query(default="attachment"),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    member = _get_org_admin_member_or_404(
        db=db,
        admin=admin,
        member_id=member_id,
        include_deleted=False,
    )
    pdf_bytes = _member_card_pdf_bytes(member, request)
    safe_slug = ((member.organization.slug if member.organization else "assonam") or "assonam").replace("/", "_")
    filename = f"tessera_{safe_slug}_{member.card_year}_{member.card_no}.pdf"
    content_disposition = "inline" if disposition == "inline" else "attachment"

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'{content_disposition}; filename="{filename}"',
        },
    )


@router.get("/members/{member_id}/documents/{doc_id}")
def download_member_document(
    request: Request,
    member_id: int,
    doc_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.member_id != member_id:
        raise HTTPException(
            status_code=404, detail="Document not found for this member"
        )

    # Check ownership via member
    if doc.member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    full_path = os.path.join(settings.UPLOAD_DIR, doc.rel_path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="File missing on disk")

    return FileResponse(
        full_path,
        filename=doc.original_filename,
        media_type=doc.mime_type or "application/octet-stream",
        content_disposition_type="attachment",
    )


@router.get("/documents/{doc_id}")
def download_document(
    request: Request,
    doc_id: int,
    preview: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    doc = db.query(MemberDocument).filter(MemberDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Check ownership via member
    if doc.member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    full_path = os.path.join(settings.UPLOAD_DIR, doc.rel_path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="File missing on disk")

    safe_inline_types = {"application/pdf", "image/jpeg", "image/png", "image/webp", "image/gif"}
    media_type = doc.mime_type or "application/octet-stream"
    return FileResponse(
        full_path, filename=doc.original_filename, media_type=media_type,
        content_disposition_type="inline" if preview and media_type in safe_inline_types else "attachment",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


class MemberDecisionBody(BaseModel):
    decision: str
    notes: Optional[str] = None


class ManualPaymentBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    amount: float = Field(..., gt=0)
    method: str
    paid_at: date
    notes: Optional[str] = None


@router.post("/members/{member_id}/send-access")
def send_member_access(
    request: Request,
    member_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    from app.services.member_bulk import acquire_sqlite_member_action_lock

    acquire_sqlite_member_action_lock(db)
    member = (
        db.query(Member)
        .filter(
            Member.id == member_id,
            Member.org_id == admin.org_id,
            Member.deleted_at.is_(None),
        )
        .populate_existing()
        .with_for_update()
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    if not is_member_active(member, now=utcnow_naive()):
        raise HTTPException(status_code=403, detail="account non attivo")

    if not member.email:
        raise HTTPException(
            status_code=400, detail="Inserisci email per inviare accesso."
        )

    if member.password_hash:
        raise HTTPException(
            status_code=400, detail="Accesso già attivo per questo socio."
        )

    last_token = _get_last_access_email_token(db, member.id)
    if last_token and last_token.created_at:
        elapsed = utcnow_naive() - last_token.created_at
        if elapsed < timedelta(minutes=ACCESS_EMAIL_THROTTLE_MINUTES):
            remaining_seconds = int(
                timedelta(minutes=ACCESS_EMAIL_THROTTLE_MINUTES).total_seconds()
                - elapsed.total_seconds()
            )
            remaining_minutes = max(1, int((remaining_seconds + 59) // 60))
            raise HTTPException(
                status_code=429,
                detail=f"Accesso inviato di recente. Riprova tra {remaining_minutes} minuti.",
            )

    _outbox_id, sent_at = _send_member_magic_link(db, request, member)
    email_sent = False
    email_status = "queued"

    audit.log_operation(
        db,
        action="member.access_sent",
        entity_type="member",
        entity_id=member.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "org_id": admin.org_id,
            "email_sent": email_sent,
            "email_status": email_status,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "ok": True,
        "email_sent": email_sent,
        "email_status": email_status,
        "last_access_email_at": sent_at.isoformat() if sent_at else None,
    }


@router.post("/members/{member_id}/send-onboarding")
def send_member_onboarding(
    request: Request,
    member_id: int,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    from app.services.member_bulk import acquire_sqlite_member_action_lock
    from app.services.member_onboarding import queue_member_onboarding

    acquire_sqlite_member_action_lock(db)
    member = (
        db.query(Member)
        .filter(Member.id == member_id, Member.org_id == admin.org_id, Member.deleted_at.is_(None))
        .populate_existing()
        .with_for_update()
        .first()
    )
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")
    pending_signup = member.status in {
        MemberStatus.PENDING_VERIFICATION, MemberStatus.PENDING_DOCS, MemberStatus.PENDING_CARDS,
    }
    active_without_password = is_member_active(member) and not member.password_hash
    if member.signup_source != SignupSource.ADMIN.value or not (pending_signup or active_without_password):
        raise HTTPException(status_code=409, detail="L'invito è disponibile per le iscrizioni manuali ancora da completare.")
    if not (member.email or "").strip():
        raise HTTPException(status_code=400, detail="Inserisci l'email del socio prima di inviare l'invito.")

    outbox_id = queue_member_onboarding(db, request, member)
    member.access_email_requested = True
    audit.log_operation(
        db, action="member.onboarding_invitation_queued", entity_type="member", entity_id=member.id,
        actor_admin_id=admin.id, actor_role=AdminRole.ORG_ADMIN.value,
        metadata={"org_id": admin.org_id, "email_status": "queued", "outbox_id": outbox_id},
        ip=get_client_ip(request), user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    return {"ok": True, "email_sent": False, "email_status": "queued", "registration_email_status": "queued"}


@router.post(
    "/members/{member_id}/decision",
    dependencies=[Depends(sqlite_card_allocation_request_guard)],
)
def member_decision(
    request: Request,
    member_id: int,
    body: MemberDecisionBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    if body.decision not in ["approve", "reject"]:
        raise HTTPException(status_code=400, detail="Invalid decision")

    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    if member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")
    if member.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Member not found")

    org = member.organization or db.query(Organization).filter(Organization.id == member.org_id).first()
    requires_payment = organization_requires_membership_payment(org)
    activation_reason = None

    member.decision_at = utcnow_naive()
    member.decision_by_admin_id = admin.id
    member.decision_notes = body.notes

    # Apply decision
    if body.decision == "approve":
        if requires_payment and not payment_status_is_paid(member.payment_status):
            member.status = MemberStatus.PENDING_CARDS
            activation_reason = "payment_pending"
        else:
            fulfillment = maybe_fulfill_member_card(
                db=db,
                member=member,
                org=org,
                request=None,
            )
            if fulfillment.reason == "member_deleted":
                db.rollback()
                raise HTTPException(status_code=404, detail="Member not found")
            if not fulfillment.issued_card and fulfillment.reason == "card_stock_exhausted":
                member.status = MemberStatus.PENDING_CARDS
            if member.status != MemberStatus.ACTIVE:
                activation_reason = fulfillment.reason
        if member.status == MemberStatus.ACTIVE:
            from app.services.annual_memberships import reactivate_current_annual_membership_term

            # maybe_fulfill_member_card dual-writes a pending annual term; flush
            # it before the explicit reactivation lookup to avoid a duplicate
            # in the same unit of work.
            db.flush()
            reactivate_current_annual_membership_term(db, member, now=member.decision_at)
    else:
        from app.services.annual_memberships import cancel_current_annual_membership_term

        cancel_current_annual_membership_term(db, member, now=member.decision_at)
        member.status = MemberStatus.REJECTED

    db.commit()

    audit.log_operation(
        db,
        action="member.decision",
        entity_type="member",
        entity_id=member.id,
        actor_admin_id=admin.id,
        actor_role="org_admin",
        metadata={
            "decision": body.decision,
            "notes": body.notes,
            "new_status": member.status.value,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    if body.decision == "approve" and member.status == MemberStatus.ACTIVE:
        try:
            maybe_send_member_card_ready_email(db, request, member.id)
        except Exception:
            logger.exception(
                "Failed card email hook after member approval for member_id=%s",
                member.id,
            )

    if body.decision == "reject":
        activation_status = "rejected"
    elif is_member_active(member, now=utcnow_naive()):
        activation_status = "active"
    elif member.status == MemberStatus.ACTIVE:
        activation_status = "membership_expired"
    else:
        activation_status = activation_reason or "activation_pending"
    return {
        "ok": True, "status": member.status.value,
        "activation_status": activation_status,
        "reason": None if activation_status in {"active", "rejected"} else activation_status,
    }


@router.post(
    "/members/{member_id}/payments/manual",
    dependencies=[Depends(sqlite_card_allocation_request_guard)],
)
def create_manual_payment(
    request: Request,
    member_id: int,
    body: ManualPaymentBody,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    from app.services.card_allocation import lock_card_allocation
    lock_card_allocation(db, admin.org_id, utcnow_naive().year)
    member = db.query(Member).filter(Member.id == member_id).with_for_update().populate_existing().first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    if member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    method = body.method.strip().lower()
    if method not in {
        "contanti",
        "bonifico",
        "altro",
        "cash",
        "bank_transfer",
        "other",
    }:
        raise HTTPException(status_code=400, detail="Metodo di pagamento non valido.")

    amount_cents = int(round(body.amount * 100))
    if amount_cents <= 0:
        raise HTTPException(status_code=400, detail="Importo non valido.")

    paid_at = datetime.combine(body.paid_at, datetime.min.time())
    notes = body.notes.strip() if body.notes else None
    if notes == "":
        notes = None

    org = member.organization or db.query(Organization).filter(Organization.id == member.org_id).first()
    requires_membership_payment = organization_requires_membership_payment(org)
    amount_decimal = Decimal(str(body.amount))
    if (
        not requires_membership_payment
        and not member.decision_at
        and member.status != MemberStatus.REJECTED
    ):
        member.decision_at = utcnow_naive()
        member.decision_by_admin_id = admin.id
        if not member.decision_notes:
            member.decision_notes = "Pagamento manuale"
    membership_payment, fulfillment, _created = apply_manual_membership_payment(
        db=db,
        member=member,
        org=org,
        admin_id=admin.id,
        amount=amount_decimal,
        currency=(org.membership_fee_currency or "EUR") if org else "EUR",
        reason=normalize_membership_payment_reason(org) if org else "Quota associativa",
        notes=notes,
        request=None,
        paid_at=paid_at,
    )
    if not _created and membership_payment.source != MembershipPaymentSource.MANUAL.value:
        raise HTTPException(status_code=409, detail="La quota risulta già pagata online.")
    if not _created and (
        membership_payment.amount != amount_decimal.quantize(Decimal("0.01"))
        or (membership_payment.confirmed_at and membership_payment.confirmed_at.date() != body.paid_at)
    ):
        raise HTTPException(status_code=409, detail="La quota è già registrata con dati diversi. Verifica il pagamento esistente.")
    legacy_payment = create_legacy_manual_member_payment(
        db=db, member=member, org=org, admin_id=admin.id,
        amount=membership_payment.amount,
        method=method, notes=membership_payment.notes,
        paid_at=membership_payment.confirmed_at, membership_payment=membership_payment,
    )
    if not member.decision_at and member.status != MemberStatus.REJECTED:
        member.decision_at = utcnow_naive()
        member.decision_by_admin_id = admin.id
        if not member.decision_notes:
            member.decision_notes = "Pagamento manuale"

    db.commit()
    db.refresh(legacy_payment)
    db.refresh(member)

    audit.log_operation(
        db,
        action="member.payment.manual",
        entity_type="member_payment",
        entity_id=legacy_payment.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "org_id": admin.org_id,
            "member_id": member.id,
            "amount_cents": amount_cents,
            "method": method,
            "paid_at": paid_at.isoformat(),
            "membership_payment_id": membership_payment.id,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    audit.log_operation(
        db,
        action="member.payment.membership_manual",
        entity_type="membership_payment",
        entity_id=membership_payment.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.ORG_ADMIN.value,
        metadata={
            "org_id": admin.org_id,
            "member_id": member.id,
            "status": membership_payment.status,
            "source": membership_payment.source,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    if fulfillment.issued_card:
        try:
            maybe_send_member_card_ready_email(db, request, member.id)
        except Exception:
            logger.exception(
                "Failed card email hook after manual payment for member_id=%s",
                member.id,
            )

    return {
        "ok": True,
        "payment": {
            "id": legacy_payment.id,
            "amount_cents": legacy_payment.amount_cents,
            "amount": round(legacy_payment.amount_cents / 100, 2),
            "method": legacy_payment.method,
            "paid_at": legacy_payment.paid_at.isoformat() if legacy_payment.paid_at else None,
            "notes": legacy_payment.notes,
        },
        "member_status": member.status.value if member.status else None,
        "card_assigned": fulfillment.issued_card,
        "membership_payment": {
            "id": membership_payment.id,
            "status": membership_payment.status,
            "source": membership_payment.source,
            "amount": float(membership_payment.amount),
            "currency": membership_payment.currency,
            "payment_reason": membership_payment.payment_reason,
            "confirmed_at": membership_payment.confirmed_at.isoformat()
            if membership_payment.confirmed_at
            else None,
            "notes": membership_payment.notes,
        },
    }


@router.delete("/members/{member_id}")
def delete_member(
    request: Request,
    member_id: int,
    db: Session = Depends(get_db),
):
    """
    Delete (soft-delete) a member.
    Revokes access immediately.
    """
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")

    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    if member.org_id != admin.org_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    from app.services.annual_memberships import cancel_current_annual_membership_term

    now = utcnow_naive()
    released_card_no = member.card_no
    released_card_namespace = getattr(member, "card_namespace", "digital")
    released_card_year = member.card_year
    released_batch_id = member.batch_id
    member = replace_member_password(
        db,
        member_id=member.id,
        expected_version=member.auth_version,
        password_hash=None,
    )
    cancel_current_annual_membership_term(db, member, now=now)
    release_card_number(
        db,
        org_id=member.org_id,
        year=released_card_year,
        card_no=released_card_no,
        card_namespace=released_card_namespace,
        batch_id=released_batch_id,
    )
    member.deleted_at = now
    member.deleted_by_admin_id = admin.id
    member.status = MemberStatus.REJECTED
    member.decision_at = now
    member.decision_by_admin_id = admin.id
    # Purge key identifiers so the member can be re-created later if needed.
    member.email = None
    member.phone = None
    member.fiscal_code = None
    member.birth_date = None
    member.birth_place = None
    member.birth_place_code = None
    member.gender = None
    member.password_hash = None
    member.card_no = None
    member.card_year = None
    member.card_design_variant = None
    member.batch_id = None
    member.numbering_scope_id = None
    member.external_customer_id = None
    if not member.decision_notes:
        member.decision_notes = "Disattivato da amministratore"

    db.commit()

    audit.log_operation(
        db,
        action="member.delete",
        entity_type="member",
        entity_id=member.id,
        actor_admin_id=admin.id,
        actor_role="org_admin",
        metadata={"email": member.email, "released_card_no": released_card_no},
        ip=get_client_ip(request),
    )
    db.commit()

    return {"ok": True}
