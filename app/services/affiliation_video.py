from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from app.time_utils import utcnow_naive
from app.config import settings
from app.db import SessionLocal
from app.models_affiliation import (
    AffiliationApplication,
    AffiliationVideoMode,
    VideoJob,
    VideoJobStatus,
)

logger = logging.getLogger(__name__)


_RENDER_SCRIPT_RELATIVE = Path("dist") / "renderHud.cjs"
_RENDER_BUILD_META_RELATIVE = Path("dist") / "renderHud.build.json"
_WELCOME_VIDEO_PUBLIC_ROOT = "/videos/welcome"
_WELCOME_VIDEO_GENERIC_ERROR = (
    "Il video di benvenuto non è ancora disponibile. Puoi riprovare la generazione."
)


class VideoJobsTableMissingError(RuntimeError):
    """Raised when the video_jobs table is not available yet."""


def _normalize_mode(mode: str) -> str:
    normalized = (mode or "").strip().lower()
    if normalized in {
        AffiliationVideoMode.REVIEW.value,
        AffiliationVideoMode.PAYMENT_PENDING.value,
        AffiliationVideoMode.APPROVED.value,
    }:
        return normalized
    return AffiliationVideoMode.REVIEW.value


def enqueue_affiliation_video_job(
    db: Session,
    *,
    application_id: int,
    mode: str,
    payload: dict[str, Any] | None = None,
) -> VideoJob | None:
    if not settings.AFFILIATION_VIDEO_ENABLED:
        logger.info(
            "affiliation_video_enqueue_skipped video_disabled application_id=%s mode=%s",
            application_id,
            mode,
        )
        return None

    normalized_mode = _normalize_mode(mode)
    relative_path, absolute_path = _target_video_path(application_id)
    all_jobs = (
        db.query(VideoJob)
        .filter(VideoJob.application_id == application_id)
        .order_by(VideoJob.requested_at.desc(), VideoJob.id.desc())
        .all()
    )
    same_mode_jobs = (
        [job for job in all_jobs if job.mode == normalized_mode]
    )

    for existing_job in same_mode_jobs:
        if existing_job.status in {
            VideoJobStatus.QUEUED.value,
            VideoJobStatus.PROCESSING.value,
        }:
            logger.info(
                "affiliation_video_job_reused_existing job_id=%s application_id=%s mode=%s status=%s requested_at=%s",
                existing_job.id,
                application_id,
                normalized_mode,
                existing_job.status,
                existing_job.requested_at.isoformat() if existing_job.requested_at else None,
            )
            return existing_job

    if _video_file_is_ready(absolute_path):
        reusable_job = same_mode_jobs[0] if same_mode_jobs else None
        if reusable_job is None and all_jobs:
            reusable_job = None
        if reusable_job is None:
            if all_jobs:
                reusable_job = None
            else:
                reusable_job = VideoJob(
                    application_id=application_id,
                    mode=normalized_mode,
                    status=VideoJobStatus.DONE.value,
                    payload_json=payload or {},
                )
                db.add(reusable_job)
        if reusable_job is None:
            pass
        else:
            reusable_job.status = VideoJobStatus.DONE.value
            reusable_job.output_rel_path = relative_path
            reusable_job.error_text = None
            reusable_job.finished_at = utcnow_naive()
            db.flush()
            logger.info(
                "affiliation_video_job_reused_ready job_id=%s application_id=%s mode=%s output_rel_path=%s",
                reusable_job.id,
                application_id,
                normalized_mode,
                relative_path,
            )
            return reusable_job

    job = VideoJob(
        application_id=application_id,
        mode=normalized_mode,
        status=VideoJobStatus.QUEUED.value,
        payload_json=payload or {},
    )
    db.add(job)
    db.flush()
    logger.info(
        "affiliation_video_job_created job_id=%s application_id=%s mode=%s requested_at=%s",
        job.id,
        application_id,
        normalized_mode,
        job.requested_at.isoformat() if job.requested_at else None,
    )
    return job


def video_job_output_url(job: VideoJob | None) -> str | None:
    if not job or not job.output_rel_path:
        return None
    rel = str(job.output_rel_path).replace("\\", "/").lstrip("/")
    if rel.startswith("welcome/"):
        return f"/videos/{rel}"
    if rel.startswith("affiliation-videos/"):
        return f"/uploads/{rel}"
    return f"/generated-videos/{rel}"


