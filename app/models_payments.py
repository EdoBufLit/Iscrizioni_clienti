import sqlalchemy as sa
from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship

from app.models_types import (
    GENERIC_JSON_TYPE,
    MembershipPaymentKind,
    OrganizationPaymentProvider,
    utcnow_aware,
)

from .model_base import Base
from .time_utils import utcnow_naive


class MemberPayment(Base):
    __tablename__ = "member_payments"

    id = Column(Integer, primary_key=True, index=True)
    membership_payment_id = Column(Integer, ForeignKey("membership_payments.id", ondelete="SET NULL"), nullable=True, unique=True)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    admin_id = Column(Integer, ForeignKey("admin_users.id"), nullable=True)
    amount_cents = Column(Integer, nullable=False)
    method = Column(String, nullable=False)  # cash | bank_transfer | other
    paid_at = Column(DateTime, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow_naive)

    member = relationship("Member", back_populates="payments")
    organization = relationship("Organization")
    admin = relationship("AdminUser")


class MembershipPayment(Base):
    __tablename__ = "membership_payments"

    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    socio_id = Column(Integer, ForeignKey("members.id"), nullable=True, index=True)
    annual_term_id = Column(
        Integer,
        ForeignKey("annual_membership_terms.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    temporary_purchase_id = Column(
        Integer, ForeignKey("temporary_membership_purchases.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    membership_year = Column(Integer, nullable=True, index=True)
    payment_kind = Column(
        String,
        nullable=False,
        default=MembershipPaymentKind.INITIAL.value,
        server_default=MembershipPaymentKind.INITIAL.value,
        index=True,
    )
    application_id = Column(Integer, nullable=True, index=True)
    provider = Column(
        String,
        nullable=False,
        default=OrganizationPaymentProvider.SUMUP.value,
        server_default=OrganizationPaymentProvider.SUMUP.value,
    )
    payment_reason = Column(String, nullable=True)
    amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String, nullable=False, default="EUR", server_default="EUR")
    status = Column(String, nullable=False, index=True)
    source = Column(String, nullable=False, index=True)
    checkout_reference = Column(String, nullable=True, unique=True)
    sumup_checkout_id = Column(String, nullable=True, index=True)
    hosted_checkout_url = Column(Text, nullable=True)
    raw_create_response = Column(GENERIC_JSON_TYPE, nullable=True)
    raw_last_status_response = Column(GENERIC_JSON_TYPE, nullable=True)
    # Capability used by the public checkout-result poller.  Only the keyed
    # hash is persisted; the raw value lives in an HttpOnly, path-scoped
    # browser cookie.
    status_token_hash = Column(String, nullable=True, index=True)
    status_token_expires_at = Column(DateTime(timezone=True), nullable=True)
    # A held number is unavailable to every issuer, including after the
    # local expiry until the provider has been reconciled authoritatively.
    reserved_card_no = Column(Integer, nullable=True)
    reserved_batch_id = Column(
        Integer, ForeignKey("card_batches.id", ondelete="SET NULL"), nullable=True
    )
    reserved_card_year = Column(Integer, nullable=True)
    reserved_numbering_scope_id = Column(
        Integer, ForeignKey("numbering_scopes.id", ondelete="SET NULL"), nullable=True
    )
    reservation_expires_at = Column(DateTime(timezone=True), nullable=True)
    reservation_state = Column(String(length=16), nullable=True)
    confirmed_at = Column(DateTime(timezone=True), nullable=True)
    manual_marked_paid_by_user_id = Column(
        Integer, ForeignKey("admin_users.id"), nullable=True
    )
    notes = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow_aware,
        server_default=sa.func.now(),
    )
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow_aware,
        onupdate=utcnow_aware,
        server_default=sa.func.now(),
    )

    organization = relationship("Organization", back_populates="membership_payments")
    member = relationship("Member", back_populates="membership_payments")
    annual_term = relationship(
        "AnnualMembershipTerm",
        back_populates="membership_payments",
        foreign_keys=[annual_term_id],
    )
    temporary_purchase = relationship("TemporaryMembershipPurchase", foreign_keys=[temporary_purchase_id])
    manual_marked_paid_by = relationship("AdminUser")

    __table_args__ = (
        Index("ix_membership_payments_org_member_status", "org_id", "socio_id", "status"),
        Index("ix_membership_payments_term_created_id", "annual_term_id", "created_at", "id"),
        Index(
            "uq_membership_payments_held_org_card",
            "org_id", "reserved_card_no",
            unique=True,
            postgresql_where=sa.text("reservation_state = 'held'"),
            sqlite_where=sa.text("reservation_state = 'held'"),
        ),
        Index(
            "uq_membership_payments_held_scope_card",
            "reserved_numbering_scope_id", "reserved_card_no",
            unique=True,
            postgresql_where=sa.text(
                "reservation_state = 'held' AND reserved_numbering_scope_id IS NOT NULL"
            ),
            sqlite_where=sa.text(
                "reservation_state = 'held' AND reserved_numbering_scope_id IS NOT NULL"
            ),
        ),
        Index(
            "ix_membership_payments_reservation_reconcile",
            "reservation_state", "reservation_expires_at", "id",
        ),
        sa.CheckConstraint(
            "reservation_state IS NULL OR reservation_state IN ('held', 'consumed', 'released')",
            name="ck_membership_payments_reservation_state",
        ),
        sa.CheckConstraint(
            "reservation_state != 'held' OR "
            "(reserved_card_no IS NOT NULL AND reserved_card_year IS NOT NULL)",
            name="ck_membership_payments_held_card",
        ),
        Index(
            "ix_membership_payments_term_status",
            "annual_term_id",
            "status",
        ),
    )
