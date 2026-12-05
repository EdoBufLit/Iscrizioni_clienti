from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Iterable, Literal

from fastapi import Request
from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    AdminRole,
    AdminUser,
    AccountingDocument,
    OrgAdminNotification,
    OrgAdminNotificationType,
    Organization,
    OrganizationSharedDocument,
    Member,
    MemberDocument,
)
from app.services.email_outbox import build_email_payload, enqueue_email
from app.services.system_email_layout import build_system_email_html

logger = logging.getLogger(__name__)


def _resolve_frontend_base_url(request: Request | None = None) -> str:
    configured = (settings.FRONTEND_URL or "").strip().rstrip("/")
    if configured:
        return configured
    if request is not None:
        return str(request.base_url).rstrip("/")
    fallback = (settings.BASE_URL or "").strip().rstrip("/")
    return fallback


def _list_active_org_admins(db: Session, org_id: int) -> list[AdminUser]:
    return (
        db.query(AdminUser)
        .join(Organization, Organization.id == AdminUser.org_id)
        .filter(
            AdminUser.org_id == org_id,
            AdminUser.role == AdminRole.ORG_ADMIN,
            AdminUser.is_active.is_(True),
            AdminUser.deleted_at.is_(None),
            Organization.is_active.is_(True),
            Organization.deleted_at.is_(None),
        )
        .order_by(AdminUser.id.asc())
        .all()
    )


def _unique_org_admin_recipient_emails(admins: Iterable[AdminUser]) -> list[tuple[AdminUser, str]]:
    recipients: list[tuple[AdminUser, str]] = []
    seen: set[str] = set()
    for admin in admins:
        normalized_email = (admin.email or "").strip().lower()
        if not normalized_email or normalized_email in seen:
            continue
        seen.add(normalized_email)
        recipients.append((admin, normalized_email))
    return recipients


def _create_notification_rows(
    db: Session,
    *,
    admins: Iterable[AdminUser],
    org_id: int,
    notification_type: OrgAdminNotificationType,
    title: str,
    body: str,
    href: str,
) -> int:
    created = 0
    for admin in admins:
        db.add(
            OrgAdminNotification(
                admin_user_id=admin.id,
                org_id=org_id,
                type=notification_type.value,
                title=title,
                body=body,
                href=href,
                is_read=False,
            )
        )
        created += 1
    return created


def _build_email_html(
    *,
    heading: str,
    title: str,
    body: str,
    cta_url: str,
    cta_label: str,
    organization_name: str,
) -> str:
    return build_system_email_html(
        title=title,
        eyebrow=heading,
        body=body,
        preheader=body,
        organization_name=organization_name,
        cta_url=cta_url,
        cta_label=cta_label,
    )


def notify_org_admins_about_capacity(
    db: Session,
    *,
    org_id: int,
    organization_name: str,
    source: Literal["attendance", "bookings"],
    day: date,
    people: int,
    capacity: int,
) -> bool:
    admins = _list_active_org_admins(db, org_id)
    if not admins:
        return False

    remaining = capacity - people
    section = "Presenze" if source == "attendance" else "Prenotazioni"
    href = (
        "/org-admin/presenze"
        if source == "attendance"
        else f"/org-admin/prenotazioni?section=agenda&date={day.isoformat()}"
    )
    if remaining > 0:
        notification_type = OrgAdminNotificationType.CAPACITY_WARNING
        title = "Capienza quasi esaurita"
        detail = (
            "Rimane 1 posto disponibile."
            if remaining == 1
            else f"Rimangono {remaining} posti disponibili."
        )
    else:
        notification_type = OrgAdminNotificationType.CAPACITY_REACHED
        title = "Capienza esaurita"
        if remaining == 0:
            detail = "Il limite è stato raggiunto."
        else:
            excess = -remaining
            unit = "posto" if excess == 1 else "posti"
            detail = f"Il limite è superato di {excess} {unit}."

    title = f"{title} · {section}"
    body = f"Per il {day:%d/%m/%Y} il conteggio è di {people} su {capacity}. {detail}"
    _create_notification_rows(
        db,
        admins=admins,
        org_id=org_id,
        notification_type=notification_type,
        title=title,
        body=body,
        href=href,
    )
    cta_url = f"{_resolve_frontend_base_url()}{href}"
    html_body = _build_email_html(
        heading="Capienza del locale",
        title=title,
        body=body,
        cta_url=cta_url,
        cta_label=f"Apri {section}",
        organization_name=organization_name,
    )
    for admin, email in _unique_org_admin_recipient_emails(admins):
        enqueue_email(
            db,
            email_type=notification_type.value,
            to_email=email,
            subject=f"{title} · {organization_name}",
            payload=build_email_payload(
                text_body=f"{title}\n\n{body}\n\nApri {section} {cta_url}",
                html_body=html_body,
                meta={"admin_id": admin.id, "org_id": org_id, "href": href},
            ),
            priority=2,
            dedupe_key=f"{notification_type.value}:{org_id}:{source}:{day.isoformat()}:{admin.id}",
        )
    return True


