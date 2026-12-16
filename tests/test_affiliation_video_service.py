import json
import subprocess
import uuid
from datetime import datetime
from pathlib import Path

from app.config import settings
from app.db import SessionLocal
from app.models_affiliation import (
    AffiliationApplication,
    AffiliationApplicationStatus,
    AffiliationDocsStatus,
    AffiliationPaymentStatus,
    AffiliationVideoMode,
    VideoJob,
    VideoJobStatus,
)
from app.services import affiliation_video as affiliation_video_service


def test_process_video_job_marks_done_when_file_exists_even_with_non_zero_exit(
    monkeypatch,
    tmp_path,
):
    renderer_dir = tmp_path / "renderer"
    renderer_dir.mkdir(parents=True, exist_ok=True)
    output_dir = tmp_path / "welcome"
    output_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(settings, "AFFILIATION_VIDEO_ENABLED", True, raising=False)
    monkeypatch.setattr(
        settings,
        "AFFILIATION_VIDEO_RENDERER_DIR",
        str(renderer_dir),
        raising=False,
    )
    monkeypatch.setattr(
        settings,
        "AFFILIATION_VIDEO_OUTPUT_DIR",
        str(output_dir),
        raising=False,
    )

    render_script = renderer_dir / "dist" / "renderHud.cjs"
    render_script.parent.mkdir(parents=True, exist_ok=True)
    render_script.write_text("// test renderer", encoding="utf-8")

    render_sessions = []
    original_render = affiliation_video_service._render_job

    def inspect_render_session(db, job):
        render_sessions.append(db)
        return original_render(db, job)

    def fake_build(_renderer_dir):
        assert not render_sessions[-1].in_transaction(), "Build must not hold an idle DB transaction"
        return render_script

    monkeypatch.setattr(affiliation_video_service, "_render_job", inspect_render_session)
    monkeypatch.setattr(affiliation_video_service, "_ensure_renderer_build", fake_build)

    def fake_run(command, cwd=None, capture_output=None, text=None, **kwargs):
        assert not render_sessions[-1].in_transaction(), "Rendering must not hold an idle DB transaction"
        assert isinstance(command, list)
        assert kwargs.get("shell") in {None, False}
        output_path = Path(command[command.index("--output") + 1])
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(b"synthetic-mp4")
        stdout = json.dumps({"path": str(output_path)})
        return subprocess.CompletedProcess(
            args=command,
            returncode=23,
            stdout=stdout,
            stderr="renderer warned but produced output",
        )

    monkeypatch.setattr(affiliation_video_service.subprocess, "run", fake_run)

    with SessionLocal() as db:
        application = AffiliationApplication(
            public_token=f"video-worker-{uuid.uuid4().hex[:12]}",
            status=AffiliationApplicationStatus.UNDER_REVIEW.value,
            docs_status=AffiliationDocsStatus.PENDING.value,
            payment_status=AffiliationPaymentStatus.CHECKOUT_PENDING.value,
            payment_amount_cents=9000,
            organization_name="Associazione Video Worker",
            applicant_email=f"video-worker-{uuid.uuid4().hex[:10]}@example.com",
        )
        db.add(application)
        db.flush()

        job = VideoJob(
            application_id=application.id,
            mode=AffiliationVideoMode.REVIEW.value,
            status=VideoJobStatus.QUEUED.value,
            payload_json={"trigger": "test"},
            requested_at=datetime(2000, 1, 1),
        )
        db.add(job)
        db.commit()
        job_id = int(job.id)
        application_id = int(application.id)

    stats = affiliation_video_service.process_video_jobs_once(limit=1)

    assert stats == {"claimed": 1, "done": 1, "failed": 0}

    with SessionLocal() as db:
        updated_job = db.query(VideoJob).filter(VideoJob.id == job_id).first()
        assert updated_job is not None
        assert updated_job.status == VideoJobStatus.DONE.value
        assert updated_job.output_rel_path == f"welcome/{application_id}.mp4"
        assert updated_job.error_text is None


def test_renderer_source_fingerprint_is_stable_non_security_checksum(tmp_path):
    renderer_dir = tmp_path / "renderer"
    src_dir = renderer_dir / "src"
    src_dir.mkdir(parents=True)
    (renderer_dir / "package.json").write_text('{"scripts":{"build":"vite build"}}', encoding="utf-8")
    (src_dir / "renderHud.ts").write_text("export const value = 1;", encoding="utf-8")

    first = affiliation_video_service._compute_renderer_source_fingerprint(renderer_dir)
    second = affiliation_video_service._compute_renderer_source_fingerprint(renderer_dir)

    assert first == second
    assert len(first) == 40


