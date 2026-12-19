"""Organization-only generation and archive API."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import FileResponse

from app.config import settings
from app.db import get_db
from app.models_modulistica import Document, Job
from app.routes.modulistica_catalog import PDF_RESPONSE, private
from app.services.modulistica import archive, jobs, selection, storage, variables
from app.services.modulistica.render import logo_bytes, render
from app.services.modulistica.schemas import (
    ArchivePage,
    Bundle,
    Choices,
    Generate,
    JobData,
    KeyData,
    ReceiptData,
    Selection,
    Spec,
    Toggle,
)
from app.services.modulistica.scope import current, org_admin, organization, record

router = APIRouter(
    prefix="/api/org-admin/modulistica",
    tags=["Modulistica"],
    dependencies=[Depends(private)],
)
actor = Depends(org_admin)
session = Depends(get_db)


@router.get("/members", response_model=Choices)
def members(
    q: str = Query("", max_length=120),
    status: str = "",
    year: int | None = Query(None, ge=1900, le=2200),
    card: Literal["annual", "temporary"] | None = None,
    start: date | None = None,
    end: date | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=2000),
    member_id: int | None = None,
    admin=actor,
    db=session,
):
    if end == date.max or start == date.min:
        raise HTTPException(422, "Periodo non valido")
    return selection.search(
        db,
        admin.org_id,
        q,
        status,
        year,
        card,
        start,
        end,
        offset,
        min(limit, settings.DOCUMENT_MAX_MEMBERS),
        member_id,
    )


@router.get("/members/{key}/payments", response_model=list[ReceiptData])
def payments(key: int, allocation_id: int | None = None, admin=actor, db=session):
    query = variables.allocations(db, admin.org_id, [key])
    if allocation_id:
        query = query.filter(variables.Allocation.id == allocation_id)
    selection.by_ids(db, admin.org_id, [key])
    return [
        {
            "id": a.id,
            "reference": r.reference,
            "receipt_id": r.id,
            "version": r.version,
            "method": variables.METHODS.get(r.method, r.method),
            "description": variables.allocation_reason(a, r),
            "date": r.paid_on,
            "year": a.membership_year,
            "amount": a.amount_cents,
            "currency": r.currency,
        }
        for a, r in query.limit(100)
    ]


@router.post("/preview", response_class=Response, responses=PDF_RESPONSE)
def preview(body: Selection, admin=actor, db=session):
    spec = Spec.model_validate(current(db, admin, body).spec)
    variables.validate_inputs(spec, body, settings.DOCUMENT_MAX_MEMBERS)
    org = organization(db, admin.org_id)
    ids = body.member_ids[:1] if spec.subject == "member" else body.member_ids
    people = selection.by_ids(db, org.id, body.member_ids)
    info = variables.prepare(db, org, spec, ids, body.allocation_id, body.receipt_version)
    data = variables.resolve(org, spec, body, [people[i] for i in ids], info)
    if data["missing"]:
        raise HTTPException(
            422, "Dati mancanti: " + ", ".join(data["missing"].values())
        )
    logo = logo_bytes(org.logo_path)
    return Response(
        render(spec, data, logo), media_type="application/pdf", headers=storage.HEADERS
    )


@router.post("/jobs", response_model=JobData)
def generate(body: Generate, admin=actor, db=session):
    return jobs.submit(db, admin, body)


@router.get("/jobs", response_model=list[JobData])
def recent_jobs(admin=actor, db=session):
    rows = (
        db.query(Job)
        .filter(Job.org_id == admin.org_id, Job.total >= 1)
        .order_by(Job.id.desc())
        .limit(10)
        .all()
    )
    documents = {j.id: [] for j in rows}
    for job_id, doc_id in (
        db.query(Document.job_id, Document.id)
        .filter(Document.org_id == admin.org_id, Document.job_id.in_(documents))
        .order_by(Document.position)
    ):
        documents[job_id].append(doc_id)
    return [jobs.result(db, j, documents[j.id]) for j in rows]


@router.get("/jobs/{key}", response_model=JobData)
def job(key: int, admin=actor, db=session):
    return jobs.result(db, jobs.find(db, admin.org_id, key))


@router.post("/jobs/{key}/retry", response_model=JobData)
def retry(key: int, admin=actor, db=session):
    return jobs.retry(db, admin, key)


@router.get("/documents", response_model=ArchivePage)
def documents(
    q: str = Query("", max_length=160),
    category: str = Query("", max_length=80),
    status: Literal["active", "archived", "draft", "final"] = "active",
    member_id: int | None = None,
    allocation_id: int | None = Query(None, ge=1),
    order: Literal["recent", "old", "size", "title"] = "recent",
    offset: int = Query(0, ge=0),
    limit: int = Query(15, ge=1, le=50),
    admin=actor,
    db=session,
):
    return archive.listing(
        db,
        admin.org_id,
        search=q,
        category=category,
        status=status,
        member_id=member_id,
        allocation_id=allocation_id,
        order=order,
        offset=offset,
        limit=limit,
    )


@router.post("/drafts", response_model=KeyData)
def save(body: Selection, draft_id: int | None = None, admin=actor, db=session):
    v = current(db, admin, body)
    draft = archive.get(db, admin.org_id, draft_id, True) if draft_id else None
    return archive.draft(db, admin, v, body, draft)


@router.get("/drafts/{key}", response_model=Selection)
def open_draft(key: int, admin=actor, db=session):
    return archive.draft_inputs(db, archive.get(db, admin.org_id, key))


@router.post("/documents/{key}/copy", response_model=KeyData)
def copy(key: int, admin=actor, db=session):
    return archive.duplicate(db, admin, archive.get(db, admin.org_id, key))


@router.put("/documents/{key}/archive", response_model=KeyData)
def change_state(key: int, body: Toggle, admin=actor, db=session):
    doc = archive.get(db, admin.org_id, key, True)
    if body.enabled:
        from app.services.modulistica.publications import revoke_active
        revoke_active(db, admin, doc)
    doc.archived = body.enabled
    record(db, admin, "document.archive", key, enabled=body.enabled)
    db.commit()
    return {"id": key}


@router.delete("/documents/{key}", response_model=KeyData)
def delete(key: int, admin=actor, db=session):
    archive.remove(db, admin, archive.get(db, admin.org_id, key, True))
    return {"id": key}


@router.get("/documents/{key}/pdf", response_class=FileResponse, responses=PDF_RESPONSE)
def pdf(key: int, admin=actor, db=session):
    _, path = archive.files(db, admin, [key])[0]
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=f"documento-{key}.pdf",
        headers=storage.HEADERS,
    )


@router.post(
    "/bundle",
    response_class=Response,
    responses={
        200: {
            "content": {
                "application/pdf": {"schema": {"type": "string", "format": "binary"}},
                "application/zip": {"schema": {"type": "string", "format": "binary"}},
            }
        }
    },
)
def download(body: Bundle, admin=actor, db=session):
    return storage.bundle(archive.files(db, admin, body.ids), body.format)
