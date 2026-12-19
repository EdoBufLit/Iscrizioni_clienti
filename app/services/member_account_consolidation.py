"""Consolidate personal logins after explicit verification of the login mailbox."""

from app.time_utils import utcnow_naive
from datetime import datetime
from hashlib import sha256

from sqlalchemy import and_, func, or_, text, update
from sqlalchemy.orm import Session

from app.models import Member, MemberAccount, Token, TokenType
from app.services.member_accounts import AUTH_PURPOSES, ensure_member_account, member_login_email
from app.services.member_sessions import consume_member_auth_token
from app.utils import hash_token


def lock_member_login_email(db: Session, normalized_email: str) -> None:
    """Serialize signup and verified consolidation before acquiring account locks."""
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        digest = sha256(f"member-login-email:{normalized_email}".encode()).digest()
        lock_key = int.from_bytes(digest[:8], byteorder="big", signed=True)
        db.execute(text("SELECT pg_advisory_xact_lock(:lock_key)"), {"lock_key": lock_key})
    elif dialect == "sqlite":
        from app.services.member_bulk import acquire_sqlite_member_action_lock

        acquire_sqlite_member_action_lock(db)


def lock_same_email_members(db: Session, normalized_email: str) -> tuple[list[MemberAccount], list[Member]]:
    lock_member_login_email(db, normalized_email)
    accounts = (
        db.query(MemberAccount)
        .filter(func.lower(func.trim(MemberAccount.email)) == normalized_email)
        .order_by(MemberAccount.id)
        .populate_existing()
        .with_for_update()
        .all()
    )
    members = (
        db.query(Member)
        .filter(
            or_(
                Member.account_id.in_([account.id for account in accounts]),
                and_(
                    Member.account_id.is_(None),
                    Member.deleted_at.is_(None),
                    func.lower(func.trim(Member.email)) == normalized_email,
                ),
            )
        )
        .order_by(Member.id)
        .populate_existing()
        .with_for_update()
        .all()
    )
    return accounts, members


def consume_and_consolidate_member_login(
    db: Session, *, raw_token: str, verified_email: str,
) -> Member | None:
    """Consume an explicit login email proof and retain the proved account.

    The caller must validate the server-signed binding between the raw token
    and the destination address before invoking this service.
    """
    email = verified_email.strip().lower()
    if not email:
        return None

    accounts, members = lock_same_email_members(db, email)
    member_id = db.query(Token.member_id).filter(
        Token.token_hash == hash_token(raw_token),
        Token.purpose == TokenType.LOGIN_MAGIC_LINK,
    ).scalar()
    if not any(item.id == member_id and item.deleted_at is None for item in members):
        return None

    member = consume_member_auth_token(db, raw_token=raw_token, purpose=TokenType.LOGIN_MAGIC_LINK)
    if (
        member is None
        or not getattr(member, "_account_auth_proved", False)
        or (member_login_email(member) or "").strip().lower() != email
    ):
        return None

    if all(item.account_id == member.account_id and member.account_id is not None for item in members) and len(accounts) == 1:
        return member
    if member.account_id is None and len(members) == 1 and not accounts:
        return member

    keeper = ensure_member_account(db, member)
    keeper.auth_version += 1
    for account in accounts:
        if account.id != keeper.id:
            account.auth_version += 1
            account.email = None
            account.password_hash = None
            account.preferred_member_id = None
    for item in members:
        item.account_id = keeper.id
        item.password_hash = keeper.password_hash
        item.auth_version += 1

    db.execute(
        update(Token)
        .where(
            Token.member_id.in_([item.id for item in members]),
            Token.purpose.in_(AUTH_PURPOSES),
            Token.used_at.is_(None),
        )
        .values(used_at=utcnow_naive())
        .execution_options(synchronize_session=False)
    )
    db.flush()
    db.expire(member, ["account"])
    return member
