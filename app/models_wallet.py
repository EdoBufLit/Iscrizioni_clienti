"""Wallet pass persistence and transaction-local job tracking."""
from copy import deepcopy
from types import SimpleNamespace

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    case,
    event,
    inspect,
    select,
    update,
)
from sqlalchemy.orm import Session, relationship

from app.model_base import Base
from app.models_members import Member, TemporaryMembershipPurchase
from app.models_organization import Organization
from app.time_utils import utcnow_naive


class GoogleWalletPass(Base):
    __tablename__ = "google_wallet_passes"

    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="SET NULL"), nullable=True, index=True)
    org_id = Column(Integer, ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    object_id = Column(String(255), nullable=False, unique=True)
    class_id = Column(String(255), nullable=False)
    kind = Column(String(16), nullable=False, default="annual")
    temporary_purchase_id = Column(Integer, nullable=True, index=True)
    revoked = Column(Boolean, nullable=False, default=False, server_default="0")
    provisioning = Column(Boolean, nullable=False, default=False, server_default="0")
    desired_revision = Column(Integer, nullable=False, default=1, server_default="1")
    synced_revision = Column(Integer, nullable=False, default=0, server_default="0")
    payload_json = Column(JSON, nullable=True)
    payload_hash = Column(String(64), nullable=True)
    next_check_at = Column(DateTime, nullable=False, default=utcnow_naive, index=True)
    last_synced_at = Column(DateTime, nullable=True)
    last_error = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow_naive)
    job = relationship("GoogleWalletSyncJob", back_populates="wallet_pass", uselist=False, cascade="all, delete-orphan")


class GoogleWalletSyncJob(Base):
    __tablename__ = "google_wallet_sync_jobs"

    id = Column(Integer, primary_key=True)
    pass_id = Column(Integer, ForeignKey("google_wallet_passes.id", ondelete="CASCADE"), nullable=False, unique=True)
    status = Column(String(16), nullable=False, default="pending", server_default="pending")
    available_at = Column(DateTime, nullable=False, default=utcnow_naive)
    attempts = Column(Integer, nullable=False, default=0, server_default="0")
    lease_token = Column(String(36), nullable=True)
    lease_expires_at = Column(DateTime, nullable=True)
    last_error = Column(Text, nullable=True)
    wallet_pass = relationship("GoogleWalletPass", back_populates="job")
    __table_args__ = (Index("ix_wallet_sync_dispatch", "status", "available_at"),)


_MEMBER_FIELDS = {
    "first_name", "last_name", "status", "deleted_at", "expired_at", "card_no", "card_year",
    "card_namespace", "card_design_variant", "membership_type", "valid_from", "valid_until",
    "annual_rolling_valid_through",
    "google_wallet_object_id", "google_wallet_class_id",
}
_ORG_FIELDS = {
    "name", "slug", "club_display_name", "is_active", "card_logo_url", "card_style_json",
    "logo_path", "wallet_bg_color", "wallet_logo_url", "wallet_hero_image_url",
    "wallet_title_override", "wallet_is_test_prefix",
}


def _temporary_purchase(db, member):
    pending = [purchase for purchase in db.new | db.dirty
               if isinstance(purchase, TemporaryMembershipPurchase)
               and (purchase.member_id, purchase.card_no, purchase.card_year) == (member.id, member.card_no, member.card_year)]
    if pending:
        return max(pending, key=lambda purchase: purchase.id or 0)
    return (db.query(TemporaryMembershipPurchase)
            .filter(TemporaryMembershipPurchase.member_id == member.id,
                    TemporaryMembershipPurchase.card_no == member.card_no,
                    TemporaryMembershipPurchase.card_year == member.card_year)
            .order_by(TemporaryMembershipPurchase.id.desc()).first())


def _queue(db, wallet_pass, *, now=None):
    now = now or utcnow_naive()
    wallet_pass.next_check_at = now
    if wallet_pass.id is None:
        wallet_pass.desired_revision = 1
        if wallet_pass.job is None:
            wallet_pass.job = GoogleWalletSyncJob(status="pending", available_at=now, attempts=0)
        return
    db.execute(update(GoogleWalletPass).where(GoogleWalletPass.id == wallet_pass.id).values(
        desired_revision=GoogleWalletPass.desired_revision + 1), execution_options={"synchronize_session": False})
    db.expire(wallet_pass, ["desired_revision"])
    table = GoogleWalletSyncJob.__table__
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    else:
        from sqlalchemy.dialects.sqlite import insert
    statement = insert(table).values(pass_id=wallet_pass.id, status="pending", available_at=now, attempts=0)
    db.execute(statement.on_conflict_do_update(index_elements=[table.c.pass_id], set_={
        "available_at": now,
        "status": case((table.c.status == "processing", "processing"), else_="pending"),
    }))


