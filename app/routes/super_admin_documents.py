# Extracted from app.routes.super_admin during Phase 5; behavior and route order are unchanged.
from app.time_utils import utcnow_naive
import hashlib
import json
import os
import uuid
from app import audit
from app.config import settings
from app.db import get_db
from app.log_redaction import redact_for_log
from app.middleware import get_client_ip
from app.models import AccountingCategory, AccountingDocument, AccountingFolder, AccountingShareLink, AdminRole, Organization, OrganizationSharedDocument, OrganizationSharedDocumentAssignment
from app.services.accounting import DEFAULT_ACCOUNTING_CATEGORY_CODE, accounting_document_preview_available, build_accounting_file_response, ensure_accounting_seed_data, get_default_accounting_category, get_default_accounting_folder, is_accounting_previewable_mime, save_accounting_upload_file, slugify_accounting_label
from app.services.accounting_capability import accounting_share_token
from app.services.file_deletion import enqueue_file_deletion
from app.services.org_admin_notifications import notify_org_admins_about_accounting_document, notify_org_admins_about_shared_document
from app.services.statute_upload import enforce_statute_request_size_from_headers, save_statute_pdf
from app.utils import save_upload_file
from datetime import datetime
from fastapi import Depends, File, Form, HTTPException, Query, Request, UploadFile, APIRouter
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload
from typing import Optional
from app.routes.super_admin_shared import _require_super_admin, logger

router = APIRouter()

_ALLOWED_SHARED_DOCUMENT_KINDS = {"general", "accounting"}

_ALLOWED_SHARED_DOCUMENT_TARGET_MODES = {
    "single",
    "multiple",
    "all",
    "accounting_enabled",
}

_SHARED_DOCUMENT_ALLOWED_EXTENSIONS = {
    ".pdf": {"application/pdf"},
    ".png": {"image/png"},
    ".jpg": {"image/jpeg"},
    ".jpeg": {"image/jpeg"},
    ".csv": {"text/csv", "application/csv"},
    ".xls": {"application/vnd.ms-excel"},
    ".xlsx": {
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/octet-stream",
    },
    ".doc": {"application/msword"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream",
    },
}

class CreateAccountingFolderBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=120)
    year: Optional[int] = Field(default=None, ge=2000, le=2200)
    is_active: bool = True
    sort_order: Optional[int] = None

class UpdateAccountingFolderBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    year: Optional[int] = Field(default=None, ge=2000, le=2200)
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None

class CreateAccountingCategoryBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=120)
    is_active: bool = True
    sort_order: Optional[int] = None

class UpdateAccountingCategoryBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None

def _normalize_optional_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None

def _serialize_document_target(org: Organization) -> dict[str, object]:
    return {
        "id": org.id,
        "name": org.name,
        "slug": org.slug,
        "is_active": bool(org.is_active),
        "accounting_enabled": bool(org.accounting_enabled),
    }

def _serialize_shared_document(
    document: OrganizationSharedDocument,
    *,
    include_recipients: bool = False,
) -> dict[str, object]:
    recipient_rows = []
    for assignment in sorted(
        document.assignments,
        key=lambda item: (
            item.organization.name.lower() if item.organization and item.organization.name else "",
            item.association_id,
        ),
    ):
        org = assignment.organization
        if not org:
            continue
        recipient_rows.append(
            {
                "id": org.id,
                "name": org.name,
                "slug": org.slug,
                "accounting_enabled": bool(org.accounting_enabled),
                "assigned_at": assignment.created_at.isoformat()
                if assignment.created_at
                else None,
            }
        )

    payload = {
        "id": document.id,
        "title": document.title,
        "description": document.description,
        "kind": document.kind,
        "created_at": document.created_at.isoformat() if document.created_at else None,
        "original_filename": document.original_filename,
        "mime_type": document.mime_type,
        "size_bytes": document.size_bytes,
        "recipient_count": len(recipient_rows),
        "recipient_preview": recipient_rows[:5],
        "download_url": f"/api/super-admin/documents/{document.id}/download",
        "uploaded_by": {
            "id": document.uploaded_by_admin.id,
            "email": document.uploaded_by_admin.email,
        }
        if document.uploaded_by_admin
        else None,
    }
    if include_recipients:
        payload["recipients"] = recipient_rows
    return payload

def _serialize_accounting_folder(
    folder: AccountingFolder,
    *,
    document_count: int = 0,
) -> dict[str, object]:
    return {
        "id": folder.id,
        "name": folder.name,
        "slug": folder.slug,
        "year": folder.year,
        "sort_order": folder.sort_order,
        "is_active": bool(folder.is_active),
        "is_default": bool(folder.is_default),
        "document_count": int(document_count),
        "created_at": folder.created_at.isoformat() if folder.created_at else None,
        "updated_at": folder.updated_at.isoformat() if folder.updated_at else None,
    }

