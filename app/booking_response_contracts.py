"""Read-side booking representations shared by list, detail and agenda contracts."""
from typing import Any

from typing_extensions import TypedDict


class BookingEventRecord(TypedDict):
    id: int
    booking_id: int
    event_type: str
    payload_json: dict[str, Any]
    created_at: str | None
    created_by_user_id: int | None


class ReminderResponse(TypedDict):
    status: str
    label: str
    event_type: str
    created_at: str | None


class BookingRoom(TypedDict):
    id: int
    name: str
    is_active: bool


class BookingTable(BookingRoom):
    room_id: int
    capacity: int
    shape: str
    is_out_of_service: bool


class BookingForm(TypedDict):
    id: int
    title: str
    public_slug: str


class BookingSubmission(TypedDict):
    id: int
    submitted_at: str | None
    status: str | None


class BookingReviewer(TypedDict):
    id: int
    email: str | None


class ReviewSummary(TypedDict):
    status: str | None
    reviewed_at: str | None
    review_reason: str | None
    reviewed_by: BookingReviewer | None


class BookingAnswer(TypedDict):
    key: str
    label: str
    value: str


class BookingRecord(TypedDict):
    id: int
    association_id: int
    member_id: int | None
    form_id: int | None
    submission_id: int | None
    status: str
    customer_name: str
    customer_email: str | None
    customer_phone: str | None
    booking_date: str | None
    booking_time: str | None
    party_size: int | None
    notes: str | None
    notes_preview: str | None
    event_summary: str | None
    customer_note: str | None
    customer_note_submitted_at: str | None
    customer_note_reviewed_at: str | None
    has_unreviewed_customer_note: bool
    customer_reminder_response: ReminderResponse | None
    room_id: int | None
    table_id: int | None
    room: BookingRoom | None
    table: BookingTable | None
    created_at: str | None
    updated_at: str | None
    confirmed_at: str | None
    cancelled_at: str | None
    source_form: BookingForm | None
    submission: BookingSubmission | None
    request_status: str | None
    request_review_summary: ReviewSummary | None
    request_payload_summary: list[BookingAnswer]
    events: list[BookingEventRecord]


class BookingPage(TypedDict):
    items: list[BookingRecord]
    total: int


class BookingDetail(TypedDict):
    booking: BookingRecord


class BookingDay(BookingPage):
    date: str


class WeekDay(BookingDay):
    weekday: str


class BookingWeek(TypedDict):
    week_start: str
    week_end: str
    days: list[WeekDay]
    total: int
