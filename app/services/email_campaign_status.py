from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models import EmailCampaign, EmailCampaignRecipient

CAMPAIGN_STATUS_DRAFT = "draft"
CAMPAIGN_STATUS_SCHEDULED = "scheduled"
CAMPAIGN_STATUS_SENDING = "sending"
CAMPAIGN_STATUS_SENT = "sent"
CAMPAIGN_STATUS_FAILED = "failed"
CAMPAIGN_STATUS_PARTIAL_FAILED = "partial_failed"

RECIPIENT_STATUS_QUEUED = "queued"
RECIPIENT_STATUS_PROCESSING = "processing"
RECIPIENT_STATUS_SENT = "sent"
RECIPIENT_STATUS_FAILED = "failed"


def _normalize_text(value: str | None) -> str | None:
    cleaned = str(value or "").strip()
    return cleaned or None

CAMPAIGN_STATUS_DRAFT = "draft"

CAMPAIGN_STATUS_SCHEDULED = "scheduled"

CAMPAIGN_STATUS_SENDING = "sending"

CAMPAIGN_STATUS_SENT = "sent"

CAMPAIGN_STATUS_FAILED = "failed"

CAMPAIGN_STATUS_PARTIAL_FAILED = "partial_failed"

RECIPIENT_STATUS_QUEUED = "queued"

RECIPIENT_STATUS_PROCESSING = "processing"

RECIPIENT_STATUS_SENT = "sent"

RECIPIENT_STATUS_FAILED = "failed"

def refresh_campaign_status(db: Session, campaign_id: int) -> str | None:
    campaign = db.query(EmailCampaign).filter(EmailCampaign.id == campaign_id).first()
    if campaign is None:
        return None

    recipients = (
        db.query(EmailCampaignRecipient)
        .filter(EmailCampaignRecipient.campaign_id == campaign_id)
        .all()
    )
    if not recipients:
        campaign.status = CAMPAIGN_STATUS_DRAFT
        db.flush()
        return campaign.status

    statuses = {(recipient.delivery_status or "").strip().lower() for recipient in recipients}
    statuses.discard("")
    if statuses == {RECIPIENT_STATUS_SENT}:
        campaign.status = CAMPAIGN_STATUS_SENT
    elif statuses and statuses.issubset({RECIPIENT_STATUS_FAILED}):
        campaign.status = CAMPAIGN_STATUS_FAILED
    elif RECIPIENT_STATUS_FAILED in statuses and RECIPIENT_STATUS_SENT in statuses:
        campaign.status = CAMPAIGN_STATUS_PARTIAL_FAILED
    else:
        campaign.status = CAMPAIGN_STATUS_SENDING
    db.flush()
    return campaign.status

def mark_campaign_recipient_sent(
    db: Session,
    *,
    recipient_id: int,
    provider_message_id: str | None,
    sent_at: datetime,
) -> None:
    recipient = (
        db.query(EmailCampaignRecipient)
        .filter(EmailCampaignRecipient.id == recipient_id)
        .first()
    )
    if recipient is None:
        return
    recipient.delivery_status = RECIPIENT_STATUS_SENT
    recipient.provider_message_id = provider_message_id
    recipient.error_message = None
    recipient.sent_at = sent_at
    db.flush()
    refresh_campaign_status(db, recipient.campaign_id)

def mark_campaign_recipient_processing(
    db: Session,
    *,
    recipient_id: int,
) -> None:
    recipient = (
        db.query(EmailCampaignRecipient)
        .filter(EmailCampaignRecipient.id == recipient_id)
        .first()
    )
    if recipient is None:
        return
    recipient.delivery_status = RECIPIENT_STATUS_PROCESSING
    recipient.error_message = None
    db.flush()
    refresh_campaign_status(db, recipient.campaign_id)

def mark_campaign_recipient_failed(
    db: Session,
    *,
    recipient_id: int,
    error_message: str,
) -> None:
    recipient = (
        db.query(EmailCampaignRecipient)
        .filter(EmailCampaignRecipient.id == recipient_id)
        .first()
    )
    if recipient is None:
        return
    recipient.delivery_status = RECIPIENT_STATUS_FAILED
    recipient.error_message = _normalize_text(error_message) or "smtp_delivery_failed"
    db.flush()
    refresh_campaign_status(db, recipient.campaign_id)