def _serialize_accounting_category(
    category: AccountingCategory,
    *,
    document_count: int = 0,
) -> dict[str, object]:
    return {
        "id": category.id,
        "code": category.code,
        "name": category.name,
        "is_system": bool(category.is_system),
        "sort_order": category.sort_order,
        "is_active": bool(category.is_active),
        "document_count": int(document_count),
        "created_at": category.created_at.isoformat() if category.created_at else None,
        "updated_at": category.updated_at.isoformat() if category.updated_at else None,
    }

def _serialize_accounting_share_link(
    request: Request,
    link: AccountingShareLink,
) -> dict[str, object]:
    base_url = str(request.base_url).rstrip("/")
    raw_token = accounting_share_token(link)
    return {
        "id": link.id,
        "token": raw_token,
        "url": f"{base_url}/api/public/accounting-share/{raw_token}",
        "expires_at": link.expires_at.isoformat() if link.expires_at else None,
        "revoked_at": link.revoked_at.isoformat() if link.revoked_at else None,
        "created_at": link.created_at.isoformat() if link.created_at else None,
    }

def _serialize_accounting_document(
    request: Request,
    document: AccountingDocument,
    *,
    include_share_links: bool = False,
) -> dict[str, object]:
    preview_available = accounting_document_preview_available(document)
    payload = {
        "id": document.id,
        "title": document.title,
        "description": document.description,
        "created_at": document.created_at.isoformat() if document.created_at else None,
        "updated_at": document.updated_at.isoformat() if document.updated_at else None,
        "original_filename": document.original_filename,
        "mime_type": document.mime_type,
        "file_size": document.file_size,
        "preview_enabled": bool(document.preview_enabled),
        "preview_available": preview_available,
        "is_share_enabled": bool(document.is_share_enabled),
        "legacy_shared_document_id": document.legacy_shared_document_id,
        "organization": (
            {
                "id": document.organization.id,
                "name": document.organization.name,
                "slug": document.organization.slug,
            }
            if document.organization is not None
            else None
        ),
        "folder": (
            _serialize_accounting_folder(document.folder)
            if document.folder is not None
            else None
        ),
        "category": (
            _serialize_accounting_category(document.category)
            if document.category is not None
            else None
        ),
        "uploaded_by": (
            {
                "id": document.uploaded_by_admin.id,
                "email": document.uploaded_by_admin.email,
            }
            if document.uploaded_by_admin is not None
            else None
        ),
        "download_url": f"/api/super-admin/accounting/documents/{document.id}/download",
        "preview_url": f"/api/super-admin/accounting/documents/{document.id}/preview"
        if preview_available
        else None,
        "open_url": (
            f"/api/super-admin/accounting/documents/{document.id}/preview"
            if preview_available
            else f"/api/super-admin/accounting/documents/{document.id}/download"
        ),
    }
    if include_share_links:
        payload["share_links"] = [
            _serialize_accounting_share_link(request, link)
            for link in sorted(
                document.share_links or [],
                key=lambda item: (item.created_at or datetime.min),
                reverse=True,
            )
        ]
    return payload

def _get_accounting_folder_or_404(db: Session, folder_id: int) -> AccountingFolder:
    folder = (
        db.query(AccountingFolder)
        .filter(AccountingFolder.id == folder_id, AccountingFolder.org_id.is_(None))
        .first()
    )
    if folder is None:
        raise HTTPException(status_code=404, detail="Cartella contabile non trovata.")
    return folder

def _get_accounting_category_or_404(
    db: Session, category_id: int
) -> AccountingCategory:
    category = (
        db.query(AccountingCategory)
        .filter(
            AccountingCategory.id == category_id,
            AccountingCategory.org_id.is_(None),
        )
        .first()
    )
    if category is None:
        raise HTTPException(status_code=404, detail="Categoria contabile non trovata.")
    return category

def _get_accounting_document_or_404(
    db: Session,
    document_id: int,
) -> AccountingDocument:
    document = (
        db.query(AccountingDocument)
        .options(
            joinedload(AccountingDocument.organization),
            joinedload(AccountingDocument.folder),
            joinedload(AccountingDocument.category),
            joinedload(AccountingDocument.uploaded_by_admin),
            joinedload(AccountingDocument.share_links),
        )
        .filter(AccountingDocument.id == document_id)
        .first()
    )
    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Documento contabile non trovato.",
        )
    return document

