from __future__ import annotations

from app.time_utils import utcnow_naive
import html
import secrets
from datetime import datetime, timedelta
from typing import Any

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.models import (
    AdminRole,
    AdminUser,
    Booking,
    BookingActionToken,
    BookingEvent,
    BookingStatus,
    OrgAdminNotification,
)
from app.services.booking_formatting import format_booking_date_it
from app.services.bookings import update_booking_status
from app.services.system_email_layout import build_system_email_html
from app.services.email_outbox import build_email_payload, enqueue_email
from app.services.email_sender import build_sender_payload
from app.utils import hash_token

BOOKING_ACTION_CONFIRM = "confirm"
BOOKING_ACTION_CANCEL = "cancel"
BOOKING_ACTION_NOTE = "note"
BOOKING_ACTIONS = {BOOKING_ACTION_CONFIRM, BOOKING_ACTION_CANCEL, BOOKING_ACTION_NOTE}
BOOKING_ACTION_TOKEN_HOURS = 24


def create_booking_action_links(db: Session, *, booking: Booking) -> dict[str, str]:
    base = (settings.FRONTEND_URL or settings.BASE_URL or "").strip().rstrip("/")
    if not base:
        base = ""
    result: dict[str, str] = {}
    expires_at = utcnow_naive() + timedelta(hours=BOOKING_ACTION_TOKEN_HOURS)
    for action in (BOOKING_ACTION_CONFIRM, BOOKING_ACTION_CANCEL, BOOKING_ACTION_NOTE):
        raw_token = secrets.token_urlsafe(16)
        db.add(
            BookingActionToken(
                booking_id=booking.id,
                action=action,
                token_hash=hash_token(raw_token),
                expires_at=expires_at,
            )
        )
        result[action] = f"{base}/b/{raw_token}"
    db.flush()
    return result


def get_booking_action_token(db: Session, *, raw_token: str) -> BookingActionToken:
    normalized = (raw_token or "").strip()
    if not normalized:
        raise HTTPException(status_code=404, detail="Link prenotazione non valido.")
    token = (
        db.query(BookingActionToken)
        .options(
            joinedload(BookingActionToken.booking).joinedload(Booking.organization),
            joinedload(BookingActionToken.booking).joinedload(Booking.form),
            joinedload(BookingActionToken.booking).joinedload(Booking.submission),
        )
        .filter(BookingActionToken.token_hash == hash_token(normalized))
        .first()
    )
    if token is None or token.action not in BOOKING_ACTIONS or token.booking is None:
        raise HTTPException(status_code=404, detail="Link prenotazione non valido.")
    return token


def _lock_and_reload_booking_transition(
    db: Session,
    *,
    raw_token: str,
    booking_id: int,
) -> BookingActionToken:
    """Serialize confirm/cancel for one booking until the caller commits."""

    _lock_transition(db, booking_id)
    return get_booking_action_token(db, raw_token=raw_token)


def _lock_transition(db: Session, booking_id: int):
    bind = db.get_bind()
    dialect_name = str(
        getattr(getattr(bind, "dialect", None), "name", "") or ""
    ).lower()
    if dialect_name == "sqlite":
        # The capability lookup opened a read transaction. End it before taking
        # SQLite's cross-process write reservation, then reload all state.
        db.rollback()
        db.execute(text("BEGIN IMMEDIATE"))
    elif dialect_name == "postgresql":
        db.execute(
            text(
                "SELECT pg_advisory_xact_lock("
                "hashtext('booking_customer_action'), "
                "CAST(:booking_id AS INTEGER))"
            ),
            {"booking_id": int(booking_id)},
        )
    else:
        (
            db.query(Booking.id)
            .filter(Booking.id == int(booking_id))
            .with_for_update()
            .one()
        )

    db.expire_all()


