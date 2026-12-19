"""Deliver the latest committed card state without holding DB transactions over HTTP."""
from __future__ import annotations

import hashlib
import json
import logging
import uuid
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from sqlalchemy import or_, update

from app.db import SessionLocal
from app.models import Member
from app.models_wallet import (
    _MEMBER_FIELDS,
    _ORG_FIELDS,
    GoogleWalletPass,
    GoogleWalletSyncJob,
    _queue,
    _temporary_purchase,
    register_wallet_pass,
    revoke_member_wallet_passes,
    revoke_provisioned_pass,
    track_wallet_changes,
)
from app.services.card_design import resolve_card_design_variant
from app.services.card_identity import DIGITAL_CARD_NAMESPACE, card_namespace
from app.services.google_wallet import wallet_identity
from app.time_utils import utcnow_naive

logger = logging.getLogger(__name__)


def _utc(value):
    return value.astimezone(timezone.utc).replace(tzinfo=None) if value is not None and value.tzinfo else value


def _digest(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def snapshot_wallet_member(db, member):
    """Materialize only renderer inputs before releasing the request's read transaction."""
    from app.services.google_wallet import GoogleWalletConfigError
    try:
        identity = wallet_identity(member)
    except GoogleWalletConfigError:
        # Provisioning reports configuration failures through the API's existing handler.
        identity = None
    fields = _MEMBER_FIELDS | {"id", "org_id", "email", "joined_at"}
    organization = member.organization
    org_fields = _ORG_FIELDS | {"id", "card_email_subject", "logo_url", "wallet_test_mode"}
    org_snapshot = SimpleNamespace(**{key: getattr(organization, key, None) for key in org_fields})
    snapshot = SimpleNamespace(**{key: getattr(member, key, None) for key in fields})
    snapshot.card_design_variant = resolve_card_design_variant(member, organization)
    snapshot.organization = org_snapshot
    snapshot._prepared_wallet_identity = identity
    return snapshot


def _payload_for_pass(db, record):
    from app.services.google_wallet import (
        _build_backend_base_url,
        _build_generic_object_payload,
        _build_member_verify_url,
    )

    member = db.get(Member, record.member_id) if record.member_id is not None else None
    if record.revoked or member is None or member.deleted_at is not None or member.organization is None or not member.organization.is_active:
        return {"id": record.object_id, "state": "INACTIVE"}, utcnow_naive() + timedelta(days=1)
    status = getattr(member.status, "value", member.status)
    if status not in {"active", "expired"}:
        return {"id": record.object_id, "state": "INACTIVE"}, utcnow_naive() + timedelta(days=1)
    if record.kind == "temporary":
        from app.models import TemporaryMembershipPurchase

        purchase = db.get(TemporaryMembershipPurchase, record.temporary_purchase_id) if record.temporary_purchase_id else None
        if purchase is not None:
            snapshot = snapshot_wallet_member(db, member)
            for name in ("card_no", "card_year", "valid_from", "valid_until"):
                setattr(snapshot, name, getattr(purchase, name))
            snapshot.card_design_variant = resolve_card_design_variant(purchase, member.organization)
            snapshot.membership_type = "temporary"
            snapshot.card_namespace = DIGITAL_CARD_NAMESPACE
            snapshot.status = "active" if status == "active" and purchase.status in {"active", "expired"} else "rejected"
            member = snapshot
        else:
            # Unlinked legacy passes must never inherit another issuance's number or QR.
            payload = deepcopy(record.payload_json) if record.payload_json else {"id": record.object_id}
            from app.services.card_verification import parse_card_verification_token
            barcode = payload.get("barcode", {}).get("value", "")
            proof = parse_card_verification_token(barcode.rstrip("/").rsplit("/", 1)[-1])
            end = payload.get("validTimeInterval", {}).get("end", {}).get("date")
            expiry = _utc(datetime.fromisoformat(end.replace("Z", "+00:00"))) if end else None
            matches = proof and (proof["card_number"], proof["card_year"], proof.get("card_namespace", DIGITAL_CARD_NAMESPACE)) == (member.card_no, member.card_year, card_namespace(member))
            payload["state"] = "ACTIVE" if status == "active" and matches and expiry and expiry > utcnow_naive() else "EXPIRED"
            if (
                payload["state"] == "ACTIVE"
                and proof is not None
                and proof["member_id"] == member.id
                and proof["org_id"] == member.org_id == record.org_id
            ):
                # Shorten only the exact existing issuance, and keep both actions in sync.
                verify_url = _build_member_verify_url(member, _build_backend_base_url())
                payload["barcode"]["value"] = verify_url
                links = (payload.get("linksModuleData") or {}).get("uris")
                for link in links or ():
                    if link.get("uri") == barcode:
                        link["uri"] = verify_url
            return payload, min(expiry, utcnow_naive() + timedelta(days=1)) if expiry and expiry > utcnow_naive() else utcnow_naive() + timedelta(days=1)
    elif member.membership_type == "temporary":
        payload = deepcopy(record.payload_json) if record.payload_json else {"id": record.object_id}
        payload["state"] = "EXPIRED"
        return payload, utcnow_naive() + timedelta(days=1)
    payload = _build_generic_object_payload(member=member, class_id=record.class_id, object_id=record.object_id)
    if not member.organization.is_active:
        payload["state"] = "INACTIVE"
    from app.services.member_membership import resolve_member_valid_until

    now = utcnow_naive()
    expiry = _utc(resolve_member_valid_until(member))
    next_check = min(expiry, now + timedelta(days=1)) if expiry and expiry > now else now + timedelta(days=1)
    return payload, next_check


def refresh_due_wallet_passes(*, limit=25):
    """Bounded backstop for time boundaries and bulk database updates."""
    now = utcnow_naive()
    with SessionLocal() as db:
        db.info["wallet_sync_skip"] = True
        legacy = (db.query(Member).filter(Member.google_wallet_object_id.isnot(None),
                    Member.google_wallet_class_id.isnot(None),
                    ~Member.id.in_(db.query(GoogleWalletPass.member_id).filter(GoogleWalletPass.member_id.isnot(None))))
                  .limit(limit).all())
        for member in legacy:
            register_wallet_pass(db, member, class_id=member.google_wallet_class_id, object_id=member.google_wallet_object_id)
        db.flush()
        records = (db.query(GoogleWalletPass).filter(GoogleWalletPass.next_check_at <= now)
                   .order_by(GoogleWalletPass.next_check_at, GoogleWalletPass.id).limit(limit).all())
        for record in records:
            try:
                payload, next_check = _payload_for_pass(db, record)
            except Exception as exc:
                record.last_error = type(exc).__name__
                record.next_check_at = now + timedelta(minutes=15)
                logger.warning("wallet_snapshot_failed pass_id=%s error_type=%s", record.id, type(exc).__name__)
                continue
            digest = _digest(payload)
            if record.payload_hash != digest:
                record.payload_hash = digest
                _queue(db, record, now=now)
            record.next_check_at = next_check
        db.commit()


@dataclass(frozen=True)
class ClaimedWalletJob:
    id: int
    pass_id: int
    lease_token: str


def claim_wallet_job():
    now = utcnow_naive()
    with SessionLocal() as db:
        ready = or_(GoogleWalletSyncJob.status.in_(["pending", "failed"]),
                    (GoogleWalletSyncJob.status == "processing") & (GoogleWalletSyncJob.lease_expires_at <= now))
        query = (db.query(GoogleWalletSyncJob).filter(ready, GoogleWalletSyncJob.available_at <= now)
                 .order_by(GoogleWalletSyncJob.available_at, GoogleWalletSyncJob.id))
        if db.get_bind().dialect.name == "postgresql":
            query = query.with_for_update(skip_locked=True)
        job = query.first()
        if job is None:
            return None
        lease = str(uuid.uuid4())
        result = db.execute(update(GoogleWalletSyncJob).where(GoogleWalletSyncJob.id == job.id, ready).values(
            status="processing", lease_token=lease, lease_expires_at=now + timedelta(seconds=300),
            attempts=GoogleWalletSyncJob.attempts + 1))
        if result.rowcount != 1:
            db.rollback()
            return None
        claimed = ClaimedWalletJob(job.id, job.pass_id, lease)
        db.commit()
        return claimed


def process_wallet_job(claimed, *, sync=None):
    from app.services.google_wallet import (
        GoogleWalletApiError,
        GoogleWalletConfigError,
        patch_google_wallet_object,
    )

    failure = None
    delay = None
    try:
        with SessionLocal() as db:
            db.info["wallet_sync_skip"] = True
            record = db.get(GoogleWalletPass, claimed.pass_id)
            if record is None:
                return False
            revision = record.desired_revision
            payload, next_check = _payload_for_pass(db, record)
            object_id = record.object_id
            provisioning = record.provisioning
            db.commit()
        exists = (sync or patch_google_wallet_object)(object_id=object_id, payload=payload)
        if exists is False and provisioning:
            raise GoogleWalletApiError(status_code=404, message="Provisioning not yet visible")
    except Exception as exc:
        # Provider bodies and credential paths are never stored in delivery errors.
        failure = type(exc).__name__
        delay = 900 if isinstance(exc, GoogleWalletConfigError) else getattr(exc, "retry_after", None)
        logger.warning("wallet_sync_failed pass_id=%s error_type=%s", claimed.pass_id, failure)
    with SessionLocal() as db:
        db.info["wallet_sync_skip"] = True
        record = db.query(GoogleWalletPass).filter_by(id=claimed.pass_id).with_for_update().first()
        if record is None:
            return False
        job = db.query(GoogleWalletSyncJob).filter_by(id=claimed.id, lease_token=claimed.lease_token, status="processing").with_for_update().first()
        if job is None:
            _queue(db, record)
            db.commit()
            return False
        now = utcnow_naive()
        record.last_error = failure
        job.last_error = failure
        job.lease_token = None
        job.lease_expires_at = None
        if failure:
            job.status = "failed"
            job.available_at = now + timedelta(seconds=delay or min(3600, 30 * 2 ** min(job.attempts - 1, 7)))
        else:
            record.provisioning = False
            record.synced_revision = revision
            record.last_synced_at = now if exists is not False else None
            record.payload_json = {"id": record.object_id, "state": "INACTIVE"} if record.revoked else payload
            if record.desired_revision == revision:
                record.payload_hash = _digest(payload)
                record.next_check_at = next_check
                job.status = "completed"
            else:
                job.status = "pending"
                job.available_at = now
        db.commit()
        return failure is None


def process_wallet_sync_once(*, limit=25, sync=None, heartbeat=None):
    refresh_due_wallet_passes(limit=limit)
    stats = {"claimed": 0, "synced": 0, "failed": 0}
    for _ in range(limit):
        claimed = claim_wallet_job()
        if claimed is None:
            break
        stats["claimed"] += 1
        ok = process_wallet_job(claimed, sync=sync)
        stats["synced" if ok else "failed"] += 1
        if heartbeat:
            heartbeat()
    return stats
