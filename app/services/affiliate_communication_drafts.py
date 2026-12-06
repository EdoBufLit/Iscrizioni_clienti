"""Private drafts for central communications, independent of delivery."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.models import AffiliateCommunicationDraft
from app.services.communication_content import (
    CommunicationDocument, decode_communication_body, document_payload, encode_communication_body,
)


def serialize_draft(item: AffiliateCommunicationDraft, *, summary: bool = False) -> dict:
    body, document = decode_communication_body(item.body)
    common = {
        "id": item.id,
        "subject": item.subject,
        "updated_at": item.updated_at.isoformat() + "Z",
        "revision": item.revision,
    }
    if summary:
        return {**common, "excerpt": " ".join(body.split())[:180]}
    return {
        **common,
        "body": body,
        "audience": item.audience,
        "organization_ids": item.organization_ids,
        **({"document": document_payload(document)} if document else {}),
    }


def find_draft(
    db: Session, *, draft_id: str, owner_admin_id: int, lock: bool = False,
) -> AffiliateCommunicationDraft | None:
    query = db.query(AffiliateCommunicationDraft).filter_by(id=draft_id, owner_admin_id=owner_admin_id)
    if lock:
        query = query.with_for_update()
    return query.one_or_none()


def missing_draft() -> HTTPException:
    return HTTPException(404, "Bozza non trovata.")


def changed_draft() -> HTTPException:
    return HTTPException(409, "La bozza è stata modificata. Riaprila per vedere la versione più recente.")


def check_draft_revision(draft: AffiliateCommunicationDraft | None, revision: int) -> AffiliateCommunicationDraft:
    if draft is None:
        raise missing_draft()
    if draft.revision != revision:
        raise changed_draft()
    return draft


def save_draft(
    db: Session, *, draft_id: str, owner_admin_id: int, subject: str, body: str,
    audience: str, organization_ids: list[int], document: CommunicationDocument | None,
    revision: int | None,
) -> AffiliateCommunicationDraft:
    values = {
        "subject": subject,
        "body": encode_communication_body(body, document),
        "audience": audience,
        "organization_ids": organization_ids,
    }

    def same_save(item: AffiliateCommunicationDraft) -> bool:
        matching_revisions = (1,) if revision is None else (revision, revision + 1)
        return item.revision in matching_revisions and all(getattr(item, key) == value for key, value in values.items())

    item = find_draft(db, draft_id=draft_id, owner_admin_id=owner_admin_id, lock=True)
    if item is None:
        if revision is not None:
            raise missing_draft()
        item = AffiliateCommunicationDraft(id=draft_id, owner_admin_id=owner_admin_id, **values)
        db.add(item)
    else:
        if same_save(item):
            return item
        if item.revision != revision:
            raise changed_draft()
        for key, value in values.items():
            setattr(item, key, value)

    try:
        db.commit()
    except (IntegrityError, StaleDataError):
        db.rollback()
        latest = find_draft(db, draft_id=draft_id, owner_admin_id=owner_admin_id)
        if latest is not None:
            if same_save(latest):
                return latest
            raise changed_draft()
        if revision is not None or db.get(AffiliateCommunicationDraft, draft_id) is not None:
            raise missing_draft()
        raise
    return item


def delete_draft(db: Session, *, draft_id: str, owner_admin_id: int, revision: int) -> None:
    item = find_draft(db, draft_id=draft_id, owner_admin_id=owner_admin_id, lock=True)
    db.delete(check_draft_revision(item, revision))
    try:
        db.commit()
    except StaleDataError as exc:
        db.rollback()
        raise changed_draft() from exc