def consume_booking_action_token(
    db: Session,
    *,
    raw_token: str,
    note: str | None = None,
) -> dict[str, Any]:
    normalized_token = (raw_token or "").strip()
    if not normalized_token:
        raise HTTPException(status_code=404, detail="Link prenotazione non valido.")
    request_started_at = utcnow_naive()
    now = request_started_at
    has_note = bool((note or "").strip())
    token = get_booking_action_token(db, raw_token=normalized_token)
    booking = token.booking
    action = token.action

    # Claim the token in the database before producing any side effect. The
    # conditional UPDATE is atomic: concurrent transactions can load the same
    # URL, but only one can transition used_at from NULL and continue. When no
    # note was supplied, a note token is intentionally excluded so validation
    # can fail without consuming it.
    transition_claimed = True
    if action in {BOOKING_ACTION_CONFIRM, BOOKING_ACTION_CANCEL}:
        # Confirm and cancel are separate one-time capabilities: a customer may
        # legitimately confirm and later change their mind via the cancel link.
        # A transaction-scoped booking lock serializes opposing requests. If the
        # sibling was consumed after this request began, this request overlapped
        # the winner: leave its token unused so it can be deliberately retried.
        token = _lock_and_reload_booking_transition(
            db,
            raw_token=normalized_token,
            booking_id=int(booking.id),
        )
        booking = token.booking
        action = token.action
        now = utcnow_naive()
        opposing_action = (
            BOOKING_ACTION_CANCEL
            if action == BOOKING_ACTION_CONFIRM
            else BOOKING_ACTION_CONFIRM
        )
        opposing_used_at = (
            db.query(BookingActionToken.used_at)
            .filter(
                BookingActionToken.booking_id == booking.id,
                BookingActionToken.action == opposing_action,
                BookingActionToken.used_at.isnot(None),
            )
            .order_by(BookingActionToken.used_at.desc())
            .limit(1)
            .scalar()
        )
        transition_claimed = not (
            opposing_used_at is not None
            and opposing_used_at >= request_started_at
        )
        if token.used_at is not None or token.expires_at <= now:
            claimed = 0
        elif transition_claimed:
            claimed = (
                db.query(BookingActionToken)
                .filter(
                    BookingActionToken.id == token.id,
                    BookingActionToken.action == action,
                    BookingActionToken.used_at.is_(None),
                    BookingActionToken.expires_at > now,
                )
                .update(
                    {BookingActionToken.used_at: now},
                    synchronize_session=False,
                )
            )
        else:
            claimed = 0
    else:
        claim_query = db.query(BookingActionToken).filter(
            BookingActionToken.id == token.id,
            BookingActionToken.action == BOOKING_ACTION_NOTE,
            BookingActionToken.used_at.is_(None),
            BookingActionToken.expires_at > now,
        )
        if not has_note:
            claim_query = claim_query.filter(BookingActionToken.id == -1)
        claimed = claim_query.update(
            {BookingActionToken.used_at: now},
            synchronize_session=False,
        )

    db.refresh(token)
    if claimed < 1:
        if token.expires_at <= now:
            reason = "expired"
        elif token.used_at is not None:
            reason = "used"
        elif action == BOOKING_ACTION_NOTE and not has_note:
            raise HTTPException(
                status_code=422,
                detail="Inserisci una nota per la prenotazione.",
            )
        elif action in {BOOKING_ACTION_CONFIRM, BOOKING_ACTION_CANCEL} and not transition_claimed:
            reason = "conflict"
        else:
            # Fail closed if the conditional claim was lost for any other
            # reason; no status/event/notification is allowed in this branch.
            reason = "used"
        return {
            "ok": False,
            "reason": reason,
            "action": action,
            "booking": booking,
        }

    if action == BOOKING_ACTION_NOTE and not has_note:
        # Defensive guard: the UPDATE excludes this state, so reaching it would
        # indicate an unexpected database/ORM inconsistency.
        raise HTTPException(status_code=422, detail="Inserisci una nota per la prenotazione.")

    if action == BOOKING_ACTION_CONFIRM:
        update_booking_status(
            db,
            booking=booking,
            next_status=BookingStatus.CONFIRMED.value,
            room_id=booking.room_id,
            table_id=booking.table_id,
            notes=booking.notes,
            notify_customer=False,
        )
        event_type = "customer_reconfirmed_from_reminder"
        _record_booking_event(db, booking=booking, event_type=event_type, payload={"source": "secure_link"})
        _notify_admins(
            db,
            booking=booking,
            notification_type="booking_customer_confirmed",
            title=f"Prenotazione confermata da {booking.customer_name}",
            body=_booking_admin_body(booking, prefix="Il cliente ha confermato la prenotazione."),
            email_subject=f"Prenotazione confermata da {booking.customer_name}",
        )
    elif action == BOOKING_ACTION_CANCEL:
        _cancel(db, booking, "reminder")
    else:
        submit_booking_customer_note(
            db,
            booking=booking,
            note=note,
            source="secure_link",
            event_type="customer_note_from_reminder",
        )
    db.flush()
    return {"ok": True, "action": action, "booking": booking}