def notify_org_admins_about_member_document(
    db: Session,
    *,
    member: Member,
    document: MemberDocument,
) -> int:
    """Add a bell alert in the document writer's transaction, without email.

    Writers call this only for a newly persisted version. Identical retries
    return the existing document and never create another notification.
    """
    admins = _list_active_org_admins(db, member.org_id)
    name = " ".join(part for part in (member.first_name, member.last_name) if part).strip() or "Un socio"
    label = {"identity": "il documento di identità", "fiscal_code": "il codice fiscale"}.get(document.doc_type, "un documento")
    return _create_notification_rows(
        db,
        admins=admins,
        org_id=member.org_id,
        notification_type=OrgAdminNotificationType.MEMBER_DOCUMENT,
        title="Documento socio da verificare",
        body=f"{name} ha inviato {label}. Apri il profilo per verificarlo.",
        href=f"/org-admin/soci/{member.id}?tab=documents",
    )


def notify_org_admins_about_shared_document(
    db: Session,
    *,
    organization: Organization,
    document: OrganizationSharedDocument,
    request: Request,
) -> dict[str, int]:
    admins = _list_active_org_admins(db, organization.id)
    recipient_emails = _unique_org_admin_recipient_emails(admins)
    href = (
        "/org-admin/contabilita"
        if document.kind == "accounting"
        else "/org-admin/documenti"
    )
    frontend_base_url = _resolve_frontend_base_url(request)
    cta_url = f"{frontend_base_url}{href}"
    is_accounting = document.kind == "accounting"
    title = (
        "Nuovo documento contabile disponibile"
        if is_accounting
        else "Nuovo documento disponibile"
    )
    body = (
        f"Il Super Admin ha caricato il documento \"{document.title}\" nella sezione Contabilità."
        if is_accounting
        else f"Il Super Admin ha caricato il documento \"{document.title}\" nella sezione Documenti."
    )
    notification_type = (
        OrgAdminNotificationType.DOCUMENT_ACCOUNTING
        if is_accounting
        else OrgAdminNotificationType.DOCUMENT_GENERAL
    )

    notifications_created = _create_notification_rows(
        db,
        admins=admins,
        org_id=organization.id,
        notification_type=notification_type,
        title=title,
        body=body,
        href=href,
    )

    emails_queued = 0
    subject = (
        f"Nuovo documento contabile per {organization.name}"
        if is_accounting
        else f"Nuovo documento per {organization.name}"
    )
    heading = "Nuovo documento contabile" if is_accounting else "Nuovo documento"
    html_body = _build_email_html(
        heading=heading,
        title=document.title,
        body=body,
        cta_url=cta_url,
        cta_label="Apri Contabilità" if is_accounting else "Apri Documenti",
        organization_name=organization.name,
    )
    text_body = f"{title}\n\n{body}\n\nApri la dashboard: {cta_url}"

    for admin, email in recipient_emails:
        enqueue_email(
            db,
            email_type=notification_type.value,
            to_email=email,
            subject=subject,
            payload=build_email_payload(
                text_body=text_body,
                html_body=html_body,
                meta={
                    "admin_id": admin.id,
                    "org_id": organization.id,
                    "document_id": document.id,
                    "href": href,
                },
            ),
            priority=3,
            dedupe_key=f"{notification_type.value}:{document.id}:{admin.id}",
        )
        emails_queued += 1

    logger.info(
        "org_admin_document_alerts_queued org_id=%s document_id=%s type=%s admin_ids=%s recipient_emails=%s notifications=%s emails=%s",
        organization.id,
        document.id,
        notification_type.value,
        [admin.id for admin in admins],
        [email for _, email in recipient_emails],
        notifications_created,
        emails_queued,
    )

    return {
        "notifications_created": notifications_created,
        "emails_queued": emails_queued,
    }