def _ensure_accounting_enabled_org(db: Session, org_id: int) -> Organization:
    org = (
        db.query(Organization)
        .filter(Organization.id == org_id, Organization.deleted_at.is_(None))
        .first()
    )
    if org is None:
        raise HTTPException(status_code=404, detail="Associazione non trovata.")
    if not bool(org.accounting_enabled):
        raise HTTPException(
            status_code=422,
            detail="La Contabilità deve essere attiva per l'associazione destinataria.",
        )
    return org

def _next_global_sort_order(db: Session, model) -> int:
    current = (
        db.query(func.max(model.sort_order)).filter(model.org_id.is_(None)).scalar() or 0
    )
    return int(current) + 10

def _build_unique_folder_slug(
    db: Session,
    *,
    name: str,
    folder_id: int | None = None,
) -> str:
    base_slug = slugify_accounting_label(name)
    candidate = base_slug
    suffix = 2
    while True:
        query = db.query(AccountingFolder).filter(AccountingFolder.slug == candidate)
        if folder_id is not None:
            query = query.filter(AccountingFolder.id != folder_id)
        if query.first() is None:
            return candidate
        candidate = f"{base_slug}-{suffix}"
        suffix += 1

def _build_unique_category_code(
    db: Session,
    *,
    name: str,
    category_id: int | None = None,
) -> str:
    base_code = f"custom_{slugify_accounting_label(name)}"
    candidate = base_code
    suffix = 2
    while True:
        query = db.query(AccountingCategory).filter(AccountingCategory.code == candidate)
        if category_id is not None:
            query = query.filter(AccountingCategory.id != category_id)
        if query.first() is None:
            return candidate
        candidate = f"{base_code}_{suffix}"
        suffix += 1

async def _save_shared_document_file(upload_file: UploadFile) -> tuple[str, int, str]:
    content_type = (upload_file.content_type or "").strip().lower()
    file_ext = os.path.splitext(upload_file.filename or "")[1].lower()
    allowed_types = _SHARED_DOCUMENT_ALLOWED_EXTENSIONS.get(file_ext)
    if not allowed_types or content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Formato file non supportato. Usa PDF, immagini o documenti Office comuni.",
        )

    safe_filename = "".join(
        c for c in (upload_file.filename or "document") if c.isalnum() or c in "._-"
    ).strip("._")
    if not safe_filename:
        safe_filename = f"document{file_ext or '.bin'}"

    sub_directory = os.path.join("org-shared-documents", utcnow_naive().strftime("%Y/%m"))
    target_dir = os.path.join(settings.UPLOAD_DIR, sub_directory)
    os.makedirs(target_dir, exist_ok=True)

    unique_filename = f"{uuid.uuid4()}_{safe_filename}"
    full_path = os.path.join(target_dir, unique_filename)
    size_bytes = 0
    sha256_hash = hashlib.sha256()

    try:
        with open(full_path, "wb") as buffer:
            while True:
                chunk = await upload_file.read(4096)
                if not chunk:
                    break
                size_bytes += len(chunk)
                if size_bytes > 20 * 1024 * 1024:
                    raise HTTPException(status_code=400, detail="File troppo grande. Max 20 MB.")
                buffer.write(chunk)
                sha256_hash.update(chunk)
    except Exception:
        if os.path.exists(full_path):
            os.remove(full_path)
        raise

    if size_bytes <= 0:
        if os.path.exists(full_path):
            os.remove(full_path)
        raise HTTPException(status_code=400, detail="File vuoto.")

    rel_path = os.path.join(sub_directory, unique_filename)
    return rel_path, size_bytes, sha256_hash.hexdigest()

def _parse_association_ids(raw_value: str | None) -> list[int]:
    if raw_value is None or not raw_value.strip():
        return []
    try:
        decoded = json.loads(raw_value)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="association_ids non valido.") from exc
    if not isinstance(decoded, list):
        raise HTTPException(status_code=400, detail="association_ids deve essere una lista.")

    ids: list[int] = []
    for item in decoded:
        try:
            parsed = int(item)
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail="association_ids contiene valori non validi.") from exc
        if parsed not in ids:
            ids.append(parsed)
    return ids

