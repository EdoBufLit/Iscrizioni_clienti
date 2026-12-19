"""Root-only Restic producer with optional retention for completed daily sets."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time


CONF = Path("/etc/assonam-backup")
STATE = Path("/var/lib/assonam-backup")
APP = Path("/opt/assonam/app")
ARCHIVES = Path("/opt/assonam/backups")
DEPLOY_LOCK = Path("/home/deploy/.assonam-deploy/deploy.lock")
FILES = [APP / "data", APP / ".env", APP / "secrets", APP / "docker-compose.yml",
         APP / "docker-compose.prod.yml", APP / "docker-compose.apple-wallet.yml",
         APP / "docker-compose.evolution-lite.yml",
         Path("/var/lib/docker/volumes/app_evolution_instances/_data"),
         Path("/etc/nginx"), Path("/etc/letsencrypt")]
DB = ["docker", "exec", "app-db-1"]
RESTIC = ["restic", "--no-cache", "-r", "sftp:storagebox:restic",
          "--password-file", str(CONF / "password"),
          "-o", "sftp.command=ssh -F /etc/assonam-backup/ssh_config -s storagebox sftp"]


def protected_config():
    for name in ("", "enabled", "password", "identity", "known_hosts", "ssh_config", "repository-id"):
        path = CONF / name
        info = path.lstat()
        kind = stat.S_ISREG if name else stat.S_ISDIR
        if (not kind(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o077
                or not info.st_size):
            raise ValueError("Missing or unsafe Storage Box configuration")
    if (CONF / "enabled").read_text().strip() != "approved":
        raise ValueError("Storage Box backup disabled")
    expected = (CONF / "repository-id").read_text().strip()
    if not re.fullmatch("[a-f0-9]{64}", expected):
        raise ValueError("Invalid repository ID")
    return expected


def run(args, *, output=subprocess.PIPE, source=None):
    return subprocess.run(args, stdin=source, stdout=output, stderr=subprocess.DEVNULL,
                          check=True).stdout


def checksum(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(chunk)
    return sha.hexdigest()


def dump_set(dest):
    dest.mkdir(mode=0o700)
    result = {}
    with (dest / "roles.sql").open("xb") as output:
        run([*DB, "pg_dumpall", "-U", "assonam", "--roles-only"], output=output)
    for database in ("assonam", "evolution"):
        path = dest / (database + ".dump")
        with path.open("xb") as output:
            run([*DB, "pg_dump", "--lock-wait-timeout=5s", "-Fc", "-U", "assonam", database],
                output=output)
        with path.open("rb") as source:
            toc = run(["docker", "exec", "-i", "app-db-1", "pg_restore", "--list"], source=source)
        tables = {line.split()[5] for line in toc.splitlines()
                  if re.match(rb"^\d+; \d+ \d+ TABLE public ", line)}
        required = ({b"members", b"alembic_version"} if database == "assonam"
                    else {b"Instance", b"_prisma_migrations"})
        if not required <= tables:
            raise ValueError("Unexpected dump contents")
        result[database] = {"tables": len(tables), "bytes": path.stat().st_size,
                            "sha256": checksum(path)}
    images = run(["docker", "ps", "--filter", "label=com.docker.compose.project=app",
                  "--format", "{{.ID}}"]).decode().split()
    inventory = run(["docker", "inspect", "-f",
                     '{{index .Config.Labels "com.docker.compose.service"}} {{.Image}}', *images])
    version = run([*DB, "psql", "-XAt", "-U", "assonam", "-d", "assonam", "-v",
                   "ON_ERROR_STOP=1", "-c",
                   "SELECT current_setting('server_version_num'),version_num FROM alembic_version"])
    manifest = {"databases": result, "postgres_alembic": version.decode().strip(),
                "roles_sha256": checksum(dest / "roles.sql"),
                "images": inventory.decode().splitlines(), "utc": datetime.now(timezone.utc).isoformat()}
    (dest / "manifest.json").write_text(json.dumps(manifest, sort_keys=True))


def check_repository():
    expected = protected_config()
    if json.loads(run([*RESTIC, "cat", "config"]))["id"] != expected:
        raise ValueError("Storage Box repository mismatch")


def backup(kind):
    check_repository()
    # The release archive already exists. Only the two database dumps need local space.
    staging = 0 if kind == "history" else int(run([
        *DB, "psql", "-XAt", "-U", "assonam", "-d", "assonam", "-v", "ON_ERROR_STOP=1",
        "-c", "SELECT pg_database_size('assonam') + pg_database_size('evolution')"]))
    if shutil.disk_usage(STATE).free < 3_000_000_000 + 128 * 1024**2 + staging:
        raise ValueError("Insufficient staging space")
    start = time.time()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    paths = []
    if kind == "history":
        paths.append(ARCHIVES)
    else:
        paths.extend(FILES)
        paths.extend(p for p in (APP / "docker-compose.logging.yml",
                                  APP / "docker-compose.evolution-logging.yml") if p.exists())
        if kind == "release":
            paths.extend([ARCHIVES, Path("/usr/local/lib/assonam")])
    if any(not p.exists() or p.is_symlink() for p in paths):
        raise ValueError("Incomplete backup sources")
    if kind != "history":
        target = STATE / (kind + "-" + stamp)
        dump_set(target)
        paths.append(target)
    output = run([*RESTIC, "backup", "--json", "--host", "assonam-hetzner",
                  "--tag", kind, "--", *map(str, paths)])
    summary, = [r for line in output.splitlines()
                if (r := json.loads(line)).get("message_type") == "summary"]
    snapshot = summary["snapshot_id"]
    if not re.fullmatch("[a-f0-9]{8,64}", snapshot):
        raise ValueError("No valid snapshot ID")
    saved, = json.loads(run([*RESTIC, "snapshots", "--json", snapshot]))
    if (not saved["id"].startswith(snapshot) or saved["hostname"] != "assonam-hetzner"
            or set(saved["paths"]) != set(map(str, paths)) or saved["tags"] != [kind]):
        raise ValueError("Snapshot metadata mismatch")
    record = {"kind": kind, "snapshot": saved["id"], "utc": stamp,
              "duration": round(time.time() - start), "bytes": summary["total_bytes_processed"]}
    receipt = STATE / (kind + "-" + stamp + ".json")
    with receipt.open("x") as handle:
        json.dump(record, handle)
    pending = STATE / ".pending"
    pending.write_bytes(receipt.read_bytes())
    pending.replace(STATE / ("last-" + kind + ".json"))
    print(kind, "completed", record["duration"], "seconds", record["bytes"], "bytes")


def retention_inventory(candidates, restored=None):
    """Compare each named file to an isolated restore. No removal or approval here."""
    inventory = []
    for name in candidates:
        if not re.fullmatch(r"(?:hold-daily-20261219/)?[a-zA-Z0-9_-]+\.(?:dump|sql\.gz)", name):
            raise ValueError("Unexpected archive name")
        path = ARCHIVES / name
        if path.resolve() != path or not path.is_file():
            raise ValueError("Expected a regular local archive")
        info = path.stat()
        item = {"file": name, "allocated": info.st_blocks * 512, "links": info.st_nlink,
                "status": "hold"}
        if restored:
            copy = restored / path.relative_to("/")
            if (not copy.is_file() or copy.resolve() != copy or copy.samefile(path)
                    or checksum(copy) != checksum(path)):
                raise ValueError("Independent restore does not match local archive")
            item["status"] = "checksum matched, hold until database restore and approval"
        inventory.append(item)
    return inventory


def local_preview(restored):
    candidates = (CONF / "retention-candidates.txt").read_text().splitlines()
    if len(set(candidates)) != 22 or len(candidates) != 22:
        raise ValueError("Unexpected candidate list")
    items = retention_inventory(candidates, restored)
    keep = {}
    for kind, count in (("daily", 3), ("release", 2)):
        receipts = sorted(STATE.glob(kind + "-[0-9]*.json"), reverse=True)
        keep[kind] = [p.stem for p in receipts[:count]]
    print(json.dumps({"keep_at_minimum": keep, "hold": items,
                      "allocated": sum(i["allocated"] for i in items)}))


def independent_job(kind):
    check_repository()
    if kind == "retention":
        # Only the daily series. Never expire release or historical snapshots here.
        run([*RESTIC, "forget", "--dry-run", "--host", "assonam-hetzner", "--tag", "daily",
             "--group-by", "host,tags", "--keep-daily", "14", "--keep-weekly", "8",
             "--keep-monthly", "12"], output=None)
    else:
        weekday = datetime.now(timezone.utc).isoweekday()
        flag = "--read-data" if kind == "full" else f"--read-data-subset={weekday}/7"
        run([*RESTIC, "check", flag])
        print("Repository check completed", kind)


def verify_remote_file(snapshot, source):
    if source.is_symlink() or not source.is_file() or source.stat().st_nlink != 1:
        raise ValueError("Unexpected daily file")
    restored = hashlib.sha256()
    with subprocess.Popen([*RESTIC, "dump", snapshot, str(source)], stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL) as reader:
        for block in iter(lambda: reader.stdout.read(1024 * 1024), b""):
            restored.update(block)
        if reader.wait() or restored.hexdigest() != checksum(source):
            raise ValueError("Daily remote copy does not match local data")


def retire_daily(folder, receipt):
    """Only retire a completed daily SQL set after matching its remote copy."""
    snapshot = receipt["snapshot"]
    if (receipt["kind"] != "daily" or not re.fullmatch("[0-9a-f]{64}", snapshot)
            or folder.name != "daily-" + receipt["utc"] or folder.parent != STATE
            or folder.is_symlink()):
        raise ValueError("Invalid daily receipt")
    names = {"assonam.dump", "evolution.dump", "roles.sql", "manifest.json"}
    if {p.name for p in folder.iterdir()} != names:
        raise ValueError("Unexpected local set")
    for name in sorted(names):
        verify_remote_file(snapshot, folder / name)
    manifest = json.loads((folder / "manifest.json").read_text())
    image = run(["docker", "inspect", "-f", "{{.Image}}", "app-db-1"]).decode().strip()
    for db in ("assonam", "evolution"):
        expected = manifest["databases"][db]
        run(["bash", str(Path(__file__).with_name("verify_pg_dump.sh")), str(folder / (db + ".dump")),
             image, db, expected["sha256"], str(expected["tables"])])
    (STATE / (folder.name + ".verified")).write_text(snapshot + "\n")
    for name in names:
        (folder / name).unlink()
    folder.rmdir()


def apply_daily_retention():
    # Never include the one-off history, release archives, or legacy cron files.
    completed = sorted((p for p in STATE.iterdir() if re.fullmatch(
        r"daily-\d{8}T\d{6}Z", p.name) and p.is_dir() and not p.is_symlink()
        and p.with_suffix(".json").is_file()), reverse=True)
    # Transition from the previous daily cron without counting duplicate hard links.
    legacy = STATE / "legacy-daily.json"
    if legacy.is_file():
        spec = json.loads(legacy.read_text())
        if not re.fullmatch("[0-9a-f]{64}", spec["snapshot"]):
            raise ValueError("Invalid history snapshot")
        for name in sorted(spec["files"])[:min(len(completed), 3)]:
            if not re.fullmatch(r"assonam_2026-12-1[789]_03-15-01\.sql\.gz", name):
                raise ValueError("Unexpected legacy daily")
            source = ARCHIVES / "hold-daily-20261219" / name
            if source.exists():
                verify_remote_file(spec["snapshot"], source)
                source.unlink()
    if len(completed) <= 3:
        return
    for folder in completed[3:]:
        retire_daily(folder, json.loads(folder.with_suffix(".json").read_text()))
    run([*RESTIC, "forget", "--host", "assonam-hetzner", "--tag", "daily",
         "--group-by", "host,tags", "--keep-daily", "14", "--keep-weekly", "8",
         "--keep-monthly", "12", "--prune"])


def main():
    import fcntl

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("daily", "history", "release", "local", "retention",
                                         "check", "full"))
    parser.add_argument("--restored", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    if args.kind == "local":
        return local_preview(args.restored)
    if args.kind in ("retention", "check", "full"):
        return independent_job(args.kind)
    with DEPLOY_LOCK.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        backup(args.kind)
        if args.kind == "daily" and (CONF / "retention-enabled").is_file():
            apply_daily_retention()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"Backup or retention stopped ({type(exc).__name__}). Check the last receipt.")