def notify_org_admins_about_accounting_document(
    db: Session,
    *,
    organization: Organization,
    document: AccountingDocument,
    request: Request,
) -> dict[str, int]:
    admins = _list_active_org_admins(db, organization.id)
    recipient_emails = _unique_org_admin_recipient_emails(admins)
    href = "/org-admin/contabilita"
    frontend_base_url = _resolve_frontend_base_url(request)
    cta_url = f"{frontend_base_url}{href}"
    title = "Nuovo documento contabile disponibile"
    body = (
        f'Il Super Admin ha caricato il documento "{document.title}" nella sezione Contabilità.'
    )
    notification_type = OrgAdminNotificationType.DOCUMENT_ACCOUNTING

    notifications_created = _create_notification_rows(
        db,
        admins=admins,
        org_id=organization.id,
        notification_type=notification_type,
        title=title,
        body=body,
        href=href,
    )

    subject = f"Nuovo documento contabile per {organization.name}"
    html_body = _build_email_html(
        heading="Nuovo documento contabile",
        title=document.title,
        body=body,
        cta_url=cta_url,
        cta_label="Apri Contabilità",
        organization_name=organization.name,
    )
    text_body = f"{title}\n\n{body}\n\nApri la dashboard: {cta_url}"

    emails_queued = 0
    for admin, email in recipient_emails:
        enqueue_email(
            db,
            email_type=notification_type.value,
            to_email=email,
            subject=subject,
            payload=build_email_payload(
                text_body=text_body,
                html_body=html_body,
                meta={
                    "admin_id": admin.id,
                    "org_id": organization.id,
                    "document_id": document.id,
                    "href": href,
                },
            ),
            priority=3,
            dedupe_key=f"{notification_type.value}:accounting:{document.id}:{admin.id}",
        )
        emails_queued += 1

    logger.info(
        "org_admin_accounting_alerts_queued org_id=%s document_id=%s admin_ids=%s recipient_emails=%s notifications=%s emails=%s",
        organization.id,
        document.id,
        [admin.id for admin in admins],
        [email for _, email in recipient_emails],
        notifications_created,
        emails_queued,
    )

    return {
        "notifications_created": notifications_created,
        "emails_queued": emails_queued,
    }


def notify_org_admins_low_cards(
    db: Session,
    *,
    organization: Organization,
    remaining: int,
    now: datetime,
    request: Request | None = None,
) -> dict[str, int]:
    admins = _list_active_org_admins(db, organization.id)
    recipient_emails = _unique_org_admin_recipient_emails(admins)
    href = "/org-admin/tessere"
    frontend_base_url = _resolve_frontend_base_url(request)
    cta_url = f"{frontend_base_url}{href}" if frontend_base_url else href
    title = "Tessere in esaurimento"
    body = (
        f"L'associazione {organization.name} ha solo {remaining} tessere disponibili. "
        "Controlla subito la sezione Tessere."
    )

    notifications_created = _create_notification_rows(
        db,
        admins=admins,
        org_id=organization.id,
        notification_type=OrgAdminNotificationType.LOW_CARDS,
        title=title,
        body=body,
        href=href,
    )

    html_body = build_system_email_html(
        eyebrow="Disponibilità tessere",
        title=title,
        body=(
            "La disponibilità della tua associazione è sotto soglia. "
            "Controlla le scorte e richiedi nuove tessere dalla sezione Tessere "
            "per continuare le iscrizioni."
        ),
        preheader=f"Restano {remaining} tessere per {organization.name}. Controlla le scorte nell'area riservata.",
        metric_value=str(remaining),
        metric_label="Tessere disponibili",
        cta_url=cta_url,
        cta_label="Apri tessere",
        organization_name=organization.name,
    )
    text_body = f"{title}\n\n{body}\n\nApri la dashboard: {cta_url}"

    emails_queued = 0
    alert_marker = now.isoformat()
    for admin, email in recipient_emails:
        enqueue_email(
            db,
            email_type=OrgAdminNotificationType.LOW_CARDS.value,
            to_email=email,
            subject=f"Tessere in esaurimento per {organization.name}",
            payload=build_email_payload(
                text_body=text_body,
                html_body=html_body,
                meta={
                    "admin_id": admin.id,
                    "org_id": organization.id,
                    "remaining": remaining,
                    "href": href,
                },
            ),
            priority=2,
            dedupe_key=f"low_cards:{organization.id}:{admin.id}:{alert_marker}",
        )
        emails_queued += 1

    logger.info(
        "org_admin_low_cards_alerts_queued org_id=%s remaining=%s admin_ids=%s recipient_emails=%s notifications=%s emails=%s",
        organization.id,
        remaining,
        [admin.id for admin in admins],
        [email for _, email in recipient_emails],
        notifications_created,
        emails_queued,
    )

    return {
        "notifications_created": notifications_created,
        "emails_queued": emails_queued,
    }
