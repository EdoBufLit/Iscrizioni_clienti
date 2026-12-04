from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal
from app.models_affiliation_telegram import AffiliationTelegramNotification
from app.services.email_outbox import compute_backoff, utcnow_aware
from app.services.telegram_notifications import send_telegram_message

logger = logging.getLogger(__name__)

_DELIVERY_LEASE = timedelta(minutes=2)
_DELIVERY_BATCH_SIZE = 3


@dataclass(frozen=True)
class _Delivery:
    event_id: int
    message_text: str
    attempt: int


def enqueue_affiliation_telegram_notification(
    db: Session,
    *,
    event_id: int,
    application_id: int,
    organization_name: str | None,
    payment_label: str,
    review_url: str,
) -> None:
    """Queue one Telegram message per submission event in the caller's transaction."""
    name = " ".join((organization_name or "").split())[:500] or "Associazione"
    message = (
        f"Nuova richiesta di affiliazione · AFF-{application_id:06d}\n\n"
        f"Associazione: {name}\n"
        f"Pagamento: {payment_label}\n\n"
        f"Apri Affiliazioni: {review_url}"
    )
    insert = sqlite_insert if db.get_bind().dialect.name == "sqlite" else postgresql_insert
    db.execute(
        insert(AffiliationTelegramNotification)
        .values(event_id=event_id, message_text=message, available_at=utcnow_aware())
        .on_conflict_do_nothing(index_elements=["event_id"])
    )


def _claim_next() -> _Delivery | None:
    now = utcnow_aware()
    outbox = AffiliationTelegramNotification
    with SessionLocal() as db:
        row = (
            db.query(outbox.event_id, outbox.message_text, outbox.attempts)
            .filter(outbox.available_at <= now)
            .order_by(outbox.available_at, outbox.event_id)
            .first()
        )
        if row is None:
            return None

        updated = db.execute(
            update(outbox)
            .where(
                outbox.event_id == row.event_id,
                outbox.attempts == row.attempts,
                outbox.available_at <= now,
            )
            .values(available_at=now + _DELIVERY_LEASE, attempts=outbox.attempts + 1)
            .execution_options(synchronize_session=False)
        )
        if updated.rowcount != 1:
            return None

        db.commit()
        return _Delivery(row.event_id, row.message_text, row.attempts + 1)


def _finish_delivery(
    delivery: _Delivery, provider_message_id: str | None
) -> None:
    outbox = AffiliationTelegramNotification
    with SessionLocal() as db:
        values = (
            {
                "provider_message_id": provider_message_id,
                "sent_at": utcnow_aware(),
                "available_at": None,
                "message_text": None,
            }
            if provider_message_id
            else {"available_at": compute_backoff(delivery.attempt)}
        )
        db.execute(
            update(outbox)
            .where(
                outbox.event_id == delivery.event_id,
                outbox.attempts == delivery.attempt,
            )
            .values(**values)
            .execution_options(synchronize_session=False)
        )
        db.commit()


def process_affiliation_telegram_once() -> dict[str, int]:
    stats = {"sent": 0, "retry_scheduled": 0}
    if not ((settings.TG_BOT_TOKEN or "").strip() and (settings.TG_CHAT_ID or "").strip()):
        return stats

    for _ in range(_DELIVERY_BATCH_SIZE):
        delivery = _claim_next()
        if delivery is None:
            break
        try:
            provider_message_id = send_telegram_message(delivery.message_text)
        except Exception as exc:
            logger.warning(
                "affiliation_telegram_delivery_failed event_id=%s attempt=%s error_type=%s",
                delivery.event_id,
                delivery.attempt,
                type(exc).__name__,
            )
            provider_message_id = None
        _finish_delivery(delivery, provider_message_id)
        stats["sent" if provider_message_id else "retry_scheduled"] += 1
    return stats