def serialize_video_job(job: VideoJob | None) -> dict[str, Any] | None:
    if job is None:
        return None
    return {
        "id": job.id,
        "application_id": job.application_id,
        "mode": job.mode,
        "status": job.status,
        "provider": job.provider,
        "output_url": video_job_output_url(job),
        "error_text": job.error_text,
        "requested_at": job.requested_at.isoformat() if job.requested_at else None,
        "started_at": job.started_at.isoformat() if job.started_at else None,
        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
    }


def _renderer_fingerprint_targets(renderer_dir: Path) -> list[Path]:
    return [
        renderer_dir / "package.json",
        renderer_dir / "package-lock.json",
        renderer_dir / "src" / "env.ts",
        renderer_dir / "src" / "renderHud.ts",
        renderer_dir / "src" / "audio",
        renderer_dir / "src" / "remotion",
        renderer_dir / "public",
    ]


def _iter_renderer_source_files(renderer_dir: Path) -> list[Path]:
    files: list[Path] = []
    for target in _renderer_fingerprint_targets(renderer_dir):
        if not target.exists():
            continue
        if target.is_file():
            files.append(target)
            continue
        files.extend(
            path
            for path in target.rglob("*")
            if path.is_file()
        )
    return sorted(files)


def _compute_renderer_source_fingerprint(renderer_dir: Path) -> str:
    # Non-security fingerprint: this only invalidates the local renderer build cache.
    digest = _new_non_security_sha1()  # nosec B324 - non-security cache fingerprint.
    files = _iter_renderer_source_files(renderer_dir)
    if not files:
        digest.update(b"missing-renderer-sources")
        return digest.hexdigest()

    for file_path in files:
        relative = file_path.relative_to(renderer_dir).as_posix()
        try:
            stats = file_path.stat()
        except OSError:
            continue
        digest.update(f"{relative}:{stats.st_size}:{int(stats.st_mtime)}\n".encode("utf-8"))
    return digest.hexdigest()


def _new_non_security_sha1():
    try:
        return hashlib.sha1(usedforsecurity=False)  # nosec B324 - non-security cache fingerprint.
    except TypeError:
        return hashlib.sha1()  # nosec B324 - compatibility fallback; non-security only.


def _resolve_directory(path: Path, *, label: str) -> Path:
    resolved = path.resolve()
    if not resolved.exists() or not resolved.is_dir():
        raise RuntimeError(f"{label} directory not found: {resolved}")
    return resolved


def _resolve_child_path(path: Path, parent: Path, *, label: str) -> Path:
    resolved = path.resolve()
    try:
        resolved.relative_to(parent)
    except ValueError as exc:
        raise RuntimeError(f"{label} must stay inside {parent}") from exc
    return resolved


def _path_is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def _read_renderer_build_meta(meta_path: Path) -> dict[str, Any] | None:
    try:
        raw = meta_path.read_text(encoding="utf-8")
    except OSError:
        return None
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _write_renderer_build_meta(
    meta_path: Path,
    *,
    source_fingerprint: str,
    render_script: Path,
) -> None:
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source_fingerprint": source_fingerprint,
        "built_at": utcnow_naive().isoformat(),
        "render_script_mtime": int(render_script.stat().st_mtime),
    }
    meta_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _ensure_renderer_build(renderer_dir: Path) -> Path:
    renderer_root = _resolve_directory(renderer_dir, label="Renderer")
    render_script = _resolve_child_path(
        renderer_root / _RENDER_SCRIPT_RELATIVE,
        renderer_root,
        label="Render script",
    )
    build_meta_path = _resolve_child_path(
        renderer_root / _RENDER_BUILD_META_RELATIVE,
        renderer_root,
        label="Render build metadata",
    )
    source_fingerprint = _compute_renderer_source_fingerprint(renderer_root)
    build_meta = _read_renderer_build_meta(build_meta_path)

    if (
        render_script.exists()
        and build_meta
        and build_meta.get("source_fingerprint") == source_fingerprint
    ):
        logger.info(
            "affiliation_video_build_cache_hit renderer_dir=%s source_fingerprint=%s",
            renderer_root,
            source_fingerprint,
        )
        return render_script

    npm_binary = "npm.cmd" if os.name == "nt" else "npm"
    build_started_at = utcnow_naive()
    rebuild_reason = "missing_dist"
    if render_script.exists() and not build_meta:
        rebuild_reason = "missing_build_meta"
    elif render_script.exists():
        rebuild_reason = "source_fingerprint_changed"
    logger.info(
        "affiliation_video_build_start renderer_dir=%s source_fingerprint=%s rebuild_reason=%s",
        renderer_root,
        source_fingerprint,
        rebuild_reason,
    )
    subprocess.run(
        [npm_binary, "run", "build"],
        cwd=str(renderer_root),
        check=True,
        capture_output=True,
        text=True,
    )

    if not render_script.exists():
        raise RuntimeError("Renderer build completed but dist/renderHud.cjs is missing.")
    # The build can regenerate fingerprinted inputs (the asset copies produced by
    # scripts/sync-assets.cjs live under public/ and the SFX directories), so the
    # meta must describe the post-build tree. Persisting the pre-build value would
    # make every following job rebuild and would defeat the Remotion bundle cache.
    _write_renderer_build_meta(
        build_meta_path,
        source_fingerprint=_compute_renderer_source_fingerprint(renderer_root),
        render_script=render_script,
    )
    build_ms = int((utcnow_naive() - build_started_at).total_seconds() * 1000)
    logger.info(
        "affiliation_video_build_end renderer_dir=%s build_ms=%s source_fingerprint=%s",
        renderer_root,
        build_ms,
        source_fingerprint,
    )
    return render_script


