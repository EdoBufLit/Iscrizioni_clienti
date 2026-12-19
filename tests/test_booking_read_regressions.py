from datetime import date
from pathlib import Path
from types import SimpleNamespace

from sqlalchemy import event

from app.db import SessionLocal, engine
from app.models import Booking, BookingEvent, Form, FormSubmission, Organization, Room, RoomTable
from app.routes.org_admin import list_org_admin_rooms, org_admin_bookings_agenda_day
from app.services.bookings import agenda_day_payload, agenda_period_summary, agenda_week_payload


def test_retired_uploads_example_contains_no_active_nginx_directives():
    example = Path(__file__).resolve().parents[1] / "ops/nginx/assonam-uploads-static.conf.example"
    assert all(not line.strip() or line.lstrip().startswith("#")
               for line in example.read_text(encoding="utf-8").splitlines())


def test_room_list_counts_without_multiplying_rows(monkeypatch):
    with SessionLocal() as db:
        org = Organization(name="Room counts", slug="room-count-regression", communications_enabled=True)
        other = Organization(name="Other", slug="room-count-other")
        db.add_all([org, other])
        db.flush()
        busy = Room(association_id=org.id, name="Busy")
        empty = Room(association_id=org.id, name="Empty", is_active=False)
        foreign = Room(association_id=other.id, name="Foreign")
        db.add_all([busy, empty, foreign])
        db.flush()
        db.add_all(RoomTable(association_id=org.id, room_id=busy.id, name=str(i)) for i in range(20))
        db.add_all(Booking(association_id=org.id, room_id=busy.id, customer_name="Test",
                           booking_date=date(2026, 10, 17), status="confirmed") for _ in range(1000))
        db.flush()
        monkeypatch.setattr("app.routes.org_admin_bookings._get_current_org_admin",
                            lambda *_: SimpleNamespace(org_id=org.id, organization=org))
        statements = []

        def capture(conn, cursor, statement, params, context, many):
            statements.append((statement, params))

        event.listen(db.connection(), "before_cursor_execute", capture)
        try:
            response = list_org_admin_rooms(None, include_inactive=True, db=db)
        finally:
            event.remove(db.connection(), "before_cursor_execute", capture)

        assert [(r["name"], r["table_count"], r["booking_count"]) for r in response["items"]] == [
            ("Busy", 20, 1000), ("Empty", 0, 0),
        ]
        assert response["total"] == 2
        assert len(statements) == 1
        stmt, params = statements[0]
        assert db.connection().exec_driver_sql(f"select count(*) from ({stmt}) as result", params).scalar_one() == 2
        active = list_org_admin_rooms(None, include_inactive=False, db=db)
        assert [r["name"] for r in active["items"]] == ["Busy"]


def test_agenda_batches_reminder_events():
    day = date(2026, 10, 17)
    with SessionLocal() as db:
        org = Organization(name="Agenda events", slug="agenda-events-regression")
        db.add(org)
        db.flush()
        bookings = [Booking(association_id=org.id, customer_name=str(i), booking_date=day,
                            status="confirmed") for i in range(100)]
        db.add_all(bookings)
        db.flush()
        db.add(BookingEvent(booking_id=bookings[0].id, event_type="customer_reconfirmed_from_reminder"))
        org_id = org.id
        booking_id = bookings[0].id
        db.flush()
        db.expire_all()
        for read in (
            *(lambda limit=n: agenda_day_payload(db, association_id=org_id, agenda_date=day, limit=limit)
              for n in (1, 25, 100)),
            lambda: agenda_week_payload(db, association_id=org_id, agenda_date=day)["days"][5],
        ):
            statements = []

            def capture(conn, cursor, statement, params, context, many):
                statements.append(statement)

            event.listen(db.connection(), "before_cursor_execute", capture)
            try:
                payload = read()
            finally:
                event.remove(db.connection(), "before_cursor_execute", capture)
            first = next(item for item in payload["items"] if item["id"] == booking_id)
            assert first["customer_reminder_response"]["status"] == "confirmed"
            assert sum("FROM booking_events" in stmt for stmt in statements) == 1
            db.expire_all()


def test_agenda_filters_before_count_and_pagination(monkeypatch):
    day = date(2026, 10, 17)
    with SessionLocal() as db:
        org = Organization(name="Agenda queue", slug="agenda-queue-regression", communications_enabled=True)
        other = Organization(name="Other queue", slug="agenda-queue-other")
        db.add_all([org, other])
        db.flush()
        form = Form(association_id=org.id, title="Test", public_slug="agenda-queue-form")
        db.add(form)
        db.flush()
        request = FormSubmission(association_id=org.id, form_id=form.id, status=" New ")
        db.add(request)
        db.flush()
        db.add_all(Booking(association_id=org.id, customer_name=str(i), booking_date=day,
                           booking_time="18:00", status="confirmed") for i in range(100))
        db.add_all([
            Booking(association_id=org.id, customer_name="Linked", booking_date=day, form_id=form.id,
                    submission_id=request.id, booking_time="20:00", status="confirmed"),
            Booking(association_id=other.id, customer_name="Foreign", booking_date=day, status="pending"),
        ])
        db.flush()
        monkeypatch.setattr("app.routes.org_admin_bookings._get_current_org_admin",
                            lambda *_: SimpleNamespace(org_id=org.id, organization=org))

        def page(queue, offset=0):
            return org_admin_bookings_agenda_day(None, day, None, None, 100, offset, db, queue=queue)

        assert page(None)["total"] == 101
        assert page("pending")["total"] == 1
        assert [row["customer_name"] for row in page("pending")["items"]] == ["Linked"]
        assert page("pending", 100)["items"] == []
        assert len(page("managed")["items"]) == page("managed")["total"] == 100
        summary = agenda_period_summary(db, association_id=org.id, date_from=day, date_to=day)["days"][0]
        assert (summary["total"], summary["request_pending"]) == (101, 1)
