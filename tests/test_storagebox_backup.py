import json
from pathlib import Path
import subprocess

import pytest

from scripts import storagebox_backup as box


def test_missing_credentials_never_calls_restic(monkeypatch, tmp_path):
    monkeypatch.setattr(box, "CONF", tmp_path / "missing")
    monkeypatch.setattr(box, "run", lambda *a, **k: pytest.fail("unexpected connection"))
    with pytest.raises(FileNotFoundError):
        box.backup("daily")


def test_foreign_repository_blocks_upload(monkeypatch):
    monkeypatch.setattr(box, "protected_config", lambda: "a" * 64)
    monkeypatch.setattr(box, "run", lambda args: b'{"id":"wrong"}')
    with pytest.raises(ValueError, match="mismatch"):
        box.backup("daily")


@pytest.mark.parametrize("failure", ["", "dump", "partial", "inventory"])
def test_daily_backup_requires_both_dumps_and_complete_snapshot(tmp_path, monkeypatch, failure):
    monkeypatch.setattr(box, "STATE", tmp_path)
    monkeypatch.setattr(box, "FILES", [tmp_path / "data"])
    box.FILES[0].mkdir()
    monkeypatch.setattr(box, "check_repository", lambda: None)
    monkeypatch.setattr(box.shutil, "disk_usage", lambda _: box.shutil._ntuple_diskusage(
        20_000_000_000, 0, 20_000_000_000))
    paths = []
    commands = []
    marker = tmp_path / "last-daily.json"
    marker.write_text("previous")

    def run(args, output=None, source=None):
        commands.append(args)
        if "psql" in args and "pg_database_size" in args[-1]:
            return b"530000000"
        if "pg_dump" in args or "pg_dumpall" in args:
            output.write(b"synthetic")
        elif "pg_restore" in args:
            names = (["members", "alembic_version"] if source.name.endswith("assonam.dump")
                     else ["Instance", "_prisma_migrations"])
            if failure == "dump" and "Instance" in names:
                names.pop()
            return "".join(f"2; 1259 10 TABLE public {name} user\n" for name in names).encode()
        elif "backup" in args:
            if failure == "partial":
                raise subprocess.CalledProcessError(3, args)
            paths.extend(args[args.index("--") + 1:])
            return json.dumps({"message_type": "summary", "snapshot_id": "a" * 8,
                               "total_bytes_processed": 123}).encode()
        elif "snapshots" in args:
            return json.dumps([{"id": "a" * 64, "hostname": "assonam-hetzner", "tags": ["daily"],
                                "paths": [] if failure == "inventory" else paths}]).encode()
        return b"fixture"

    monkeypatch.setattr(box, "run", run)
    if failure:
        with pytest.raises((ValueError, subprocess.CalledProcessError)):
            box.backup("daily")
        assert marker.read_text() == "previous"
    else:
        box.backup("daily")
        assert json.loads(marker.read_text())["snapshot"] == "a" * 64
        manifest = json.loads((Path(paths[-1]) / "manifest.json").read_text())
        assert set(manifest["databases"]) == {"assonam", "evolution"}
    assert [c[-1] for c in commands if "pg_dump" in c] == ["assonam", "evolution"]
    assert all("forget" not in c and "prune" not in c for c in commands)


def test_retention_is_daily_preview_only(monkeypatch):
    commands = []
    monkeypatch.setattr(box, "check_repository", lambda: None)
    monkeypatch.setattr(box, "run", lambda args, **kw: commands.append(args))
    box.independent_job("retention")
    cmd, = commands
    assert cmd[cmd.index("forget"):] == [
        "forget", "--dry-run", "--host", "assonam-hetzner", "--tag", "daily",
        "--group-by", "host,tags", "--keep-daily", "14", "--keep-weekly", "8",
        "--keep-monthly", "12",
    ]