def _resolve_frontend_base() -> str:
    configured = (settings.FRONTEND_URL or "").strip().rstrip("/")
    if configured:
        return configured
    return (settings.BASE_URL or "").strip().rstrip("/")


def _build_logo_url(application: AffiliationApplication) -> str:
    frontend_base = _resolve_frontend_base()
    # Reuse website logo as default when no dedicated organization logo exists yet.
    if frontend_base:
        return f"{frontend_base}/logo-transparent.png"
    return ""


def public_welcome_video_url(application_id: int) -> str:
    return f"{_WELCOME_VIDEO_PUBLIC_ROOT}/{application_id}.mp4"


def _target_video_path(application_id: int) -> tuple[str, Path]:
    output_root = _resolve_directory(
        Path(settings.AFFILIATION_VIDEO_OUTPUT_DIR),
        label="Affiliation video output",
    )
    file_name = f"{application_id}.mp4"
    relative = os.path.join("welcome", file_name)
    absolute = _resolve_child_path(
        output_root / file_name,
        output_root,
        label="Affiliation video output path",
    )
    absolute.parent.mkdir(parents=True, exist_ok=True)
    return relative.replace("\\", "/"), absolute


def _video_file_is_ready(path: Path) -> bool:
    try:
        return path.is_file() and path.stat().st_size > 0
    except OSError:
        return False


def _sanitize_welcome_video_error(error_text: str | None) -> str | None:
    if not (error_text or "").strip():
        return None
    return _WELCOME_VIDEO_GENERIC_ERROR


def resolve_welcome_video_state(
    *,
    application_id: int,
    latest_job: VideoJob | None,
) -> dict[str, Any]:
    _relative_path, absolute_path = _target_video_path(application_id)
    if _video_file_is_ready(absolute_path):
        return {
            "welcome_video_ready": True,
            "welcome_video_url": public_welcome_video_url(application_id),
            "welcome_video_error": None,
        }

    return {
        "welcome_video_ready": False,
        "welcome_video_url": video_job_output_url(latest_job),
        "welcome_video_error": _sanitize_welcome_video_error(
            latest_job.error_text if latest_job else None
        ),
    }


def _extract_json_line(stdout: str) -> dict[str, Any]:
    lines = [line.strip() for line in (stdout or "").splitlines() if line.strip()]
    for line in reversed(lines):
        if not line.startswith("{"):
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    raise RuntimeError("Renderer output did not include a JSON payload.")


