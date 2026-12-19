from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import func, or_
from sqlalchemy.orm import load_only

from app.models import AnnualMembershipTerm as Term
from app.models import Member
from app.time_utils import as_naive_utc

from .registry import STATUS


def members(db, org_id):
    return db.query(Member).filter_by(org_id=org_id, deleted_at=None, purged_at=None)


def name(person):
    return " ".join(filter(None, (person.first_name, person.last_name))).strip()


def by_ids(db, org_id, ids, *, strict=True):
    people = (
        {
            m.id: m
            for m in members(db, org_id)
            .options(
                load_only(
                    Member.first_name,
                    Member.last_name,
                    Member.status,
                    Member.birth_date,
                    Member.birth_place,
                    Member.email,
                    Member.fiscal_code,
                    Member.joined_at,
                    Member.card_no,
                )
            )
            .filter(Member.id.in_(ids))
            .all()
        }
        if ids
        else {}
    )
    if strict and len(people) != len(ids):
        raise HTTPException(404, "Uno o più soci non disponibili")
    return people


def search(db, org_id, q, status, year, card, start, end, offset, limit, member_id):
    query = members(db, org_id)
    if member_id:
        query = query.filter(Member.id == member_id)
    if q:
        first, last = (
            func.coalesce(Member.first_name, ""),
            func.coalesce(Member.last_name, ""),
        )
        query = query.filter(
            or_(
                (first + " " + last).icontains(q.strip(), autoescape=True),
                (last + " " + first).icontains(q.strip(), autoescape=True),
            )
        )
    if status:
        if status not in STATUS:
            raise HTTPException(422, "Stato non previsto")
        query = query.filter(Member.status == status)
    if year:
        query = query.filter(
            or_(
                Member.card_year == year,
                db.query(Term)
                .filter(
                    Term.org_id == org_id,
                    Term.member_id == Member.id,
                    Term.membership_year == year,
                )
                .exists(),
            )
        )
    if card:
        query = query.filter(Member.membership_type == card)

    def midnight(day):
        return as_naive_utc(
            datetime.combine(day, time.min, tzinfo=ZoneInfo("Europe/Rome"))
        )

    if start:
        query = query.filter(Member.joined_at >= midnight(start))
    if end:
        query = query.filter(Member.joined_at < midnight(end + timedelta(days=1)))
    total = query.count()
    rows = (
        query.options(load_only(Member.first_name, Member.last_name, Member.card_no))
        .order_by(Member.last_name, Member.first_name, Member.id)
        .offset(offset)
        .limit(limit)
        .all()
    )
    return {
        "total": total,
        "items": [{"id": m.id, "name": name(m), "card": m.card_no} for m in rows],
    }
