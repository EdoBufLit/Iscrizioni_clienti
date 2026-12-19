from __future__ import annotations

from app.time_utils import utcnow_naive
import csv
import io
import uuid
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal

from sqlalchemy import event

from app.db import SessionLocal, engine
from app.models import AdminRole, AdminUser, Member, MemberStatus, Organization
from app.services.member_exports import iter_members_csv
from app.services.member_imports import commit_member_import, parse_member_import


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


def _org_admin(db):
    suffix = uuid.uuid4().hex[:10]
    org = Organization(
        name=f"Import fase3 {suffix}",
        slug=f"import-phase3-{suffix}",
        is_active=True,
    )
    db.add(org)
    db.flush()
    admin = AdminUser(
        email=f"import-admin-{suffix}@example.com",
        org_id=org.id,
        role=AdminRole.ORG_ADMIN,
        is_active=True,
    )
    db.add(admin)
    db.commit()
    return org, admin


def test_d09_import_preview_and_commit_use_bounded_identifier_queries():
    db = SessionLocal()
    try:
        org, admin = _org_admin(db)
        existing = [
            Member(
                org_id=org.id,
                first_name="Esistente",
                last_name=str(index),
                email=f"existing-{org.id}-{index}@example.com",
                status=MemberStatus.ACTIVE,
            )
            for index in range(250)
        ]
        db.add_all(existing)
        db.commit()

        rows = ["nome;cognome;email"]
        for index in range(300):
            rows.append(
                f"Nome;Cognome {index:05};new-{org.id}-{index}@example.com"
            )
        # Include one existing and one duplicate-file identifier to preserve
        # duplicate precedence and row errors.
        rows.append(
            f"Duplicato;Esistente;existing-{org.id}-0@example.com"
        )
        rows.append(
            f"Duplicato;File;new-{org.id}-0@example.com"
        )
        content = "\n".join(rows).encode("utf-8")
        batch = parse_member_import(db, organization=org, admin=admin, content=content)
        db.commit()
        assert batch.total_rows == 302
        assert batch.valid_rows == 300
        assert batch.error_rows == 2
        row_errors = {
            row.row_number: [error["code"] for error in (row.errors_json or [])]
            for row in batch.rows
        }
        assert "duplicate_existing" in row_errors[302]
        assert "duplicate_file" in row_errors[303]

        with capture_selects() as statements:
            created = commit_member_import(
                db,
                batch=batch,
                admin=admin,
                policy="valid_only",
                activation_mode="pending",
            )
        db.commit()
        assert created == 300
        # The old implementation executed two SELECTs per valid row (600 here).
        assert len(statements) <= 10, len(statements)
        assert db.query(Member).filter(Member.import_batch_id == batch.id).count() == 300
    finally:
        db.rollback()
        db.close()


def test_d09_csv_export_streams_bounded_chunks_without_full_materialization():
    db = SessionLocal()
    try:
        org, admin = _org_admin(db)
        db.add_all(
            [
                Member(
                    org_id=org.id,
                    first_name="=Formula",
                    last_name=f"Socio {index:05}",
                    email=f"export-{org.id}-{index}@example.com",
                    fiscal_code=f"RSSMRA{index % 100:02d}A01H501Z",
                    status=MemberStatus.ACTIVE,
                    card_no=10000 + index,
                    card_year=utcnow_naive().year,
                    joined_at=datetime(2026, 1, 1),
                )
                for index in range(1200)
            ]
        )
        db.commit()
        org_id = org.id
        generator = iter_members_csv(org_id=org_id, now=utcnow_naive(), chunk_size=250)
        first_chunk = next(generator)
        assert first_chunk.startswith("\ufeffNome;Cognome;Email;")
        assert "\r\n" in first_chunk
        # Header is yielded before any member row is fetched.
        rest = "".join(generator)
        data = first_chunk + rest
        parsed = list(csv.reader(io.StringIO(data.lstrip("\ufeff")), delimiter=";"))
        assert len(parsed) == 1201
        assert parsed[1][0] == "'=Formula"
        assert parsed[1][1] == "Socio 00000"
        assert parsed[1][7] == "2026-01-01"
        assert parsed[-1][1] == "Socio 01199"
        assert len(first_chunk) < 64 * 1024
    finally:
        db.rollback()
        db.close()