def submit_booking_customer_note(
    db: Session,
    *,
    booking: Booking,
    note: str | None,
    source: str,
    event_type: str = "customer_note_from_reminder",
) -> Booking:
    normalized_note = (note or "").strip()
    if not normalized_note:
        raise HTTPException(status_code=422, detail="Inserisci una nota per la prenotazione.")
    booking.customer_note = normalized_note[:4000]
    booking.customer_note_submitted_at = utcnow_naive()
    booking.customer_note_reviewed_at = None
    _record_booking_event(
        db,
        booking=booking,
        event_type=event_type,
        payload={"source": source, "note": booking.customer_note},
    )
    _notify_admins(
        db,
        booking=booking,
        notification_type="booking_customer_note",
        title=f"Nota su prenotazione da {booking.customer_name}",
        body=_booking_admin_body(booking, prefix=f"Il cliente ha inviato una nota: {booking.customer_note}"),
        email_subject=f"Nota su prenotazione da {booking.customer_name}",
    )
    db.flush()
    return booking


def apply_booking_text_reply(
    db: Session,
    *,
    booking: Booking,
    message_text: str,
) -> dict[str, Any]:
    normalized = _normalize_reply(message_text)
    if normalized not in {"confirm", "cancel"}:
        return {"matched": False}
    # A reply may have been queued while the member cancelled in the portal.
    booking = (
        db.query(Booking).filter_by(id=booking.id, association_id=booking.association_id)
        .with_for_update().populate_existing().one()
    )
    if booking.status == BookingStatus.CANCELLED.value:
        return {"matched": False}
    if normalized == "confirm":
        update_booking_status(
            db,
            booking=booking,
            next_status=BookingStatus.CONFIRMED.value,
            room_id=booking.room_id,
            table_id=booking.table_id,
            notes=booking.notes,
            notify_customer=False,
        )
        event_type = "customer_reconfirmed_from_reply"
        title = f"Prenotazione confermata da {booking.customer_name}"
        prefix = "Il cliente ha risposto SI al reminder WhatsApp."
    else:
        update_booking_status(
            db,
            booking=booking,
            next_status=BookingStatus.CANCELLED.value,
            room_id=booking.room_id,
            table_id=booking.table_id,
            notes=booking.notes,
            notify_customer=False,
        )
        event_type = "customer_cancelled_from_reply"
        title = f"Prenotazione annullata da {booking.customer_name}"
        prefix = "Il cliente ha risposto NO al reminder WhatsApp."
    _record_booking_event(db, booking=booking, event_type=event_type, payload={"source": "whatsapp_reply"})
    _notify_admins(
        db,
        booking=booking,
        notification_type=event_type,
        title=title,
        body=_booking_admin_body(booking, prefix=prefix),
        email_subject=title,
    )
    db.flush()
    return {"matched": True, "action": normalized}