def test_scheduled_retention_only_expires_completed_daily_sets(tmp_path, monkeypatch):
    monkeypatch.setattr(box, "STATE", tmp_path)
    removed = []
    commands = []
    monkeypatch.setattr(box, "retire_daily", lambda folder, receipt: removed.append(folder.name))
    monkeypatch.setattr(box, "run", lambda args: commands.append(args))
    for kind in ("history", "release", "daily"):
        for day in range(1, 5):
            folder = tmp_path / f"{kind}-2026120{day}T000000Z"
            folder.mkdir()
            folder.with_suffix(".json").write_text("{}")
    (tmp_path / "daily-20261205T000000Z").mkdir()
    box.apply_daily_retention()
    assert removed == ["daily-20261201T000000Z"]
    cmd, = commands
    assert cmd[cmd.index("forget"):] == [
        "forget", "--host", "assonam-hetzner", "--tag", "daily", "--group-by", "host,tags",
        "--keep-daily", "14", "--keep-weekly", "8", "--keep-monthly", "12", "--prune",
    ]


def test_legacy_rotation_requires_completed_replacement_and_matching_copy(tmp_path, monkeypatch):
    monkeypatch.setattr(box, "STATE", tmp_path)
    monkeypatch.setattr(box, "ARCHIVES", tmp_path)
    legacy = tmp_path / "hold-daily-20261219"
    legacy.mkdir()
    files = [f"assonam_2026-12-{day}_03-15-01.sql.gz" for day in (17, 18, 19)]
    for name in files:
        (legacy / name).write_bytes(b"fixture")
    (tmp_path / "legacy-daily.json").write_text(json.dumps({"snapshot": "a" * 64, "files": files}))
    daily = tmp_path / "daily-20261220T043000Z"
    daily.mkdir()
    box.apply_daily_retention()
    assert len(list(legacy.iterdir())) == 3
    daily.with_suffix(".json").write_text("{}")
    monkeypatch.setattr(box, "verify_remote_file", lambda *_: (_ for _ in ()).throw(ValueError()))
    with pytest.raises(ValueError):
        box.apply_daily_retention()
    assert len(list(legacy.iterdir())) == 3
    seen = []
    monkeypatch.setattr(box, "verify_remote_file", lambda sid, p: seen.append((sid, p.name)))
    box.apply_daily_retention()
    assert seen == [("a" * 64, files[0])]
    assert sorted(p.name for p in legacy.iterdir()) == files[1:]


@pytest.mark.parametrize("failure", ["checksum", "restore", None])
def test_retention_requires_remote_contents_and_both_pg_restores(tmp_path, monkeypatch, failure):
    import io
    from unittest.mock import MagicMock

    monkeypatch.setattr(box, "STATE", tmp_path)
    stamp = "20261219T000000Z"
    folder = tmp_path / ("daily-" + stamp)
    folder.mkdir()
    receipt = {"snapshot": "a" * 64, "utc": stamp, "kind": "daily"}
    for name in ("roles.sql", "assonam.dump", "evolution.dump"):
        (folder / name).write_bytes(b"fixture")
    (folder / "manifest.json").write_text(json.dumps({"databases": {
        db: {"sha256": "b" * 64, "tables": 2} for db in ("assonam", "evolution")
    }}))

    def remote(args, **kw):
        assert args[-3:-1] == ["dump", receipt["snapshot"]]
        proc = MagicMock()
        proc.__enter__.return_value = proc
        proc.stdout = io.BytesIO(b"wrong" if failure == "checksum" else Path(args[-1]).read_bytes())
        proc.wait.return_value = 0
        return proc

    verified = []

    def verify(args):
        if args[0] == "docker":
            return b"sha256:fixture"
        verified.append(args[-3])
        if failure == "restore" and args[-3] == "evolution":
            raise ValueError("Restore failed")

    monkeypatch.setattr(box.subprocess, "Popen", remote)
    monkeypatch.setattr(box, "run", verify)
    if failure:
        with pytest.raises(ValueError):
            box.retire_daily(folder, receipt)
        assert len(list(folder.iterdir())) == 4
        assert not folder.with_suffix(".verified").exists()
    else:
        box.retire_daily(folder, receipt)
        assert verified == ["assonam", "evolution"]
        assert not folder.exists() and folder.with_suffix(".verified").is_file()
