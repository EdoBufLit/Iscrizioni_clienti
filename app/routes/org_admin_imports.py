from app.routes.org_admin_shared import _get_current_org_admin
import csv
import io
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from fastapi import UploadFile, File
from app.db import get_db
from app.models import AdminRole, MemberImportBatch
from app.services.csv_safety import neutralize_csv_formula
from app.services.sqlite_card_allocation_guard import sqlite_card_allocation_request_guard
from app.services.member_imports import (
    MAX_IMPORT_BYTES,
    MemberImportError,
    commit_member_import,
    member_import_template,
    parse_member_import,
    rollback_member_import,
    serialize_import_batch,
)
from app.middleware import get_client_ip
from app import audit

router = APIRouter()


class CommitMemberImportBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    policy: Literal["all_or_nothing", "valid_only"] = "all_or_nothing"
    activation_mode: Literal["pending", "active"] = "pending"
    confirmation: str = Field(..., min_length=6, max_length=64)


@router.get("/members/imports/template.csv")
def download_member_import_template(request: Request, db: Session = Depends(get_db)):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return StreamingResponse(
        member_import_template(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=modello-import-soci.csv"},
    )


@router.get("/members/imports")
def list_member_import_batches(request: Request, db: Session = Depends(get_db)):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    batches = (
        db.query(MemberImportBatch)
        .filter(MemberImportBatch.org_id == admin.org_id)
        .order_by(MemberImportBatch.created_at.desc(), MemberImportBatch.id.desc())
        .limit(30)
        .all()
    )
    return {"items": [serialize_import_batch(batch, include_rows=False) for batch in batches]}


@router.post("/members/imports/preview")
def preview_member_import(
    request: Request,
    upload: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin or not admin.organization:
        raise HTTPException(status_code=401, detail="Not authenticated")
    filename = (upload.filename or "").strip().lower()
    if not filename.endswith(".csv"):
        raise HTTPException(status_code=415, detail="Carica un file con estensione .csv")
    content = upload.file.read(MAX_IMPORT_BYTES + 1)
    try:
        batch = parse_member_import(
            db,
            organization=admin.organization,
            admin=admin,
            content=content,
        )
        audit.log_operation(
            db,
            action="member.import_previewed",
            category="member",
            entity_type="member_import_batch",
            entity_id=batch.id,
            actor_admin_id=admin.id,
            actor_role=AdminRole.ORG_ADMIN.value,
            org_id=admin.org_id,
            metadata={
                "total_rows": batch.total_rows,
                "valid_rows": batch.valid_rows,
                "error_rows": batch.error_rows,
            },
            ip=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
        db.commit()
        db.refresh(batch)
        return serialize_import_batch(batch)
    except MemberImportError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/members/imports/{batch_id}")
def get_member_import_batch(
    batch_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    batch = (
        db.query(MemberImportBatch)
        .filter(MemberImportBatch.id == batch_id, MemberImportBatch.org_id == admin.org_id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Importazione non trovata")
    return serialize_import_batch(batch)


@router.get("/members/imports/{batch_id}/errors.csv")
def export_member_import_errors(
    batch_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    batch = (
        db.query(MemberImportBatch)
        .filter(MemberImportBatch.id == batch_id, MemberImportBatch.org_id == admin.org_id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Importazione non trovata")
    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output)
    writer.writerow(["riga", "campo", "codice", "errore"])
    for row in batch.rows:
        for error in row.errors_json or []:
            writer.writerow(
                [
                    row.row_number,
                    neutralize_csv_formula(error.get("field") or ""),
                    neutralize_csv_formula(error.get("code") or ""),
                    neutralize_csv_formula(error.get("message") or ""),
                ]
            )
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=errori-import-{batch.id}.csv"},
    )


@router.post(
    "/members/imports/{batch_id}/commit",
    dependencies=[Depends(sqlite_card_allocation_request_guard)],
)
def commit_member_import_batch(
    batch_id: int,
    body: CommitMemberImportBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    batch = (
        db.query(MemberImportBatch)
        .filter(MemberImportBatch.id == batch_id, MemberImportBatch.org_id == admin.org_id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Importazione non trovata")
    expected = (
        f"ATTIVA {batch.valid_rows} SOCI"
        if body.activation_mode == "active"
        else f"IMPORTA {batch.valid_rows} SOCI"
    )
    if body.confirmation.strip() != expected:
        raise HTTPException(status_code=422, detail=f"Digita esattamente: {expected}")
    try:
        imported = commit_member_import(
            db,
            batch=batch,
            admin=admin,
            policy=body.policy,
            activation_mode=body.activation_mode,
        )
        audit.log_operation(
            db,
            action="member.import_committed",
            category="member",
            entity_type="member_import_batch",
            entity_id=batch.id,
            actor_admin_id=admin.id,
            actor_role=AdminRole.ORG_ADMIN.value,
            org_id=admin.org_id,
            metadata={
                "imported_rows": imported,
                "activation_mode": body.activation_mode,
                "commit_policy": body.policy,
            },
            ip=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
        db.commit()
        return {"ok": True, "batch": serialize_import_batch(batch)}
    except MemberImportError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/members/imports/{batch_id}/rollback")
def rollback_member_import_batch(
    batch_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _get_current_org_admin(request, db)
    if not admin:
        raise HTTPException(status_code=401, detail="Not authenticated")
    batch = (
        db.query(MemberImportBatch)
        .filter(MemberImportBatch.id == batch_id, MemberImportBatch.org_id == admin.org_id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Importazione non trovata")
    try:
        removed = rollback_member_import(db, batch=batch)
        audit.log_operation(
            db,
            action="member.import_rolled_back",
            category="member",
            entity_type="member_import_batch",
            entity_id=batch.id,
            actor_admin_id=admin.id,
            actor_role=AdminRole.ORG_ADMIN.value,
            org_id=admin.org_id,
            metadata={"removed_rows": removed},
            ip=get_client_ip(request),
            user_agent=request.headers.get("user-agent"),
        )
        db.commit()
        return {"ok": True, "removed_rows": removed, "batch": serialize_import_batch(batch)}
    except MemberImportError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc
