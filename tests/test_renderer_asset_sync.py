from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
RENDERER_ROOT = REPO_ROOT / "video-renderer" / "services" / "welcome-video"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_sync_assets_generates_documented_copies_from_canonical_sources(tmp_path):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is required to execute the renderer asset sync script")

    copies = [
        ("assets/audio/welcome_hud_audio.wav", "public/welcome_hud_audio.wav"),
        ("assets/logo.png", "public/logo-transparent.png"),
        ("assets/sfx/rise/rise.mp3", "assets/sfx/rise/rise1.mp3"),
        (
            "assets/sfx/impact/DSGNBoom-High-quality_FM_radi-Elevenlabs.mp3",
            "assets/sfx/impact/DSGNBoom-High-quality_FM_radi-Elevenlabs (1).mp3",
        ),
        ("assets/sfx/whoosh/logo_whoosh.mp3", "assets/sfx/whoosh/whoosh1.mp3"),
        ("assets/sfx/sparkle/sparkle.mp3", "assets/sfx/sparkle/sparkle1.mp3"),
    ]

    script_dir = tmp_path / "scripts"
    script_dir.mkdir()
    shutil.copy2(RENDERER_ROOT / "scripts" / "sync-assets.cjs", script_dir / "sync-assets.cjs")
    for source_relative, _target_relative in copies:
        source = RENDERER_ROOT / source_relative
        assert source.is_file(), f"missing canonical renderer asset {source_relative}"
        destination = tmp_path / source_relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)

    subprocess.run([node, str(script_dir / "sync-assets.cjs")], check=True)

    for source_relative, target_relative in copies:
        source = tmp_path / source_relative
        target = tmp_path / target_relative
        assert target.is_file(), f"sync script did not generate {target_relative}"
        assert _sha256(source) == _sha256(target)


def _prepare_sync_tree(tmp_path):
    copies = [
        ("assets/audio/welcome_hud_audio.wav", "public/welcome_hud_audio.wav"),
        ("assets/logo.png", "public/logo-transparent.png"),
        ("assets/sfx/rise/rise.mp3", "assets/sfx/rise/rise1.mp3"),
        (
            "assets/sfx/impact/DSGNBoom-High-quality_FM_radi-Elevenlabs.mp3",
            "assets/sfx/impact/DSGNBoom-High-quality_FM_radi-Elevenlabs (1).mp3",
        ),
        ("assets/sfx/whoosh/logo_whoosh.mp3", "assets/sfx/whoosh/whoosh1.mp3"),
        ("assets/sfx/sparkle/sparkle.mp3", "assets/sfx/sparkle/sparkle1.mp3"),
    ]
    script_dir = tmp_path / "scripts"
    script_dir.mkdir()
    shutil.copy2(RENDERER_ROOT / "scripts" / "sync-assets.cjs", script_dir / "sync-assets.cjs")
    for source_relative, _target_relative in copies:
        source = RENDERER_ROOT / source_relative
        assert source.is_file(), f"missing canonical renderer asset {source_relative}"
        destination = tmp_path / source_relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    return script_dir / "sync-assets.cjs", copies


def test_sync_assets_is_idempotent_and_preserves_mtimes(tmp_path):
    """A second run must not rewrite already identical copies.

    `public/` and the SFX directories are fingerprinted inputs of both the
    Python renderer build cache and the Remotion bundle cache, and both
    fingerprints include mtime. Rewriting identical copies would invalidate
    those caches on every build.

    The read-only target proves the copy is skipped rather than rewritten:
    `fs.copyFileSync` fails on a read-only destination on every platform, while
    an up-to-date copy must be left untouched.
    """
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is required to execute the renderer asset sync script")

    script, copies = _prepare_sync_tree(tmp_path)
    subprocess.run([node, str(script)], check=True)

    first_mtimes = {
        target_relative: (tmp_path / target_relative).stat().st_mtime_ns
        for _source_relative, target_relative in copies
    }
    assert all(value > 0 for value in first_mtimes.values())

    protected_target = tmp_path / "public" / "logo-transparent.png"
    original_mode = protected_target.stat().st_mode
    protected_target.chmod(0o444)
    try:
        subprocess.run([node, str(script)], check=True)
    finally:
        protected_target.chmod(original_mode)

    for _source_relative, target_relative in copies:
        assert (tmp_path / target_relative).stat().st_mtime_ns == first_mtimes[target_relative]


def test_sync_assets_rewrites_a_diverging_copy(tmp_path):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is required to execute the renderer asset sync script")

    script, copies = _prepare_sync_tree(tmp_path)
    subprocess.run([node, str(script)], check=True)

    stale_target = tmp_path / "public" / "logo-transparent.png"
    stale_target.write_bytes(b"stale-logo")

    subprocess.run([node, str(script)], check=True)

    assert _sha256(stale_target) == _sha256(tmp_path / "assets" / "logo.png")
    for source_relative, target_relative in copies:
        assert _sha256(tmp_path / source_relative) == _sha256(tmp_path / target_relative)
