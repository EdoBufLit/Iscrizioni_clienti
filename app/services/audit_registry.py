from __future__ import annotations

import csv
import io
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from sqlalchemy import literal, or_
from sqlalchemy.orm import Query, Session

from app.log_redaction import redact_for_log, redact_mapping
from app.models import (
    AdminUser,
    AffiliationApplication,
    AnnualMembershipTerm,
    AttendanceStation,
    Booking,
    CardBatch,
    FormSubmission,
    IntegrationApiKey,
    Member,
    MemberContactChange,
    MemberDocument,
    MemberImportBatch,
    MemberPayment,
    MembershipPayment,
    OperationLog,
    Organization,
    RechargeRequest,
    TemporaryMembershipPurchase,
)
from app.models_accounting import AccountingReceipt
from app.services.csv_safety import neutralize_csv_formula


ALLOWED_AUDIT_OUTCOMES = {"success", "failure", "blocked", "warning"}
MAX_AUDIT_PAGE_SIZE = 100
_LEGACY_INTEGRATION_ACTIONS = {"integration_ingest_member", "integration_issue_member"}


@dataclass(frozen=True)
class _Target:
    org_id: int | None
    member_id: int | None = None
    name: str | None = None


_NULL = literal(None)
# Entity identifiers are only meaningful paired with the type recorded by the producer.
# Fetch ID, ownership and the specific label needed by the registry, not full records.
_TARGET_FIELDS = {
    "accounting_receipt": (AccountingReceipt.id, AccountingReceipt.org_id, _NULL, _NULL),
    "admin_user": (AdminUser.id, AdminUser.org_id, _NULL, _NULL),
    "affiliation_application": (
        AffiliationApplication.id, AffiliationApplication.approved_org_id, _NULL, AffiliationApplication.organization_name,
    ),
    "annual_membership_term": (AnnualMembershipTerm.id, AnnualMembershipTerm.org_id, AnnualMembershipTerm.member_id, _NULL),
    "association": (Organization.id, Organization.id, _NULL, Organization.name),
    "attendance_station": (AttendanceStation.id, AttendanceStation.org_id, _NULL, AttendanceStation.name),
    "booking": (Booking.id, Booking.association_id, Booking.member_id, _NULL),
    "card_batch": (CardBatch.id, CardBatch.org_id, _NULL, _NULL),
    "form_submission": (FormSubmission.id, FormSubmission.association_id, FormSubmission.submitted_by_user_id, _NULL),
    "integration_api_key": (IntegrationApiKey.id, IntegrationApiKey.org_id, _NULL, _NULL),
    "member": (Member.id, Member.org_id, Member.id, _NULL),
    "member_contact_change": (MemberContactChange.id, MemberContactChange.org_id, MemberContactChange.member_id, _NULL),
    "member_document": (MemberDocument.id, _NULL, MemberDocument.member_id, _NULL),
    "member_import_batch": (MemberImportBatch.id, MemberImportBatch.org_id, _NULL, _NULL),
    "member_payment": (MemberPayment.id, MemberPayment.org_id, MemberPayment.member_id, _NULL),
    "membership_payment": (MembershipPayment.id, MembershipPayment.org_id, MembershipPayment.socio_id, _NULL),
    "organization": (Organization.id, Organization.id, _NULL, Organization.name),
    "recharge_request": (RechargeRequest.id, RechargeRequest.association_id, _NULL, _NULL),
    "temporary_membership_purchase": (
        TemporaryMembershipPurchase.id, TemporaryMembershipPurchase.org_id, TemporaryMembershipPurchase.member_id, _NULL,
    ),
}