def mark_booking_customer_note_reviewed(
    db: Session,
    *,
    booking: Booking,
    admin_id: int,
) -> Booking:
    booking.customer_note_reviewed_at = utcnow_naive()
    _record_booking_event(
        db,
        booking=booking,
        event_type="customer_note_reviewed",
        payload={"admin_id": admin_id},
        created_by_user_id=admin_id,
    )
    db.flush()
    return booking


def render_booking_action_page(*, token: BookingActionToken, error: str | None = None) -> str:
    booking = token.booking
    action = token.action
    action_label = {
        BOOKING_ACTION_CONFIRM: "Conferma prenotazione",
        BOOKING_ACTION_CANCEL: "Annulla prenotazione",
        BOOKING_ACTION_NOTE: "Modifica o note",
    }.get(action, "Prenotazione")
    used = token.used_at is not None
    expired = token.expires_at <= utcnow_naive()
    disabled = used or expired
    summary = _booking_summary_lines(booking)
    if action == BOOKING_ACTION_NOTE and not disabled:
        form = (
            "<form method='post' class='form'>"
            "<label for='note'>Nota per la segreteria</label>"
            "<textarea id='note' name='note' rows='5' maxlength='4000' required "
            "placeholder='Esempio: arriviamo 15 minuti dopo, siamo in 5 invece che 4...'></textarea>"
            "<button type='submit'>Invia nota</button>"
            "</form>"
        )
    elif used:
        form = "<p class='muted'>Questa risposta e' gia' stata registrata.</p>"
    elif disabled:
        form = "<p class='muted'>Questo link e' scaduto.</p>"
    else:
        form = "<form method='post'><button type='submit'>Conferma azione</button></form>"
    error_html = f"<p class='error'>{html.escape(error)}</p>" if error else ""
    return _page_shell(
        title=action_label,
        body=(
            f"<h1>{html.escape(action_label)}</h1>"
            f"{error_html}"
            f"<div class='summary'>{summary}</div>"
            f"{form}"
        ),
    )


def render_booking_action_auto_submit_page(*, token: BookingActionToken) -> str:
    booking = token.booking
    action_label = {
        BOOKING_ACTION_CONFIRM: "Conferma prenotazione",
        BOOKING_ACTION_CANCEL: "Annulla prenotazione",
    }.get(token.action, "Prenotazione")
    summary = _booking_summary_lines(booking)
    if token.used_at is not None:
        return _page_shell(
            title=action_label,
            body=(
                f"<h1>{html.escape(action_label)}</h1>"
                f"<div class='summary'>{summary}</div>"
                "<p class='muted'>Questa risposta e' gia' stata registrata.</p>"
            ),
        )
    if token.expires_at <= utcnow_naive():
        return _page_shell(
            title=action_label,
            body=(
                f"<h1>{html.escape(action_label)}</h1>"
                f"<div class='summary'>{summary}</div>"
                "<p class='muted'>Questo link e' scaduto.</p>"
            ),
        )
    button_label = "Conferma adesso" if token.action == BOOKING_ACTION_CONFIRM else "Annulla adesso"
    return _page_shell(
        title=action_label,
        body=(
            f"<h1>{html.escape(action_label)}</h1>"
            f"<div class='summary'>{summary}</div>"
            "<p class='muted'>Controlla i dettagli e conferma esplicitamente l'azione.</p>"
            "<form method='post' id='booking-action-form'>"
            f"<button type='submit'>{html.escape(button_label)}</button>"
            "</form>"
        ),
    )


def render_booking_action_result(*, title: str, message: str) -> str:
    return _page_shell(
        title=title,
        body=f"<h1>{html.escape(title)}</h1><p>{html.escape(message)}</p>",
    )


def render_booking_action_missing() -> str:
    return _page_shell(
        title="Link prenotazione non valido",
        body=(
            "<h1>Link prenotazione non valido</h1>"
            "<p>Non siamo riusciti a trovare questa azione. Controlla di aver aperto il link completo ricevuto su WhatsApp.</p>"
        ),
    )


