from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.models_types import GENERIC_JSON_TYPE, BookingStatus

from .model_base import Base
from .time_utils import utcnow_naive


class Form(Base):
    __tablename__ = "forms"

    id = Column(Integer, primary_key=True, index=True)
    association_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    accent_color = Column(String, nullable=True)
    submit_button_text = Column(String, nullable=True)
    show_logo = Column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    cover_image_url = Column(Text, nullable=True)
    page_style = Column(
        String, nullable=False, default="editorial", server_default="editorial"
    )
    public_slug = Column(String, nullable=False, unique=True, index=True)
    is_active = Column(
        Boolean, nullable=False, default=False, server_default="false", index=True
    )
    visibility = Column(
        String, nullable=False, default="public", server_default="public", index=True
    )
    success_message = Column(Text, nullable=True)
    notification_email = Column(String, nullable=True)
    allow_multiple_submissions = Column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    notify_admin_on_submit = Column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    send_user_confirmation = Column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    whatsapp_auto_reply_enabled = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    whatsapp_auto_reply_template = Column(Text, nullable=True)
    whatsapp_confirmation_template = Column(Text, nullable=True)
    whatsapp_rejection_template = Column(Text, nullable=True)
    admin_notification_template_id = Column(
        Integer, ForeignKey("email_templates.id"), nullable=True, index=True
    )
    user_confirmation_template_id = Column(
        Integer, ForeignKey("email_templates.id"), nullable=True, index=True
    )
    create_internal_request = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    create_booking = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    form_type = Column(
        String, nullable=False, default="generic", server_default="generic", index=True
    )
    booking_enabled = Column(
        Boolean, nullable=False, default=False, server_default="false", index=True
    )
    member_booking_visibility = Column(String(16), nullable=False, default="hidden", server_default="hidden")
    member_booking_visible_until = Column(Date, nullable=True)
    booking_requires_manual_confirmation = Column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    booking_success_message_override = Column(Text, nullable=True)
    booking_notification_enabled = Column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    booking_admin_confirmation_email_enabled = Column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    booking_admin_confirmation_email_subject = Column(String, nullable=True)
    booking_admin_confirmation_email_body = Column(Text, nullable=True)
    booking_auto_assign_enabled = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    booking_field_mapping = Column(GENERIC_JSON_TYPE, nullable=True)
    booking_event_date = Column(Date, nullable=True)
    booking_event_time = Column(String, nullable=True)
    booking_event_details = Column(Text, nullable=True)
    booking_dynamic_events_enabled = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    booking_availability_mode = Column(
        String, nullable=False, default="all", server_default="all"
    )
    booking_event_series_ids = Column(GENERIC_JSON_TYPE, nullable=True)
    font_preset = Column(String, nullable=False, default="classic", server_default="classic")
    survey_post_event_enabled = Column(
        Boolean, nullable=False, default=False, server_default="false", index=True
    )
    survey_post_event_delay_hours = Column(
        Integer, nullable=False, default=2, server_default="2"
    )
    survey_post_event_message_template = Column(Text, nullable=True)
    created_by_user_id = Column(Integer, ForeignKey("admin_users.id"), nullable=True, index=True)
    created_at = Column(DateTime, nullable=False, default=utcnow_naive, index=True)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=utcnow_naive,
        onupdate=utcnow_naive,
    )

    organization = relationship(
        "Organization",
        back_populates="forms",
        foreign_keys=[association_id],
    )
    created_by_user = relationship(
        "AdminUser",
        back_populates="forms",
        foreign_keys=[created_by_user_id],
    )
    admin_notification_template = relationship(
        "EmailTemplate",
        foreign_keys=[admin_notification_template_id],
        overlaps="admin_action_forms",
    )
    user_confirmation_template = relationship(
        "EmailTemplate",
        foreign_keys=[user_confirmation_template_id],
        overlaps="user_action_forms",
    )
    fields = relationship(
        "FormField",
        back_populates="form",
        cascade="all, delete-orphan",
        order_by="FormField.sort_order.asc(), FormField.id.asc()",
    )
    submissions = relationship(
        "FormSubmission",
        back_populates="form",
        cascade="all, delete-orphan",
        order_by="FormSubmission.submitted_at.desc(), FormSubmission.id.desc()",
    )
    bookings = relationship(
        "Booking",
        back_populates="form",
        cascade="all, delete-orphan",
        order_by="Booking.created_at.desc(), Booking.id.desc()",
    )
    whatsapp_automations = relationship(
        "WhatsAppAutomation",
        back_populates="form",
        foreign_keys="WhatsAppAutomation.form_id",
        cascade="all, delete-orphan",
    )