def _render_job(db: Session, job: VideoJob) -> None:
    started_processing_at = utcnow_naive()
    queue_wait_ms: int | None = None
    if job.requested_at and job.started_at:
        queue_wait_ms = max(
            0,
            int((job.started_at - job.requested_at).total_seconds() * 1000),
        )
    logger.info(
        "affiliation_video_render_start job_id=%s application_id=%s mode=%s queue_wait_ms=%s",
        job.id,
        job.application_id,
        job.mode,
        queue_wait_ms,
    )
    application = (
        db.query(AffiliationApplication)
        .filter(AffiliationApplication.id == job.application_id)
        .first()
    )
    if application is None:
        job.status = VideoJobStatus.FAILED.value
        job.error_text = "Application not found"
        job.finished_at = utcnow_naive()
        return

    renderer_dir = _resolve_directory(Path(settings.AFFILIATION_VIDEO_RENDERER_DIR), label="Renderer")

    org_name = (
        (application.organization_name or "").strip()
        or (application.organization_legal_name or "").strip()
        or f"Applicazione #{application.id}"
    )
    logo_url = _build_logo_url(application)
    relative_path, absolute_path = _target_video_path(application.id)
    existing_done_same_mode = (
        db.query(VideoJob)
        .filter(
            VideoJob.application_id == application.id,
            VideoJob.mode == job.mode,
            VideoJob.status == VideoJobStatus.DONE.value,
            VideoJob.id != job.id,
        )
        .order_by(VideoJob.finished_at.desc(), VideoJob.id.desc())
        .first()
    )
    if existing_done_same_mode is not None and _video_file_is_ready(absolute_path):
        job.status = VideoJobStatus.DONE.value
        job.output_rel_path = relative_path
        job.error_text = None
        job.finished_at = utcnow_naive()
        return

    # Snapshot command inputs and release the read transaction before build
    # or rendering. These subprocesses can outlive the DB idle timeout.
    application_id = application.id
    mode = _normalize_mode(job.mode)
    db.commit()
    render_script = _ensure_renderer_build(renderer_dir)
    command = [
        "node",
        str(render_script),
        "--orgId",
        str(application_id),
        "--orgName",
        org_name,
        "--mode",
        mode,
        "--template",
        "personalized",
        "--output",
        str(absolute_path),
    ]
    if logo_url:
        command.extend(["--logoUrl", logo_url])

    result = subprocess.run(
        command,
        cwd=str(renderer_dir),
        capture_output=True,
        text=True,
    )
    payload: dict[str, Any] | None = None
    try:
        payload = _extract_json_line(result.stdout)
    except Exception:
        payload = None

    finalize_started_at = utcnow_naive()
    logger.info(
        "affiliation_video_finalize_start job_id=%s application_id=%s output=%s renderer_output=%s",
        job.id,
        job.application_id,
        absolute_path,
        str(payload.get("path")) if payload else None,
    )
    source_path = Path(str(payload.get("path") or "").strip()) if payload else absolute_path
    if source_path and _video_file_is_ready(source_path):
        resolved_source = source_path.resolve()
        allowed_roots = [
            Path(settings.AFFILIATION_VIDEO_OUTPUT_DIR).resolve(),
            renderer_dir.resolve(),
        ]
        if not any(_path_is_relative_to(resolved_source, root) for root in allowed_roots):
            raise RuntimeError("Renderer output path is outside allowed video directories.")
        if resolved_source != absolute_path.resolve():
            absolute_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(resolved_source, absolute_path)
    finalize_ms = int((utcnow_naive() - finalize_started_at).total_seconds() * 1000)
    logger.info(
        "affiliation_video_finalize_end job_id=%s application_id=%s finalize_ms=%s output_ready=%s",
        job.id,
        job.application_id,
        finalize_ms,
        _video_file_is_ready(absolute_path),
    )

    file_ready = _video_file_is_ready(absolute_path)
    if file_ready:
        if result.returncode != 0:
            logger.warning(
                "affiliation_video_renderer_non_zero_but_file_ready job_id=%s application_id=%s returncode=%s",
                job.id,
                job.application_id,
                result.returncode,
            )
        job.status = VideoJobStatus.DONE.value
        job.output_rel_path = relative_path
        job.error_text = None
        job.finished_at = utcnow_naive()
        processing_ms = int((job.finished_at - (job.started_at or started_processing_at)).total_seconds() * 1000)
        total_ms = None
        if job.requested_at:
            total_ms = int((job.finished_at - job.requested_at).total_seconds() * 1000)
        logger.info(
            "affiliation_video_render_end job_id=%s application_id=%s mode=%s processing_ms=%s total_ms=%s renderer_timings=%s render_concurrency_resolved=%s bundle_cache_hit=%s parallel_encoding=%s slowest_frames=%s total_frames=%s cpu_info=%s bundle_fingerprint=%s",
            job.id,
            job.application_id,
            job.mode,
            processing_ms,
            total_ms,
            payload.get("timingsMs") if isinstance(payload, dict) else None,
            payload.get("renderConcurrencyResolved") if isinstance(payload, dict) else None,
            payload.get("bundleCacheHit") if isinstance(payload, dict) else None,
            payload.get("parallelEncoding") if isinstance(payload, dict) else None,
            payload.get("slowestFrames") if isinstance(payload, dict) else None,
            payload.get("totalFrames") if isinstance(payload, dict) else None,
            payload.get("cpuInfo") if isinstance(payload, dict) else None,
            payload.get("bundleFingerprint") if isinstance(payload, dict) else None,
        )
        return

    if result.returncode != 0:
        stderr = (result.stderr or "").strip()
        stdout = (result.stdout or "").strip()
        details = stderr or stdout or "renderer exited non-zero"
        raise RuntimeError(
            f"Renderer exited with code {result.returncode}: {details[:1000]}"
        )

    job.status = VideoJobStatus.FAILED.value
    job.error_text = "Renderer completed without producing the expected MP4 output."
    job.finished_at = utcnow_naive()


