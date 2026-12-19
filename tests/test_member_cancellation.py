from datetime import timedelta

from app.db import SessionLocal
from app.models import Booking, BookingEvent, Member, OrgAdminNotification, Room, RoomTable
from app.services.booking_rooms import _active_bookings_by_table
from app.services.booking_customer_actions import create_booking_action_links, consume_booking_action_token
from app.time_utils import utcnow_naive
from tests.test_document_delivery import login, setup


def test_cancel_member_booking(client, setup):
    ids, _, _ = setup
    now = utcnow_naive()
    with SessionLocal() as db:
        member = db.get(Member, ids[0])
        member.card_year = now.year
        rows = [Booking(member_id=ids[i], association_id=db.get(Member, ids[i]).org_id,
                        booking_date=now.date()+timedelta(days=days), booking_time="20:00",
                        customer_name="Anna", party_size=3, status=status)
                for i, days, status in [(0, 1, "confirmed"), (0, -1, "pending"), (0, 1, "seated"),
                                        (1, 1, "confirmed"), (3, 1, "new")]]
        room = Room(association_id=member.org_id, name="Sala")
        db.add(room)
        db.flush()
        table = RoomTable(association_id=member.org_id, room_id=room.id, name="A", capacity=3)
        db.add(table)
        db.flush()
        rows[0].room_id, rows[0].table_id = room.id, table.id
        scope = dict(association_id=member.org_id, room_id=room.id)
        db.add_all(rows)
        db.flush()
        assert len(_active_bookings_by_table(db, **scope)[table.id]) == 1
        table.is_out_of_service = True
        keys = [b.id for b in rows]
        token = create_booking_action_links(db, booking=rows[0])["confirm"].split("/")[-1]
        second_token = create_booking_action_links(db, booking=rows[0])["cancel"].split("/")[-1]
        db.commit()
    login(client, ids[0])
    url = "/api/member/bookings"
    items = {b["id"]: b for b in client.get(url).json()["items"]}
    assert set(items) == set(keys[:3])
    assert not items[keys[0]]["cancel_reason"] and items[keys[1]]["cancel_reason"]

    def cancel(index, revision=None):
        return client.post(f"{url}/{keys[index]}/cancel", json={
            "confirm":True, "revision":revision or items.get(keys[index], {}).get("revision","")})

    assert cancel(0, "stale").status_code == 409
    for index in [1, 2]:
        assert cancel(index).status_code == 409
    for index in [3, 4]:
        assert cancel(index).status_code == 404
    for _ in range(2):
        assert cancel(0).json()["booking"]["status"] == "cancelled"
    with SessionLocal() as db:
        assert _active_bookings_by_table(db, **scope) == {}
        assert not consume_booking_action_token(db, raw_token=token)["ok"]
        assert not consume_booking_action_token(db, raw_token=second_token)["ok"]
        assert db.query(BookingEvent).filter_by(booking_id=keys[0], event_type="customer_cancelled_from_member_area").count() == 1
        assert db.query(OrgAdminNotification).filter_by(type="booking_customer_cancelled").count() == 1
