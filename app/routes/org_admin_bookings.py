from app.time_utils import utcnow_naive
from app.booking_response_contracts import BookingDay, BookingDetail, BookingPage, BookingWeek
from app.response_contracts import AgendaSummary, read_responses
# Extracted from app.routes.org_admin during Phase 5; behavior and route order are unchanged.
import re
from app import audit
from app.db import get_db
from app.middleware import get_client_ip
from app.models import AdminRole, Form as AssociationForm, Booking, BookingEvent, BookingEventSeries, BookingEventTimeSlot, FormSubmission, OperationLog, Room, RoomTable
from app.services.booking_customer_actions import mark_booking_customer_note_reviewed
from app.services.booking_rooms import BOOKING_OCCUPANCY_ACTIVE_STATUSES, apply_room_table_updates, apply_room_updates, get_room_for_org_admin, get_room_table_for_org_admin, list_room_summaries, list_room_tables_for_org_admin, resolve_assignment_targets, room_map_payload, serialize_room, serialize_room_table, update_table_positions, validate_booking_assignment
from app.services.bookings import agenda_day_payload, agenda_period_summary, agenda_week_payload, list_bookings, serialize_booking, update_booking_status
from app.services.forms import FORM_SUBMISSION_STATUS_CONFIRMED, FORM_SUBMISSION_STATUS_PENDING, FORM_SUBMISSION_STATUS_REJECTED, ensure_forms_module_enabled, normalize_submission_status
from app.services.org_capacity import check_booking_capacity
from app.services.whatsapp_automation import maybe_send_form_submission_decision_whatsapp_automations
from app.services.whatsapp_evolution import normalize_phone
from datetime import date, datetime
from fastapi import Depends, HTTPException, Query, Request, APIRouter
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session, joinedload
from typing import Literal, Optional
from app.routes.org_admin_shared import _get_current_org_admin, _normalize_optional_text, _validate_optional_email, logger

router = APIRouter()

class UpdateBookingStatusBody(BaseModel):
    status: str = Field(min_length=1, max_length=40)
    room_id: Optional[int] = None
    table_id: Optional[int] = None
    notes: Optional[str] = None
    notify_customer: bool = True
    customer_name: Optional[str] = Field(default=None, max_length=255)
    customer_email: Optional[str] = Field(default=None, max_length=255)
    customer_phone: Optional[str] = Field(default=None, max_length=40)
    booking_date: Optional[date] = None
    booking_time: Optional[str] = Field(default=None, max_length=5)
    party_size: Optional[int] = Field(default=None, ge=1, le=1000)

class UpdateBookingPhoneBody(BaseModel):
    customer_phone: Optional[str] = Field(default=None, max_length=40)

class UpsertBookingEventSeriesBody(BaseModel):
    title: Optional[str] = Field(default=None, max_length=160)
    name: Optional[str] = Field(default=None, max_length=160)
    description: Optional[str] = None
    recurrence_type: str = Field(default="weekly", max_length=20)
    weekday: Optional[int] = Field(default=None, ge=0, le=6)
    event_date: Optional[date] = None
    specific_date: Optional[date] = None
    is_active: bool = True
    is_default: bool = False
    is_closed: bool = False
    time_slots: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def require_title_or_legacy_name(self) -> "UpsertBookingEventSeriesBody":
        title = (self.title or self.name or "").strip()
        if not title:
            raise ValueError("Inserisci il nome della serata prenotabile.")
        self.title = title
        return self