def _resolve_document_targets(
    *,
    db: Session,
    kind: str,
    target_mode: str,
    association_ids: list[int],
) -> list[Organization]:
    if kind not in _ALLOWED_SHARED_DOCUMENT_KINDS:
        raise HTTPException(status_code=422, detail="Tipo documento non valido.")
    if target_mode not in _ALLOWED_SHARED_DOCUMENT_TARGET_MODES:
        raise HTTPException(status_code=422, detail="Modalità destinatari non valida.")

    base_query = db.query(Organization).filter(Organization.deleted_at.is_(None))
    if target_mode == "all":
        targets = (
            base_query.order_by(Organization.name.asc(), Organization.id.asc()).all()
        )
    elif target_mode == "accounting_enabled":
        targets = (
            base_query.filter(Organization.accounting_enabled.is_(True))
            .order_by(Organization.name.asc(), Organization.id.asc())
            .all()
        )
    else:
        if not association_ids:
            raise HTTPException(status_code=422, detail="Seleziona almeno un'associazione.")
        targets = (
            base_query.filter(Organization.id.in_(association_ids))
            .order_by(Organization.name.asc(), Organization.id.asc())
            .all()
        )
        found_ids = {org.id for org in targets}
        missing_ids = [org_id for org_id in association_ids if org_id not in found_ids]
        if missing_ids:
            raise HTTPException(
                status_code=404,
                detail=f"Associazioni non trovate: {', '.join(str(item) for item in missing_ids)}",
            )
        if target_mode == "single" and len(targets) != 1:
            raise HTTPException(
                status_code=422,
                detail="La modalità singola richiede una sola associazione.",
            )

    if not targets:
        raise HTTPException(status_code=422, detail="Nessun destinatario disponibile.")

    if kind == "accounting":
        invalid_targets = [org for org in targets if not bool(org.accounting_enabled)]
        if invalid_targets:
            names = ", ".join(org.name for org in invalid_targets[:5])
            raise HTTPException(
                status_code=422,
                detail=f"I documenti contabili possono essere inviati solo ad associazioni con contabilità attiva. Destinatari non validi: {names}",
            )

    return targets

