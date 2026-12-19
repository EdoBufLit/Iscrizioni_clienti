import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import tarfile
from types import SimpleNamespace

import pytest

from scripts import rollback_guard as guard


def digest(data):
    return hashlib.sha256(data).hexdigest()


def make_archive(path, fault=None):
    entries = {}

    def blob(data):
        key = "blobs/sha256/" + digest(data)
        entries[key] = data
        return key

    def descriptor(key):
        return {"digest": "sha256:" + key.split("/")[-1]}

    first, second = b"a" * 2_500_000, b"second"
    layers = [blob(gzip.compress(first)), blob(second)]
    config = blob(json.dumps({"rootfs": {"diff_ids": [
        "sha256:" + digest(first), "sha256:" + digest(second),
    ]}}).encode())
    image = blob(json.dumps({
        "config": descriptor(config),
        "layers": [descriptor(k) for k in (layers[::-1] if fault == "oci" else layers)],
    }).encode())
    index = blob(json.dumps({"manifests": [
        {**descriptor(image), "platform": {"os": "linux", "architecture": "amd64"}},
    ]}).encode())
    entries["index.json"] = json.dumps({"manifests": [descriptor(index)]}).encode()
    entries["manifest.json"] = json.dumps([{
        "Config": config, "Layers": layers[::-1] if fault == "order" else layers,
    }]).encode()
    if fault == "missing":
        del entries[layers[0]]
    if fault == "corrupt":
        entries[layers[1]] = b"broken"
    with tarfile.open(path, "w:gz") as archive:
        for name, data in entries.items():
            member = tarfile.TarInfo(name)
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    path.chmod(0o600)
    return digest(path.read_bytes()), [k.split("/")[-1] for k in (config, image, index)]


@pytest.fixture
def archive_path(tmp_path, monkeypatch):
    path = tmp_path / "rollback.tar.gz"
    monkeypatch.setattr(guard.platform, "machine", lambda: "x86_64")
    if os.name == "nt":
        # Windows chmod does not implement the Unix permission bits.
        original = Path.lstat

        def private_stat(self):
            info = original(self)
            if self != path:
                return info
            return SimpleNamespace(st_mode=stat.S_IFREG | 0o600, st_ino=info.st_ino,
                                   st_ctime_ns=info.st_ctime_ns, st_size=info.st_size)

        monkeypatch.setattr(Path, "lstat", private_stat)
    return path


def test_archive_supports_config_manifest_and_index_ids(archive_path):
    sha, ids = make_archive(archive_path)
    assert guard.verify_archive(archive_path, sha, ids)["images"] == sorted(ids)
    with pytest.raises(ValueError, match="checksum"):
        guard.verify_archive(archive_path, "0" * 64, ids)
    with pytest.raises(ValueError, match="Missing rollback"):
        guard.verify_archive(archive_path, sha, ["f" * 64])


@pytest.mark.parametrize("fault,reason", [
    ("missing", "Incomplete image"), ("corrupt", "Broken or duplicate"),
    ("order", "Layer sequence"), ("oci", "mismatched OCI"),
])
def test_archive_rejects_inconsistent_layers(archive_path, fault, reason):
    sha, ids = make_archive(archive_path, fault)
    with pytest.raises(ValueError, match=reason):
        guard.verify_archive(archive_path, sha, ids)


def test_proof_enforces_owner_permissions_age_and_release(tmp_path, monkeypatch):
    path = tmp_path / "proof"
    info = SimpleNamespace(st_uid=0, st_mode=stat.S_IFREG | 0o644, st_size=200)
    monkeypatch.setattr(Path, "lstat", lambda self: info)
    ids = ["a" * 64]
    path.write_text(json.dumps({"images": ids, "verified": 100, "sha256": "b" * 64}))
    guard.check_proof(path, ids, 86500)
    for now, images in [(99, ids), (86501, ids), (101, []), (101, ["c" * 64])]:
        with pytest.raises(ValueError, match="mismatched"):
            guard.check_proof(path, images, now)
    for uid, mode in [(1, stat.S_IFREG | 0o600), (0, stat.S_IFREG | 0o666), (0, stat.S_IFLNK)]:
        info.st_uid, info.st_mode = uid, mode
        with pytest.raises(ValueError, match="protected"):
            guard.check_proof(path, ids, 101)


def test_active_images_includes_partial_rollout_and_requires_web(monkeypatch):
    a, b = "a" * 64, "b" * 64
    inventory = [f"web sha256:{a}", f"email-worker sha256:{b}", f"db sha256:{a}"]

    def inspect(args, **kwargs):
        assert "docker" == args[0]
        if args[1] == "ps":
            assert "-aq" in args and "label=com.docker.compose.project=app" in args
            return "one two three"
        return "\n".join(inventory)

    monkeypatch.setattr(guard.subprocess, "check_output", inspect)
    assert guard.active_images() == [a, b]
    inventory.pop(0)
    with pytest.raises(ValueError, match="No web"):
        guard.active_images()