def _filtered_query(
    db: Session,
    *,
    org_id: int | None,
    cursor: int | None,
    category: str | None,
    action: str | None,
    outcome: str | None,
    date_from: date | None,
    date_to: date | None,
    search: str | None,
) -> Query:
    query = db.query(OperationLog)
    if org_id is not None:
        # Tenant boundary: legacy rows without an explicit organization are not
        # exposed to association administrators.
        query = query.filter(OperationLog.org_id == org_id)
    if cursor is not None:
        query = query.filter(OperationLog.id < cursor)
    if category:
        query = query.filter(OperationLog.category == category.strip().lower())
    if action:
        query = query.filter(OperationLog.action == action.strip())
    if outcome:
        normalized_outcome = outcome.strip().lower()
        if normalized_outcome in ALLOWED_AUDIT_OUTCOMES:
            query = query.filter(OperationLog.outcome == normalized_outcome)
    if date_from:
        query = query.filter(OperationLog.created_at >= datetime.combine(date_from, time.min))
    if date_to:
        query = query.filter(
            OperationLog.created_at < datetime.combine(date_to + timedelta(days=1), time.min)
        )
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                OperationLog.action.ilike(pattern),
                OperationLog.entity_type.ilike(pattern),
                OperationLog.actor_role.ilike(pattern),
            )
        )
    return query


def _organization_names(db: Session, org_ids: set[int]) -> dict[int, str]:
    if not org_ids:
        return {}
    return dict(
        db.query(Organization.id, Organization.name)
        .filter(Organization.id.in_(org_ids))
        .all()
    )


def _display_label(value: str | None) -> str | None:
    value = (value or "").strip()
    if "://" in value:
        return None
    return value if value and redact_for_log(value) == value else None


def _find_targets(db: Session, rows: list[OperationLog]) -> dict[tuple[str, int], _Target]:
    ids_by_type: dict[str, set[int]] = defaultdict(set)
    for row in rows:
        if row.entity_type in _TARGET_FIELDS and row.entity_id is not None:
            ids_by_type[row.entity_type].add(row.entity_id)
    return {
        (kind, target_id): _Target(org_id=org_id, member_id=member_id, name=name)
        for kind, ids in ids_by_type.items()
        for target_id, org_id, member_id, name in db.query(*_TARGET_FIELDS[kind])
        .filter(_TARGET_FIELDS[kind][0].in_(ids))
        .all()
    }


def _legacy_integration_slug(row: OperationLog) -> str | None:
    if row.action in _LEGACY_INTEGRATION_ACTIONS and row.org_id is None and isinstance(row.metadata_json, dict):
        slug = row.metadata_json.get("org_slug")
        if isinstance(slug, str) and slug:
            return slug
    return None


def _audit_items(db: Session, rows: list[OperationLog], viewer: AdminUser | None) -> list[dict]:
    targets = _find_targets(db, rows)
    member_ids = {target.member_id for target in targets.values() if target.member_id is not None}
    member_ids.update(row.actor_member_id for row in rows if row.actor_member_id is not None)
    members = {
        member_id: _Target(org_id, member_id, _display_label(" ".join(filter(None, (first, last)))) if not deleted else None)
        for member_id, org_id, first, last, deleted in db.query(
            Member.id, Member.org_id, Member.first_name, Member.last_name, Member.deleted_at
        ).filter(Member.id.in_(member_ids)).all()
    } if member_ids else {}
    legacy_slugs = {slug for row in rows if (slug := _legacy_integration_slug(row))}
    legacy_organizations = {
        slug: (org_id, created_at)
        for slug, org_id, created_at in db.query(Organization.slug, Organization.id, Organization.created_at)
        .filter(Organization.slug.in_(legacy_slugs))
        .all()
    } if legacy_slugs else {}

    related = []
    for row in rows:
        target = targets.get((row.entity_type, row.entity_id))
        subject = members.get(target.member_id) if target else None
        actor = members.get(row.actor_member_id)
        target_org_id = (target.org_id if target else None) or (subject.org_id if subject else None)
        legacy_org_id, org_created_at = legacy_organizations.get(_legacy_integration_slug(row), (None, None))
        if org_created_at and row.created_at and org_created_at > row.created_at:
            legacy_org_id = None
        event_org_id = row.org_id or legacy_org_id or target_org_id or (actor.org_id if actor else None)

        # A stale or inconsistent relation must not reveal a different tenant.
        if event_org_id != target_org_id:
            target = None
            subject = None
        if subject and subject.org_id != event_org_id:
            subject = None
        if actor and actor.org_id != event_org_id:
            actor = None
        related.append((row, event_org_id, target, subject, actor))

    names = _organization_names(db, {org_id for _, org_id, _, _, _ in related if org_id is not None})
    return [
        serialize_audit_event(
            row, _display_label(names.get(org_id)), organization_id=org_id,
            entity_name=_display_label(subject.name if row.entity_type == "member" and subject else target.name if target else None),
            subject=subject, actor_member_name=actor.name if actor else None, viewer=viewer,
        )
        for row, org_id, target, subject, actor in related
    ]