@router.get("/documents/targets")
def list_document_targets(
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    organizations = (
        db.query(Organization)
        .filter(Organization.deleted_at.is_(None))
        .order_by(Organization.name.asc(), Organization.id.asc())
        .all()
    )
    return {
        "items": [_serialize_document_target(org) for org in organizations],
        "total": len(organizations),
    }

@router.post("/documents")
async def create_shared_document(
    request: Request,
    title: str = Form(...),
    description: Optional[str] = Form(None),
    kind: str = Form(...),
    target_mode: str = Form(...),
    association_ids: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)

    normalized_title = (title or "").strip()
    if not normalized_title:
        raise HTTPException(status_code=422, detail="Titolo obbligatorio.")

    parsed_association_ids = _parse_association_ids(association_ids)
    targets = _resolve_document_targets(
        db=db,
        kind=(kind or "").strip().lower(),
        target_mode=(target_mode or "").strip().lower(),
        association_ids=parsed_association_ids,
    )

    rel_path, size_bytes, sha256 = await _save_shared_document_file(file)

    document = OrganizationSharedDocument(
        title=normalized_title,
        description=(description or "").strip() or None,
        kind=(kind or "").strip().lower(),
        rel_path=rel_path,
        original_filename=file.filename or os.path.basename(rel_path),
        mime_type=file.content_type,
        size_bytes=size_bytes,
        sha256=sha256,
        uploaded_by_admin_id=admin.id,
    )
    db.add(document)
    db.flush()

    accounting_folder = None
    accounting_category = None
    if document.kind == "accounting":
        ensure_accounting_seed_data(db)
        accounting_folder = get_default_accounting_folder(db)
        accounting_category = get_default_accounting_category(db)

    for org in targets:
        db.add(
            OrganizationSharedDocumentAssignment(
                document_id=document.id,
                association_id=org.id,
            )
        )
        if document.kind == "accounting" and accounting_folder and accounting_category:
            db.add(
                AccountingDocument(
                    org_id=org.id,
                    folder_id=accounting_folder.id,
                    category_id=accounting_category.id,
                    title=document.title,
                    description=document.description,
                    storage_key=document.rel_path,
                    original_filename=document.original_filename,
                    mime_type=document.mime_type,
                    file_size=document.size_bytes,
                    sha256=document.sha256,
                    preview_enabled=is_accounting_previewable_mime(document.mime_type),
                    is_share_enabled=False,
                    uploaded_by_admin_id=admin.id,
                    legacy_shared_document_id=document.id,
                    created_at=document.created_at,
                    updated_at=document.created_at,
                )
            )

    notification_totals = {"notifications_created": 0, "emails_queued": 0}
    for org in targets:
        result = notify_org_admins_about_shared_document(
            db,
            organization=org,
            document=document,
            request=request,
        )
        notification_totals["notifications_created"] += int(
            result.get("notifications_created", 0)
        )
        notification_totals["emails_queued"] += int(result.get("emails_queued", 0))

    audit.log_operation(
        db,
        action="org_shared_document.create",
        entity_type="organization_shared_document",
        entity_id=document.id,
        actor_admin_id=admin.id,
        actor_role=AdminRole.SUPER_ADMIN.value,
        metadata={
            "title": document.title,
            "kind": document.kind,
            "target_mode": target_mode,
            "association_ids": [org.id for org in targets],
            "size_bytes": size_bytes,
            "filename": document.original_filename,
            "notifications_created": notification_totals["notifications_created"],
            "emails_queued": notification_totals["emails_queued"],
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(document)

    document = (
        db.query(OrganizationSharedDocument)
        .options(
            joinedload(OrganizationSharedDocument.uploaded_by_admin),
            joinedload(OrganizationSharedDocument.assignments).joinedload(
                OrganizationSharedDocumentAssignment.organization
            ),
        )
        .filter(OrganizationSharedDocument.id == document.id)
        .first()
    )
    return {"ok": True, "document": _serialize_shared_document(document, include_recipients=True)}

@router.get("/documents")
def list_shared_documents(
    request: Request,
    kind: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    query = db.query(OrganizationSharedDocument).options(
        joinedload(OrganizationSharedDocument.uploaded_by_admin),
        joinedload(OrganizationSharedDocument.assignments).joinedload(
            OrganizationSharedDocumentAssignment.organization
        ),
    )
    normalized_kind = (kind or "").strip().lower()
    if normalized_kind:
        query = query.filter(OrganizationSharedDocument.kind == normalized_kind)

    documents = (
        query.order_by(
            OrganizationSharedDocument.created_at.desc(),
            OrganizationSharedDocument.id.desc(),
        ).all()
    )
    return {
        "items": [_serialize_shared_document(document) for document in documents],
        "total": len(documents),
    }

@router.get("/documents/{document_id}")
def get_shared_document_detail(
    request: Request,
    document_id: int,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    document = (
        db.query(OrganizationSharedDocument)
        .options(
            joinedload(OrganizationSharedDocument.uploaded_by_admin),
            joinedload(OrganizationSharedDocument.assignments).joinedload(
                OrganizationSharedDocumentAssignment.organization
            ),
        )
        .filter(OrganizationSharedDocument.id == document_id)
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail="Documento non trovato.")
    return _serialize_shared_document(document, include_recipients=True)

@router.get("/documents/{document_id}/download")
def download_shared_document(
    request: Request,
    document_id: int,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    document = (
        db.query(OrganizationSharedDocument)
        .filter(OrganizationSharedDocument.id == document_id)
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail="Documento non trovato.")

    full_path = os.path.join(settings.UPLOAD_DIR, document.rel_path)
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="File non trovato su disco.")

    return FileResponse(
        full_path,
        filename=document.original_filename,
        media_type=document.mime_type or "application/octet-stream",
        content_disposition_type="attachment",
    )

@router.get("/accounting/folders")
def list_accounting_folders(
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    ensure_accounting_seed_data(db)
    folders = (
        db.query(AccountingFolder)
        .filter(AccountingFolder.org_id.is_(None))
        .order_by(
            AccountingFolder.sort_order.asc(),
            AccountingFolder.year.is_(None).asc(),
            AccountingFolder.year.desc(),
            AccountingFolder.name.asc(),
            AccountingFolder.id.asc(),
        )
        .all()
    )
    counts = {
        folder_id: total
        for folder_id, total in db.query(
            AccountingDocument.folder_id,
            func.count(AccountingDocument.id),
        )
        .group_by(AccountingDocument.folder_id)
        .all()
    }
    return {
        "items": [
            _serialize_accounting_folder(folder, document_count=counts.get(folder.id, 0))
            for folder in folders
        ],
        "total": len(folders),
    }

@router.post("/accounting/folders", status_code=201)
def create_accounting_folder(
    body: CreateAccountingFolderBody,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    del admin
    normalized_name = _normalize_optional_text(body.name)
    if normalized_name is None:
        raise HTTPException(status_code=422, detail="Nome cartella obbligatorio.")
    folder = AccountingFolder(
        org_id=None,
        name=normalized_name,
        slug=_build_unique_folder_slug(db, name=normalized_name),
        year=body.year,
        sort_order=body.sort_order
        if body.sort_order is not None
        else _next_global_sort_order(db, AccountingFolder),
        is_active=bool(body.is_active),
        is_default=False,
    )
    db.add(folder)
    db.commit()
    db.refresh(folder)
    return {"folder": _serialize_accounting_folder(folder)}

@router.patch("/accounting/folders/{folder_id}")
def update_accounting_folder(
    folder_id: int,
    body: UpdateAccountingFolderBody,
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    folder = _get_accounting_folder_or_404(db, folder_id)
    payload = body.model_dump(exclude_unset=True)
    if "name" in payload:
        normalized_name = _normalize_optional_text(payload["name"])
        if normalized_name is None:
            raise HTTPException(status_code=422, detail="Nome cartella obbligatorio.")
        folder.name = normalized_name
        folder.slug = _build_unique_folder_slug(
            db,
            name=normalized_name,
            folder_id=folder.id,
        )
    if "year" in payload:
        folder.year = payload["year"]
    if "is_active" in payload:
        folder.is_active = bool(payload["is_active"])
    if "sort_order" in payload and payload["sort_order"] is not None:
        folder.sort_order = int(payload["sort_order"])
    db.add(folder)
    db.commit()
    db.refresh(folder)
    return {"folder": _serialize_accounting_folder(folder)}

@router.delete("/accounting/folders/{folder_id}")
def delete_accounting_folder(
    folder_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    folder = _get_accounting_folder_or_404(db, folder_id)
    if folder.is_default:
        raise HTTPException(
            status_code=409,
            detail="La cartella di fallback non può essere eliminata.",
        )
    documents_count = (
        db.query(func.count(AccountingDocument.id))
        .filter(AccountingDocument.folder_id == folder.id)
        .scalar()
        or 0
    )
    if documents_count:
        raise HTTPException(
            status_code=409,
            detail="Impossibile eliminare la cartella: contiene documenti.",
        )
    db.delete(folder)
    db.commit()
    return {"ok": True, "deleted_folder_id": folder_id}

@router.get("/accounting/categories")
def list_accounting_categories(
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    ensure_accounting_seed_data(db)
    categories = (
        db.query(AccountingCategory)
        .filter(AccountingCategory.org_id.is_(None))
        .order_by(
            AccountingCategory.sort_order.asc(),
            AccountingCategory.name.asc(),
            AccountingCategory.id.asc(),
        )
        .all()
    )
    counts = {
        category_id: total
        for category_id, total in db.query(
            AccountingDocument.category_id,
            func.count(AccountingDocument.id),
        )
        .group_by(AccountingDocument.category_id)
        .all()
    }
    return {
        "items": [
            _serialize_accounting_category(
                category,
                document_count=counts.get(category.id, 0),
            )
            for category in categories
        ],
        "total": len(categories),
    }

@router.post("/accounting/categories", status_code=201)
def create_accounting_category(
    body: CreateAccountingCategoryBody,
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    normalized_name = _normalize_optional_text(body.name)
    if normalized_name is None:
        raise HTTPException(status_code=422, detail="Nome categoria obbligatorio.")
    category = AccountingCategory(
        org_id=None,
        code=_build_unique_category_code(db, name=normalized_name),
        name=normalized_name,
        is_system=False,
        sort_order=body.sort_order
        if body.sort_order is not None
        else _next_global_sort_order(db, AccountingCategory),
        is_active=bool(body.is_active),
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return {"category": _serialize_accounting_category(category)}

@router.patch("/accounting/categories/{category_id}")
def update_accounting_category(
    category_id: int,
    body: UpdateAccountingCategoryBody,
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    category = _get_accounting_category_or_404(db, category_id)
    payload = body.model_dump(exclude_unset=True)
    if "name" in payload:
        normalized_name = _normalize_optional_text(payload["name"])
        if normalized_name is None:
            raise HTTPException(status_code=422, detail="Nome categoria obbligatorio.")
        category.name = normalized_name
        if not category.is_system:
            category.code = _build_unique_category_code(
                db,
                name=normalized_name,
                category_id=category.id,
            )
    if "is_active" in payload:
        category.is_active = bool(payload["is_active"])
    if "sort_order" in payload and payload["sort_order"] is not None:
        category.sort_order = int(payload["sort_order"])
    db.add(category)
    db.commit()
    db.refresh(category)
    return {"category": _serialize_accounting_category(category)}

@router.delete("/accounting/categories/{category_id}")
def delete_accounting_category(
    category_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    category = _get_accounting_category_or_404(db, category_id)
    if category.is_system or category.code == DEFAULT_ACCOUNTING_CATEGORY_CODE:
        raise HTTPException(
            status_code=409,
            detail="La categoria selezionata non può essere eliminata.",
        )
    documents_count = (
        db.query(func.count(AccountingDocument.id))
        .filter(AccountingDocument.category_id == category.id)
        .scalar()
        or 0
    )
    if documents_count:
        raise HTTPException(
            status_code=409,
            detail="Impossibile eliminare la categoria: contiene documenti.",
        )
    db.delete(category)
    db.commit()
    return {"ok": True, "deleted_category_id": category_id}

@router.get("/accounting/documents")
def list_accounting_documents(
    request: Request,
    q: Optional[str] = Query(default=None),
    org_id: Optional[int] = Query(default=None),
    folder_id: Optional[int] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    query = (
        db.query(AccountingDocument)
        .options(
            joinedload(AccountingDocument.organization),
            joinedload(AccountingDocument.folder),
            joinedload(AccountingDocument.category),
            joinedload(AccountingDocument.uploaded_by_admin),
            joinedload(AccountingDocument.share_links),
        )
        .join(Organization, Organization.id == AccountingDocument.org_id)
        .filter(Organization.deleted_at.is_(None))
    )
    normalized_q = _normalize_optional_text(q)
    if normalized_q:
        pattern = f"%{normalized_q}%"
        query = query.filter(
            or_(
                AccountingDocument.title.ilike(pattern),
                AccountingDocument.description.ilike(pattern),
                AccountingDocument.original_filename.ilike(pattern),
                Organization.name.ilike(pattern),
            )
        )
    if org_id is not None:
        query = query.filter(AccountingDocument.org_id == org_id)
    if folder_id is not None:
        query = query.filter(AccountingDocument.folder_id == folder_id)
    if category_id is not None:
        query = query.filter(AccountingDocument.category_id == category_id)

    items = (
        query.order_by(
            AccountingDocument.created_at.desc(),
            AccountingDocument.id.desc(),
        )
        .all()
    )
    return {
        "items": [
            _serialize_accounting_document(request, document, include_share_links=True)
            for document in items
        ],
        "total": len(items),
    }

@router.post("/accounting/documents", status_code=201)
async def create_accounting_document(
    request: Request,
    org_id: int = Form(...),
    folder_id: int = Form(...),
    category_id: int = Form(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    preview_enabled: bool = Form(True),
    is_share_enabled: bool = Form(False),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    organization = _ensure_accounting_enabled_org(db, org_id)
    folder = _get_accounting_folder_or_404(db, folder_id)
    category = _get_accounting_category_or_404(db, category_id)
    normalized_title = _normalize_optional_text(title)
    if normalized_title is None:
        raise HTTPException(status_code=422, detail="Titolo obbligatorio.")

    rel_path, size_bytes, sha256 = await save_accounting_upload_file(file)
    document = AccountingDocument(
        org_id=organization.id,
        folder_id=folder.id,
        category_id=category.id,
        title=normalized_title,
        description=_normalize_optional_text(description),
        storage_key=rel_path,
        original_filename=file.filename or os.path.basename(rel_path),
        mime_type=file.content_type,
        file_size=size_bytes,
        sha256=sha256,
        preview_enabled=bool(preview_enabled),
        is_share_enabled=bool(is_share_enabled),
        uploaded_by_admin_id=admin.id,
    )
    db.add(document)
    db.flush()
    notify_org_admins_about_accounting_document(
        db,
        organization=organization,
        document=document,
        request=request,
    )
    db.commit()
    document = _get_accounting_document_or_404(db, document.id)
    return {
        "ok": True,
        "document": _serialize_accounting_document(
            request, document, include_share_links=True
        ),
    }

@router.patch("/accounting/documents/{document_id}")
async def update_accounting_document(
    document_id: int,
    request: Request,
    org_id: Optional[int] = Form(None),
    folder_id: Optional[int] = Form(None),
    category_id: Optional[int] = Form(None),
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    preview_enabled: Optional[bool] = Form(None),
    is_share_enabled: Optional[bool] = Form(None),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    document = _get_accounting_document_or_404(db, document_id)
    del admin
    if org_id is not None:
        organization = _ensure_accounting_enabled_org(db, org_id)
        document.org_id = organization.id
    if folder_id is not None:
        document.folder_id = _get_accounting_folder_or_404(db, folder_id).id
    if category_id is not None:
        document.category_id = _get_accounting_category_or_404(db, category_id).id
    if title is not None:
        normalized_title = _normalize_optional_text(title)
        if normalized_title is None:
            raise HTTPException(status_code=422, detail="Titolo obbligatorio.")
        document.title = normalized_title
    if description is not None:
        document.description = _normalize_optional_text(description)
    if preview_enabled is not None:
        document.preview_enabled = bool(preview_enabled)
    if is_share_enabled is not None:
        document.is_share_enabled = bool(is_share_enabled)
    if file is not None:
        previous_storage_key = document.storage_key
        rel_path, size_bytes, sha256 = await save_accounting_upload_file(file)
        document.storage_key = rel_path
        document.original_filename = file.filename or os.path.basename(rel_path)
        document.mime_type = file.content_type
        document.file_size = size_bytes
        document.sha256 = sha256
        if previous_storage_key != rel_path:
            enqueue_file_deletion(db, previous_storage_key)
    db.add(document)
    db.commit()
    document = _get_accounting_document_or_404(db, document.id)
    return {
        "ok": True,
        "document": _serialize_accounting_document(
            request, document, include_share_links=True
        ),
    }

@router.delete("/accounting/documents/{document_id}")
def delete_accounting_document(
    document_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    document = _get_accounting_document_or_404(db, document_id)
    enqueue_file_deletion(db, document.storage_key)
    db.delete(document)
    db.commit()
    return {"ok": True, "deleted_document_id": document_id}

@router.get("/accounting/documents/{document_id}")
def get_accounting_document(
    document_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    document = _get_accounting_document_or_404(db, document_id)
    return _serialize_accounting_document(request, document, include_share_links=True)

@router.get("/accounting/documents/{document_id}/preview")
def preview_accounting_document(
    document_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    document = _get_accounting_document_or_404(db, document_id)
    if not accounting_document_preview_available(document):
        raise HTTPException(
            status_code=409,
            detail="Preview web non disponibile per questo file.",
        )
    return build_accounting_file_response(
        document,
        content_disposition_type="inline",
    )

@router.get("/accounting/documents/{document_id}/download")
def download_accounting_document(
    document_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    document = _get_accounting_document_or_404(db, document_id)
    return build_accounting_file_response(
        document,
        content_disposition_type="attachment",
    )

@router.post("/accounting/share-links/{share_link_id}/revoke")
def revoke_accounting_share_link(
    share_link_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    _require_super_admin(request, db)
    share_link = (
        db.query(AccountingShareLink)
        .filter(AccountingShareLink.id == share_link_id)
        .first()
    )
    if share_link is None:
        raise HTTPException(status_code=404, detail="Link di condivisione non trovato.")
    if share_link.revoked_at is None:
        share_link.revoked_at = utcnow_naive()
        db.add(share_link)
        db.commit()
    return {"ok": True, "share_link_id": share_link_id}

@router.post("/organizations/{org_id}/logo")
async def upload_org_logo(
    request: Request,
    org_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    rel_path, size, sha = await save_upload_file(
        file,
        allowed_types=["image/jpeg", "image/png", "image/svg+xml"],
        max_size=2 * 1024 * 1024,
    )

    org.logo_path = rel_path
    db.commit()

    audit.log_operation(
        db,
        action="org.logo.upload",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="super_admin",
        metadata={"filename": file.filename, "size": size, "sha256": sha},
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {"logo_path": rel_path}

@router.post("/organizations/{org_id}/statute")
async def upload_org_statute(
    request: Request,
    org_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    admin = _require_super_admin(request, db)
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    try:
        enforce_statute_request_size_from_headers(request.headers)
        rel_path, size, sha = await save_statute_pdf(file)
    except HTTPException as exc:
        if exc.status_code in {413, 415, 422}:
            logger.warning(
                "Rejected super-admin statute upload status=%s request_id=%s org_id=%s content_length=%s filename=%s mime=%s",
                exc.status_code,
                getattr(request.state, "request_id", None),
                org_id,
                request.headers.get("content-length"),
                redact_for_log(file.filename),
                redact_for_log(file.content_type),
            )
        raise

    new_version = "v1"
    if org.statute_version:
        if org.statute_version.startswith("v") and org.statute_version[1:].isdigit():
            ver_num = int(org.statute_version[1:])
            new_version = f"v{ver_num + 1}"
        else:
            new_version = f"{org.statute_version}_new"

    org.statute_pdf_path = rel_path
    org.statute_version = new_version
    org.statute_updated_at = utcnow_naive()
    db.commit()

    audit.log_operation(
        db,
        action="org.statute.upload",
        entity_type="organization",
        entity_id=org.id,
        actor_admin_id=admin.id,
        actor_role="super_admin",
        metadata={
            "filename": file.filename,
            "size": size,
            "sha256": sha,
            "version": new_version,
        },
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return {
        "statute_version": new_version,
        "updated_at": org.statute_updated_at,
        "has_statute": True,
    }
