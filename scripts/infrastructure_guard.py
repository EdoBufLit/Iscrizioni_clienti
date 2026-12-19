"""Hetzner disk gates and read-only infrastructure samples. No credentials in output."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import time


# Keep the existing operating reserve (logs, concurrent writes, unexpected growth).
RESERVE = 3_000_000_000
SCRATCH = 128 * 1024**2  # checkout, packed Git objects, Docker metadata and Restic index
STAGE_FILES = frozenset({
    "app.env", "control.env", "ghcr.token", "deploy_remote.sh", "infrastructure_guard.py",
    "rollback_guard.py",
})


def filesystem(path: str) -> dict:
    fs = os.statvfs(path)
    used = (fs.f_blocks - fs.f_bfree) * fs.f_frsize
    available = fs.f_bavail * fs.f_frsize
    return {
        "available": available,
        "used": used,
        "used_percent": round(100 * used / (used + available), 2),
        "inode_percent": round(100 * (fs.f_files - fs.f_ffree) / fs.f_files, 2)
        if fs.f_files else None,
    }


def database_sizes() -> dict:
    # Avoid environment dumps, database URLs, query text and row contents.
    query = """
        SELECT json_build_object(
            'assonam', pg_database_size('assonam'),
            'evolution', pg_database_size('evolution'),
            'cluster_databases', (SELECT sum(pg_database_size(datname)) FROM pg_database),
            'email_outbox', pg_total_relation_size('public.email_outbox'),
            'whatsapp_events', pg_total_relation_size('public.whatsapp_webhook_events'),
            'audit', pg_total_relation_size('public.operation_logs'),
            'wal_retained', (SELECT sum(size) FROM pg_ls_waldir()),
            'wal_generated', wal_bytes, 'wal_reset', stats_reset
        ) FROM pg_stat_wal
    """
    result = subprocess.run([
        "docker", "exec", "-i", "-e",
        "PGOPTIONS=-c default_transaction_read_only=on -c statement_timeout=10000 -c lock_timeout=1500",
        "app-db-1", "psql", "-XAt", "-v", "ON_ERROR_STOP=1", "-U", "assonam", "-d", "assonam",
    ], input=query, capture_output=True, check=True, text=True, timeout=20)
    return json.loads(result.stdout)


def growth(previous: dict, current: dict) -> dict:
    """Compare two samples of this host without persisting any state here."""
    elapsed = (datetime.fromisoformat(current["utc"])
               - datetime.fromisoformat(previous["utc"])).total_seconds()
    if previous.get("mode") != "sample" or elapsed <= 0:
        raise ValueError("Expected an earlier infrastructure sample")
    before, after = previous["postgres_bytes"], current["postgres_bytes"]
    delta = {"root_used": current["root"]["used"] - previous["root"]["used"]}
    for key in ("assonam", "evolution", "cluster_databases", "email_outbox",
                "whatsapp_events", "audit", "wal_retained"):
        delta[key] = after[key] - before[key]
    same_epoch = after["wal_reset"] and after["wal_reset"] == before["wal_reset"]
    generated = after["wal_generated"] - before["wal_generated"]
    delta["wal_generated"] = generated if same_epoch and generated >= 0 else None
    return {"seconds": elapsed, "delta_bytes": delta}


def stale_stages(root: Path, now: float, *, active: Path | None = None) -> list[Path]:
    """Only direct, private staging directories containing known temporary files."""
    if not root.exists():
        return []
    if root.is_symlink() or root.resolve() != root.absolute():
        raise ValueError("Unsafe staging root")
    # Keep the existing one-hour limit on abandoned credential bundles.
    cutoff = now - 3600
    result = []
    for path in root.iterdir():
        if path == active or not re.fullmatch(r"run\.[a-zA-Z0-9]{6}", path.name):
            continue
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_mtime >= cutoff:
            continue
        if info.st_uid != root.stat().st_uid or info.st_mode & 0o077:
            continue
        for item in path.iterdir():
            file_info = item.lstat()
            known = item.name in STAGE_FILES or re.fullmatch(r"pgloader\.[a-zA-Z0-9]{6}\.load", item.name)
            if (not known or not stat.S_ISREG(file_info.st_mode)
                    or file_info.st_nlink != 1 or file_info.st_mtime >= cutoff
                    or file_info.st_uid != info.st_uid):
                break
        else:
            result.append(path)
    return result


def expire_stages(root: Path, active: Path | None = None) -> int:
    """Explicit maintenance only, under the same advisory lock as deployment."""
    import fcntl

    info = root.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
            or info.st_mode & 0o077 or root.resolve() != root.absolute()):
        raise ValueError("Expected a private deployment root owned by this user")
    # Never create the lock, follow a symlink, recurse, or remove unknown files.
    if active is not None:
        # deploy_remote.sh already holds the lock on fd 9. Reopening its path
        # and trying to flock a second file description would deadlock.
        if active.parent != root or active.is_symlink() or not active.is_dir():
            raise ValueError("Invalid deployment stage")
        if not os.path.samestat(os.fstat(9), (root / "deploy.lock").lstat()):
            raise ValueError("Unexpected deployment lock")
        fd = os.dup(9)
    else:
        fd = os.open(root / "deploy.lock", os.O_RDWR | os.O_NOFOLLOW)
    with os.fdopen(fd, "wb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        stages = stale_stages(root, time.time(), active=active)
        for path in stages:
            directory = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                for name in os.listdir(directory):
                    if name in STAGE_FILES or re.fullmatch(r"pgloader\.[a-zA-Z0-9]{6}\.load", name):
                        os.unlink(name, dir_fd=directory)
            finally:
                os.close(directory)
            path.rmdir()
    return len(stages)


def pull_bytes(plan, local_layers, blobs=None):
    """Containerd keeps compressed content and extracted chain snapshots separately."""
    known = set()
    for layers in local_layers:
        known.update(tuple(layers[:i]) for i in range(1, len(layers) + 1))
    packed = {}
    expanded = {}
    for layers in plan.values():
        if not layers:
            raise ValueError("Empty image plan")
        chain = ()
        for digest, size, diff, disk in layers:
            if (not all(re.fullmatch(r"sha256:[0-9a-f]{64}", s) for s in (digest, diff))
                    or type(size) is not int or size <= 0 or type(disk) is not int or disk < 0):
                raise ValueError("Invalid image layer")
            chain += (diff,)
            # A recompressed layer can have the same diff ID but a different blob.
            if (blobs or {}).get(digest) != size:
                packed[digest] = max(packed.get(digest, 0), size)
            if chain not in known:
                expanded[chain] = max(expanded.get(chain, 0), disk)
    return sum(packed.values()), sum(expanded.values())


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=30).splitlines()


def inventory():
    containers = docker("ps", "-aq", "--filter", "label=com.docker.compose.project=app")
    rows = docker("inspect", "-f", '{{index .Config.Labels "com.docker.compose.service"}} {{.Image}}',
                  *containers)
    images = {image for service, image in map(str.split, rows) if service != "db"}
    if not images:
        raise ValueError("No current application images")
    return images


def current_sizes(images):
    # On this containerd host inspect.Size is compressed. The CLI shows total disk use.
    archive = sum(int(n) for n in docker("image", "inspect", "-f", "{{.Size}}", *images))
    sizes = {}
    for line in docker("image", "ls", "--no-trunc", "--format", "{{.ID}} {{.Size}}"):
        key, value = line.split()
        if key in images:
            match = re.fullmatch(r"([0-9.]+)([kMGT]?)B", value)
            sizes[key] = int(float(match[1]) * 1000 ** " kMGT".index(match[2] or " "))
    if set(sizes) != images or archive <= 0:
        raise ValueError("Incomplete Docker size inventory")
    return archive, sum(sizes.values())


def archive_bytes(size):
    return (size * 105 + 99) // 100


def budget(mode, plan=None, *, importing=False, cached=None):
    cached = cached or {}
    result = {"reserve": RESERVE}
    if mode == "rollout":
        return result
    sizes = database_sizes()
    result["temporary"] = SCRATCH
    if (mode == "pre-release" and not cached.get("reuse")) or plan is None:
        archive, replacement = current_sizes(inventory())
    if mode == "pre-release":
        # A single streamed gzip archive and custom dumps. Restic reads uploads in place.
        result["archive"] = 0 if cached.get("reuse") else archive_bytes(archive)
        result["dumps"] = sizes["assonam"] + sizes["evolution"]
    if plan is None:
        # Interactive estimate before CI has built the candidate: replace the current fleet once.
        result["images"] = (replacement * 105 + 99) // 100
    elif plan:
        local = docker("image", "inspect", "-f", "{{json .RootFS.Layers}}", *inventory())
        result["compressed"], result["extracted"] = pull_bytes(plan, map(json.loads, local), cached.get("blobs"))
    if plan is None or "APP" in plan:
        # Allow one full application database rewrite plus its WAL. No PGDATA clone.
        result["migration"] = 2 * sizes["assonam"]
    if importing:
        result["sqlite_import"] = 3 * Path("data/app.db").stat().st_size
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["pre-release", "deploy", "rollout", "sample", "expire-stages"])
    parser.add_argument("--layers", type=json.loads)
    parser.add_argument("--cached", type=json.loads)
    parser.add_argument("--targets", nargs="*", choices=["APP", "VIDEO", "EVOLUTION", "IMPORT"])
    parser.add_argument("--importing", action="store_true")
    parser.add_argument("--migration", action="store_true")
    parser.add_argument("--deploy-stage", type=Path)
    parser.add_argument("--previous", type=Path, help="Previous sample JSON from this host")
    args = parser.parse_args()
    if args.previous is not None and args.mode != "sample":
        parser.error("--previous requires sample")
    root = Path.home() / ".assonam-deploy"
    if args.mode == "expire-stages":
        print(json.dumps({"expired_stages": expire_stages(root, args.deploy_stage)}))
        return 0
    disk = filesystem("/")
    sample = {"utc": datetime.now(timezone.utc).isoformat(), "mode": args.mode, "root": disk}
    if args.mode == "sample":
        sample["stale_stages"] = len(stale_stages(root, time.time()))
        sample["postgres_bytes"] = database_sizes()
        if args.previous is not None:
            sample["growth"] = growth(json.loads(args.previous.read_text(encoding="utf-8")), sample)
    else:
        plan = args.layers
        if args.targets is not None:
            if not isinstance(plan, dict) or set(args.targets) - plan.keys():
                parser.error("Missing image measurements for requested pull")
            plan = {key: plan[key] for key in args.targets}
        sample["budget"] = budget(args.mode, plan, importing=args.importing, cached=args.cached)
        if args.migration:
            sample["budget"]["temporary"] = SCRATCH
            sample["budget"]["migration"] = 2 * database_sizes()["assonam"]
        sample["minimum_bytes"] = sum(sample["budget"].values())
    print(json.dumps(sample, sort_keys=True))
    if args.mode == "sample":
        high = max(disk["used_percent"], disk["inode_percent"] or 0)
        return 2 if high >= 80 else 1 if high >= 70 else 0
    if disk["available"] < sample["minimum_bytes"]:
        print("::error::Insufficient root filesystem headroom. Review the release budget.")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
