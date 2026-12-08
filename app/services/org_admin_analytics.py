from __future__ import annotations

from collections import Counter
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import extract, func
from sqlalchemy.orm import Session

from app.models import AnnualMembershipTerm, AttendanceStation, Member, MemberAttendance, TemporaryMembershipPurchase
from app.services.annual_memberships import ROME_TIMEZONE, as_rome_datetime
from app.services.card_identity import DIGITAL_CARD_NAMESPACE


def _utc_midnight(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=ROME_TIMEZONE).astimezone(timezone.utc)


def _issued_card_dates(db: Session, org_id: int, start: datetime, end: datetime):
    term = AnnualMembershipTerm
    purchase = TemporaryMembershipPurchase
    term_year = func.coalesce(term.card_year, term.membership_year)

    # A temporary card converted to annual retains the same issued number.
    # The purchase keeps its actual issue time, regardless of the correction date.
    issued_purchase_for_term = db.query(purchase.id).filter(
        purchase.org_id == term.org_id,
        purchase.member_id == term.member_id,
        purchase.card_no == term.card_no,
        purchase.card_year == term_year,
        purchase.issued_at.is_not(None),
        term.card_namespace == DIGITAL_CARD_NAMESPACE,
    ).exists()
    annual_dates = db.query(term.issued_at).filter(
        term.org_id == org_id,
        term.card_no.is_not(None),
        term.issued_at >= start,
        term.issued_at < end,
        ~issued_purchase_for_term,
    )
    temporary_dates = db.query(purchase.issued_at).filter(
        purchase.org_id == org_id,
        purchase.card_no.is_not(None),
        purchase.issued_at >= start,
        purchase.issued_at < end,
    )

    # Some imported memberships only have a current card pointer. An issued
    # historical record of the same card wins even outside the chart window.
    issued_term_for_member = db.query(term.id).filter(
        term.org_id == Member.org_id,
        term.member_id == Member.id,
        term.card_no == Member.card_no,
        term_year == Member.card_year,
        term.card_namespace == Member.card_namespace,
        term.issued_at.is_not(None),
    ).exists()
    issued_purchase_for_member = db.query(purchase.id).filter(
        purchase.org_id == Member.org_id,
        purchase.member_id == Member.id,
        purchase.card_no == Member.card_no,
        purchase.card_year == Member.card_year,
        purchase.issued_at.is_not(None),
        Member.card_namespace == DIGITAL_CARD_NAMESPACE,
    ).exists()
    legacy_timestamp = func.coalesce(Member.valid_from, Member.decision_at, Member.joined_at)
    legacy_dates = db.query(legacy_timestamp).filter(
        Member.org_id == org_id,
        Member.card_no.is_not(None),
        Member.card_year.is_not(None),
        legacy_timestamp >= start.replace(tzinfo=None),
        legacy_timestamp < end.replace(tzinfo=None),
        ~issued_term_for_member,
        ~issued_purchase_for_member,
    )
    for query in (annual_dates, temporary_dates, legacy_dates):
        for (issued_at,) in query.yield_per(500):
            yield as_rome_datetime(issued_at)


def membership_trend(db: Session, org_id: int, *, now: datetime | None = None) -> dict:
    today = as_rome_datetime(now).date()
    yesterday = today - timedelta(days=1)
    week_end = today - timedelta(days=today.weekday())
    week_start = week_end - timedelta(days=7)
    month_end = today.replace(day=1)
    month_start = (month_end - timedelta(days=1)).replace(day=1)

    daily_counts: Counter[date] = Counter()
    yesterday_buckets: Counter[int] = Counter()
    first_day = min(month_start, week_start, yesterday)
    for event in _issued_card_dates(db, org_id, _utc_midnight(first_day), _utc_midnight(today)):
        day = event.date()
        daily_counts[day] += 1
        if day == yesterday:
            yesterday_buckets[event.hour // 4] += 1

    def calendar_period(first: date, exclusive_end: date) -> dict:
        days = (first + timedelta(days=index) for index in range((exclusive_end - first).days))
        return {
            "start": first.isoformat(),
            "end": (exclusive_end - timedelta(days=1)).isoformat(),
            "points": [{"label": day.strftime("%d/%m"), "count": daily_counts[day]} for day in days],
        }

    return {
        "periods": {
            "day": {
                "start": yesterday.isoformat(),
                "end": yesterday.isoformat(),
                "points": [
                    {"label": f"{slot * 4:02d}:00–{(slot + 1) * 4:02d}:00", "count": yesterday_buckets[slot]}
                    for slot in range(6)
                ],
            },
            "week": calendar_period(week_start, week_end),
            "month": calendar_period(month_start, month_end),
        },
    }


def _uses_attendance(db: Session, org_id: int) -> bool:
    if db.query(MemberAttendance.id).filter(MemberAttendance.org_id == org_id).first() is not None:
        return True
    return db.query(AttendanceStation.id).filter(
        AttendanceStation.org_id == org_id,
        AttendanceStation.paired_at.is_not(None),
        AttendanceStation.revoked_at.is_(None),
    ).first() is not None


def _attendance_for_org(db: Session, org_id: int):
    return db.query(MemberAttendance).join(Member, Member.id == MemberAttendance.member_id).filter(
        MemberAttendance.org_id == org_id,
        Member.org_id == org_id,
        Member.deleted_at.is_(None),
    )


def _attendance_by_month(query):
    year = extract("year", MemberAttendance.attendance_date)
    month = extract("month", MemberAttendance.attendance_date)
    return query.with_entities(year, month, func.count()).group_by(year, month).order_by(year.desc(), month.desc())


def _month_label(year: int, month: int) -> str:
    return f"{int(year):04d}-{int(month):02d}"


def attendance_leaderboard(
    db: Session, org_id: int, *, month_start: date | None, month_end: date | None
) -> dict:
    if not _uses_attendance(db, org_id):
        return {"enabled": False, "available_months": [], "entries": []}

    attendance = _attendance_for_org(db, org_id)
    available_months = [_month_label(year, month) for year, month, _ in _attendance_by_month(attendance)]
    if month_start is not None and month_end is not None:
        attendance = attendance.filter(MemberAttendance.attendance_date.between(month_start, month_end))

    # Check-in enforces one row per member and Rome calendar day.
    total = func.count()
    leaders = (
        attendance.with_entities(Member.id, Member.first_name, Member.last_name, total)
        .group_by(Member.id, Member.first_name, Member.last_name)
        .order_by(
            total.desc(),
            func.lower(func.coalesce(Member.last_name, "")),
            func.lower(func.coalesce(Member.first_name, "")),
            Member.id,
        )
        .limit(5)
    )
    return {
        "enabled": True,
        "available_months": available_months,
        "entries": [
            {"member_id": member_id, "name": f"{first or ''} {last or ''}".strip() or "Socio", "total": count}
            for member_id, first, last, count in leaders
        ],
    }


def member_attendance_summary(db: Session, org_id: int, member_id: int) -> dict | None:
    member = db.query(Member.id).filter(
        Member.id == member_id,
        Member.org_id == org_id,
        Member.deleted_at.is_(None),
    ).first()
    if member is None:
        return None
    if not _uses_attendance(db, org_id):
        return {"enabled": False, "total": 0, "months": []}

    attendance = _attendance_for_org(db, org_id).filter(MemberAttendance.member_id == member_id)
    months = [
        {"month": _month_label(year, month), "total": count}
        for year, month, count in _attendance_by_month(attendance)
    ]
    return {"enabled": True, "total": sum(month["total"] for month in months), "months": months}
