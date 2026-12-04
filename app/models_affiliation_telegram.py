from __future__ import annotations

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text

from app.db import Base


class AffiliationTelegramNotification(Base):
    __tablename__ = "affiliation_telegram_outbox"

    event_id = Column(
        Integer, ForeignKey("affiliation_events.id", ondelete="CASCADE"), primary_key=True
    )
    message_text = Column(Text, nullable=True)
    attempts = Column(Integer, nullable=False, default=0, server_default="0")
    available_at = Column(DateTime(timezone=True), nullable=True, index=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    provider_message_id = Column(String(64), nullable=True)
