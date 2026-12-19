"""Reproducible SQLite import/export benchmarks for Phase 3 D09."""

from __future__ import annotations

from app.time_utils import utcnow_naive
import gc
import json
import os
import shutil
import statistics
import sys
import tempfile
import time
import tracemalloc
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from uuid import uuid4

TMP_DIR = Path(tempfile.mkdtemp(prefix="assonam-phase3-io-"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{(TMP_DIR / 'bench.db').as_posix()}"
os.environ.setdefault("SECRET_KEY", "phase3-io-benchmark-secret")
os.environ.setdefault("BASE_URL", "http://testserver")
os.environ.setdefault("UPLOAD_DIR", str(TMP_DIR / "uploads"))
os.environ.setdefault("SUMUP_CREDENTIALS_ENCRYPTION_KEY", "phase3-io-benchmark-key-32b")
os.environ.setdefault("AFFILIAZIONE_ENABLED", "true")
os.environ.setdefault("ENABLE_STRIPE_CONNECT_DEMO", "true")

from sqlalchemy import event  # noqa: E402

from app.db import SessionLocal, engine  # noqa: E402
from app.models import AdminRole, AdminUser, Organization  # noqa: E402
from app.services.member_exports import iter_members_csv  # noqa: E402
from app.services.member_imports import commit_member_import, parse_member_import  # noqa: E402
from init_db import init_db  # noqa: E402

init_db()


@contextmanager
def capture_selects():
    statements: list[str] = []

    def before(_conn, _cursor, statement, _parameters, _context, _executemany):
        if statement.lstrip().upper().startswith(("SELECT", "WITH")):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", before)
    try:
        yield statements
    finally:
        event.remove(engine, "before_cursor_execute", before)


def timer(call, repeats=2):
    timings = []
    result = None
    selects = 0
    runs = max(1, repeats)
    for index in range(runs):
        gc.collect()
        with capture_selects() as statements:
            started = time.perf_counter()
            result = call()
            elapsed = (time.perf_counter() - started) * 1000
        selects = len(statements)
        timings.append(elapsed)
    return result, selects, statistics.median(timings)


def main():
    sizes = [100, 1000, 5000]
    db = SessionLocal()
    try:
        suffix = uuid4().hex[:8]
        org = Organization(name=f"Bench IO {suffix}", slug=f"bench-io-{suffix}", is_active=True)
        db.add(org)
        db.flush()
        admin = AdminUser(email=f"io-{suffix}@example.com", org_id=org.id, role=AdminRole.ORG_ADMIN, is_active=True)
        db.add(admin)
        db.commit()
        results = []
        for size in sizes:
            rows = ["nome;cognome;email"]
            rows.extend(
                f"Nome;Cognome {index:05};bench-{suffix}-{size}-{index}@example.com"
                for index in range(size)
            )
            content = "\n".join(rows).encode("utf-8")
            parse_result, preview_selects, preview_ms = timer(
                lambda: parse_member_import(db, organization=org, admin=admin, content=content), repeats=1
            )
            db.commit()
            commit_result, commit_selects, commit_ms = timer(
                lambda: commit_member_import(
                    db, batch=parse_result, admin=admin, policy="valid_only", activation_mode="pending"
                ),
                repeats=1,
            )
            db.commit()
            results.append({
                "size": size,
                "preview_selects": preview_selects,
                "preview_ms": round(preview_ms, 2),
                "preview_valid_rows": parse_result.valid_rows,
                "commit_selects": commit_selects,
                "commit_ms": round(commit_ms, 2),
                "commit_imported": commit_result,
                "legacy_commit_select_upper_bound": 2 * size,
            })
        from app.models import Member, MemberStatus
        from sqlalchemy import insert
        table = Member.__table__
        for size in sizes + [50000]:
            export_suffix = f"{suffix}-{size}"
            export_org = Organization(
                name=f"Bench Export {export_suffix}",
                slug=f"bench-export-{export_suffix}",
                is_active=True,
            )
            db.add(export_org)
            db.flush()
            rows = [
                {"org_id": export_org.id, "first_name": "Export", "last_name": f"Socio {i:05}",
                 "email": f"export-{export_suffix}-{i}@example.com",
                 "status": MemberStatus.ACTIVE.value,
                 "card_no": 500000 + i, "card_year": utcnow_naive().year,
                 "card_namespace": "digital", "joined_at": datetime(2026, 1, 1)}
                for i in range(size)
            ]
            for start in range(0, size, 5000):
                db.execute(insert(table), rows[start:start + 5000])
            db.commit()
            gc.collect()
            tracemalloc.start()
            started = time.perf_counter()
            first_byte_ms = None
            chunks = 0
            total_bytes = 0
            for chunk in iter_members_csv(org_id=export_org.id, now=utcnow_naive(), chunk_size=500):
                if first_byte_ms is None:
                    first_byte_ms = (time.perf_counter() - started) * 1000
                chunks += 1
                total_bytes += len(chunk.encode("utf-8"))
            elapsed_ms = (time.perf_counter() - started) * 1000
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            results.append({
                "size": size,
                "export_first_byte_ms": round(first_byte_ms or 0, 2),
                "export_total_ms": round(elapsed_ms, 2),
                "export_chunks": chunks,
                "export_bytes": total_bytes,
                "export_peak_memory_bytes": peak,
            })
        for item in results:
            print(json.dumps(item, ensure_ascii=False), flush=True)
    finally:
        db.close()
        engine.dispose()
        shutil.rmtree(TMP_DIR, ignore_errors=True)


if __name__ == "__main__":
    main()