class FormField(Base):
    __tablename__ = "form_fields"

    id = Column(Integer, primary_key=True, index=True)
    form_id = Column(Integer, ForeignKey("forms.id"), nullable=False, index=True)
    field_key = Column(String, nullable=False)
    field_type = Column(String, nullable=False, index=True)
    label = Column(String, nullable=False)
    placeholder = Column(Text, nullable=True)
    help_text = Column(Text, nullable=True)
    is_required = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    sort_order = Column(Integer, nullable=False, default=0, server_default="0", index=True)
    options_json = Column(GENERIC_JSON_TYPE, nullable=True)

    form = relationship("Form", back_populates="fields", foreign_keys=[form_id])

    __table_args__ = (
        UniqueConstraint("form_id", "field_key", name="uq_form_fields_form_key"),
        Index("ix_form_fields_form_sort", "form_id", "sort_order"),
    )


class FormSubmission(Base):
    __tablename__ = "form_submissions"
    __table_args__ = (Index("ix_form_submissions_form_date_id", "form_id", "submitted_at", "id"),)

    id = Column(Integer, primary_key=True, index=True)
    form_id = Column(Integer, ForeignKey("forms.id"), nullable=False, index=True)
    association_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    submitted_by_user_id = Column(Integer, ForeignKey("members.id"), nullable=True, index=True)
    submitted_at = Column(DateTime, nullable=False, default=utcnow_naive, index=True)
    status = Column(String, nullable=False, default="new", server_default="new", index=True)
    payload_json = Column(GENERIC_JSON_TYPE, nullable=False, default=dict)
    reviewed_at = Column(DateTime, nullable=True)
    reviewed_by_admin_id = Column(Integer, ForeignKey("admin_users.id"), nullable=True, index=True)
    review_reason = Column(Text, nullable=True)

    form = relationship("Form", back_populates="submissions", foreign_keys=[form_id])
    organization = relationship(
        "Organization",
        back_populates="form_submissions",
        foreign_keys=[association_id],
    )
    member = relationship("Member", back_populates="form_submissions", foreign_keys=[submitted_by_user_id])
    reviewed_by_admin = relationship(
        "AdminUser",
        back_populates="reviewed_form_submissions",
        foreign_keys=[reviewed_by_admin_id],
    )
    bookings = relationship(
        "Booking",
        back_populates="submission",
        foreign_keys="Booking.submission_id",
    )


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (Index("ix_bookings_org_date_id", "association_id", "booking_date", "id"),)

    id = Column(Integer, primary_key=True, index=True)
    association_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=True, index=True)
    form_id = Column(Integer, ForeignKey("forms.id"), nullable=True, index=True)
    submission_id = Column(Integer, ForeignKey("form_submissions.id"), nullable=True, index=True)
    status = Column(String, nullable=False, default=BookingStatus.NEW.value, server_default=BookingStatus.NEW.value, index=True)
    customer_name = Column(String, nullable=False)
    customer_email = Column(String, nullable=True, index=True)
    customer_phone = Column(String, nullable=True)
    booking_date = Column(Date, nullable=True, index=True)
    booking_time = Column(String, nullable=True, index=True)
    party_size = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    room_id = Column(Integer, ForeignKey("rooms.id"), nullable=True, index=True)
    table_id = Column(Integer, ForeignKey("room_tables.id"), nullable=True, index=True)
    created_at = Column(DateTime, nullable=False, default=utcnow_naive, index=True)
    updated_at = Column(DateTime, nullable=False, default=utcnow_naive, onupdate=utcnow_naive)
    confirmed_at = Column(DateTime, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    customer_note = Column(Text, nullable=True)
    customer_note_submitted_at = Column(DateTime, nullable=True)
    customer_note_reviewed_at = Column(DateTime, nullable=True)

    organization = relationship(
        "Organization",
        back_populates="bookings",
        foreign_keys=[association_id],
    )
    member = relationship(
        "Member",
        back_populates="bookings",
        foreign_keys=[member_id],
    )
    form = relationship(
        "Form",
        back_populates="bookings",
        foreign_keys=[form_id],
    )
    submission = relationship(
        "FormSubmission",
        back_populates="bookings",
        foreign_keys=[submission_id],
    )
    room = relationship(
        "Room",
        back_populates="bookings",
        foreign_keys=[room_id],
    )
    table = relationship(
        "RoomTable",
        back_populates="bookings",
        foreign_keys=[table_id],
    )
    events = relationship(
        "BookingEvent",
        back_populates="booking",
        cascade="all, delete-orphan",
        order_by="BookingEvent.created_at.desc(), BookingEvent.id.desc()",
    )
    action_tokens = relationship(
        "BookingActionToken",
        back_populates="booking",
        cascade="all, delete-orphan",
    )


class BookingEvent(Base):
    __tablename__ = "booking_events"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=False, index=True)
    event_type = Column(String, nullable=False, index=True)
    payload_json = Column(GENERIC_JSON_TYPE, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow_naive, index=True)
    created_by_user_id = Column(Integer, ForeignKey("admin_users.id"), nullable=True, index=True)

    booking = relationship(
        "Booking",
        back_populates="events",
        foreign_keys=[booking_id],
    )
    created_by_user = relationship(
        "AdminUser",
        back_populates="booking_events",
        foreign_keys=[created_by_user_id],
    )


