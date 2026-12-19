from app.time_utils import utcnow_naive
from app.routes import join_renewal, join_signup

from app.routes.join_shared import logger

from app.routes.join_renewal import _public_renewal_org, confirm_public_renewal, get_public_renewal_context, request_public_renewal_access, verify_public_renewal_access

from app.routes.join_signup import (
    FOREIGN_BIRTH_PLACE_CODE_PATTERN,
    FOREIGN_BIRTH_PLACE_FALLBACK_NAME,
    _ALLOWED_PAYMENT_METHODS,
    _AUTO_ISSUE_CARD_VIEW_TEMPLATE,
    _EXISTING_SIGNUP_CONFLICT_DETAIL,
    _REGISTRATION_CONTINUATION_SESSION_KEY,
    _REGISTRATION_CONTINUATION_TTL_MINUTES,
    _adult_cutoff_date,
    _build_auto_issue_external_customer_id,
    _can_resume_existing_signup,
    _get_registration_continuation,
    _is_auto_issue_signup,
    _new_registration_continuation,
    _normalize_gender,
    _normalize_payment_method,
    _parse_birth_date,
    _resolve_birth_municipality,
    _resolve_client_version,
    _resolve_frontend_base_url,
    _store_registration_continuation,
    _validate_signup_fiscal_code,
    api_join_continue,
    api_join_start,
    api_join_submit_multipart,
    check_signup_allowed,
    ensure_adults_only_age_requirement,
)


from fastapi import APIRouter, Depends, HTTPException, Request, Form, UploadFile, File
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import func
from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError, IntegrityError, TimeoutError as DatabasePoolTimeout
from datetime import date, datetime, timedelta
from app.db import get_db
from app.models import (
    Organization,
    Member,
    MemberStatus,
    SignupSource,
    PaymentMethod,
    Token,
    TokenType,
    MemberDocument,
    AdminUser,
)
from app.services.email_outbox import build_email_payload, enqueue_email
from app.services.file_deletion import enqueue_file_deletion
from app.services.email_sender import build_sender_payload
from app.utils import generate_token, save_upload_file_sync, hash_token
from app.services.card_allocation import allocate_next_card
from app.services.card_design import allocated_card_design_variant
from app.services.annual_memberships import as_rome_datetime, sync_annual_membership_term
from app.services.fiscal_code import validate_fiscal_code
from app.services.integration_issuer import (
    IssueMemberCommand,
    issue_member_from_integration,
)
from app.services.member_cleanup import (
    cleanup_deleted_member_traces,
    purge_deleted_members_permanently,
)
from app.services.member_activity import is_member_active
from app.services.org_admin_sessions import get_current_org_admin_from_request
from app.services.member_membership import (
    apply_membership_defaults,
    normalize_membership_type,
    organization_allows_custom_membership_types,
    organization_membership_fee_amount,
    resolve_member_valid_until,
)
from app.services.membership_payments import organization_requires_membership_payment
from app.services.marketing_consent import grant_email_marketing_consent
from app.services.privacy_notice import record_privacy_notice_acknowledgement
from app.services.municipalities import (
    get_municipality_by_code,
    normalize_municipality_text,
)
from app.services.org_branding import resolve_club_display_name
from app.services.system_email_layout import build_system_email_html
from app.config import settings
from app.log_redaction import hash_identifier, redact_for_log
from app.middleware import get_client_ip, get_request_id
from app.services.security_rate_limits import enforce_auth_rate_limit, enforce_join_rate_limit
from app.services.member_sessions import establish_member_session, issue_member_auth_token
from app.services.member_accounts import verify_member_password
from app.services.public_renewals import (
    consume_public_renewal_proof,
    find_annual_cardholder,
    guard_existing_cardholder_signup_type,
    queue_public_renewal_link,
    require_public_renewal_member,
    submit_existing_cardholder_renewal,
)
from app.services.renewal_availability import RENEWALS_OPEN_ON, renewals_available, require_renewals_open
from app.services.renewals import request_renewal, serialize_annual_term, serialize_member_membership
from app.services.sqlite_card_allocation_guard import (
    sqlite_card_allocation_request_guard,
)
from app import audit
import logging
import os
import re
from urllib.parse import quote
from typing import Optional

logging.basicConfig(level=logging.INFO)

router = APIRouter()



# Accepted values for member payment preference in signup.
































# ── Legacy HTML redirects ─────────────────────────────────────────


@router.get("/join/continue")
def join_continue_page(request: Request, token: str, db: Session = Depends(get_db)):
    token_hash = hash_token(token)
    token_entry = (
        db.query(Token)
        .filter(
            Token.token_hash == token_hash,
            Token.purpose == TokenType.SIGNUP_CONTINUE,
            Token.expires_at > utcnow_naive(),
        )
        .first()
    )

    if not token_entry:
        return RedirectResponse(url="/")

    if token_entry.used_at:
        return RedirectResponse(url="/")

    member = db.query(Member).filter(Member.id == token_entry.member_id).first()
    organization = (
        db.query(Organization).filter(Organization.id == member.org_id).first()
    )

    return RedirectResponse(url="/")


@router.get("/join/{org_slug}")
def join_page(request: Request, org_slug: str, db: Session = Depends(get_db)):
    org = db.query(Organization).filter(Organization.slug == org_slug).first()
    if not org:
        return RedirectResponse(url="/associazioni")

    return RedirectResponse(url=f"/associazioni/{org_slug}/iscrizione")


# ── JSON API ──────────────────────────────────────────────────────






router.include_router(join_renewal.router)








router.include_router(join_signup.router)
