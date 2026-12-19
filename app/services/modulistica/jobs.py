"""Durable, bounded batches. One DB transaction owns a slice and its progress."""

import json
import logging
from contextlib import contextmanager
from hashlib import sha256
from threading import Event, Thread

from fastapi import HTTPException
from sqlalchemy import text

from app.config import settings
from app.db import SessionLocal
from app.models import AdminUser
from app.models_modulistica import Document, Job, Subject, Version
from app.services.annual_memberships import as_rome_datetime
from app.services.org_admin_sessions import org_admin_access_conditions
from app.time_utils import utcnow_naive

from . import archive, storage, variables
from .render import logo_bytes, render
from .schemas import Inputs, Spec
from .scope import current, organization, record, require
from .selection import by_ids

logger = logging.getLogger(__name__)
ACTIVE = ("queued", "running")
wake = Event()


def result(db, job, ids=None):
    if ids is None:
        ids = [
            i
            for (i,) in db.query(Document.id)
            .filter_by(org_id=job.org_id, job_id=job.id)
            .order_by(Document.position)
        ]
    return {
        "id": job.id,
        "state": job.state,
        "total": job.total,
        "succeeded": job.succeeded,
        "errors": job.errors,
        "attempts": job.attempts,
        "documents": ids,
    }


def find(db, org_id, key, lock=False):
    q = db.query(Job).filter_by(id=key, org_id=org_id)
    return require((q.with_for_update() if lock else q).first())


@contextmanager
def commit_files(db):
    created = []
    try:
        yield created
        db.commit()
    except Exception:
        db.rollback()
        for target in created:
            target.unlink(missing_ok=True)
        raise


def capacity(db, org_id):
    if (
        db.query(Job).filter(Job.org_id == org_id, Job.state.in_(ACTIVE)).count()
        >= settings.DOCUMENT_ACTIVE_JOBS
    ):
        raise HTTPException(429, "Attendi il completamento delle generazioni in corso")


def submit(db, admin, body):
    org = organization(db, admin.org_id, lock=True)
    payload = body.model_dump()
    if not body.receipt_version:
        payload.pop("receipt_version")  # Preserve pre-release idempotency keys.
    digest = sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    prior = db.query(Job).filter_by(org_id=org.id, request_key=body.request_key).first()
    if prior:
        if prior.digest != digest or prior.author_id != admin.id:
            raise HTTPException(409, "Richiesta già utilizzata")
        return result(db, prior)
    v = current(db, admin, body)
    spec = Spec.model_validate(v.spec)
    variables.validate_inputs(spec, body, settings.DOCUMENT_MAX_MEMBERS)
    by_ids(db, org.id, body.member_ids)
    capacity(db, org.id)
    if body.draft_id:
        draft = archive.get(db, org.id, body.draft_id, True)
        if draft.storage_key or draft.archived or draft.version_id != v.id:
            raise HTTPException(409, "Bozza non disponibile")
        if len(body.member_ids) > 1:
            # A queued job can still fail after the request commits. Keep a
            # recoverable copy of the submitted form, including unsaved edits.
            archive.fill_draft(db, draft, admin, v, spec, body)
            draft.archived = True
            record(db, admin, "document.archive", draft.id, enabled=True)
        else:
            db.query(Subject).filter_by(document_id=draft.id).delete()
            db.delete(draft)
    work = (
        [[i, [k]] for i, k in enumerate(body.member_ids)]
        if spec.subject == "member"
        else [[0, body.member_ids]]
    )
    inputs = body.model_dump(include=set(Inputs.model_fields) - {"member_ids"})
    inputs["values"].setdefault("documento.data", as_rome_datetime().date().isoformat())
    job = Job(
        org_id=org.id,
        author_id=admin.id,
        version_id=v.id,
        state="queued",
        request_key=body.request_key,
        digest=digest,
        inputs=inputs,
        pending=work,
        total=len(work),
    )
    db.add(job)
    db.flush()
    record(db, admin, "job.create", job.id, count=job.total)
    with commit_files(db) as created:
        if len(body.member_ids) <= 1:
            process(db, job, created, strict=True)
    wake.set()
    return result(db, job)


def retry(db, admin, key):
    organization(db, admin.org_id, lock=True)
    job = find(db, admin.org_id, key, True)
    if job.errors and job.state not in ACTIVE:
        if job.author_id != admin.id:
            raise HTTPException(403, "Solo l’autore può riprovare questa generazione")
        if job.attempts >= 3:
            raise HTTPException(409, "Limite di tentativi raggiunto")
        capacity(db, admin.org_id)
        job.pending = [[e["index"], e["ids"]] for e in job.errors]
        job.errors = []
        job.attempts += 1
        job.state = "queued"
        record(db, admin, "job.retry", job.id)
        db.commit()
        wake.set()
    return result(db, job)