class CreateRoomBody(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    is_active: bool = True

class UpdateRoomBody(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    is_active: bool = True

class CreateRoomTableBody(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    capacity: int = Field(default=2, ge=1, le=100)
    shape: str = Field(default="round", min_length=1, max_length=40)
    pos_x: int = Field(default=80, ge=0, le=4000)
    pos_y: int = Field(default=80, ge=0, le=4000)
    width: Optional[int] = Field(default=None, ge=40, le=600)
    height: Optional[int] = Field(default=None, ge=40, le=600)
    is_active: bool = True
    is_out_of_service: bool = False

class UpdateRoomTableBody(BaseModel):
    room_id: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=120)
    capacity: int = Field(default=2, ge=1, le=100)
    shape: str = Field(default="round", min_length=1, max_length=40)
    pos_x: int = Field(default=80, ge=0, le=4000)
    pos_y: int = Field(default=80, ge=0, le=4000)
    width: Optional[int] = Field(default=None, ge=40, le=600)
    height: Optional[int] = Field(default=None, ge=40, le=600)
    is_active: bool = True
    is_out_of_service: bool = False

class SaveRoomMapBody(BaseModel):
    positions: list[dict[str, int | None]] = Field(default_factory=list)

class AssignBookingTableBody(BaseModel):
    room_id: Optional[int] = None
    table_id: Optional[int] = None

def _normalize_event_slot_time(value: str) -> str:
    normalized = str(value or "").strip()[:5]
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", normalized):
        raise HTTPException(status_code=422, detail="Orario serata non valido.")
    return normalized

def _serialize_booking_event_series(series: BookingEventSeries) -> dict[str, object]:
    return {
        "id": series.id,
        "association_id": series.association_id,
        "title": series.title,
        "name": series.title,
        "description": series.description,
        "recurrence_type": series.recurrence_type,
        "weekday": series.weekday,
        "event_date": series.event_date.isoformat() if series.event_date else None,
        "specific_date": series.event_date.isoformat() if series.event_date else None,
        "is_active": bool(series.is_active),
        "is_default": bool(getattr(series, "is_default", False)),
        "is_closed": bool(getattr(series, "is_closed", False)),
        "time_slots": [
            {
                "id": slot.id,
                "event_series_id": series.id,
                "start_time": slot.start_time,
                "time": str(slot.start_time)[:5],
                "is_active": bool(slot.is_active),
                "sort_order": slot.sort_order,
            }
            for slot in list(series.time_slots or [])
        ],
        "created_at": series.created_at.isoformat() if series.created_at else None,
        "updated_at": series.updated_at.isoformat() if series.updated_at else None,
    }

@router.get("/rooms")
def list_org_admin_rooms(
    request: Request,
    include_inactive: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    rooms = list_room_summaries(
        db,
        association_id=admin.org_id,
        include_inactive=include_inactive,
    )
    return {"items": rooms, "total": len(rooms)}

@router.post("/rooms", status_code=201)
def create_org_admin_room(
    body: CreateRoomBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    room = Room(association_id=admin.org_id)
    apply_room_updates(room, name=body.name, is_active=body.is_active)
    db.add(room)
    db.commit()
    db.refresh(room)
    return {"room": serialize_room(room)}

@router.get("/rooms/{room_id}")
def get_org_admin_room(
    room_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    room = get_room_for_org_admin(db, association_id=admin.org_id, room_id=room_id)
    return {
        "room": serialize_room(room),
        "tables": [serialize_room_table(table) for table in list(room.tables or [])],
    }

@router.put("/rooms/{room_id}")
def update_org_admin_room(
    room_id: int,
    body: UpdateRoomBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    room = get_room_for_org_admin(db, association_id=admin.org_id, room_id=room_id)
    apply_room_updates(room, name=body.name, is_active=body.is_active)
    db.add(room)
    db.commit()
    db.refresh(room)
    return {"room": serialize_room(room)}

@router.delete("/rooms/{room_id}")
def delete_org_admin_room(
    room_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    room = get_room_for_org_admin(db, association_id=admin.org_id, room_id=room_id)
    table_ids = [table.id for table in list(room.tables or [])]
    (
        db.query(Booking)
        .filter(Booking.association_id == admin.org_id, Booking.room_id == room.id)
        .update({Booking.room_id: None}, synchronize_session=False)
    )
    if table_ids:
        (
            db.query(Booking)
            .filter(Booking.association_id == admin.org_id, Booking.table_id.in_(table_ids))
            .update({Booking.table_id: None}, synchronize_session=False)
        )
    db.delete(room)
    db.commit()
    return {"ok": True, "deleted_room_id": room_id}

@router.get("/rooms/{room_id}/tables")
def list_org_admin_room_tables(
    room_id: int,
    request: Request,
    include_inactive: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    get_room_for_org_admin(db, association_id=admin.org_id, room_id=room_id)
    tables = list_room_tables_for_org_admin(
        db,
        association_id=admin.org_id,
        room_id=room_id,
        include_inactive=include_inactive,
    )
    return {"items": [serialize_room_table(table) for table in tables], "total": len(tables)}

@router.post("/rooms/{room_id}/tables", status_code=201)
def create_org_admin_room_table(
    room_id: int,
    body: CreateRoomTableBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    get_room_for_org_admin(db, association_id=admin.org_id, room_id=room_id)
    table = RoomTable(association_id=admin.org_id, room_id=room_id)
    apply_room_table_updates(
        table,
        room_id=room_id,
        name=body.name,
        capacity=body.capacity,
        shape=body.shape,
        pos_x=body.pos_x,
        pos_y=body.pos_y,
        width=body.width,
        height=body.height,
        is_active=body.is_active,
        is_out_of_service=body.is_out_of_service,
    )
    db.add(table)
    db.commit()
    db.refresh(table)
    return {"table": serialize_room_table(table)}

@router.get("/tables/{table_id}")
def get_org_admin_room_table(
    table_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    table = get_room_table_for_org_admin(db, association_id=admin.org_id, table_id=table_id)
    return {"table": serialize_room_table(table)}

@router.put("/tables/{table_id}")
def update_org_admin_room_table(
    table_id: int,
    body: UpdateRoomTableBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    get_room_for_org_admin(db, association_id=admin.org_id, room_id=body.room_id)
    table = get_room_table_for_org_admin(db, association_id=admin.org_id, table_id=table_id)
    apply_room_table_updates(
        table,
        room_id=body.room_id,
        name=body.name,
        capacity=body.capacity,
        shape=body.shape,
        pos_x=body.pos_x,
        pos_y=body.pos_y,
        width=body.width,
        height=body.height,
        is_active=body.is_active,
        is_out_of_service=body.is_out_of_service,
    )
    db.add(table)
    db.commit()
    db.refresh(table)
    return {"table": serialize_room_table(table)}

@router.delete("/tables/{table_id}")
def delete_org_admin_room_table(
    table_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    table = get_room_table_for_org_admin(db, association_id=admin.org_id, table_id=table_id)
    (
        db.query(Booking)
        .filter(Booking.association_id == admin.org_id, Booking.table_id == table.id)
        .update({Booking.table_id: None}, synchronize_session=False)
    )
    db.delete(table)
    db.commit()
    return {"ok": True, "deleted_table_id": table_id}

@router.get("/rooms/{room_id}/map")
def get_org_admin_room_map(
    room_id: int,
    request: Request,
    date_value: Optional[date] = Query(default=None, alias="date"),
    time_value: Optional[str] = Query(default=None, alias="time"),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    return room_map_payload(
        db,
        association_id=admin.org_id,
        room_id=room_id,
        focus_date=date_value,
        focus_time=(time_value or "").strip() or None,
    )

@router.put("/rooms/{room_id}/map")
def save_org_admin_room_map(
    room_id: int,
    body: SaveRoomMapBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    tables = update_table_positions(
        db,
        association_id=admin.org_id,
        room_id=room_id,
        positions=body.positions,
    )
    db.commit()
    return {"ok": True, "items": [serialize_room_table(table) for table in tables]}

@router.get("/booking-event-series")
def list_org_admin_booking_event_series(
    request: Request,
    include_inactive: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    query = (
        db.query(BookingEventSeries)
        .options(joinedload(BookingEventSeries.time_slots))
        .filter(BookingEventSeries.association_id == admin.org_id)
    )
    if not include_inactive:
        query = query.filter(BookingEventSeries.is_active.is_(True))
    items = query.order_by(
        BookingEventSeries.is_default.desc(),
        BookingEventSeries.recurrence_type.asc(),
        BookingEventSeries.weekday.asc().nulls_last(),
        BookingEventSeries.event_date.asc().nulls_last(),
        BookingEventSeries.title.asc(),
    ).all()
    return {"items": [_serialize_booking_event_series(item) for item in items]}

@router.post("/booking-event-series", status_code=201)
def create_org_admin_booking_event_series(
    body: UpsertBookingEventSeriesBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    series = BookingEventSeries(association_id=admin.org_id)
    _apply_booking_event_series_updates(series, body)
    db.add(series)
    db.flush()
    _ensure_single_default_booking_event_series(db, series=series)
    _replace_booking_event_series_slots(db, series=series, slots=body.time_slots)
    db.commit()
    db.refresh(series)
    return {"series": _serialize_booking_event_series(series)}

@router.patch("/booking-event-series/{series_id}")
def update_org_admin_booking_event_series(
    series_id: int,
    body: UpsertBookingEventSeriesBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    series = (
        db.query(BookingEventSeries)
        .options(joinedload(BookingEventSeries.time_slots))
        .filter(BookingEventSeries.id == series_id, BookingEventSeries.association_id == admin.org_id)
        .first()
    )
    if series is None:
        raise HTTPException(status_code=404, detail="Serata non trovata.")
    _apply_booking_event_series_updates(series, body)
    _ensure_single_default_booking_event_series(db, series=series)
    _replace_booking_event_series_slots(db, series=series, slots=body.time_slots)
    db.commit()
    db.refresh(series)
    return {"series": _serialize_booking_event_series(series)}

@router.delete("/booking-event-series/{series_id}")
def delete_org_admin_booking_event_series(
    series_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    series = (
        db.query(BookingEventSeries)
        .filter(BookingEventSeries.id == series_id, BookingEventSeries.association_id == admin.org_id)
        .first()
    )
    if series is None:
        raise HTTPException(status_code=404, detail="Serata non trovata.")
    db.delete(series)
    db.commit()
    return {"ok": True, "deleted_series_id": series_id}

def _apply_booking_event_series_updates(series: BookingEventSeries, body: UpsertBookingEventSeriesBody) -> None:
    recurrence_type = (body.recurrence_type or "weekly").strip().lower()
    event_date = body.event_date or body.specific_date
    if recurrence_type not in {"weekly", "date"}:
        raise HTTPException(status_code=422, detail="Tipo ricorrenza serata non valido.")
    if recurrence_type == "weekly" and body.weekday is None:
        raise HTTPException(status_code=422, detail="Seleziona il giorno della settimana.")
    if recurrence_type == "date" and event_date is None:
        raise HTTPException(status_code=422, detail="Seleziona la data della serata.")
    series.title = (body.title or body.name or "").strip()
    series.description = (body.description or "").strip() or None
    series.recurrence_type = recurrence_type
    series.weekday = body.weekday if recurrence_type == "weekly" else None
    series.event_date = event_date if recurrence_type == "date" else None
    series.is_active = bool(body.is_active)
    series.is_closed = bool(body.is_closed)
    series.is_default = bool(body.is_default) and not bool(body.is_closed)
    series.updated_at = utcnow_naive()

def _ensure_single_default_booking_event_series(db: Session, *, series: BookingEventSeries) -> None:
    if not bool(getattr(series, "is_default", False)):
        return
    db.query(BookingEventSeries).filter(
        BookingEventSeries.association_id == series.association_id,
        BookingEventSeries.id != series.id,
        BookingEventSeries.is_default.is_(True),
    ).update({BookingEventSeries.is_default: False}, synchronize_session=False)

def _replace_booking_event_series_slots(
    db: Session,
    *,
    series: BookingEventSeries,
    slots: list[str],
) -> None:
    normalized_slots: list[str] = []
    for raw_slot in slots:
        slot = _normalize_event_slot_time(raw_slot)
        if slot not in normalized_slots:
            normalized_slots.append(slot)
    if not normalized_slots and not bool(getattr(series, "is_closed", False)):
        raise HTTPException(status_code=422, detail="Inserisci almeno un orario disponibile.")
    for existing in list(series.time_slots or []):
        db.delete(existing)
    db.flush()
    for index, slot in enumerate(normalized_slots):
        db.add(
            BookingEventTimeSlot(
                series_id=series.id,
                start_time=slot,
                is_active=True,
                sort_order=index,
            )
        )

@router.get("/bookings", responses=read_responses(BookingPage, 401, 403, 422))
def list_org_admin_bookings(
    request: Request,
    status: Optional[str] = Query(default=None),
    form_id: Optional[int] = Query(default=None),
    booking_date: Optional[date] = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    items = list_bookings(
        db,
        association_id=admin.org_id,
        anchor_date=booking_date,
        status=status,
        form_id=form_id,
    )
    return {
        "items": [serialize_booking(item) for item in items],
        "total": len(items),
    }

@router.get("/bookings/agenda/day", responses=read_responses(BookingDay, 401, 403, 422))
def org_admin_bookings_agenda_day(
    request: Request,
    date_value: Optional[date] = Query(default=None, alias="date"),
    status: Optional[str] = Query(default=None),
    form_id: Optional[int] = Query(default=None),
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    queue: Literal["pending", "managed"] | None = None,
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    agenda_date = date_value or utcnow_naive().date()
    return agenda_day_payload(
        db,
        association_id=admin.org_id,
        agenda_date=agenda_date,
        status=status,
        form_id=form_id,
        limit=limit,
        offset=offset,
        queue=queue,
    )

@router.get("/bookings/agenda/week", responses=read_responses(BookingWeek, 401, 403, 422))
def org_admin_bookings_agenda_week(
    request: Request,
    date_value: Optional[date] = Query(default=None, alias="date"),
    status: Optional[str] = Query(default=None),
    form_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    agenda_date = date_value or utcnow_naive().date()
    return agenda_week_payload(
        db,
        association_id=admin.org_id,
        agenda_date=agenda_date,
        status=status,
        form_id=form_id,
    )

@router.get("/bookings/agenda/summary", responses=read_responses(AgendaSummary, 401, 403, 422))
def org_admin_bookings_period_summary(request: Request, date_from: date, date_to: date,
                                     status: str | None = None, form_id: int | None = None,
                                     db: Session = Depends(get_db)):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    return agenda_period_summary(db, association_id=admin.org_id, date_from=date_from, date_to=date_to,
                                 status=status, form_id=form_id)

@router.get("/bookings/{booking_id}", responses=read_responses(BookingDetail, 401, 403, 404, 422))
def get_org_admin_booking_detail(
    booking_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.form),
            joinedload(Booking.submission),
            joinedload(Booking.events),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(
            Booking.id == booking_id,
            Booking.association_id == admin.org_id,
        )
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")
    return {"booking": serialize_booking(booking, include_events=True)}

@router.patch("/bookings/{booking_id}")
def patch_org_admin_booking(
    booking_id: int,
    body: UpdateBookingStatusBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.form).joinedload(AssociationForm.organization),
            joinedload(Booking.events),
            joinedload(Booking.submission).joinedload(FormSubmission.member),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(
            Booking.id == booking_id,
            Booking.association_id == admin.org_id,
        )
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")
    linked_submission = booking.submission
    previous_request_status = (
        normalize_submission_status(linked_submission.status)
        if linked_submission is not None
        else None
    )
    detail_changes: dict[str, dict[str, object | None]] = {}

    def _track_detail_change(field: str, previous: object | None, next_value: object | None) -> None:
        if previous == next_value:
            return
        detail_changes[field] = {"from": previous, "to": next_value}

    submitted_fields = getattr(body, "model_fields_set", set())
    if "customer_name" in submitted_fields:
        next_customer_name = _normalize_optional_text(body.customer_name)
        if not next_customer_name:
            raise HTTPException(status_code=422, detail="Inserisci il nome della prenotazione.")
        _track_detail_change("customer_name", booking.customer_name, next_customer_name)
        booking.customer_name = next_customer_name
    if "customer_email" in submitted_fields:
        next_customer_email = _validate_optional_email(body.customer_email, field_name="Email cliente")
        _track_detail_change("customer_email", booking.customer_email, next_customer_email)
        booking.customer_email = next_customer_email
    if "customer_phone" in submitted_fields:
        raw_phone = _normalize_optional_text(body.customer_phone)
        next_customer_phone = normalize_phone(raw_phone) if raw_phone else None
        if raw_phone and not next_customer_phone:
            raise HTTPException(status_code=422, detail="Numero WhatsApp non valido.")
        _track_detail_change("customer_phone", booking.customer_phone, next_customer_phone)
        booking.customer_phone = next_customer_phone
    if "booking_date" in submitted_fields:
        previous_date = booking.booking_date.isoformat() if booking.booking_date else None
        next_date = body.booking_date.isoformat() if body.booking_date else None
        _track_detail_change("booking_date", previous_date, next_date)
        booking.booking_date = body.booking_date
    if "booking_time" in submitted_fields:
        next_booking_time = _normalize_optional_text(body.booking_time)
        if next_booking_time and not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", next_booking_time):
            raise HTTPException(status_code=422, detail="Orario prenotazione non valido.")
        _track_detail_change("booking_time", booking.booking_time, next_booking_time)
        booking.booking_time = next_booking_time
    if "party_size" in submitted_fields:
        _track_detail_change("party_size", booking.party_size, body.party_size)
        booking.party_size = body.party_size

    previous_booking_status = booking.status
    next_booking_status = str(body.status or "").strip().lower()
    # Status-only PATCH requests preserve assignments; explicit null still clears them.
    update_booking_status(
        db,
        booking=booking,
        next_status=body.status,
        created_by_user_id=admin.id,
        room_id=body.room_id if "room_id" in submitted_fields else booking.room_id,
        table_id=body.table_id if "table_id" in submitted_fields else booking.table_id,
        notes=body.notes,
        notify_customer=body.notify_customer,
        check_capacity=False,
    )
    if detail_changes:
        db.add(
            BookingEvent(
                booking_id=booking.id,
                event_type="details_updated",
                payload_json={"changes": detail_changes, "source": "org_admin"},
                created_by_user_id=admin.id,
            )
        )
    request_decision: dict[str, object] | None = None
    if (
        linked_submission is not None
        and booking.form is not None
        and previous_request_status == FORM_SUBMISSION_STATUS_PENDING
        and next_booking_status in {"confirmed", "cancelled"}
    ):
        next_request_status = (
            FORM_SUBMISSION_STATUS_CONFIRMED
            if next_booking_status == "confirmed"
            else FORM_SUBMISSION_STATUS_REJECTED
        )
        linked_submission.status = next_request_status
        linked_submission.reviewed_at = utcnow_naive()
        linked_submission.reviewed_by_admin_id = admin.id
        linked_submission.review_reason = (
            None
            if next_request_status == FORM_SUBMISSION_STATUS_CONFIRMED
            else "Aggiornata da agenda prenotazioni."
        )
        whatsapp_result: dict[str, object] = {"sent": False, "reason": "unchanged"}
        try:
            whatsapp_result = maybe_send_form_submission_decision_whatsapp_automations(
                db,
                form=booking.form,
                submission=linked_submission,
                member=linked_submission.member,
                booking=booking,
                decision_status=next_request_status,
                review_reason=linked_submission.review_reason,
            )
        except Exception as exc:
            logger.exception(
                "booking_status_request_whatsapp_failed booking_id=%s submission_id=%s status=%s",
                booking.id,
                linked_submission.id,
                next_request_status,
            )
            whatsapp_result = {"sent": False, "reason": "exception", "error": str(exc)}
        else:
            sent_count = int(whatsapp_result.get("sent", 0) or 0)
            whatsapp_result = {
                **whatsapp_result,
                "sent_count": sent_count,
                "sent": sent_count > 0,
            }
        request_decision = {
            "submission_id": linked_submission.id,
            "status": next_request_status,
            "whatsapp_result": whatsapp_result,
        }
    if (
        previous_booking_status not in BOOKING_OCCUPANCY_ACTIVE_STATUSES
        or "booking_date" in detail_changes
        or "party_size" in detail_changes
    ):
        check_booking_capacity(db, booking)
    db.commit()
    db.refresh(booking)
    return {
        "booking": serialize_booking(booking, include_events=True),
        "request_decision": request_decision,
    }

@router.patch("/bookings/{booking_id}/phone")
def patch_org_admin_booking_phone(
    booking_id: int,
    body: UpdateBookingPhoneBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.form),
            joinedload(Booking.submission),
            joinedload(Booking.events),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(Booking.id == booking_id, Booking.association_id == admin.org_id)
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")

    raw_phone = _normalize_optional_text(body.customer_phone)
    normalized_phone = normalize_phone(raw_phone) if raw_phone else None
    if raw_phone and not normalized_phone:
        raise HTTPException(status_code=422, detail="Numero WhatsApp non valido.")
    previous_phone = booking.customer_phone
    booking.customer_phone = normalized_phone
    db.add(
        BookingEvent(
            booking_id=booking.id,
            event_type="customer_phone_updated",
            payload_json={
                "from": previous_phone,
                "to": normalized_phone,
                "source": "org_admin",
            },
            created_by_user_id=admin.id,
        )
    )
    audit.log_operation(
        db,
        action="booking.customer_phone_updated",
        entity_type="booking",
        entity_id=booking.id,
        actor_admin_id=admin.id,
        actor_role=admin.role.value if isinstance(admin.role, AdminRole) else str(admin.role),
        metadata={"from": previous_phone, "to": normalized_phone},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(booking)
    return {"booking": serialize_booking(booking, include_events=True)}

@router.post("/bookings/{booking_id}/reject-silent")
def reject_org_admin_booking_without_message(
    booking_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.form),
            joinedload(Booking.submission),
            joinedload(Booking.events),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(Booking.id == booking_id, Booking.association_id == admin.org_id)
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")
    update_booking_status(
        db,
        booking=booking,
        next_status="cancelled",
        created_by_user_id=admin.id,
        room_id=booking.room_id,
        table_id=booking.table_id,
        notes=booking.notes,
        notify_customer=False,
    )
    if booking.submission is not None:
        booking.submission.status = FORM_SUBMISSION_STATUS_REJECTED
        booking.submission.reviewed_at = utcnow_naive()
        booking.submission.reviewed_by_admin_id = admin.id
        booking.submission.review_reason = "Rifiutata senza invio messaggio."
    db.add(
        OperationLog(
            actor_admin_id=admin.id,
            actor_role="org_admin",
            action="booking.rejected_without_message",
            entity_type="booking",
            entity_id=booking.id,
            metadata_json={
                "booking_id": booking.id,
                "submission_id": booking.submission_id,
                "message_sent": False,
            },
        )
    )
    db.commit()
    db.refresh(booking)
    return {"booking": serialize_booking(booking, include_events=True), "message_sent": False}

@router.post("/bookings/{booking_id}/customer-note/read")
def mark_org_admin_booking_customer_note_read(
    booking_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(joinedload(Booking.events), joinedload(Booking.room), joinedload(Booking.table))
        .filter(Booking.id == booking_id, Booking.association_id == admin.org_id)
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")
    mark_booking_customer_note_reviewed(db, booking=booking, admin_id=admin.id)
    db.commit()
    db.refresh(booking)
    return {"booking": serialize_booking(booking, include_events=True)}

@router.post("/bookings/{booking_id}/assignment")
def assign_org_admin_booking(
    booking_id: int,
    body: AssignBookingTableBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.form),
            joinedload(Booking.events),
            joinedload(Booking.submission),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(Booking.id == booking_id, Booking.association_id == admin.org_id)
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")
    resolved_room, resolved_table = resolve_assignment_targets(
        db,
        association_id=admin.org_id,
        room_id=body.room_id,
        table_id=body.table_id,
    )
    validate_booking_assignment(
        db,
        booking=booking,
        room=resolved_room,
        table=resolved_table,
    )
    update_booking_status(
        db,
        booking=booking,
        next_status=booking.status,
        created_by_user_id=admin.id,
        room_id=resolved_room.id if resolved_room is not None else None,
        table_id=resolved_table.id if resolved_table is not None else None,
        notes=booking.notes,
    )
    db.commit()
    db.refresh(booking)
    return {"booking": serialize_booking(booking, include_events=True)}

@router.delete("/bookings/{booking_id}/assignment")
def unassign_org_admin_booking(
    booking_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)
    booking = (
        db.query(Booking)
        .options(
            joinedload(Booking.form),
            joinedload(Booking.events),
            joinedload(Booking.submission),
            joinedload(Booking.room),
            joinedload(Booking.table),
        )
        .filter(Booking.id == booking_id, Booking.association_id == admin.org_id)
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Prenotazione non trovata.")
    update_booking_status(
        db,
        booking=booking,
        next_status=booking.status,
        created_by_user_id=admin.id,
        room_id=None,
        table_id=None,
        notes=booking.notes,
    )
    db.commit()
    db.refresh(booking)
    return {"booking": serialize_booking(booking, include_events=True)}

class CreateManualBookingBody(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=255)
    customer_email: Optional[str] = Field(None, max_length=255)
    customer_phone: Optional[str] = Field(None, max_length=64)
    booking_date: Optional[date] = None
    booking_time: Optional[str] = Field(None, max_length=16)
    party_size: Optional[int] = Field(None, ge=1)
    room_id: Optional[int] = None
    table_id: Optional[int] = None
    status: str = Field(default="confirmed")
    notes: Optional[str] = None

@router.post("/bookings", status_code=201)
def create_org_admin_manual_booking(
    body: CreateManualBookingBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    ensure_forms_module_enabled(admin.organization)

    # Valida che la sala/tavolo appartengano a questa organizzazione se passati
    if body.room_id:
        room = (
            db.query(Room)
            .filter(Room.id == body.room_id, Room.association_id == admin.org_id)
            .first()
        )
        if not room:
            raise HTTPException(status_code=400, detail="Sala non trovata o non autorizzata")

        if body.table_id:
            table = (
                db.query(RoomTable)
                .filter(
                    RoomTable.id == body.table_id,
                    RoomTable.room_id == body.room_id,
                    RoomTable.association_id == admin.org_id,
                )
                .first()
            )
            if not table:
                raise HTTPException(status_code=400, detail="Tavolo non trovato o non autorizzato")
    elif body.table_id:
        raise HTTPException(
            status_code=400,
            detail="Seleziona una sala prima di assegnare un tavolo.",
        )

    now = utcnow_naive()
    booking = Booking(
        association_id=admin.org_id,
        status=body.status,
        customer_name=body.customer_name,
        customer_email=body.customer_email,
        customer_phone=body.customer_phone,
        booking_date=body.booking_date,
        booking_time=body.booking_time,
        party_size=body.party_size,
        room_id=body.room_id,
        table_id=body.table_id,
        notes=body.notes,
        confirmed_at=now if body.status == "confirmed" else None,
        created_at=now,
        updated_at=now
    )
    db.add(booking)
    db.flush()
    check_booking_capacity(db, booking)
    db.commit()
    db.refresh(booking)
    return {"booking": serialize_booking(booking)}