def _record_booking_event(
    db: Session,
    *,
    booking: Booking,
    event_type: str,
    payload: dict[str, Any],
    created_by_user_id: int | None = None,
) -> None:
    db.add(
        BookingEvent(
            booking_id=booking.id,
            event_type=event_type,
            payload_json=payload,
            created_by_user_id=created_by_user_id,
        )
    )


def _notify_admins(
    db: Session,
    *,
    booking: Booking,
    notification_type: str,
    title: str,
    body: str,
    email_subject: str,
) -> None:
    admins = (
        db.query(AdminUser)
        .filter(
            AdminUser.org_id == booking.association_id,
            AdminUser.role == AdminRole.ORG_ADMIN,
            AdminUser.is_active.is_(True),
            AdminUser.deleted_at.is_(None),
        )
        .all()
    )
    href = _booking_admin_href(booking)
    for admin in admins:
        db.add(
            OrgAdminNotification(
                admin_user_id=admin.id,
                org_id=booking.association_id,
                type=notification_type,
                title=title,
                body=body,
                href=href,
                is_read=False,
            )
        )
        if admin.email:
            enqueue_email(
                db,
                email_type=notification_type,
                to_email=admin.email,
                subject=email_subject,
                payload=build_email_payload(
                    text_body=f"{body}\n\nApri prenotazione: {href}",
                    html_body=build_system_email_html(
                        title=title,
                        eyebrow="Aggiornamento prenotazione",
                        organization_name=getattr(booking.organization, "name", "") or "",
                        body=body,
                        preheader=body,
                        cta_url=href,
                        cta_label="Apri prenotazione",
                    ),
                    sender=build_sender_payload(mode="association", association=booking.organization),
                    meta={
                        "booking_id": booking.id,
                        "association_id": booking.association_id,
                        "notification_type": notification_type,
                    },
                ),
                priority=3,
                dedupe_key=f"{notification_type}:{booking.id}:{admin.id}:{utcnow_naive().date().isoformat()}",
            )


def _booking_admin_href(booking: Booking) -> str:
    date_value = booking.booking_date.isoformat() if booking.booking_date else ""
    if date_value:
        return f"/org-admin/prenotazioni?date={date_value}&bookingId={booking.id}"
    return f"/org-admin/prenotazioni?bookingId={booking.id}"


def _booking_admin_body(booking: Booking, *, prefix: str) -> str:
    return f"{prefix} {_booking_summary_text(booking)}"


def _booking_summary_text(booking: Booking) -> str:
    parts = []
    if booking.booking_date:
        parts.append(format_booking_date_it(booking.booking_date))
    if booking.booking_time:
        parts.append(str(booking.booking_time)[:5])
    if booking.party_size:
        parts.append(f"{booking.party_size} persone")
    event_details = str(getattr(booking, "notes", "") or "").split("\n\nNote richiesta:", 1)[0].strip()
    if event_details:
        parts.append(event_details)
    location = " / ".join(
        item
        for item in [
            getattr(getattr(booking, "room", None), "name", None),
            getattr(getattr(booking, "table", None), "label", None) or getattr(getattr(booking, "table", None), "name", None),
        ]
        if item
    )
    if location:
        parts.append(location)
    return " - ".join(parts)


def _booking_summary_lines(booking: Booking) -> str:
    rows = [
        ("Nome", booking.customer_name),
        ("Data", format_booking_date_it(booking.booking_date, fallback="da definire")),
        ("Orario", str(booking.booking_time)[:5] if booking.booking_time else "da definire"),
        ("Persone", str(booking.party_size or "-")),
    ]
    event_details = str(getattr(booking, "notes", "") or "").split("\n\nNote richiesta:", 1)[0].strip()
    if event_details:
        rows.append(("Serata", event_details))
    return "<dl>" + "".join(
        f"<div><dt>{html.escape(label)}</dt><dd>{html.escape(value)}</dd></div>" for label, value in rows
    ) + "</dl>"