def process(db, job, created, strict=False):
    admin = (
        db.query(AdminUser)
        .filter(
            AdminUser.id == job.author_id,
            AdminUser.org_id == job.org_id,
            *org_admin_access_conditions(),
        )
        .first()
    )
    if not admin:
        job.errors = [
            *job.errors,
            *[
                {"index": i, "ids": ids, "message": "Autorizzazione revocata"}
                for i, ids in job.pending
            ],
        ]
        job.pending = []
        job.state = "failed"
        return
    org = organization(db, job.org_id)
    v = db.get(Version, job.version_id)
    spec = Spec.model_validate(v.spec)
    batch = job.pending[: settings.DOCUMENT_BATCH]
    ids = [key for _, keys in batch for key in keys]
    people = by_ids(db, org.id, ids, strict=False)
    inputs = Inputs(**job.inputs)
    payments = variables.prepare(db, org, spec, ids, inputs.allocation_id, inputs.receipt_version)
    logo = (
        logo_bytes(org.logo_path)
        if spec.logo or any(b.kind == "logo" for b in spec.blocks)
        else None
    )
    for index, keys in batch:
        try:
            if any(k not in people for k in keys):
                raise HTTPException(404, "Socio non disponibile")
            data = variables.resolve(
                org, spec, inputs, [people[k] for k in keys], payments
            )
            if data["missing"]:
                raise HTTPException(
                    422, "Dati mancanti: " + ", ".join(data["missing"].values())
                )
            pdf = render(spec, data, logo)
            storage_key = storage.save(org.id, pdf, created)
        except Exception as exc:
            if strict:
                raise
            message = (
                exc.detail
                if isinstance(exc, HTTPException)
                else "Creazione PDF non riuscita"
            )
            job.errors = [
                *job.errors,
                {"index": index, "ids": keys, "message": message},
            ]
            continue
        # Only the resolved fields and the raw form values necessary to reopen a copy.
        raw = {
            k: value
            for k, value in inputs.values.items()
            if k in data["values"] or k == "documento.numero"
        }
        # Preserve the original date/money inputs instead of storing a second copy of the text.
        data["values"] = {k: t for k, t in data["values"].items() if k not in raw}
        data["inputs"] = {"values": raw}
        source = payments.get(keys[0], {}) if spec.subject == "member" else {}
        doc = Document(
            allocation_id=source.get("allocation_id"),
            membership_year=source.get("anno"),
            org_id=org.id,
            author_id=admin.id,
            version_id=v.id,
            job_id=job.id,
            position=index,
            title=inputs.title or spec.name,
            category=spec.category,
            number=inputs.values.get("documento.numero"),
            storage_key=storage_key,
            size=len(pdf),
            snapshot=data,
        )
        db.add(doc)
        db.flush()
        db.add_all(
            Subject(document_id=doc.id, position=i, member_id=k)
            for i, k in enumerate(keys)
        )
        record(db, admin, "document.generate", doc.id, job_id=job.id, version_id=v.id)
        job.succeeded += 1
    job.pending = job.pending[len(batch) :]
    job.updated_at = utcnow_naive()
    job.state = (
        "running"
        if job.pending
        else ("partial" if job.succeeded else "failed")
        if job.errors
        else "done"
    )
    if job.state == "done" or (job.attempts >= 3 and not job.pending):
        job.inputs = {}


def run_batch(sessions=SessionLocal):
    with sessions() as db:
        if db.bind.dialect.name == "postgresql" and not db.scalar(
            text("SELECT pg_try_advisory_xact_lock(736410915)")
        ):
            return False
        job = (
            db.query(Job)
            .filter(Job.state.in_(ACTIVE))
            .order_by(Job.updated_at, Job.id)
            .with_for_update(skip_locked=True)
            .first()
        )
        if not job:
            from .publications import process_batch
            return process_batch(db)
        key = job.id
        try:
            with commit_files(db) as created:
                process(db, job, created)
        except Exception as exc:  # noqa: BLE001 - isolate an entire failed batch without logging private inputs
            logger.error(
                "modulistica_batch_failed job_id=%s error=%s", key, type(exc).__name__
            )
            db.rollback()
            job = db.query(Job).filter_by(id=key).with_for_update().first()
            if job and job.state in ACTIVE:
                job.errors = [
                    *job.errors,
                    *[
                        {"index": i, "ids": ids, "message": "Elaborazione interrotta"}
                        for i, ids in job.pending
                    ],
                ]
                job.pending = []
                job.state = "partial" if job.succeeded else "failed"
                db.commit()
        return True


def start_worker():
    stop = Event()

    def poll():
        while not stop.is_set():
            try:
                if run_batch():
                    continue
            except Exception as exc:  # noqa: BLE001 - keep the poller alive after transient failures
                logger.error(
                    "modulistica_queue_unavailable error=%s", type(exc).__name__
                )
            wake.wait(4)
            wake.clear()

    thread = Thread(target=poll, name="modulistica", daemon=True)
    thread.start()

    def shutdown():
        stop.set()
        wake.set()
        thread.join(timeout=10)

    return shutdown
