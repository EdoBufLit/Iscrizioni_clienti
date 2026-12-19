from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.routes.super_admin_shared import _require_super_admin
from app.services.email_outbox import build_email_payload, enqueue_email
from app.services.system_email_layout import build_system_email_html

router = APIRouter()


class TestEmailBody(BaseModel):
    to: EmailStr


@router.post("/test-email")
def test_email(
    request: Request,
    body: TestEmailBody,
    db: Session = Depends(get_db),
):
    """Send a test email to verify SMTP configuration. Super admin only."""
    _require_super_admin(request, db)
    outbox_id = enqueue_email(
        db,
        email_type="test_email",
        to_email=body.to,
        subject="ASSO.N.A.M. — Test Email",
        payload=build_email_payload(
            text_body=(
            "Questa email di test conferma che la configurazione SMTP "
            f"del portale ASSO.N.A.M. funziona correttamente.\n\n"
            f"Server: {settings.BASE_URL}\n"
                f"SMTP Host: {settings.SMTP_HOST or '(missing)'}"
            ),
            html_body=build_system_email_html(
                title="Email di test ricevuta", eyebrow="Configurazione email",
                body="La ricezione di questo messaggio conferma che la configurazione email del portale ASSO.N.A.M. funziona correttamente.",
                cta_url=settings.BASE_URL, cta_label="Apri il portale",
                details=[("SMTP Host", settings.SMTP_HOST or "(missing)")],
            ),
        ),
        priority=9,
    )
    db.commit()
    return {
        "ok": True,
        "status": "queued",
        "outbox_id": outbox_id,
        "smtp_configured": bool(
            settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD
        ),
        "to": body.to,
    }