def test_ensure_renderer_build_persists_post_build_fingerprint(monkeypatch, tmp_path):
    """A build that regenerates fingerprinted inputs must not force a rebuild.

    `npm run build` runs scripts/sync-assets.cjs, which writes copies under
    `public/` and the SFX directories. Those paths are fingerprinted, so storing
    the pre-build fingerprint would make every following job rebuild and would
    defeat the Remotion bundle cache.
    """
    renderer_dir = tmp_path / "renderer"
    src_dir = renderer_dir / "src"
    src_dir.mkdir(parents=True)
    (renderer_dir / "package.json").write_text('{"scripts":{"build":"node sync"}}', encoding="utf-8")
    (src_dir / "renderHud.ts").write_text("export const value = 1;", encoding="utf-8")
    pre_build_fingerprint = affiliation_video_service._compute_renderer_source_fingerprint(
        renderer_dir
    )

    def fake_build(command, cwd=None, capture_output=None, text=None, **kwargs):
        assert command[1:] == ["run", "build"]
        public_dir = renderer_dir / "public"
        public_dir.mkdir(parents=True, exist_ok=True)
        (public_dir / "logo-transparent.png").write_bytes(b"generated-logo")
        render_script = renderer_dir / "dist" / "renderHud.cjs"
        render_script.parent.mkdir(parents=True, exist_ok=True)
        render_script.write_text("// built", encoding="utf-8")
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="", stderr="")

    monkeypatch.setattr(affiliation_video_service.subprocess, "run", fake_build)

    render_script = affiliation_video_service._ensure_renderer_build(renderer_dir)

    assert render_script.exists()
    meta = affiliation_video_service._read_renderer_build_meta(
        renderer_dir / affiliation_video_service._RENDER_BUILD_META_RELATIVE
    )
    assert meta is not None
    post_build_fingerprint = affiliation_video_service._compute_renderer_source_fingerprint(
        renderer_dir
    )
    assert post_build_fingerprint != pre_build_fingerprint
    assert meta["source_fingerprint"] == post_build_fingerprint

    build_calls: list[list[str]] = []

    def counting_build(command, cwd=None, capture_output=None, text=None, **kwargs):
        build_calls.append(command)
        return fake_build(command, cwd=cwd, capture_output=capture_output, text=text, **kwargs)

    monkeypatch.setattr(affiliation_video_service.subprocess, "run", counting_build)
    affiliation_video_service._ensure_renderer_build(renderer_dir)

    assert build_calls == []


def test_process_video_job_rejects_renderer_output_outside_allowed_directories(
    monkeypatch,
    tmp_path,
):
    renderer_dir = tmp_path / "renderer"
    renderer_dir.mkdir(parents=True, exist_ok=True)
    output_dir = tmp_path / "welcome"
    output_dir.mkdir(parents=True, exist_ok=True)
    outside_dir = tmp_path / "outside"
    outside_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(settings, "AFFILIATION_VIDEO_ENABLED", True, raising=False)
    monkeypatch.setattr(
        settings,
        "AFFILIATION_VIDEO_RENDERER_DIR",
        str(renderer_dir),
        raising=False,
    )
    monkeypatch.setattr(
        settings,
        "AFFILIATION_VIDEO_OUTPUT_DIR",
        str(output_dir),
        raising=False,
    )

    render_script = renderer_dir / "dist" / "renderHud.cjs"
    render_script.parent.mkdir(parents=True, exist_ok=True)
    render_script.write_text("// test renderer", encoding="utf-8")
    monkeypatch.setattr(
        affiliation_video_service,
        "_ensure_renderer_build",
        lambda _renderer_dir: render_script,
    )

    def fake_run(command, cwd=None, capture_output=None, text=None, **kwargs):
        assert isinstance(command, list)
        assert kwargs.get("shell") in {None, False}
        outside_output = outside_dir / "rendered.mp4"
        outside_output.write_bytes(b"synthetic-mp4")
        stdout = json.dumps({"path": str(outside_output)})
        return subprocess.CompletedProcess(
            args=command,
            returncode=0,
            stdout=stdout,
            stderr="",
        )

    monkeypatch.setattr(affiliation_video_service.subprocess, "run", fake_run)

    with SessionLocal() as db:
        application = AffiliationApplication(
            public_token=f"video-worker-outside-{uuid.uuid4().hex[:12]}",
            status=AffiliationApplicationStatus.UNDER_REVIEW.value,
            docs_status=AffiliationDocsStatus.PENDING.value,
            payment_status=AffiliationPaymentStatus.CHECKOUT_PENDING.value,
            payment_amount_cents=9000,
            organization_name="Associazione Video Worker",
            applicant_email=f"video-worker-{uuid.uuid4().hex[:10]}@example.com",
        )
        db.add(application)
        db.flush()

        job = VideoJob(
            application_id=application.id,
            mode=AffiliationVideoMode.REVIEW.value,
            status=VideoJobStatus.QUEUED.value,
            payload_json={"trigger": "test"},
            requested_at=datetime(2000, 1, 1),
        )
        db.add(job)
        db.commit()
        job_id = int(job.id)

    stats = affiliation_video_service.process_video_jobs_once(limit=1)

    assert stats == {"claimed": 1, "done": 0, "failed": 1}

    with SessionLocal() as db:
        updated_job = db.query(VideoJob).filter(VideoJob.id == job_id).first()
        assert updated_job is not None
        assert updated_job.status == VideoJobStatus.FAILED.value
        assert "outside allowed video directories" in (updated_job.error_text or "")
