"""Delivery is separate from generation. No copies, public URLs or bundles."""
from hashlib import file_digest, sha256

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import aliased, defer

from app.config import settings
from app.models import AdminUser, Member, MemberNotification
from app.models_modulistica import Document, Job, Publication as P, PublicationBatch, Subject, Version
from app.services.email_outbox import build_email_payload, enqueue_email
from app.services.email_sender import build_sender_payload
from app.services.org_admin_sessions import org_admin_access_conditions
from app.time_utils import utcnow_naive
from . import storage
from .scope import organization, record


def stamp(value):
    return value.isoformat() + "Z" if value else None


def summary(p):
    return dict(id=p.id, required=p.required, **{
        key: stamp(getattr(p, key)) for key in (
            "published_at", "viewed_at", "downloaded_at", "confirmed_at",
            "revoked_at", "notified_at", "emailed_at")
    })


def recipients(db, org_id):
    # A group template remains collective even if only one person was selected.
    other = aliased(Subject)
    return (db.query(Document, Member)
            .options(defer(Document.snapshot))
            .join(Version, Version.id == Document.version_id)
            .join(Subject, Subject.document_id == Document.id)
            .join(Member, Member.id == Subject.member_id)
            .filter(Document.org_id == org_id, Document.storage_key.isnot(None),
                    Document.archived.is_(False), Version.spec["subject"].as_string() == "member",
                    Subject.position == 0, Member.org_id == org_id,
                    Member.deleted_at.is_(None), Member.purged_at.is_(None),
                    ~db.query(other).filter(other.document_id == Document.id, other.position > 0).exists()))


def latest(db, doc):
    return (db.query(P).filter_by(document_id=doc.id, org_id=doc.org_id)
            .order_by(P.id.desc()).with_for_update().first())


def fingerprint(doc):
    try:
        with storage.path(doc.org_id, doc.storage_key).open("rb") as source:
            return file_digest(source, "sha256").hexdigest()
    except OSError:
        raise HTTPException(404, "PDF non disponibile")


def publish(db, admin, doc, member, required):
    p = P(org_id=admin.org_id, member_id=member.id, document_id=doc.id,
          version_id=doc.version_id, digest=fingerprint(doc), required=required)
    db.add(p)
    db.flush()
    record(db, admin, "document.publish", doc.id, publication_id=p.id, required=required)
    return p


def revoke_active(db, admin, doc):
    p = latest(db, doc)
    if p and not p.revoked_at:
        p.revoked_at = utcnow_naive()
        record(db, admin, "document.revoke", doc.id, publication_id=p.id)
    return p


def notify(db, admin, member, p, email):
    field = "emailed_at" if email else "notified_at"
    now = utcnow_naive()
    previous = getattr(p, field)
    if previous and (now - previous).total_seconds() < 60:
        raise HTTPException(409, "Invio già richiesto. Attendi un minuto.")
    href = "/dashboard/documenti?publication=" + str(p.id)
    title = "Documento disponibile nell’area socio"
    body = "Accedi con la tessera dell’associazione e apri I miei documenti."
    if p.required and not p.confirmed_at:
        body += " È richiesta la presa visione."
    key = f"publication:{p.id}:{field}:{now.isoformat()}"
    if email:
        if not (member.email or "").strip():
            raise HTTPException(409, "Indirizzo email non disponibile")
        base = (settings.FRONTEND_URL or settings.BASE_URL).rstrip("/")
        org = organization(db, admin.org_id)
        enqueue_email(db, "member_document_available", member.email, title,
                      build_email_payload(text_body=f"{org.name}\n{body}\n{base}{href}",
                                          sender=build_sender_payload(mode="association", association=org)),
                      priority=3, dedupe_key=key)
    else:
        db.add(MemberNotification(org_id=p.org_id, member_id=p.member_id, type="document_available",
                                  title=title, body=body, href=href, dedupe_key=key))
    setattr(p, field, now)
    record(db, admin, "document.notify", p.document_id, publication_id=p.id, email=email)


def roster(db, job):
    # Generation jobs are bounded by DOCUMENT_MAX_MEMBERS. Return only IDs
    # for the confirmation token and queue, page names separately.
    last = (db.query(func.max(P.id)).filter(P.document_id == Document.id, P.org_id == job.org_id)
            .correlate(Document).scalar_subquery())
    query = (recipients(db, job.org_id).outerjoin(P, P.id == last)
             .filter(Document.job_id == job.id).order_by(Document.id))
    pairs = [[d, m] for d, m in query.filter(P.id.is_(None)).with_entities(Document.id, Member.id)]
    return query, pairs, sha256(str(pairs).encode()).hexdigest()


def process_batch(db):
    batch = (db.query(PublicationBatch).filter_by(done=False).order_by(PublicationBatch.job_id)
             .with_for_update(skip_locked=True).first())
    if not batch:
        return False
    job = db.get(Job, batch.job_id)
    admin = db.query(AdminUser).filter(AdminUser.id == batch.author_id, AdminUser.org_id == job.org_id,
                                       *org_admin_access_conditions()).first()
    try:
        organization(db, job.org_id)
    except HTTPException:
        admin = None
    portion = batch.pending[:settings.DOCUMENT_BATCH] if admin else batch.pending
    if admin:
        for key, member_id in portion:
            row = (recipients(db, job.org_id).filter(Document.id == key, Document.job_id == job.id,
                                                     Member.id == member_id)
                   .with_for_update(of=Document).first())
            if row and not latest(db, row[0]):
                try:
                    publish(db, admin, *row, batch.required)
                except HTTPException:
                    pass  # Missing file. Continue without exposing a broken delivery.
                else:
                    batch.succeeded += 1
                    continue
            batch.skipped += 1
    else:
        batch.skipped += len(portion)
    batch.pending = batch.pending[len(portion):]
    batch.done = not batch.pending
    db.commit()
    return True