def serialize_audit_event(
    row: OperationLog,
    organization_name: str | None,
    *,
    organization_id: int | None = None,
    entity_name: str | None = None,
    subject: _Target | None = None,
    actor_member_name: str | None = None,
    viewer: AdminUser | None = None,
) -> dict:
    organization_id = organization_id if organization_id is not None else row.org_id
    viewer_role = getattr(viewer.role, "value", viewer.role) if viewer is not None else None
    is_self = (
        viewer is not None
        and row.actor_admin_id == viewer.id
        and row.actor_member_id is None
        and row.actor_role in {viewer_role, "admin", None}
    )
    return {
        "id": row.id,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "category": row.category or (row.action or "other").partition(".")[0],
        "action": row.action,
        "outcome": row.outcome or "success",
        "actor": {
            "role": row.actor_role or ("integration" if row.action in _LEGACY_INTEGRATION_ACTIONS else None),
            "admin_id": row.actor_admin_id,
            "member_id": row.actor_member_id,
            "is_self": is_self,
            "member_name": actor_member_name,
        },
        "organization": {
            "id": organization_id,
            "name": organization_name,
        }
        if organization_id is not None
        else None,
        "entity": {"type": row.entity_type, "id": row.entity_id, "name": entity_name},
        "member": {"id": subject.member_id, "name": subject.name} if subject else None,
        "request_id": row.request_id,
        # Redact again at read time to protect older records written before the
        # centralized redaction policy existed.
        "metadata": redact_mapping(row.metadata_json) if row.metadata_json else None,
    }


def list_audit_events(
    db: Session,
    *,
    org_id: int | None = None,
    viewer: AdminUser | None = None,
    cursor: int | None = None,
    limit: int = 50,
    category: str | None = None,
    action: str | None = None,
    outcome: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    search: str | None = None,
) -> dict:
    page_size = max(1, min(int(limit), MAX_AUDIT_PAGE_SIZE))
    rows = (
        _filtered_query(
            db,
            org_id=org_id,
            cursor=cursor,
            category=category,
            action=action,
            outcome=outcome,
            date_from=date_from,
            date_to=date_to,
            search=search,
        )
        .order_by(OperationLog.id.desc())
        .limit(page_size + 1)
        .all()
    )
    has_more = len(rows) > page_size
    page = rows[:page_size]
    return {
        "items": _audit_items(db, page, viewer),
        "next_cursor": page[-1].id if has_more and page else None,
        "has_more": has_more,
    }


def audit_events_csv(
    db: Session,
    *,
    org_id: int | None = None,
    category: str | None = None,
    action: str | None = None,
    outcome: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    search: str | None = None,
    max_rows: int = 10_000,
) -> io.StringIO:
    rows = (
        _filtered_query(
            db,
            org_id=org_id,
            cursor=None,
            category=category,
            action=action,
            outcome=outcome,
            date_from=date_from,
            date_to=date_to,
            search=search,
        )
        .order_by(OperationLog.id.desc())
        .limit(max_rows)
        .all()
    )
    names = _organization_names(db, {row.org_id for row in rows if row.org_id is not None})
    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output)
    writer.writerow(
        [
            neutralize_csv_formula(cell)
            for cell in [
                "data_utc",
                "categoria",
                "azione",
                "esito",
                "ruolo_attore",
                "associazione",
                "tipo_entita",
                "id_entita",
                "request_id",
            ]
        ]
    )
    for row in rows:
        writer.writerow(
            [
                neutralize_csv_formula(cell)
                for cell in [
                    row.created_at.isoformat() if row.created_at else "",
                    row.category or (row.action or "other").partition(".")[0],
                    row.action or "",
                    row.outcome or "success",
                    row.actor_role or "",
                    names.get(row.org_id, ""),
                    row.entity_type or "",
                    row.entity_id if row.entity_id is not None else "",
                    row.request_id or "",
                ]
            ]
        )
    output.seek(0)
    return output
