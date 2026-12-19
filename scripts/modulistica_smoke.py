"""Serve the built SPA against one disposable PostgreSQL schema for Playwright."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from uuid import uuid4

from test_env import ROOT, postgres_test_env

sys.path.insert(0, str(ROOT))


def smoke():
    release = "--release4" in sys.argv
    import uvicorn
    from sqlalchemy import create_engine, text
    from starlette.requests import Request

    env = postgres_test_env()
    schema = "modulistica_" + uuid4().hex
    control = create_engine(env["DATABASE_URL"])
    with control.begin() as conn:
        assert conn.scalar(text("select current_database()")) == "stock_tests"
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
    try:
        with TemporaryDirectory() as uploads:
            url = "http://127.0.0.1:18470"
            env.update(UPLOAD_DIR=uploads, BASE_URL=url, FRONTEND_URL=url)
            env["DATABASE_URL"] += "?options=-csearch_path%3D" + schema
            os.environ.update(env)
            from app.db import Base, SessionLocal, engine
            from app.main import app
            from app.models import AdminRole, AdminUser, Member, Organization
            from app.services.modulistica.jobs import start_worker
            from app.services.org_admin_sessions import (
                ORG_ADMIN_SESSION_COOKIE,
                create_org_admin_persistent_session,
            )
            from app.services.super_admin_auth import (
                SUPER_ADMIN_SESSION_COOKIE,
                create_super_admin_session,
            )
            from app.time_utils import utcnow_naive

            with engine.begin() as conn:
                assert conn.scalar(text("select current_schema()")) == schema
                Base.metadata.create_all(conn)
            with SessionLocal() as db:
                org = Organization(
                    name="Circolo Aurora",
                    slug="aurora",
                    email="segreteria@example.org",
                    city="Bologna",
                    communications_enabled=True,
                )
                db.add(org)
                db.flush()
                user = AdminUser(org_id=org.id, email="ufficio@example.org")
                root = AdminUser(
                    role=AdminRole.SUPER_ADMIN, email="catalogo@example.org"
                )
                db.add_all([user, root])
                db.flush()
                org_cookie = create_org_admin_persistent_session(
                    db, user, mfa_verified=True
                )[1]
                super_cookie = create_super_admin_session(
                    db,
                    root,
                    Request({"type": "http", "headers": []}),
                    mfa_verified=True,
                )[1]
                for i in range(36):
                    db.add(
                        Member(
                            org_id=org.id,
                            first_name=["Giulia", "Luca", "Ada", "Leo"][i % 4],
                            last_name="Esempio "
                            + (str(i + 1) if i < 35 else "CognomeMoltoLungo" * 5),
                            email=f"socio{i}@example.org",
                            status="active",
                            membership_type="annual",
                            card_no=i + 501,
                            card_year=2026,
                            joined_at=utcnow_naive(),
                        )
                    )
                if release:
                    from datetime import timedelta
                    from app.models import AccountingAllocation, AccountingReceipt, Booking
                    from app.security import get_password_hash

                    db.flush()
                    member = db.query(Member).filter_by(email="socio0@example.org").one()
                    member.password_hash = get_password_hash("TestPass123!")
                    member.card_year = utcnow_naive().year
                    db.add(Booking(association_id=org.id, member_id=member.id, customer_name="Giulia",
                                   booking_date=utcnow_naive().date()+timedelta(days=2),
                                   booking_time="20:00", party_size=3, status="confirmed"))
                    receipt = AccountingReceipt(org_id=org.id, amount_cents=5000, method="cash",
                                                paid_on=utcnow_naive().date(), source="manual",
                                                reference="INC-33", description="Acconto quota")
                    db.add(receipt)
                    db.flush()
                    db.add(AccountingAllocation(org_id=org.id, receipt_id=receipt.id, member_id=member.id,
                                                member_name="Giulia Esempio 1", kind="initial",
                                                target_key="initial:1", membership_year=member.card_year,
                                                amount_cents=2500, expected_cents=5000))
                db.commit()
            server = uvicorn.Server(
                uvicorn.Config(
                    app,
                    host="127.0.0.1",
                    port=18470,
                    lifespan="off",
                    log_level="warning",
                )
            )
            thread = Thread(target=server.run, daemon=True)
            thread.start()
            stop = start_worker()
            try:
                for _ in range(100):
                    if server.started:
                        break
                    time.sleep(0.1)
                assert server.started
                credentials = {
                    "url": url,
                    "cookies": [
                        {"name": k, "value": v, "url": url, "httpOnly": True}
                        for k, v in [
                            (ORG_ADMIN_SESSION_COOKIE, org_cookie),
                            (SUPER_ADMIN_SESSION_COOKIE, super_cookie),
                        ]
                    ],
                }
                subprocess.run(
                    ["node", "scripts/release4_smoke.cjs" if release else "scripts/modulistica_smoke.cjs"],
                    cwd=ROOT,
                    input=json.dumps(credentials),
                    text=True,
                    check=True,
                    timeout=360,
                )
                pdfs = list(Path(uploads, "modulistica").rglob("*.pdf"))
                sizes = [p.stat().st_size for p in pdfs]
                assert len(sizes) == (1 if release else 38) and min(sizes) > 0
                print(
                    f"Archive: {len(sizes)} PDFs, {sum(sizes)} bytes, "
                    f"min={min(sizes)}, max={max(sizes)}"
                )
            finally:
                server.should_exit = True
                thread.join(timeout=10)
                stop()
                engine.dispose()
    finally:
        with control.begin() as conn:
            conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        control.dispose()


if __name__ == "__main__":
    smoke()
