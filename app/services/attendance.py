from __future__ import annotations

from app.time_utils import utcnow_naive
from dataclasses import dataclass
from datetime import date, datetime

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    AnnualMembershipTerm,
    Member,
    MemberAttendance,
    MembershipType,
)
from app.services.annual_memberships import as_rome_datetime
from app.services.card_identity import DIGITAL_CARD_NAMESPACE, card_namespace, format_card_number_label
from app.services.card_verification import (
    card_snapshot_membership_type,
    extract_card_verification_token,
    parse_card_verification_token,
    resolve_card_verification_membership,
)
from app.services.member_membership import resolve_member_membership_type
from app.services.member_activity import (
    MEMBER_INACTIVE_REASON_ASSOCIATION,
    MEMBER_INACTIVE_REASON_DELETED,
    MEMBER_INACTIVE_REASON_EXPIRED,
    MEMBER_INACTIVE_REASON_NOT_APPROVED,
)
from app.services.org_capacity import check_attendance_capacity


@dataclass(frozen=True)
class AttendanceCheckInResult:
    created: bool
    item: MemberAttendance


def serialize_utc(value: datetime) -> str:
    rendered = value.isoformat()
    if value.tzinfo is None:
        return f"{rendered}Z"
    return rendered


def attendance_card_namespace(item: MemberAttendance) -> str:
    """Use the issued card's history even after the member renews digitally."""
    member = item.member
    if member is not None:
        for term in getattr(member, "annual_membership_terms", ()):
            if term.card_no == item.card_no and term.card_year == item.card_year:
                return card_namespace(term)
        if member.card_no == item.card_no and member.card_year == item.card_year:
            return card_namespace(member)
    return DIGITAL_CARD_NAMESPACE


def serialize_attendance(item: MemberAttendance) -> dict[str, object]:
    member = item.member
    station = item.scanner_station
    namespace = attendance_card_namespace(item)
    return {
        "id": item.id,
        "member_id": item.member_id,
        "member_name": (
            f"{member.first_name or ''} {member.last_name or ''}".strip()
            if member
            else "Socio"
        ),
        "card_no": item.card_no,
        "card_namespace": namespace,
        "card_number_label": format_card_number_label(item.card_no, namespace),
        "card_year": item.card_year,
        "membership_type": item.membership_type,
        "attendance_date": item.attendance_date.isoformat(),
        "checked_in_at": serialize_utc(item.checked_in_at),
        "source": item.source,
        "scanner_station_id": item.scanner_station_id,
        "scanner_station_name": station.name if station else None,
    }


def existing_attendance(
    db: Session,
    *,
    org_id: int,
    member_id: int,
    attendance_date: date,
) -> MemberAttendance | None:
    return (
        db.query(MemberAttendance)
        .filter(
            MemberAttendance.org_id == org_id,
            MemberAttendance.member_id == member_id,
            MemberAttendance.attendance_date == attendance_date,
        )
        .first()
    )


def check_in_member_from_qr(
    db: Session,
    *,
    org_id: int,
    qr_value: str,
    source: str,
    checked_in_by_admin_id: int | None = None,
    scanner_station_id: int | None = None,
) -> AttendanceCheckInResult:
    if (checked_in_by_admin_id is None) == (scanner_station_id is None):
        raise ValueError("Exactly one attendance actor is required")

    token = extract_card_verification_token(qr_value)
    payload = parse_card_verification_token(token) if token else None
    if not payload:
        raise HTTPException(status_code=404, detail="QR non valido o non emesso da ASSONAM")
    if payload["org_id"] != org_id:
        raise HTTPException(status_code=404, detail="Tessera di un’altra associazione")

    checked_at = utcnow_naive()
    member, annual_term, inactive_reason = resolve_card_verification_membership(
        db,
        payload=payload,
        checked_at=checked_at,
    )
    if member is None:
        raise HTTPException(status_code=404, detail="Tessera non trovata")
    if inactive_reason:
        if inactive_reason == MEMBER_INACTIVE_REASON_DELETED:
            message = "Tessera non trovata"
        elif inactive_reason == MEMBER_INACTIVE_REASON_ASSOCIATION:
            message = "Associazione inattiva"
        elif annual_term is None and (
            member.card_no != payload["card_number"]
            or member.card_year != payload["card_year"]
            or card_namespace(member) != payload.get("card_namespace", DIGITAL_CARD_NAMESPACE)
        ):
            message = "Tessera non trovata"
        elif inactive_reason == MEMBER_INACTIVE_REASON_EXPIRED:
            message = "Tessera scaduta"
        elif inactive_reason == MEMBER_INACTIVE_REASON_NOT_APPROVED:
            message = "Tessera non ancora attiva o non approvata"
        else:
            message = "Tessera non attiva"
        raise HTTPException(status_code=409, detail=message)

    attendance_date = as_rome_datetime(checked_at).date()
    existing = existing_attendance(
        db,
        org_id=org_id,
        member_id=member.id,
        attendance_date=attendance_date,
    )
    if existing is not None:
        return AttendanceCheckInResult(created=False, item=existing)

    resolved_term: AnnualMembershipTerm | None = annual_term
    card_no = resolved_term.card_no if resolved_term else payload["card_number"]
    card_year = resolved_term.card_year if resolved_term else payload["card_year"]
    membership_type = card_snapshot_membership_type(resolved_term, member)
    attendance = MemberAttendance(
        org_id=org_id,
        member_id=member.id,
        checked_in_by_admin_id=checked_in_by_admin_id,
        scanner_station_id=scanner_station_id,
        card_no=card_no,
        card_year=card_year,
        membership_type=membership_type,
        attendance_date=attendance_date,
        source=source,
        checked_in_at=checked_at,
    )
    db.add(attendance)
    try:
        db.flush()
        check_attendance_capacity(db, attendance)
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = existing_attendance(
            db,
            org_id=org_id,
            member_id=member.id,
            attendance_date=attendance_date,
        )
        if existing is None:
            raise
        return AttendanceCheckInResult(created=False, item=existing)

    db.refresh(attendance)
    return AttendanceCheckInResult(created=True, item=attendance)
