#!/usr/bin/env python3
"""Persistent, isolated local test workflows for ASSO.N.A.M.

PostgreSQL environment binds only to loopback (default 127.0.0.1:55432), uses
only the stock_tests database, and stores persistent state under .test-env/.
It prefers Docker Compose when available and otherwise bootstraps a local
embedded PostgreSQL 16 runtime once (no admin rights required).
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
TEST_ENV_DIR = ROOT / ".test-env"
LOG_DIR = TEST_ENV_DIR / "logs"
PROVIDER_FILE = TEST_ENV_DIR / "provider"
EMBEDDED_DIR = TEST_ENV_DIR / "pgserver"
EMBEDDED_PGDATA = TEST_ENV_DIR / "pgdata"
EMBEDDED_VERSION = "pgserver==0.1.4"
DOCKER_COMPOSE_FILE = ROOT / "docker-compose.test.yml"
DOCKER_PROJECT = "assonam-test"

DEFAULT_PORT = 55432
DB_NAME = "stock_tests"
DB_USER = "assonam"
DB_PASSWORD = "assonam_local_test_password"
ADMIN_DB = "postgres"

POSTGRES_TESTS = [
    "tests/test_card_reservations_postgres.py",
    "tests/test_automatic_card_lots_postgres.py",
    "tests/test_checkout_postgres_resilience.py",
    "tests/test_member_accounts_postgres.py",
    "tests/test_member_auth_postgres.py",
    "tests/test_member_operations_postgres.py",
    "tests/test_modulistica_postgres.py",
    "tests/test_temporary_memberships_postgres.py",
    "tests/test_db_timeouts.py",
]
TARGETED_BACKEND_TESTS = ["tests/test_phase5_route_contract.py"]
TARGETED_FRONTEND_TESTS = [
    "src/lib/api.facade.test.ts",
    "src/pages/org-admin/components/bookings/bookingUtils.test.ts",
    "src/pages/org-admin/components/forms/formWorkspaceUtils.test.ts",
]

VERBOSE = False


def configured_test_database_port() -> int:
    raw = os.environ.get("ASSONAM_TEST_PG_PORT", str(DEFAULT_PORT)).strip()
    try:
        port = int(raw)
    except ValueError as exc:
        raise SystemExit(f"Invalid ASSONAM_TEST_PG_PORT: {raw!r}") from exc
    if not (1024 <= port <= 65535) or port == 5432:
        raise SystemExit(
            "ASSONAM_TEST_PG_PORT must be 1024-65535 and must not be 5432 "
            "(reserved to avoid accidental connections to a default PostgreSQL instance)."
        )
    return port


def postgres_url() -> str:
    return (
        f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}"
        f"@127.0.0.1:{configured_test_database_port()}/{DB_NAME}"
    )


def assert_safe_database_url(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    database = parsed.path.lstrip("/")
    if parsed.scheme not in {"postgresql", "postgresql+psycopg2"}:
        raise SystemExit(f"Refusing non-PostgreSQL test URL: {parsed.scheme!r}")
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise SystemExit(f"Refusing non-loopback test database host: {host!r}")
    if database != DB_NAME:
        raise SystemExit(f"Refusing test database other than {DB_NAME!r}: {database!r}")
    if (parsed.port or 5432) == 5432:
        raise SystemExit("Refusing test database on default PostgreSQL port 5432.")


def base_test_env() -> dict[str, str]:
    env = os.environ.copy()
    env["APP_ENV"] = "test"
    env["SECRET_KEY"] = "test-secret-key-for-qa-local-not-production"
    env["BASE_URL"] = "http://localhost:8000"
    env.pop("FRONTEND_URL", None)
    env["UPLOAD_DIR"] = "data/uploads"
    env["SUMUP_CREDENTIALS_ENCRYPTION_KEY"] = "test-sumup-encryption-key-32-bytes"
    env["AFFILIAZIONE_ENABLED"] = "true"
    env["ENABLE_STRIPE_CONNECT_DEMO"] = "true"
    env["PYTHONUTF8"] = "1"
    env["NO_COLOR"] = "1"
    for key in list(env):
        upper = key.upper()
        if upper.startswith(("STRIPE_", "TWILIO_", "OPENAI_")):
            env.pop(key, None)
        elif upper.startswith("SUMUP_") and upper != "SUMUP_CREDENTIALS_ENCRYPTION_KEY":
            env.pop(key, None)
    return env


def sqlite_test_env() -> dict[str, str]:
    env = base_test_env()
    env["DATABASE_URL"] = "sqlite://"
    return env


def postgres_test_env() -> dict[str, str]:
    url = postgres_url()
    assert_safe_database_url(url)
    env = base_test_env()
    env["DATABASE_URL"] = url
    env["FRONTEND_URL"] = "http://localhost:8000"
    return env


def read_provider() -> str | None:
    try:
        value = PROVIDER_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return value if value in {"docker", "embedded"} else None


def write_provider(provider: str) -> None:
    TEST_ENV_DIR.mkdir(parents=True, exist_ok=True)
    PROVIDER_FILE.write_text(provider + "\n", encoding="utf-8")


def docker_ready() -> bool:
    if not shutil.which("docker"):
        return False
    try:
        result = subprocess.run(
            ["docker", "info"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def resolve_provider() -> str:
    requested = os.environ.get("ASSONAM_TEST_PG_PROVIDER", "auto").strip().lower()
    if requested in {"docker", "embedded"}:
        return requested
    if requested != "auto":
        raise SystemExit(
            "ASSONAM_TEST_PG_PROVIDER must be auto, docker or embedded."
        )
    active = read_provider()
    if active:
        return active
    return "docker" if docker_ready() else "embedded"


def docker_compose_cmd() -> list[str]:
    return [
        "docker",
        "compose",
        "-f",
        str(DOCKER_COMPOSE_FILE),
        "-p",
        DOCKER_PROJECT,
    ]


def find_embedded_bin() -> Path | None:
    exe_name = "postgres.exe" if os.name == "nt" else "postgres"
    if not EMBEDDED_DIR.exists():
        return None
    for candidate in EMBEDDED_DIR.rglob(exe_name):
        if candidate.is_file():
            return candidate.parent
    return None


def bootstrap_embedded() -> Path:
    existing = find_embedded_bin()
    if existing:
        return existing
    if os.name != "nt" and hasattr(os, "geteuid") and os.geteuid() == 0:
        raise SystemExit(
            "Embedded PostgreSQL cannot run as root. Use Docker or run as a regular user."
        )
    print("[setup] Installing embedded PostgreSQL binaries into .test-env (one-time)...")
    TEST_ENV_DIR.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--no-input",
            "--quiet",
            "--target",
            str(EMBEDDED_DIR),
            EMBEDDED_VERSION,
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        print(result.stdout)
        raise SystemExit(
            "Failed to install embedded PostgreSQL binaries. Install Docker or "
            "PostgreSQL 16 binaries, or check network access."
        )
    bin_dir = find_embedded_bin()
    if not bin_dir:
        raise SystemExit("Embedded PostgreSQL install completed but binaries were not found.")
    return bin_dir


def pg_binary(bin_dir: Path, name: str) -> str:
    suffix = ".exe" if os.name == "nt" else ""
    return str(bin_dir / f"{name}{suffix}")


def embedded_running(bin_dir: Path) -> bool:
    if not (EMBEDDED_PGDATA / "PG_VERSION").exists():
        return False
    result = subprocess.run(
        [pg_binary(bin_dir, "pg_ctl"), "-D", str(EMBEDDED_PGDATA), "status"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return result.returncode == 0


def init_embedded(bin_dir: Path) -> None:
    if (EMBEDDED_PGDATA / "PG_VERSION").exists():
        return
    if EMBEDDED_PGDATA.exists() and any(EMBEDDED_PGDATA.iterdir()):
        raise SystemExit(
            f"{EMBEDDED_PGDATA} exists but is not a valid PostgreSQL data directory."
        )
    EMBEDDED_PGDATA.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [
            pg_binary(bin_dir, "initdb"),
            "-D",
            str(EMBEDDED_PGDATA),
            "-U",
            DB_USER,
            "-A",
            "trust",
            "--encoding=UTF8",
            "--no-locale",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        print(result.stdout)
        raise SystemExit("Failed to initialize embedded PostgreSQL data directory.")


def start_embedded() -> None:
    bin_dir = bootstrap_embedded()
    init_embedded(bin_dir)
    if embedded_running(bin_dir):
        return
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOG_DIR / "postgres-embedded.log"
    ctl_log = LOG_DIR / "postgres-ctl.log"
    # Do not use a pipe here: the detached postgres process would inherit it
    # and keep it open, making subprocess.run wait forever on Windows.
    with ctl_log.open("w", encoding="utf-8", errors="replace") as ctl_out:
        result = subprocess.run(
            [
                pg_binary(bin_dir, "pg_ctl"),
                "-D",
                str(EMBEDDED_PGDATA),
                "-l",
                str(log_file),
                "-o",
                f"-p {configured_test_database_port()} -h 127.0.0.1",
                "start",
                "-w",
                "-t",
                "60",
            ],
            stdin=subprocess.DEVNULL,
            stdout=ctl_out,
            stderr=subprocess.STDOUT,
        )
    if result.returncode != 0:
        try:
            print(ctl_log.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            pass
        try:
            print(log_file.read_text(encoding="utf-8", errors="replace")[-4000:])
        except OSError:
            pass
        raise SystemExit("Failed to start embedded PostgreSQL.")


def stop_embedded() -> None:
    bin_dir = find_embedded_bin()
    if not bin_dir or not embedded_running(bin_dir):
        return
    result = subprocess.run(
        [
            pg_binary(bin_dir, "pg_ctl"),
            "-D",
            str(EMBEDDED_PGDATA),
            "-m",
            "fast",
            "stop",
            "-w",
            "-t",
            "30",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        print(result.stdout)
        raise SystemExit("Failed to stop embedded PostgreSQL.")


def start_docker() -> None:
    if not docker_ready():
        raise SystemExit("Docker is not available or the Docker daemon is not running.")
    if not DOCKER_COMPOSE_FILE.exists():
        raise SystemExit(f"Missing {DOCKER_COMPOSE_FILE}")
    env = os.environ.copy()
    env["ASSONAM_TEST_PG_PORT"] = str(configured_test_database_port())
    result = subprocess.run(
        docker_compose_cmd() + ["up", "-d"],
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        print(result.stdout)
        raise SystemExit("Failed to start PostgreSQL test container.")
    if VERBOSE:
        print(result.stdout)


def stop_docker() -> None:
    if not docker_ready():
        return
    result = subprocess.run(
        docker_compose_cmd() + ["down"],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        print(result.stdout)
        raise SystemExit("Failed to stop PostgreSQL test container.")
    if VERBOSE:
        print(result.stdout)


def wait_ready(timeout: int = 90) -> None:
    import psycopg2

    deadline = time.time() + timeout
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            conn = psycopg2.connect(
                host="127.0.0.1",
                port=configured_test_database_port(),
                user=DB_USER,
                password=DB_PASSWORD,
                dbname=ADMIN_DB,
                connect_timeout=2,
            )
            conn.close()
            return
        except Exception as exc:  # pragma: no cover - depends on OS timing
            last_error = exc
            time.sleep(0.5)
    raise SystemExit(f"PostgreSQL test server did not become ready: {last_error}")


def ensure_database() -> None:
    import psycopg2
    from psycopg2 import sql

    conn = psycopg2.connect(
        host="127.0.0.1",
        port=configured_test_database_port(),
        user=DB_USER,
        password=DB_PASSWORD,
        dbname=ADMIN_DB,
        connect_timeout=5,
    )
    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
            if not cur.fetchone():
                cur.execute(
                    sql.SQL("CREATE DATABASE {}").format(sql.Identifier(DB_NAME))
                )
    finally:
        conn.close()


def drop_and_recreate_database() -> None:
    import psycopg2
    from psycopg2 import sql

    conn = psycopg2.connect(
        host="127.0.0.1",
        port=configured_test_database_port(),
        user=DB_USER,
        password=DB_PASSWORD,
        dbname=ADMIN_DB,
        connect_timeout=5,
    )
    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                "WHERE datname = %s AND pid <> pg_backend_pid()",
                (DB_NAME,),
            )
            cur.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(
                    sql.Identifier(DB_NAME)
                )
            )
    finally:
        conn.close()
    ensure_database()


ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")


def strip_ansi(text: str) -> str:
    return ANSI_ESCAPE.sub("", text)


def concise_failure_output(output: str, max_lines: int = 160) -> str:
    lines = output.splitlines()
    if len(lines) <= max_lines:
        return output.rstrip()
    starts = [
        index
        for index, line in enumerate(lines)
        if line.startswith("=") and ("FAILURES" in line or "ERRORS" in line)
    ]
    summary_starts = [
        index
        for index, line in enumerate(lines)
        if line.startswith("=") and "short test summary info" in line
    ]
    if starts or summary_starts:
        parts: list[str] = []
        start = starts[0] if starts else summary_starts[0]
        end = len(lines)
        for index in range(start + 1, len(lines)):
            if lines[index].startswith("=") and "warnings summary" in lines[index]:
                end = index
                break
        parts.append("\n".join(lines[start:end]))
        if summary_starts and summary_starts[0] > end:
            parts.append("\n".join(lines[summary_starts[0]:]))
        return "\n".join(parts).rstrip()
    return "\n".join(lines[-max_lines:]).rstrip()


def run_command(
    label: str,
    cmd: list[str],
    *,
    cwd: Path = ROOT,
    env: dict[str, str] | None = None,
    log_name: str | None = None,
    tail: int = 3,
) -> tuple[int, str, Path]:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = log_name or re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-") or "command"
    log_path = LOG_DIR / f"{safe_name}.log"
    result = subprocess.run(
        cmd,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    output = strip_ansi(result.stdout or "")
    log_path.write_text(output, encoding="utf-8")
    lines = [line for line in output.splitlines() if line.strip()]
    if result.returncode == 0:
        print(f"[ok] {label}")
        if VERBOSE:
            if output.strip():
                print(output.rstrip())
        elif tail > 0 and lines:
            for line in lines[-tail:]:
                print(f"    {line}")
    else:
        print(f"[FAIL] {label} (exit {result.returncode})")
        print(f"Log: {log_path}")
        concise = concise_failure_output(output)
        print(concise if concise.strip() else "(no output)")
    return result.returncode, output, log_path


def current_alembic_revision() -> str | None:
    import psycopg2

    try:
        conn = psycopg2.connect(
            host="127.0.0.1",
            port=configured_test_database_port(),
            user=DB_USER,
            password=DB_PASSWORD,
            dbname=DB_NAME,
            connect_timeout=5,
        )
    except Exception:
        return None
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT version_num FROM alembic_version")
            row = cur.fetchone()
            return row[0] if row else None
    except Exception:
        return None
    finally:
        conn.close()


def schema_state() -> tuple[bool, bool]:
    import psycopg2

    conn = psycopg2.connect(
        host="127.0.0.1",
        port=configured_test_database_port(),
        user=DB_USER,
        password=DB_PASSWORD,
        dbname=DB_NAME,
        connect_timeout=5,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT to_regclass('public.organizations'), "
                "to_regclass('public.alembic_version')"
            )
            organizations, version = cur.fetchone()
            return organizations is not None, version is not None
    finally:
        conn.close()


def run_migrations() -> None:
    env = postgres_test_env()
    has_schema, has_alembic_version = schema_state()

    if not has_schema or not has_alembic_version:
        # The repository's test/dev bootstrap creates the schema from models,
        # applies legacy compatibility steps and seeds baseline data.
        code, _, _ = run_command(
            "initialize test schema (init_db)",
            [
                sys.executable,
                "-c",
                "from init_db import init_db; init_db()",
            ],
            env=env,
            log_name="init-db",
            tail=0,
        )
        if code != 0:
            raise SystemExit(code)
        has_schema, has_alembic_version = schema_state()

    if has_schema and not has_alembic_version:
        code, _, _ = run_command(
            "alembic stamp head",
            [sys.executable, "-m", "alembic", "stamp", "head"],
            env=env,
            log_name="alembic-stamp",
            tail=0,
        )
        if code != 0:
            raise SystemExit(code)

    code, _, _ = run_command(
        "alembic upgrade head",
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env=env,
        log_name="alembic",
        tail=0,
    )
    if code != 0:
        raise SystemExit(code)
    revision = current_alembic_revision()
    if revision:
        print(f"    schema revision: {revision}")


def start_environment(*, migrate: bool) -> str:
    provider = resolve_provider()
    if provider == "docker":
        start_docker()
    else:
        start_embedded()
    write_provider(provider)
    wait_ready()
    ensure_database()
    if migrate:
        run_migrations()
    return provider


def database_ready() -> bool:
    import psycopg2

    try:
        conn = psycopg2.connect(
            host="127.0.0.1",
            port=configured_test_database_port(),
            user=DB_USER,
            password=DB_PASSWORD,
            dbname=DB_NAME,
            connect_timeout=2,
        )
        conn.close()
        return True
    except Exception:
        return False


def cmd_up(_: argparse.Namespace) -> None:
    provider = start_environment(migrate=True)
    print(f"[ok] PostgreSQL test environment ready ({provider})")
    print(f"     URL: {postgres_url()}")


def cmd_down(_: argparse.Namespace) -> None:
    provider = resolve_provider()
    if provider == "docker":
        stop_docker()
    else:
        stop_embedded()
    print(f"[ok] PostgreSQL test environment stopped ({provider}); data kept in .test-env/")


def cmd_status(_: argparse.Namespace) -> None:
    provider = read_provider() or resolve_provider()
    running = database_ready()
    revision = current_alembic_revision() if running else None
    state = "running" if running else "stopped"
    print(f"provider={provider} state={state} host=127.0.0.1 port={configured_test_database_port()} db={DB_NAME}")
    if running:
        print(f"url={postgres_url()}")
        print(f"schema_revision={revision or 'not migrated'}")
    else:
        print("hint: run `scripts/test_env.py up` to start/reuse the isolated test database")


def cmd_reset(_: argparse.Namespace) -> None:
    provider = start_environment(migrate=False)
    drop_and_recreate_database()
    run_migrations()
    print(f"[ok] stock_tests reset and migrated ({provider})")


def cmd_backend(args: argparse.Namespace) -> None:
    tests = clean_remainder(args.tests) or TARGETED_BACKEND_TESTS
    env = sqlite_test_env()
    code, _, _ = run_command(
        "targeted backend tests",
        [sys.executable, "-m", "pytest", "-q", *tests],
        env=env,
        log_name="backend-targeted",
        tail=1,
    )
    raise SystemExit(code)


def parse_junit(path: Path) -> tuple[int, int, int]:
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return 0, 0, 0
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    tests = sum(int(s.attrib.get("tests", 0)) for s in suites)
    skipped = sum(int(s.attrib.get("skipped", 0)) for s in suites)
    failures = sum(
        int(s.attrib.get("failures", 0)) + int(s.attrib.get("errors", 0))
        for s in suites
    )
    return tests, skipped, failures


def run_postgres_tests(tests: list[str]) -> None:
    start_environment(migrate=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    junit_path = LOG_DIR / "postgres-junit.xml"
    junit_path.unlink(missing_ok=True)
    env = postgres_test_env()
    code, _, _ = run_command(
        "PostgreSQL integration tests",
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "--noconftest",
            f"--junitxml={junit_path}",
            *tests,
        ],
        env=env,
        log_name="postgres-tests",
        tail=0,
    )
    total, skipped, failures = parse_junit(junit_path)
    if code != 0 or failures or skipped or total == 0:
        print(
            f"PostgreSQL result: tests={total} skipped={skipped} failures={failures}"
        )
        if skipped:
            print("All PostgreSQL tests must run without skips; check the local test database.")
        raise SystemExit(code or 1)
    print(f"    {total} passed, 0 skipped, 0 failed")


def cmd_postgres(args: argparse.Namespace) -> None:
    tests = clean_remainder(args.tests) or POSTGRES_TESTS
    run_postgres_tests(tests)


def ensure_frontend_dependencies() -> None:
    if (FRONTEND / "node_modules").is_dir():
        return
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("npm not found; install Node.js/npm first.")
    print("[setup] frontend/node_modules missing; running npm ci (one-time)...")
    code, _, _ = run_command(
        "npm ci",
        [npm, "ci", "--no-audit", "--no-fund"],
        cwd=FRONTEND,
        log_name="npm-ci",
        tail=2,
    )
    if code != 0:
        raise SystemExit(code)


def run_frontend_typecheck() -> None:
    ensure_frontend_dependencies()
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("npm not found; install Node.js/npm first.")
    code, _, _ = run_command(
        "frontend typecheck",
        [npm, "run", "typecheck"],
        cwd=FRONTEND,
        log_name="frontend-typecheck",
        tail=0,
    )
    if code != 0:
        raise SystemExit(code)


def run_frontend_vitest(files: list[str]) -> None:
    ensure_frontend_dependencies()
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("npm not found; install Node.js/npm first.")
    cmd = [npm, "run", "test:run", "--", "--maxWorkers=4", "--reporter=dot", *files]
    code, _, _ = run_command(
        "frontend tests" if not files else "targeted frontend tests",
        cmd,
        cwd=FRONTEND,
        log_name="frontend-tests",
        tail=3,
    )
    if code != 0:
        raise SystemExit(code)


def cmd_frontend(args: argparse.Namespace) -> None:
    run_frontend_typecheck()
    files = [] if args.all else (clean_remainder(args.files) or TARGETED_FRONTEND_TESTS)
    run_frontend_vitest(files)


def cmd_validate(_: argparse.Namespace) -> None:
    code, _, _ = run_command(
        "Python compileall",
        [sys.executable, "-m", "compileall", "-q", "app", "init_db.py", "scripts"],
        log_name="compileall",
        tail=1,
    )
    if code != 0:
        raise SystemExit(code)

    env = sqlite_test_env()
    code, _, _ = run_command(
        "full backend test suite",
        [sys.executable, "-m", "pytest", "-q", "-rs"],
        env=env,
        log_name="backend-full",
        tail=3,
    )
    if code != 0:
        raise SystemExit(code)

    run_postgres_tests(POSTGRES_TESTS)

    run_frontend_typecheck()
    run_frontend_vitest([])
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("npm not found; install Node.js/npm first.")
    code, _, _ = run_command(
        "frontend production build",
        [npm, "run", "build"],
        cwd=FRONTEND,
        log_name="frontend-build",
        tail=3,
    )
    if code != 0:
        raise SystemExit(code)
    print("[ok] full application validation passed")


def clean_remainder(values: list[str]) -> list[str]:
    values = list(values or [])
    if values and values[0] == "--":
        values = values[1:]
    return values


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Persistent isolated test environment and validation commands."
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Show full command output on success as well (failures always show full diagnostics).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("up", help="Start/reuse isolated PostgreSQL and run migrations.")
    sub.add_parser("down", help="Stop PostgreSQL test environment (keep data).")
    sub.add_parser("status", help="Show test environment status.")
    sub.add_parser("reset", help="Drop/recreate stock_tests and run migrations.")

    p_backend = sub.add_parser("backend", help="Run targeted backend pytest tests (SQLite).")
    p_backend.add_argument("tests", nargs=argparse.REMAINDER)

    p_pg = sub.add_parser(
        "postgres", help="Run PostgreSQL integration tests (auto-start, zero skips allowed)."
    )
    p_pg.add_argument("tests", nargs=argparse.REMAINDER)

    p_frontend = sub.add_parser(
        "frontend", help="Run frontend typecheck plus targeted or full Vitest tests."
    )
    p_frontend.add_argument("--all", action="store_true", help="Run all frontend Vitest tests.")
    p_frontend.add_argument("files", nargs=argparse.REMAINDER)

    sub.add_parser(
        "validate",
        help="Full application validation: compileall, backend, PostgreSQL, frontend tests/build.",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    global VERBOSE
    parser = build_parser()
    args = parser.parse_args(argv)
    VERBOSE = bool(getattr(args, "verbose", False))
    TEST_ENV_DIR.mkdir(parents=True, exist_ok=True)
    handlers = {
        "up": cmd_up,
        "down": cmd_down,
        "status": cmd_status,
        "reset": cmd_reset,
        "backend": cmd_backend,
        "postgres": cmd_postgres,
        "frontend": cmd_frontend,
        "validate": cmd_validate,
    }
    handlers[args.command](args)


if __name__ == "__main__":
    main()