class BookingActionToken(Base):
    __tablename__ = "booking_action_tokens"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id"), nullable=False, index=True)
    action = Column(String, nullable=False, index=True)
    token_hash = Column(String, nullable=False, unique=True, index=True)
    expires_at = Column(DateTime, nullable=False, index=True)
    used_at = Column(DateTime, nullable=True, index=True)
    created_at = Column(DateTime, nullable=False, default=utcnow_naive, index=True)

    booking = relationship(
        "Booking",
        back_populates="action_tokens",
        foreign_keys=[booking_id],
    )


class BookingEventSeries(Base):
    __tablename__ = "booking_event_series"

    id = Column(Integer, primary_key=True, index=True)
    association_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    recurrence_type = Column(String, nullable=False, default="weekly", server_default="weekly", index=True)
    weekday = Column(Integer, nullable=True, index=True)
    event_date = Column(Date, nullable=True, index=True)
    is_active = Column(Boolean, nullable=False, default=True, server_default="true", index=True)
    is_default = Column(Boolean, nullable=False, default=False, server_default="false", index=True)
    is_closed = Column(Boolean, nullable=False, default=False, server_default="false", index=True)
    created_at = Column(DateTime, nullable=False, default=utcnow_naive, index=True)
    updated_at = Column(DateTime, nullable=False, default=utcnow_naive, onupdate=utcnow_naive)

    organization = relationship(
        "Organization",
        back_populates="booking_event_series",
        foreign_keys=[association_id],
    )
    time_slots = relationship(
        "BookingEventTimeSlot",
        back_populates="series",
        cascade="all, delete-orphan",
        order_by="BookingEventTimeSlot.sort_order.asc(), BookingEventTimeSlot.id.asc()",
    )

    __table_args__ = (
        Index("ix_booking_event_series_org_active_weekday", "association_id", "is_active", "weekday"),
        Index("ix_booking_event_series_org_active_date", "association_id", "is_active", "event_date"),
    )


class BookingEventTimeSlot(Base):
    __tablename__ = "booking_event_time_slots"

    id = Column(Integer, primary_key=True, index=True)
    series_id = Column(Integer, ForeignKey("booking_event_series.id"), nullable=False, index=True)
    start_time = Column(String, nullable=False, index=True)
    is_active = Column(Boolean, nullable=False, default=True, server_default="true", index=True)
    sort_order = Column(Integer, nullable=False, default=0, server_default="0", index=True)
    created_at = Column(DateTime, nullable=False, default=utcnow_naive, index=True)

    series = relationship(
        "BookingEventSeries",
        back_populates="time_slots",
        foreign_keys=[series_id],
    )


class Room(Base):
    __tablename__ = "rooms"

    id = Column(Integer, primary_key=True, index=True)
    association_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, server_default="true", index=True)
    created_at = Column(DateTime, nullable=False, default=utcnow_naive, index=True)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=utcnow_naive,
        onupdate=utcnow_naive,
    )

    organization = relationship(
        "Organization",
        back_populates="rooms",
        foreign_keys=[association_id],
    )
    tables = relationship(
        "RoomTable",
        back_populates="room",
        cascade="all, delete-orphan",
        order_by="RoomTable.name.asc(), RoomTable.id.asc()",
    )
    bookings = relationship(
        "Booking",
        back_populates="room",
        foreign_keys="Booking.room_id",
    )


class RoomTable(Base):
    __tablename__ = "room_tables"

    id = Column(Integer, primary_key=True, index=True)
    association_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    room_id = Column(Integer, ForeignKey("rooms.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    capacity = Column(Integer, nullable=False, default=2, server_default="2")
    shape = Column(String, nullable=False, default="round", server_default="round")
    pos_x = Column(Integer, nullable=False, default=80, server_default="80")
    pos_y = Column(Integer, nullable=False, default=80, server_default="80")
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True, server_default="true", index=True)
    is_out_of_service = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        index=True,
    )
    created_at = Column(DateTime, nullable=False, default=utcnow_naive, index=True)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=utcnow_naive,
        onupdate=utcnow_naive,
    )

    organization = relationship(
        "Organization",
        back_populates="room_tables",
        foreign_keys=[association_id],
    )
    room = relationship(
        "Room",
        back_populates="tables",
        foreign_keys=[room_id],
    )
    bookings = relationship(
        "Booking",
        back_populates="table",
        foreign_keys="Booking.table_id",
    )

    __table_args__ = (
        UniqueConstraint("room_id", "name", name="uq_room_tables_room_name"),
    )
