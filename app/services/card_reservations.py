"""Durable card holds: provider confirmation, never the local clock, releases stock."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Callable
from urllib.parse import urlencode, urlsplit

from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal
from app.models import MembershipPayment, Organization
from app.services.card_holds import (
    PAID_STATUSES,
    RESERVATION_MINUTES,
    STOCK_EXHAUSTED_MESSAGE,
    _allocation,
    _definitively_unpaid_expired,
    _lock_payment,
    _require_reserved_year_open,
    _utc,
    find_member_paid_reservation,
    release_payment_reservation,
    reserve_payment_card,
    reserved_payment_allocation,
    settle_paid_reservation_for_existing_card,
)

logger = logging.getLogger(__name__)


def _provider_request(org: Organization, *, method: str, path: str):
    from app.services.sumup_gateway import _sumup_request, decrypt_sumup_api_key
    return _sumup_request(method=method, path=path, api_key=decrypt_sumup_api_key(org.sumup_api_key_encrypted))


def _hosted_url(payload: dict[str, Any]) -> str | None:
    hosted = payload.get("hosted_checkout") or {}
    return (payload.get("hosted_checkout_url") or hosted.get("checkout_url")
            or hosted.get("hosted_checkout_url") or payload.get("checkout_url"))


def ensure_checkout_reference_recovered(db: Session, payment: MembershipPayment, org: Organization, *, now: datetime | None = None) -> bool:
    """Recover a lost POST response without ever repeating POST /checkouts."""
    payment = _lock_payment(db, payment)
    if payment.sumup_checkout_id:
        return True
    if not payment.checkout_reference:
        return False
    reference = payment.checkout_reference
    # Never keep the shared numbering-scope lock across a provider request.
    # The committed hold remains part of occupancy while I/O is outstanding.
    db.commit()
    payload = _provider_request(org, method="GET", path="checkouts?" + urlencode({"checkout_reference": reference}))
    if isinstance(payload, list):
        rows = payload
    elif isinstance(payload, dict) and isinstance(payload.get("items"), list):
        rows = payload["items"]
        if payload.get("next_cursor") or payload.get("next"):
            raise HTTPException(status_code=502, detail="Risposta SumUp incompleta durante la verifica del pagamento.")
    else:
        raise HTTPException(status_code=502, detail="Risposta SumUp non valida durante la verifica del pagamento.")
    matches = [r for r in rows if isinstance(r, dict) and r.get("checkout_reference") == reference]
    if len(matches) > 1:
        raise HTTPException(status_code=409, detail="Più checkout associati al pagamento: verifica amministrativa necessaria.")
    if rows and not matches:
        raise HTTPException(status_code=502, detail="Risposta SumUp non coerente con il riferimento del pagamento.")
    payment = _lock_payment(db, payment)
    if payment.sumup_checkout_id:
        return True
    if payment.checkout_reference != reference:
        raise HTTPException(status_code=409, detail="Il tentativo di pagamento è cambiato durante la verifica.")
    if matches:
        found = matches[0]
        if not found.get("id"):
            raise HTTPException(status_code=502, detail="Risposta SumUp priva dell'identificativo checkout.")
        payment.sumup_checkout_id = str(found["id"])
        payment.hosted_checkout_url = _hosted_url(found)
        payment.raw_create_response = found
        db.flush()
        return True
    if (
        payment.reservation_state == "held" and payment.status not in PAID_STATUSES
        and payment.reservation_expires_at is not None and _utc(now) >= _utc(payment.reservation_expires_at)
    ):
        # The original POST always carries this absolute valid_until. Once it
        # has passed, an empty successful reference lookup cannot create a new
        # payable checkout. An error/unknown response never reaches this branch.
        payment.reservation_state = "released"
        payment.status = "expired"
        db.flush()
    return False


def reconcile_payment_reservation(db: Session, payment: MembershipPayment, org: Organization, *, request: Request | None = None, now: datetime | None = None) -> str:
    """Commit durable holds before I/O; caller commits the final verified state."""
    from app.services.payment_fulfillment import update_payment_state_from_sumup
    from app.services.sumup_gateway import verify_sumup_checkout

    payment = _lock_payment(db, payment)
    if payment.reservation_state != "held":
        return payment.reservation_state or "legacy"
    if payment.status in PAID_STATUSES:
        # A paid reservation is not a timed lease. Re-attempt workflow delivery
        # even days later, retaining the number while approval is outstanding.
        if payment.payment_kind == "renewal":
            from app.services.renewal_issuance import complete_renewal_payment
            complete_renewal_payment(db, payment=payment, now=now)
        elif payment.payment_kind == "temporary" and payment.temporary_purchase_id is not None:
            from app.services.temporary_issuance import fulfill_purchase
            fulfill_purchase(db, purchase=payment.temporary_purchase, payment=payment, now=now)
        elif payment.member is not None:
            from app.services.payment_fulfillment import maybe_fulfill_member_card
            maybe_fulfill_member_card(db=db, member=payment.member, org=org, payment=payment, request=request)
        return payment.reservation_state
    if not ensure_checkout_reference_recovered(db, payment, org, now=now):
        return payment.reservation_state or "legacy"
    checkout_id = payment.sumup_checkout_id
    db.commit()
    verified = verify_sumup_checkout(org, payment)
    payment = _lock_payment(db, payment)
    if payment.sumup_checkout_id != checkout_id:
        raise HTTPException(status_code=409, detail="Il tentativo di pagamento è cambiato durante la verifica.")
    update_payment_state_from_sumup(db=db, payment=payment, org=org, verified_payload=verified, request=request)
    if payment.status in PAID_STATUSES or payment.reservation_state != "held":
        return payment.reservation_state
    if payment.reservation_expires_at is None or _utc(now) < _utc(payment.reservation_expires_at):
        return "held"
    # Deactivation may race a successful payment or fail while a transaction is
    # processing. Always GET again, even when DELETE did not succeed.
    if not _definitively_unpaid_expired(verified):
        db.commit()
        try:
            _provider_request(org, method="DELETE", path=f"checkouts/{checkout_id}")
        except HTTPException:
            logger.warning("membership_checkout_deactivation_pending payment_id=%s", payment.id)
        verified = verify_sumup_checkout(org, payment)
        payment = _lock_payment(db, payment)
        update_payment_state_from_sumup(db=db, payment=payment, org=org, verified_payload=verified, request=request)
    release_payment_reservation(db, payment, verified_payload=verified)
    return payment.reservation_state


def _worker_request() -> Request:
    base = urlsplit(settings.BASE_URL)
    return Request({
        "type": "http", "http_version": "1.1", "method": "POST", "scheme": base.scheme or "https",
        "path": "/api/webhooks/sumup", "root_path": "", "query_string": b"",
        "headers": [(b"host", base.netloc.encode())], "server": (base.hostname or "localhost", base.port or (443 if base.scheme == "https" else 80)),
        "client": ("127.0.0.1", 0),
    })


def reconcile_membership_payments_once(*, limit: int = 50, heartbeat: Callable[[], Any] | None = None) -> dict[str, int]:
    if limit < 1:
        raise ValueError("limit must be positive")
    with SessionLocal() as db:
        ids = list(db.execute(
            select(MembershipPayment.id).where(MembershipPayment.reservation_state == "held")
            .order_by(MembershipPayment.updated_at.asc(), MembershipPayment.id.asc()).limit(limit)
        ).scalars())
    result = {"checked": 0, "held": 0, "consumed": 0, "released": 0, "errors": 0}
    for payment_id in ids:
        with SessionLocal() as db:
            try:
                payment = db.get(MembershipPayment, payment_id)
                if payment is None:
                    continue
                org = db.get(Organization, payment.org_id)
                if org is None:
                    continue
                state = reconcile_payment_reservation(db, payment, org, request=_worker_request())
                payment.updated_at = _utc()
                db.commit()
                result["checked"] += 1
                if state in {"held", "consumed", "released"}:
                    result[state] += 1
            except Exception as exc:
                db.rollback()
                result["errors"] += 1
                logger.error("membership_reservation_reconcile_failed payment_id=%s error_type=%s", payment_id, type(exc).__name__)
                # Keep failed jobs in rotation so an outage for one association
                # cannot starve every later hold in the batch queue.
                payment = db.get(MembershipPayment, payment_id)
                if payment is not None:
                    payment.updated_at = _utc()
                    db.commit()
            finally:
                if heartbeat is not None:
                    heartbeat()
    return result