def _error_mentions_missing_video_jobs_table(exc: Exception) -> bool:
    message = str(exc).lower()
    if "video_jobs" not in message:
        return False
    return (
        "undefinedtable" in message
        or "does not exist" in message
        or "no such table" in message
    )


def _claim_jobs_for_processing(db: Session, batch_limit: int) -> list[VideoJob]:
    claimed_ids: list[int] = []
    bind = db.get_bind()
    dialect_name = (bind.dialect.name or "").lower() if bind is not None else ""

    try:
        for _ in range(batch_limit):
            query = (
                db.query(VideoJob)
                .filter(VideoJob.status == VideoJobStatus.QUEUED.value)
                .order_by(VideoJob.requested_at.asc(), VideoJob.id.asc())
            )
            if dialect_name != "sqlite":
                query = query.with_for_update(skip_locked=True)

            job = query.first()
            if job is None:
                break

            job.status = VideoJobStatus.PROCESSING.value
            job.started_at = utcnow_naive()
            job.finished_at = None
            job.error_text = None
            db.flush()
            if job.id is not None:
                claimed_ids.append(int(job.id))

        db.commit()
    except (ProgrammingError, OperationalError) as exc:
        db.rollback()
        if _error_mentions_missing_video_jobs_table(exc):
            raise VideoJobsTableMissingError(
                "video_jobs table missing — run alembic upgrade head"
            ) from exc
        raise

    if not claimed_ids:
        return []

    jobs = (
        db.query(VideoJob)
        .filter(VideoJob.id.in_(claimed_ids))
        .order_by(VideoJob.requested_at.asc(), VideoJob.id.asc())
        .all()
    )
    for job in jobs:
        queue_wait_ms: int | None = None
        if job.requested_at and job.started_at:
            queue_wait_ms = max(
                0,
                int((job.started_at - job.requested_at).total_seconds() * 1000),
            )
        logger.info(
            "affiliation_video_job_claimed job_id=%s application_id=%s mode=%s requested_at=%s started_at=%s queue_wait_ms=%s",
            job.id,
            job.application_id,
            job.mode,
            job.requested_at.isoformat() if job.requested_at else None,
            job.started_at.isoformat() if job.started_at else None,
            queue_wait_ms,
        )
    return jobs


def process_video_jobs_once(limit: int | None = None) -> dict[str, int]:
    if not settings.AFFILIATION_VIDEO_ENABLED:
        return {"claimed": 0, "done": 0, "failed": 0}

    batch_limit = max(1, int(limit or 1))
    stats = {"claimed": 0, "done": 0, "failed": 0}

    with SessionLocal() as db:
        jobs = _claim_jobs_for_processing(db, batch_limit)
        stats["claimed"] = len(jobs)

        for job in jobs:
            try:
                _render_job(db, job)
                db.commit()
                if job.status == VideoJobStatus.DONE.value:
                    stats["done"] += 1
                    logger.info(
                        "affiliation_video_job_done job_id=%s application_id=%s mode=%s",
                        job.id,
                        job.application_id,
                        job.mode,
                    )
                else:
                    stats["failed"] += 1
                    logger.warning(
                        "affiliation_video_job_marked_failed job_id=%s application_id=%s mode=%s error=%s",
                        job.id,
                        job.application_id,
                        job.mode,
                        job.error_text,
                    )
            except Exception as exc:
                db.rollback()
                failed_job = db.query(VideoJob).filter(VideoJob.id == job.id).first()
                if failed_job is not None:
                    failed_job.status = VideoJobStatus.FAILED.value
                    failed_job.error_text = str(exc)
                    failed_job.finished_at = utcnow_naive()
                    db.commit()
                stats["failed"] += 1
                logger.exception(
                    "affiliation_video_job_failed job_id=%s application_id=%s",
                    job.id,
                    job.application_id,
                )

    return stats
