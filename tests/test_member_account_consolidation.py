from app.time_utils import utcnow_naive
from datetime import datetime, timedelta
from uuid import uuid4

from app.db import SessionLocal
from app.models import Member, MemberAccount, MemberStatus, Organization, TokenType
from app.services.member_account_consolidation import consume_and_consolidate_member_login
from app.services.member_sessions import issue_member_auth_token


def _member(db, org, email, password_hash, account=None):
    member = Member(
        org_id=org.id, first_name="Ada", last_name="Collaudo",
        email=email, password_hash=password_hash, account=account,
        status=MemberStatus.ACTIVE, joined_at=utcnow_naive(),
    )
    db.add(member)
    db.flush()
    return member


def _token(db, member, email):
    return issue_member_auth_token(
        db, member=member, purpose=TokenType.LOGIN_MAGIC_LINK,
        recipient_email=email, expires_at=utcnow_naive() + timedelta(minutes=10),
    )[0]


def test_verified_login_consolidates_duplicate_identities_and_revokes_old_proofs():
    suffix = uuid4().hex
    email = f"same-{suffix}@example.com"
    with SessionLocal() as db:
        clubs = [Organization(name=f"Club {i}", slug=f"merge-{suffix}-{i}", is_active=True) for i in range(5)]
        keeper = MemberAccount(email=email, password_hash="keep-hash")
        previous = MemberAccount(email=f" {email.upper()} ", password_hash="retire-hash")
        unrelated = MemberAccount(email=f"different-{suffix}@example.com")
        db.add_all([*clubs, keeper, previous, unrelated])
        db.flush()
        proved = _member(db, clubs[0], email, "keep-hash", keeper)
        transferred = _member(db, clubs[1], email, "retire-hash", previous)
        another_transferred = _member(db, clubs[2], f"contact-{suffix}@example.com", "retire-hash", previous)
        legacy = _member(db, clubs[3], email, "legacy-hash")
        contact_only = _member(db, clubs[4], email, None, unrelated)
        keeper.preferred_member_id = proved.id
        token = _token(db, proved, email)
        previous_token = _token(db, transferred, email)
        contact_token = _token(db, contact_only, email)
        keeper_id = keeper.id
        previous_id = previous.id
        unrelated_id = unrelated.id
        proved_id = proved.id
        transferred_ids = [transferred.id, another_transferred.id, legacy.id]
        contact_id = contact_only.id
        db.commit()

    with SessionLocal() as db:
        assert consume_and_consolidate_member_login(db, raw_token=contact_token, verified_email=email) is None
        result = consume_and_consolidate_member_login(db, raw_token=token, verified_email=email)
        assert result.id == proved_id
        db.commit()

    with SessionLocal() as db:
        keeper = db.get(MemberAccount, keeper_id)
        previous = db.get(MemberAccount, previous_id)
        assert keeper.preferred_member_id == proved_id
        assert keeper.password_hash == "keep-hash"
        assert keeper.auth_version == 2
        assert previous.auth_version == 2
        assert previous.email is None
        assert previous.password_hash is None
        assert db.get(Member, contact_id).account_id == unrelated_id
        assert all(db.get(Member, identifier).account_id == keeper_id for identifier in transferred_ids)
        assert all(db.get(Member, identifier).password_hash == "keep-hash" for identifier in transferred_ids)
        assert all(db.get(Member, identifier).auth_version == 2 for identifier in transferred_ids)
        assert consume_and_consolidate_member_login(db, raw_token=previous_token, verified_email=email) is None
        assert consume_and_consolidate_member_login(db, raw_token=token, verified_email=email) is None


def test_verified_legacy_login_keeps_its_password_and_adopts_other_legacy_card():
    suffix = uuid4().hex
    email = f"legacy-{suffix}@example.com"
    with SessionLocal() as db:
        clubs = [Organization(name=f"Club {i}", slug=f"legacy-{suffix}-{i}", is_active=True) for i in range(2)]
        db.add_all(clubs)
        db.flush()
        proved = _member(db, clubs[0], email, "main-hash")
        other = _member(db, clubs[1], email, "other-hash")
        token = _token(db, proved, email)
        proved_id, other_id = proved.id, other.id
        db.commit()

    with SessionLocal() as db:
        result = consume_and_consolidate_member_login(db, raw_token=token, verified_email=email)
        assert result.id == proved_id
        assert result.account.preferred_member_id == proved_id
        assert result.account.password_hash == "main-hash"
        assert db.get(Member, other_id).account_id == result.account_id
        db.commit()
