import json
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest

from scripts import infrastructure_guard as guard


@pytest.mark.parametrize("mode,threshold", [
    ("pre-release", 14_700_000_000), ("deploy", 9_500_000_000), ("rollout", 3_000_000_000),
])
def test_disk_gate_boundary(monkeypatch, mode, threshold):
    monkeypatch.setattr(sys, "argv", ["guard", mode])
    for available, result in [(threshold - 1, 2), (threshold, 0)]:
        monkeypatch.setattr(guard, "filesystem", lambda _: {"available": available})
        assert guard.main() == result


def test_monitor_reports_only_aggregates(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(sys, "argv", ["guard", "sample"])
    monkeypatch.setattr(Path, "home", lambda: tmp_path)

    def fake_run(args, **kwargs):
        assert "default_transaction_read_only=on" in " ".join(args)
        assert "pg_total_relation_size" in kwargs["input"]
        assert "pg_stat_wal" in kwargs["input"]
        return type("Response", (), {"stdout": '{"assonam": 1234}'})

    monkeypatch.setattr(guard.subprocess, "run", fake_run)
    for disk, inode, expected in [(69, 19, 0), (70, 19, 1), (79, 80, 2), (90, 19, 2)]:
        monkeypatch.setattr(guard, "filesystem", lambda _: {
            "used_percent": disk, "inode_percent": inode,
        })
        assert guard.main() == expected
        assert json.loads(capsys.readouterr().out)["postgres_bytes"] == {"assonam": 1234}


def test_growth_distinguishes_retained_wal_from_generation_and_reset():
    def sample(day, used, retained, generated, epoch):
        return {
            "mode": "sample", "utc": f"2026-12-{day}T00:00:00+00:00",
            "root": {"used": used},
            "postgres_bytes": {
                "assonam": used, "evolution": 300, "cluster_databases": used + 300,
                "email_outbox": 100, "whatsapp_events": 42, "audit": 10,
                "wal_retained": retained, "wal_generated": generated, "wal_reset": epoch,
            },
        }

    before = sample(17, 1000, 100, 200, "a")
    after = sample(18, 1100, 80, 600, "a")
    change = guard.growth(before, after)
    assert change["seconds"] == 86400
    assert change["delta_bytes"]["assonam"] == 100
    assert change["delta_bytes"]["wal_retained"] == -20
    assert change["delta_bytes"]["wal_generated"] == 400
    for reset in (sample(18, 1100, 80, 700, "b"), sample(18, 1100, 80, 1, "a")):
        assert guard.growth(before, reset)["delta_bytes"]["wal_generated"] is None
    with pytest.raises(ValueError):
        guard.growth(after, before)


@pytest.mark.skipif(os.name != "posix", reason="Linux deployment permissions and flock")
def test_expiration_is_confined_to_private_stale_stages(tmp_path):
    import fcntl

    root = tmp_path.resolve() / ".assonam-deploy"
    root.mkdir(mode=0o700)
    lock = root / "deploy.lock"
    lock.touch()
    old = time.time() - 3 * 86400
    for name in ("run.aaaaaa", "run.bbbbbb", "run.cccccc", "run.dddddd", "other"):
        stage = root / name
        stage.mkdir(mode=0o700)
        temp = stage / "app.env"
        temp.touch()
        if name == "run.bbbbbb":
            (stage / "keep").touch()
        if name == "run.cccccc":
            (stage / "ghcr.token").symlink_to(lock)
        if name != "run.dddddd":
            os.utime(temp, (old, old))
        os.utime(stage, (old, old))
    (root / "run.eeeeee").symlink_to(root / "other", target_is_directory=True)
    with lock.open("r+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        with pytest.raises(BlockingIOError):
            guard.expire_stages(root)
    assert guard.expire_stages(root) == 1
    assert not (root / "run.aaaaaa").exists()
    assert (root / "run.eeeeee").is_symlink()
    assert all((root / n / "app.env").exists() for n in (
        "run.bbbbbb", "run.cccccc", "run.dddddd", "other",
    ))


def test_pgdata_is_always_explicit_and_deploy_checks_before_checkout():
    repo = Path(__file__).resolve().parents[1]
    workflow = (repo / ".github/workflows/deploy-hetzner.yml").read_text(encoding="utf-8")
    deploy = (repo / "scripts/deploy_remote.sh").read_text(encoding="utf-8")
    restore = (repo / "scripts/verify_pg_dump.sh").read_text(encoding="utf-8")
    assert "--tmpfs /var/lib/postgresql/data:" in workflow
    assert "--tmpfs /var/lib/postgresql/data:" in restore
    assert "--network=none" in restore and "--rm" in restore
    assert "pgdata:/var/lib/postgresql/data" in (repo / "docker-compose.yml").read_text()
    assert "assonam_test_pgdata:/var/lib/postgresql/data" in (
        repo / "docker-compose.test.yml"
    ).read_text()
    assert deploy.index('infrastructure_guard.py" deploy') < deploy.index("git fetch")
    assert deploy.rindex('infrastructure_guard.py" deploy') < deploy.index('mv -f "$ENV_TMP" .env')
    assert "-mmin +60" not in deploy
    assert deploy.index('infrastructure_guard.py" rollout') < deploy.index("run -T --rm --no-deps migrate")
    assert "scripts/infrastructure_guard.py" in workflow.split("scp -p")[-1]
    assert "scripts/rollback_guard.py" in workflow.split("scp -p")[-1]
    assert "rollback_guard.py" in guard.STAGE_FILES
    assert deploy.index('rollback_guard.py"') < deploy.index("git fetch")
    assert 'infrastructure_guard.py" rollout' in deploy.split(
        'if [ "$APP_RUNTIME_ROLLOUT_NEEDED" = "true" ]; then', 1
    )[1].split('up -d --no-deps ${APP_RUNTIME_UP_FLAGS} web', 1)[0]
    for override in ("docker-compose.logging.yml", "docker-compose.evolution-logging.yml"):
        assert override in deploy and override in workflow
    assert 'evolution-logging.enabled' in deploy
    assert "- 'docker-compose.evolution-logging.yml'" not in workflow


@pytest.mark.skipif(sys.platform != "linux", reason="Linux deployment shell and flock")
def test_deploy_cleanup_inherits_lock_and_preserves_current_stage(tmp_path):
    root = tmp_path.resolve() / ".assonam-deploy"
    root.mkdir(mode=0o700)
    old = time.time() - 7200
    active = root / "run.ABC123"
    abandoned = root / "run.XYZ123"
    for path in (active, abandoned):
        path.mkdir(mode=0o700)
        bundle = path / "app.env"
        bundle.touch()
        os.utime(bundle, (old, old))
        os.utime(path, (old, old))
    subprocess.run([
        "bash", "-ec",
        'exec 9>"$HOME/.assonam-deploy/deploy.lock"\n'
        'flock -n 9\n'
        '"$1" -I -B "$2" expire-stages --deploy-stage "$3"\n'
        '! flock -n "$HOME/.assonam-deploy/deploy.lock" true',
        "test", sys.executable, guard.__file__, str(active),
    ], check=True, env={**os.environ, "HOME": str(tmp_path.resolve())}, timeout=10)
    assert (active / "app.env").exists()
    assert not abandoned.exists()
