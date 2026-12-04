import uuid
from datetime import timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.models import AffiliationApplication, AffiliationEvent
from app.models_affiliation_telegram import AffiliationTelegramNotification
from app.services import affiliation_telegram


@pytest.fixture
def telegram_db(monkeypatch):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(
        engine,
        tables=[
            AffiliationApplication.__table__,
            AffiliationEvent.__table__,
            AffiliationTelegramNotification.__table__,
        ],
    )
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(affiliation_telegram, "SessionLocal", sessions)
    monkeypatch.setattr(affiliation_telegram.settings, "TG_BOT_TOKEN", "test-token")
    monkeypatch.setattr(affiliation_telegram.settings, "TG_CHAT_ID", "test-chat")
    yield sessions
    engine.dispose()


def _queue_submission(db, application, *, payment_label):
    event = AffiliationEvent(
        application_id=application.id,
        event_type="application_submitted",
        actor_type="public",
    )
    db.add(event)
    db.flush()
    _enqueue_notification(db, event, application, payment_label)
    return event


def _enqueue_notification(db, event, application, payment_label):
    affiliation_telegram.enqueue_affiliation_telegram_notification(
        db,
        event_id=event.id,
        application_id=application.id,
        organization_name="Associazione Prova",
        payment_label=payment_label,
        review_url=f"https://assonam.example/super-admin/affiliazioni?applicationId={application.id}",
    )


def test_telegram_queues_with_the_request_transaction_and_dedupes_by_event(telegram_db):
    with telegram_db() as db:
        application = AffiliationApplication(public_token=uuid.uuid4().hex)
        db.add(application)
        db.flush()
        _queue_submission(db, application, payment_label="Non confermato")
        db.rollback()
        assert db.query(AffiliationTelegramNotification).count() == 0

        application = AffiliationApplication(public_token=uuid.uuid4().hex)
        db.add(application)
        db.flush()
        original_event = _queue_submission(db, application, payment_label="Non confermato")
        _enqueue_notification(db, original_event, application, "Confermato")
        _queue_submission(db, application, payment_label="Confermato")
        db.commit()

        queued = db.query(AffiliationTelegramNotification).order_by(
            AffiliationTelegramNotification.event_id
        ).all()
        assert len(queued) == 2
        assert "Pagamento: Non confermato" in queued[0].message_text
        assert "Pagamento: Confermato" in queued[1].message_text
        assert f"AFF-{application.id:06d}" in queued[0].message_text
        assert f"?applicationId={application.id}" in queued[0].message_text


def test_telegram_retries_failed_send_and_leaves_sent_messages_alone(telegram_db, monkeypatch):
    with telegram_db() as db:
        application = AffiliationApplication(public_token=uuid.uuid4().hex)
        db.add(application)
        db.flush()
        event_id = _queue_submission(db, application, payment_label="Non confermato").id
        db.commit()

    sent_messages = []

    def fake_send(message):
        sent_messages.append(message)
        if len(sent_messages) == 1:
            raise TimeoutError("temporary error")
        return "123"

    monkeypatch.setattr(affiliation_telegram, "send_telegram_message", fake_send)

    assert affiliation_telegram.process_affiliation_telegram_once() == {
        "sent": 0, "retry_scheduled": 1
    }
    assert affiliation_telegram.process_affiliation_telegram_once() == {
        "sent": 0, "retry_scheduled": 0
    }
    with telegram_db() as db:
        queued = db.get(AffiliationTelegramNotification, event_id)
        assert queued.attempts == 1
        assert queued.sent_at is None
        queued.available_at = affiliation_telegram.utcnow_aware() - timedelta(seconds=1)
        db.commit()

    assert affiliation_telegram.process_affiliation_telegram_once() == {
        "sent": 1, "retry_scheduled": 0
    }
    assert affiliation_telegram.process_affiliation_telegram_once() == {
        "sent": 0, "retry_scheduled": 0
    }
    assert len(sent_messages) == 2
    assert sent_messages[0] == sent_messages[1]
    with telegram_db() as db:
        queued = db.get(AffiliationTelegramNotification, event_id)
        assert queued.attempts == 2
        assert queued.sent_at is not None
        assert queued.available_at is None
        assert queued.message_text is None
        assert queued.provider_message_id == "123"
