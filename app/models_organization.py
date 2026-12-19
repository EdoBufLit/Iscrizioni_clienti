import sqlalchemy as sa
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship

from .model_base import Base
from .time_utils import utcnow_naive


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    slug = Column(String, unique=True, index=True)
    statute_version = Column(String)
    statute_pdf_path = Column(
        String, nullable=True
    )  # Path relative to static or uploads
    statute_updated_at = Column(DateTime, nullable=True)
    privacy_version = Column(String)

    # Extended details
    address_line1 = Column(String, nullable=True)
    address_line2 = Column(String, nullable=True)
    city = Column(String, index=True, nullable=True)
    province = Column(String, nullable=True)
    postal_code = Column(String, nullable=True)
    country = Column(String, default="Italy")
    description = Column(Text, nullable=True)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    whatsapp_e164 = Column(String, nullable=True)
    website = Column(String, nullable=True)
    max_capacity = Column(Integer, nullable=True)
    logo_path = Column(String, nullable=True)
    club_display_name = Column(String, nullable=True)
    card_email_subject = Column(String, nullable=True)
    card_logo_url = Column(String, nullable=True)
    card_style_json = Column(Text, nullable=True)
    wallet_bg_color = Column(String, nullable=True)
    wallet_logo_url = Column(String, nullable=True)
    wallet_hero_image_url = Column(String, nullable=True)
    wallet_title_override = Column(String, nullable=True)
    apple_wallet_background_color = Column(String(7), nullable=True)
    apple_wallet_foreground_color = Column(String(7), nullable=True)
    apple_wallet_label_color = Column(String(7), nullable=True)
    apple_wallet_title = Column(String(40), nullable=True)
    wallet_is_test_prefix = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    auto_approve_signup = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    # Explicit calendar-year exception; it expires instead of rolling forever.
    next_year_card_requests_source_year = Column(Integer, nullable=True)
    next_year_card_requests_enabled_at = Column(DateTime, nullable=True)
    annual_card_rolling_validity = Column(
        Boolean, nullable=False, default=False, server_default=sa.false()
    )
    require_membership_document = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    adults_only_banner_enabled = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    communications_enabled = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    sender_email_local_part = Column(String, nullable=True)
    email_from_name_override = Column(String, nullable=True)
    reply_to_email = Column(String, nullable=True)
    booking_whatsapp_reminder_enabled = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    booking_whatsapp_reminder_hours_before = Column(
        Integer, nullable=False, default=24, server_default="24"
    )
    booking_whatsapp_reminder_template = Column(Text, nullable=True)
    stripe_connected_account_id = Column(String, nullable=True, unique=True)
    stripe_platform_subscription_status = Column(String, nullable=True)
    stripe_platform_subscription_id = Column(String, nullable=True)
    accounting_enabled = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    payment_provider = Column(String, nullable=True)
    payment_required_before_card = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    cash_only_signup_payment = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    membership_payment_label = Column(String, nullable=True)
    membership_fee_amount = Column(Numeric(10, 2), nullable=True)
    temporary_membership_fee_amount = Column(Numeric(10, 2), nullable=True)
    membership_fee_currency = Column(
        String, nullable=False, default="EUR", server_default="EUR"
    )
    custom_membership_types_enabled = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    temporary_membership_duration_value = Column(Integer, nullable=True)
    temporary_membership_duration_unit = Column(String, nullable=True)
    payment_button_label = Column(
        String, nullable=False, default="Paga con carta", server_default="Paga con carta"
    )
    sumup_enabled = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    sumup_api_key_encrypted = Column(Text, nullable=True)
    sumup_api_key_last4 = Column(String, nullable=True)
    sumup_api_key_configured_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True)
    last_low_cards_alert_at = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime, nullable=True)
    numbering_scope_id = Column(
        Integer, ForeignKey("numbering_scopes.id"), nullable=True, index=True
    )

    created_by_admin_id = Column(Integer, ForeignKey("admin_users.id"), nullable=True)
    created_at = Column(DateTime, default=utcnow_naive)
    updated_at = Column(DateTime, default=utcnow_naive, onupdate=utcnow_naive)

    numbering_scope = relationship(
        "NumberingScope",
        back_populates="organizations",
        foreign_keys=[numbering_scope_id],
    )
    members = relationship("Member", back_populates="organization")
    batches = relationship("CardBatch", back_populates="organization")
    integration_api_keys = relationship(
        "IntegrationApiKey", back_populates="organization"
    )
    recharge_requests = relationship(
        "RechargeRequest", back_populates="organization"
    )
    member_import_batches = relationship(
        "MemberImportBatch",
        back_populates="organization",
        passive_deletes=True,
    )
    admins = relationship(
        "AdminUser", back_populates="organization", foreign_keys="AdminUser.org_id"
    )
    affiliation_applications = relationship(
        "AffiliationApplication",
        back_populates="approved_organization",
        foreign_keys="AffiliationApplication.approved_org_id",
    )
    sent_referrals = relationship(
        "Referral",
        back_populates="referrer_organization",
        foreign_keys="Referral.referrer_org_id",
    )
    shared_document_assignments = relationship(
        "OrganizationSharedDocumentAssignment",
        back_populates="organization",
        foreign_keys="OrganizationSharedDocumentAssignment.association_id",
    )
    membership_payments = relationship("MembershipPayment", back_populates="organization")
    member_notifications = relationship(
        "MemberNotification",
        back_populates="organization",
        foreign_keys="MemberNotification.org_id",
        passive_deletes=True,
    )
    annual_membership_terms = relationship(
        "AnnualMembershipTerm",
        back_populates="organization",
        foreign_keys="AnnualMembershipTerm.org_id",
        passive_deletes=True,
    )
    accounting_folders = relationship(
        "AccountingFolder",
        back_populates="organization",
        foreign_keys="AccountingFolder.org_id",
    )
    accounting_categories = relationship(
        "AccountingCategory",
        back_populates="organization",
        foreign_keys="AccountingCategory.org_id",
    )
    accounting_documents = relationship(
        "AccountingDocument",
        back_populates="organization",
        foreign_keys="AccountingDocument.org_id",
    )
    email_campaigns = relationship(
        "EmailCampaign",
        back_populates="organization",
        foreign_keys="EmailCampaign.association_id",
        cascade="all, delete-orphan",
    )
    email_templates = relationship(
        "EmailTemplate",
        back_populates="organization",
        foreign_keys="EmailTemplate.association_id",
        cascade="all, delete-orphan",
    )
    email_builder_assets = relationship(
        "EmailBuilderAsset",
        back_populates="organization",
        foreign_keys="EmailBuilderAsset.association_id",
        cascade="all, delete-orphan",
    )
    email_campaign_recipients = relationship(
        "EmailCampaignRecipient",
        back_populates="organization",
        foreign_keys="EmailCampaignRecipient.association_id",
    )
    whatsapp_automations = relationship(
        "WhatsAppAutomation",
        back_populates="organization",
        foreign_keys="WhatsAppAutomation.association_id",
        cascade="all, delete-orphan",
    )
    forms = relationship(
        "Form",
        back_populates="organization",
        foreign_keys="Form.association_id",
        cascade="all, delete-orphan",
    )
    form_submissions = relationship(
        "FormSubmission",
        back_populates="organization",
        foreign_keys="FormSubmission.association_id",
    )
    bookings = relationship(
        "Booking",
        back_populates="organization",
        foreign_keys="Booking.association_id",
        cascade="all, delete-orphan",
    )
    booking_event_series = relationship(
        "BookingEventSeries",
        back_populates="organization",
        foreign_keys="BookingEventSeries.association_id",
        cascade="all, delete-orphan",
    )
    rooms = relationship(
        "Room",
        back_populates="organization",
        foreign_keys="Room.association_id",
        cascade="all, delete-orphan",
    )
    room_tables = relationship(
        "RoomTable",
        back_populates="organization",
        foreign_keys="RoomTable.association_id",
        cascade="all, delete-orphan",
    )
    whatsapp_connection = relationship(
        "WhatsAppConnection",
        back_populates="organization",
        foreign_keys="WhatsAppConnection.org_id",
        uselist=False,
        cascade="all, delete-orphan",
    )
    whatsapp_chats = relationship(
        "WhatsAppChat",
        back_populates="organization",
        foreign_keys="WhatsAppChat.org_id",
        cascade="all, delete-orphan",
    )
    whatsapp_messages = relationship(
        "WhatsAppMessage",
        back_populates="organization",
        foreign_keys="WhatsAppMessage.org_id",
        cascade="all, delete-orphan",
    )
    managed_numbering_scopes = relationship(
        "NumberingScope",
        back_populates="owner_organization",
        foreign_keys="NumberingScope.owner_org_id",
    )
