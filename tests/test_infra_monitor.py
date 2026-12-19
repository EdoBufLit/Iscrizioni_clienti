import json

import pytest

from scripts import infra_monitor as monitor


def observation(delta=0):
    return {
        "root": {"available": 16_000_000_000, "used_percent": 60, "inode_percent": 10},
        "release_bytes": 8_900_000_000, "deploy_bytes": 7_400_000_000,
        "stale_stages": 0,
        "growth": {"seconds": 900, "delta_bytes": {
            "root_used": delta, "wal_retained": 1, "wal_generated": 20,
        }},
    }


def test_capacity_wal_and_stale_backup_thresholds():
    rows = [observation(4_000_000) for _ in range(96)]
    assert monitor.alerts(rows, 100000, 0) == ["backup-overdue", "wal-growth", "capacity-30d"]
    rows[-1]["growth"]["delta_bytes"]["wal_generated"] = None
    rows[-1]["root"].update(available=8_800_000_000, inode_percent=80)
    assert monitor.alerts(rows, 100000) == ["capacity-critical", "release-headroom"]


def test_failed_observation_preserves_sample_and_history(tmp_path, monkeypatch):
    monkeypatch.setattr(monitor, "STATE", tmp_path)
    monkeypatch.setattr(monitor, "DEPLOY", tmp_path)
    (tmp_path / "deploy.lock").touch()
    monkeypatch.setattr(monitor.guard, "filesystem", lambda _: observation()["root"])
    monkeypatch.setattr(monitor.guard, "database_sizes", lambda: {})
    monkeypatch.setattr(monitor.guard, "budget", lambda mode: {"archive": 10, "dumps": 20})
    monitor.sample(1700000000)
    dest = tmp_path / "sample.json"
    saved = dest.read_text()
    assert not json.loads(saved)["alerts"]
    monkeypatch.setattr(monitor.guard, "database_sizes", lambda: pytest.fail("unavailable"))
    with pytest.raises(pytest.fail.Exception):
        monitor.sample(1700000900)
    assert dest.read_text() == saved