def _normalize_reply(value: str) -> str | None:
    normalized = " ".join((value or "").strip().lower().replace("ì", "i").split())
    if normalized in {"si", "s", "ok", "confermo", "conferma", "yes"}:
        return "confirm"
    if normalized in {"no", "n", "annulla", "annullo", "non posso", "cancella"}:
        return "cancel"
    return None


def _page_shell(*, title: str, body: str) -> str:
    return (
        "<!doctype html><html lang='it'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{html.escape(title)}</title>"
        "<style>"
        "body{margin:0;background:#F5F7F7;color:#152224;font-family:Inter,system-ui,-apple-system,Segoe UI,sans-serif}"
        "main{max-width:560px;margin:0 auto;padding:32px 20px 48px}"
        "h1{font-size:28px;line-height:1.1;margin:0 0 20px;font-weight:800}"
        ".summary{border:1px solid #D9E0E2;background:#fff;border-radius:16px;padding:18px;margin:0 0 20px}"
        "dl{margin:0;display:grid;gap:12px}dl div{display:flex;justify-content:space-between;gap:16px}"
        "dt{font-weight:700;color:#52636B}dd{margin:0;text-align:right;font-weight:800}"
        "label{display:block;font-weight:800;margin:0 0 8px}textarea{box-sizing:border-box;width:100%;border:1px solid #D9E0E2;border-radius:14px;padding:14px;font:inherit}"
        "button{margin-top:16px;width:100%;border:0;border-radius:14px;background:#1E3A8A;color:white;padding:14px 18px;font-weight:800;font-size:16px}"
        ".muted{color:#52636B;font-weight:650}.error{border:1px solid #fecaca;background:#fef2f2;color:#991b1b;border-radius:12px;padding:12px}"
        "</style></head><body><main>"
        f"{body}"
        "</main></body></html>"
    )


def _cancel(db, booking, source):
    update_booking_status(
        db,
        booking=booking,
        next_status=BookingStatus.CANCELLED.value,
        room_id=booking.room_id,
        table_id=booking.table_id,
        notes=booking.notes,
        notify_customer=False,
    )
    event_type = "customer_cancelled_from_" + source
    _record_booking_event(db, booking=booking, event_type=event_type, payload={"source": "secure_link" if source == "reminder" else source})
    _notify_admins(
        db,
        booking=booking,
        notification_type="booking_customer_cancelled",
        title=f"Prenotazione annullata da {booking.customer_name}",
        body=_booking_admin_body(booking, prefix="Il cliente ha annullato la prenotazione."),
        email_subject=f"Prenotazione annullata da {booking.customer_name}",
    )


def cancel_member_booking(db, booking_id, member_id, org_id, revision):
    from app.services.bookings import cancellation_reason

    query = db.query(Booking).filter_by(id=booking_id, member_id=member_id, association_id=org_id)
    if not query.with_entities(Booking.id).first():
        raise HTTPException(404, "Prenotazione non trovata.")
    _lock_transition(db, booking_id)
    booking = query.with_for_update().first()
    if not booking:
        raise HTTPException(404, "Prenotazione non trovata.")
    if booking.status == BookingStatus.CANCELLED.value:
        return booking
    reason = cancellation_reason(booking)
    if reason:
        raise HTTPException(409, reason)
    if booking.updated_at.isoformat() != revision:
        raise HTTPException(409, "Prenotazione modificata. Aggiorna la pagina e verifica i dettagli.")
    _cancel(db, booking, "member_area")
    # Don't let a previous reminder reopen the cancelled reservation.
    db.query(BookingActionToken).filter(
        BookingActionToken.booking_id == booking.id,
        BookingActionToken.used_at.is_(None),
        BookingActionToken.action.in_((BOOKING_ACTION_CONFIRM, BOOKING_ACTION_CANCEL)),
    ).update({BookingActionToken.used_at: utcnow_naive()}, synchronize_session=False)
    db.flush()
    return booking
