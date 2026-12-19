import json
import pytest

from scripts import release_guard as release


@pytest.mark.parametrize("failure", ["remote", "changed", None])
def test_proof_requires_remote_copy_and_stable_images(monkeypatch, tmp_path, failure):
    ids = ["a" * 64]
    images = iter([ids, ["b" * 64] if failure == "changed" else ids])
    monkeypatch.setattr(release.rollback, "active_images", lambda: next(images))
    archive = tmp_path / "rollback.tar.gz"
    archive.write_bytes(b"archive")
    monkeypatch.setattr(release, "protect", lambda _: (archive, {"images": ids}))
    monkeypatch.setattr(release.box, "STATE", tmp_path)
    monkeypatch.setattr(release.box, "backup", lambda kind: (tmp_path / f"last-{kind}.json")
                        .write_text(json.dumps({"snapshot": "c" * 64})))
    checked = []

    def verify(snapshot, source):
        assert snapshot == "c" * 64
        if failure == "remote":
            raise ValueError("Remote copy unavailable")
        checked.append(source.name)

    monkeypatch.setattr(release.box, "verify_remote_file", verify)
    proof = tmp_path / "proof"
    monkeypatch.setattr(release.rollback, "PROOF", proof)
    monkeypatch.setattr(release.rollback, "check_proof", lambda *_: None)
    if failure:
        with pytest.raises(ValueError):
            release.prepare()
        assert not proof.exists()
    else:
        release.prepare()
        assert checked == ["rollback.tar.gz", "restore-tags", "sha256"]
        assert json.loads(proof.read_text())["snapshot"] == "c" * 64


def test_existing_archive_is_verified_again(monkeypatch, tmp_path):
    monkeypatch.setattr(release, "destination", lambda _: (tmp_path, "tags"))
    (tmp_path / "restore-tags").write_text("tags")
    (tmp_path / "sha256").write_text("0" * 64)
    (tmp_path / "rollback.tar.gz").write_bytes(b"corrupt")
    with pytest.raises(ValueError):
        release.protect(["a" * 64])
