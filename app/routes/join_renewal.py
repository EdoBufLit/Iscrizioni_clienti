# Extracted from app.routes.join during Phase 5; behavior and route order are unchanged.
from app import audit
from app.db import get_db
from app.middleware import get_client_ip
from app.models import Organization
from app.services.annual_memberships import as_rome_datetime
from app.services.member_membership import resolve_member_valid_until
from app.services.member_sessions import establish_member_session
from app.services.public_renewals import consume_public_renewal_proof, find_annual_cardholder, queue_public_renewal_link, require_public_renewal_member
from app.services.renewal_availability import RENEWALS_OPEN_ON, renewals_available, require_renewals_open
from app.services.renewals import request_renewal, serialize_annual_term, serialize_member_membership
from app.services.security_rate_limits import enforce_auth_rate_limit, enforce_join_rate_limit
from app.services.sqlite_card_allocation_guard import sqlite_card_allocation_request_guard
from fastapi import Depends, Form, HTTPException, Request, APIRouter
from fastapi.responses import RedirectResponse
from sqlalchemy import func
from sqlalchemy.orm import Session
from urllib.parse import quote

router = APIRouter()

def _public_renewal_org(db: Session, org_slug: str) -> Organization:
    org = db.query(Organization).filter(
        func.lower(Organization.slug) == org_slug.strip().lower(),
        Organization.deleted_at.is_(None),
        Organization.is_active.is_(True),
    ).first()
    if org is None:
        raise HTTPException(status_code=404, detail="Associazione non disponibile.")
    return org

@router.get("/api/join/{org_slug}/renewal")
def get_public_renewal_context(request: Request, org_slug: str, db: Session = Depends(get_db)):
    org = _public_renewal_org(db, org_slug)
    if not renewals_available():
        return {"renewal_available": False, "renewal_opens_on": RENEWALS_OPEN_ON.isoformat(), "membership": None,
                "first_name": "", "last_name": "", "card_year": None, "valid_through": None,
                "fee_amount": float(org.membership_fee_amount or 0), "currency": str(org.membership_fee_currency or "EUR")}
    member = require_public_renewal_member(request, db, org=org)
    expiry = resolve_member_valid_until(member)
    return {
        "renewal_available": True,
        "renewal_opens_on": RENEWALS_OPEN_ON.isoformat(),
        "first_name": member.first_name,
        "last_name": member.last_name,
        "card_year": member.card_year,
        "valid_through": as_rome_datetime(expiry).date().isoformat() if expiry else None,
        "fee_amount": float(org.membership_fee_amount or 0),
        "currency": str(org.membership_fee_currency or "EUR"),
        "membership": serialize_member_membership(db, member=member),
    }

@router.post("/api/join/{org_slug}/renewal/request")
def request_public_renewal_access(
    request: Request,
    org_slug: str,
    email: str = Form(..., max_length=320),
    db: Session = Depends(get_db),
):
    require_renewals_open()
    enforce_join_rate_limit(db, client_ip=get_client_ip(request))
    org = _public_renewal_org(db, org_slug)
    member = find_annual_cardholder(db, org_id=org.id, email=email)
    if member is not None:
        queue_public_renewal_link(db, member=member)
        db.commit()
    return {"ok": True, "message": "Se sei già socio di questa associazione, riceverai un link sicuro per il rinnovo."}

@router.get("/api/join/{org_slug}/renewal/verify")
def verify_public_renewal_access(request: Request, org_slug: str, token: str, db: Session = Depends(get_db)):
    enforce_auth_rate_limit(db, client_ip=get_client_ip(request))
    org = _public_renewal_org(db, org_slug)
    destination = f"/associazioni/{quote(org.slug, safe='')}/iscrizione?rinnovo=1"
    member = consume_public_renewal_proof(db, org=org, raw_token=token)
    headers = {"Cache-Control": "private, no-store", "Referrer-Policy": "no-referrer"}
    if member is None:
        db.rollback()
        return RedirectResponse(destination + "&link=expired", status_code=302, headers=headers)
    establish_member_session(request, member)
    db.commit()
    audit.member_verified(member_id=member.id, ip=get_client_ip(request))
    return RedirectResponse(destination, status_code=302, headers=headers)

@router.post(
    "/api/join/{org_slug}/renewal/confirm",
    dependencies=[Depends(sqlite_card_allocation_request_guard)],
)
def confirm_public_renewal(request: Request, org_slug: str, db: Session = Depends(get_db)):
    org = _public_renewal_org(db, org_slug)
    member = require_public_renewal_member(request, db, org=org)
    result = request_renewal(db, member=member)
    payload = {
        "ok": True,
        "action": result.action,
        "checkout_required": result.checkout_required,
        "term": serialize_annual_term(db, result.term),
    }
    audit.log_operation(
        db,
        action="membership.renewal_requested",
        entity_type="annual_membership_term",
        entity_id=result.term.id,
        actor_member_id=member.id,
        actor_role="member",
        metadata={"org_id": org.id, "membership_year": result.term.membership_year, "source": "public_wizard"},
        ip=get_client_ip(request),
    )
    db.commit()
    return payload
