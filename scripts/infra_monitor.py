"""Root-owned systemd sampler. Retain aggregates only and report to the journal."""
import json
import os
from pathlib import Path
import sys
import time
from datetime import datetime, timezone

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import infrastructure_guard as guard
else:
    from scripts import infrastructure_guard as guard


STATE = Path("/var/lib/assonam-monitor")
BACKUPS = Path("/var/lib/assonam-backup")
DEPLOY = Path("/home/deploy/.assonam-deploy")
DAY = 86400


def alerts(samples, now, last_backup=None):
    latest = samples[-1]
    root = latest["root"]
    result = []
    high = max(root["used_percent"], root["inode_percent"] or 0)
    if high >= 70:
        result.append("capacity-critical" if high >= 80 else "capacity-warning")
    if root["available"] < latest.get("release_bytes", guard.RESERVE):
        result.append("release-headroom")
    if latest["stale_stages"]:
        result.append("stale-staging")
    if last_backup is not None and now - last_backup > 26 * 3600:
        result.append("backup-overdue")
    if len(samples) >= 4 and all(
        0 < row.get("growth", {}).get("seconds", 0) <= 1800
        and row["growth"]["delta_bytes"]["wal_retained"] > 0
        and row["growth"]["delta_bytes"]["wal_generated"] is not None
        for row in samples[-3:]
    ):
        result.append("wal-growth")
    # Ignore interrupted series, maintenance and large discontinuities.
    deltas = [s["growth"] for s in samples if s.get("growth")
              and 0 < s["growth"]["seconds"] <= 1800
              and s["growth"]["delta_bytes"]["wal_generated"] is not None
              and abs(s["growth"]["delta_bytes"]["root_used"]) < 500_000_000]
    seconds = sum(d["seconds"] for d in deltas)
    if seconds >= DAY:
        change = sum(d["delta_bytes"]["root_used"] for d in deltas)
        if root["available"] - change * 30 * DAY / seconds < latest.get("deploy_bytes", guard.RESERVE):
            result.append("capacity-30d")
    return result


def sample(now):
    # A failed read must never overwrite the last successful observation.
    utc = datetime.fromtimestamp(now, timezone.utc)
    dest = STATE / "sample.json"
    previous = json.loads(dest.read_text()) if dest.exists() else None
    lock_time = (DEPLOY / "deploy.lock").stat().st_mtime
    row = {"utc": utc.isoformat(), "mode": "sample", "root": guard.filesystem("/"),
           "postgres_bytes": guard.database_sizes(), "deploy_lock": lock_time,
           "stale_stages": len(guard.stale_stages(DEPLOY, now))}
    estimate = guard.budget("pre-release")
    row["release_bytes"] = sum(estimate.values())
    row["deploy_bytes"] = row["release_bytes"] - estimate["dumps"] - estimate["archive"]
    if previous and previous.get("deploy_lock") == lock_time:
        row["growth"] = guard.growth(previous, row)
    history = []
    for path in sorted(STATE.glob("????-??-??.jsonl")):
        if path.stat().st_mtime < now - 90 * DAY:
            path.unlink()
        elif path.stat().st_mtime >= now - 7 * DAY:
            history.extend(json.loads(line) for line in path.read_text().splitlines())
    last_backup = None
    if Path("/etc/assonam-backup/enabled").is_file():
        marker = BACKUPS / "last-daily.json"
        last_backup = marker.stat().st_mtime if marker.exists() else 0
    row["alerts"] = alerts(history + [row], now, last_backup)
    payload = json.dumps(row, sort_keys=True) + "\n"
    log = STATE / f"{utc.date()}.jsonl"
    temporary = STATE / "pending"
    temporary.write_text((log.read_text() if log.exists() else "") + payload)
    temporary.replace(log)
    temporary.write_text(payload)
    temporary.replace(dest)
    print(("<3>" if row["alerts"] else "<6>") + payload.strip(), flush=True)


def main():
    os.umask(0o077)
    now = time.time()
    if sys.argv[1:] == ["sample"]:
        sample(now)
    elif sys.argv[1:] == ["watch"]:
        path = STATE / "sample.json"
        if not path.is_file() or now - path.stat().st_mtime >= 1800:
            sys.exit("Missing infrastructure sample for 30 minutes")
    else:
        sys.exit("Expected sample or watch")


if __name__ == "__main__":
    main()