def register_wallet_pass(db, member, *, class_id, object_id, payload=None, source_member=None):
    source_member = source_member or member
    record = next((p for p in db.new if isinstance(p, GoogleWalletPass) and p.object_id == object_id), None)
    record = record or db.query(GoogleWalletPass).filter_by(object_id=object_id).first()
    if record is None:
        kind = "temporary" if source_member.membership_type == "temporary" else "annual"
        purchase = _temporary_purchase(db, source_member) if kind == "temporary" else None
        record = GoogleWalletPass(member_id=member.id, org_id=member.org_id, class_id=class_id,
                                 object_id=object_id, kind=kind, temporary_purchase_id=purchase.id if purchase else None,
                                 revoked=False, desired_revision=1, synced_revision=0)
        db.add(record)
    if payload is not None:
        record.payload_json = deepcopy(payload)
    _queue(db, record)
    return record


def revoke_provisioned_pass(db, *, class_id, object_id, source_member):
    """Keep a durable revocation even if the member vanished during provisioning."""
    record = db.query(GoogleWalletPass).filter_by(object_id=object_id).first()
    if record is None:
        record = GoogleWalletPass(member_id=None, org_id=None, class_id=class_id, object_id=object_id,
                                 kind="temporary" if source_member.membership_type == "temporary" else "annual")
        db.add(record)
    record.member_id = None
    record.revoked = True
    record.payload_json = {"id": object_id, "state": "INACTIVE"}
    record.provisioning = False
    _queue(db, record)


def revoke_member_wallet_passes(db, member):
    """Bulk purges bypass ORM delete hooks; enqueue revocations before removing FKs."""
    records = db.query(GoogleWalletPass).filter_by(member_id=member.id).all()
    if not records and member.google_wallet_object_id and member.google_wallet_class_id:
        records = [register_wallet_pass(db, member, class_id=member.google_wallet_class_id,
                                       object_id=member.google_wallet_object_id)]
    for record in records:
        record.member_id = None
        record.revoked = True
        record.payload_json = {"id": record.object_id, "state": "INACTIVE"}
        _queue(db, record)


def track_wallet_changes(db):
    if db.info.get("wallet_sync_skip"):
        return
    members = [m for m in db.dirty | db.deleted if isinstance(m, Member)
               and (m in db.deleted or any(inspect(m).attrs[name].history.has_changes() for name in _MEMBER_FIELDS))]
    for member in members:
        records = db.query(GoogleWalletPass).filter_by(member_id=member.id).all()
        if not records:
            previous = db.execute(select(Member.__table__).where(Member.id == member.id)).mappings().first()
            if previous and previous["google_wallet_object_id"] and previous["google_wallet_class_id"]:
                source = SimpleNamespace(**previous)
                records = [register_wallet_pass(db, member, class_id=source.google_wallet_class_id,
                                                object_id=source.google_wallet_object_id, source_member=source)]
            elif member.google_wallet_object_id and member.google_wallet_class_id:
                records = [register_wallet_pass(db, member, class_id=member.google_wallet_class_id,
                                                object_id=member.google_wallet_object_id)]
        for record in records:
            if member in db.deleted:
                record.member_id = None
                record.revoked = True
                record.payload_json = {"id": record.object_id, "state": "INACTIVE"}
            _queue(db, record)
    for organization in db.dirty | db.deleted:
        if not isinstance(organization, Organization):
            continue
        if organization not in db.deleted and not any(inspect(organization).attrs[name].history.has_changes()
                                                      for name in _ORG_FIELDS if name in inspect(organization).attrs):
            continue
        for record in db.query(GoogleWalletPass).filter_by(org_id=organization.id).all():
            if organization in db.deleted:
                record.org_id = None
                record.revoked = True
            _queue(db, record)


def _track_wallet_changes(session, _flush_context, _instances):
    track_wallet_changes(session)


if not event.contains(Session, "before_flush", _track_wallet_changes):
    event.listen(Session, "before_flush", _track_wallet_changes)
