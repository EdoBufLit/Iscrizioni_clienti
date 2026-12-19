import sqlalchemy as sa
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    and_,
    func,
)
from sqlalchemy.orm import relationship

from app.models_types import (
    MembershipPaymentStatus,
    MemberStatus,
    SafeMemberStatusType,
    SafePaymentMethodType,
    SignupSource,
    utcnow_aware,
)

from .model_base import Base
from .time_utils import utcnow_naive


class MemberAccount(Base):
    """Personal login identity; association records keep their own data/history.

    Email is deliberately not globally unique: a shared household mailbox is
    not evidence that two legacy association memberships are the same person.
    """

    __tablename__ = "member_accounts"

    id = Column(Integer, primary_key=True)
    email = Column(String, nullable=True, index=True)
    password_hash = Column(String, nullable=True)
    preferred_member_id = Column(Integer, nullable=True)
    auth_version = Column(Integer, nullable=False, default=1, server_default="1")
    created_at = Column(DateTime, nullable=False, default=utcnow_naive)
    members = relationship("Member", back_populates="account", passive_deletes=True)


class Member(Base):
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(Integer, ForeignKey("member_accounts.id", ondelete="SET NULL"), nullable=True, index=True)
    org_id = Column(Integer, ForeignKey("organizations.id"))
    first_name = Column(String)
    last_name = Column(String)
    email = Column(String, index=True)
    phone = Column(String)
    fiscal_code = Column(String)
    birth_date = Column(Date, nullable=True)
    birth_place = Column(String, nullable=True)
    birth_place_code = Column(String, nullable=True)
    gender = Column(String, nullable=True)
    payment_method = Column(SafePaymentMethodType(), nullable=True)
    payment_required = Column(
        Boolean, nullable=False, default=False, server_default="0"
    )
    payment_status = Column(
        String,
        nullable=False,
        default=MembershipPaymentStatus.NOT_REQUIRED.value,
        server_default=MembershipPaymentStatus.NOT_REQUIRED.value,
        index=True,
    )
    payment_completed_at = Column(DateTime(timezone=True), nullable=True)
    password_hash = Column(String, nullable=True)
    auth_version = Column(Integer, nullable=False, default=1, server_default="1")
    status = Column(SafeMemberStatusType(), default=MemberStatus.PENDING_DOCS.value)

    card_no = Column(Integer, nullable=True)
    card_namespace = Column(String(24), nullable=False, default="digital", server_default="digital")
    card_year = Column(Integer, nullable=True)
    card_design_variant = Column(String(32), nullable=True)
    membership_type = Column(String, nullable=True)
    valid_from = Column(DateTime, nullable=True)
    valid_until = Column(DateTime, nullable=True, index=True)
    annual_rolling_valid_through = Column(Date, nullable=True)
    membership_fee_snapshot = Column(Numeric(10, 2), nullable=True)
    batch_id = Column(Integer, ForeignKey("card_batches.id"), nullable=True)
    numbering_scope_id = Column(
        Integer, ForeignKey("numbering_scopes.id"), nullable=True, index=True
    )
    card_email_sent_at = Column(DateTime, nullable=True)
    card_delivered_at = Column(DateTime, nullable=True)
    access_email_requested = Column(Boolean, nullable=False, default=False, server_default=sa.false())
    google_wallet_class_id = Column(String, nullable=True)
    google_wallet_object_id = Column(String, nullable=True)
    google_wallet_added_at = Column(DateTime, nullable=True)
    google_wallet_last_error = Column(Text, nullable=True)
    google_wallet_last_synced_at = Column(DateTime, nullable=True)

    joined_at = Column(DateTime, nullable=True)
    member_type = Column(String, nullable=True)
    internal_notes = Column(Text, nullable=True)
    is_manual = Column(Boolean, default=False, nullable=False, server_default="0")
    card_is_paid = Column(Boolean, nullable=False, default=False, server_default="0")
    card_paid_at = Column(DateTime(timezone=True), nullable=True)
    card_payment_status = Column(String, nullable=True)

    accepted_statute_at = Column(DateTime, nullable=True)
    accepted_statute_version = Column(String, nullable=True)

    accepted_privacy_at = Column(DateTime, nullable=True)
    accepted_privacy_version = Column(String, nullable=True)
    # Immutable evidence for the platform notice rendered at acknowledgement.
    # The association-specific version above remains separate because the two
    # controllers/notices can evolve independently.
    accepted_privacy_notice_version = Column(String(length=32), nullable=True)
    accepted_privacy_notice_sha256 = Column(String(length=64), nullable=True)

    # Optional, purpose-specific consent. It is intentionally independent
    # from the mandatory privacy-notice acknowledgement above.
    marketing_email_consent = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default=sa.false(),
        index=True,
    )
    marketing_email_consent_at = Column(DateTime(timezone=True), nullable=True)
    marketing_email_consent_withdrawn_at = Column(DateTime(timezone=True), nullable=True)
    marketing_email_consent_version = Column(String(length=32), nullable=True)

    signup_source = Column(
        String, nullable=True, server_default=SignupSource.ASSONAM_FORM.value
    )
    import_batch_id = Column(
        Integer,
        ForeignKey("member_import_batches.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    external_customer_id = Column(String, nullable=True)

    signup_ip = Column(String, nullable=True)
    signup_user_agent = Column(String, nullable=True)

    decision_at = Column(DateTime, nullable=True)
    decision_by_admin_id = Column(Integer, ForeignKey("admin_users.id"), nullable=True)
    decision_notes = Column(Text, nullable=True)

    expired_at = Column(DateTime, nullable=True)
    purged_at = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by_admin_id = Column(Integer, ForeignKey("admin_users.id"), nullable=True)

    account = relationship("MemberAccount", back_populates="members")
    organization = relationship("Organization", back_populates="members")
    numbering_scope = relationship(
        "NumberingScope",
        back_populates="members",
        foreign_keys=[numbering_scope_id],
    )
    documents = relationship("MemberDocument", back_populates="member")
    payments = relationship("MemberPayment", back_populates="member")
    membership_payments = relationship("MembershipPayment", back_populates="member")
    annual_membership_terms = relationship(
        "AnnualMembershipTerm",
        back_populates="member",
        foreign_keys="AnnualMembershipTerm.member_id",
        order_by="AnnualMembershipTerm.membership_year.desc()",
        passive_deletes=True,
    )
    contact_changes = relationship(
        "MemberContactChange",
        back_populates="member",
        foreign_keys="MemberContactChange.member_id",
        passive_deletes=True,
        order_by="MemberContactChange.created_at.desc()",
    )
    notifications = relationship(
        "MemberNotification",
        back_populates="member",
        foreign_keys="MemberNotification.member_id",
        passive_deletes=True,
    )
    tokens = relationship("Token", back_populates="member")
    batch = relationship("CardBatch")
    import_batch = relationship(
        "MemberImportBatch",
        back_populates="members",
        foreign_keys=[import_batch_id],
    )
    form_submissions = relationship(
        "FormSubmission",
        back_populates="member",
        foreign_keys="FormSubmission.submitted_by_user_id",
    )
    bookings = relationship(
        "Booking",
        back_populates="member",
        foreign_keys="Booking.member_id",
    )

    __table_args__ = (
        UniqueConstraint("org_id", "card_namespace", "card_no", name="uix_org_card"),
        UniqueConstraint(
            "org_id",
            "signup_source",
            "external_customer_id",
            name="uix_member_external_source",
        ),
        Index(
            "uq_members_org_year_lower_email_active",
            "org_id",
            "card_year",
            func.lower(email),
            unique=True,
            sqlite_where=and_(
                deleted_at.is_(None), email.isnot(None), card_year.isnot(None)
            ),
            postgresql_where=and_(
                deleted_at.is_(None), email.isnot(None), card_year.isnot(None)
            ),
        ),
        Index("ix_members_card_year_deleted", "card_year", "deleted_at"),
    )


class TemporaryMembershipPurchase(Base):
    """Immutable offer and issued-card history for repeat temporary memberships."""

    __tablename__ = "temporary_membership_purchases"

    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=False, index=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    status = Column(String(32), nullable=False, default="payment_pending", index=True)
    method = Column(String(16), nullable=False)
    amount = Column(Numeric(10, 2), nullable=True)
    currency = Column(String(3), nullable=False, default="EUR")
    duration_value = Column(Integer, nullable=True)
    duration_unit = Column(String(8), nullable=True)
    source = Column(String(24), nullable=False, default="member_area")
    card_no = Column(Integer, nullable=True)
    card_year = Column(Integer, nullable=True)
    card_design_variant = Column(String(32), nullable=True)
    batch_id = Column(Integer, ForeignKey("card_batches.id", ondelete="SET NULL"), nullable=True, index=True)
    numbering_scope_id = Column(Integer, ForeignKey("numbering_scopes.id"), nullable=True, index=True)
    issued_at = Column(DateTime(timezone=True), nullable=True)
    valid_from = Column(DateTime(timezone=True), nullable=True)
    valid_until = Column(DateTime(timezone=True), nullable=True, index=True)
    issue_reason = Column(String(80), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow_aware)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow_aware, onupdate=utcnow_aware)

    member = relationship("Member", foreign_keys=[member_id])
    organization = relationship("Organization", foreign_keys=[org_id])
    numbering_scope = relationship("NumberingScope", foreign_keys=[numbering_scope_id])

    __table_args__ = (
        Index("uq_temporary_purchase_open_member", "member_id", unique=True,
              sqlite_where=sa.text("status IN ('payment_pending','manual_pending','paid_waiting_card')"),
              postgresql_where=sa.text("status IN ('payment_pending','manual_pending','paid_waiting_card')")),
        Index("ix_temporary_purchase_card", "org_id", "card_year", "card_no"),
    )
