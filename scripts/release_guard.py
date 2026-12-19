"""Root-owned deployment entry point. No user paths or commands are accepted."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import infrastructure_guard as disk
    import rollback_guard as rollback
    import storagebox_backup as box
else:
    from scripts import infrastructure_guard as disk, rollback_guard as rollback, storagebox_backup as box


def export_images(path, ids):
    # Hash the stream at creation and independently re-read the archive from disk.
    digest = hashlib.sha256()
    with path.open("xb") as out, subprocess.Popen(
        ["docker", "save", *("sha256:" + key for key in ids)], stdout=subprocess.PIPE
    ) as save:
        with subprocess.Popen(["gzip", "-1", "-c"], stdin=save.stdout, stdout=subprocess.PIPE) as gzip:
            save.stdout.close()
            for block in iter(lambda: gzip.stdout.read(1024 * 1024), b""):
                if shutil.disk_usage(path.parent).free < disk.RESERVE + len(block):
                    raise ValueError("Insufficient space for rollback archive")
                digest.update(block)
                out.write(block)
            if gzip.wait() or save.wait():
                raise ValueError("Docker image export failed")
        out.flush()
        os.fsync(out.fileno())
    return digest.hexdigest()


def destination(ids):
    containers = disk.docker("ps", "-aq", "--filter", "label=com.docker.compose.project=app")
    tags = disk.docker("inspect", "-f", "{{.Image}} {{.Config.Image}}", *containers)
    tags = sorted({row for row in tags if row.split()[0][7:] in ids})
    if {row.split()[0][7:] for row in tags} != set(ids):
        raise ValueError("Active release changed before export")
    mapping = "\n".join(tags) + "\n"
    key = hashlib.sha256(mapping.encode()).hexdigest()
    folder = box.ARCHIVES / ("rollback-" + key)
    return folder, mapping


def estimate():
    ids = rollback.active_images()
    folder, _ = destination(ids)
    # Only count content actually present in this host's containerd store.
    store = Path("/var/lib/containerd/io.containerd.content.v1.content/blobs/sha256")
    blobs = {}
    if store.is_dir():
        for key in ids:
            index = store / key
            if not index.is_file():
                continue
            doc = json.loads(index.read_bytes())
            for desc in doc.get("manifests", [{"digest": "sha256:" + key}]):
                name = desc["digest"].removeprefix("sha256:")
                if not rollback.HEX.fullmatch(name) or not (store / name).is_file():
                    continue
                for layer in json.loads((store / name).read_bytes()).get("layers", []):
                    digest = layer["digest"]
                    blob = digest.removeprefix("sha256:")
                    if rollback.HEX.fullmatch(blob) and (store / blob).is_file():
                        blobs[digest] = (store / blob).stat().st_size
    return {"reuse": (folder / "rollback.tar.gz").is_file(), "blobs": blobs}


def protect(ids):
    folder, mapping = destination(ids)
    archive = folder / "rollback.tar.gz"
    if folder.exists():
        if folder.is_symlink() or (folder / "restore-tags").read_text() != mapping:
            raise ValueError("Invalid rollback directory")
        expected = (folder / "sha256").read_text().strip()
        proof = rollback.verify_archive(archive, expected, ids)
    else:
        size, _ = disk.current_sizes({"sha256:" + key for key in ids})
        if shutil.disk_usage(box.ARCHIVES).free < disk.RESERVE + disk.SCRATCH + disk.archive_bytes(size):
            raise ValueError("Insufficient space for rollback archive")
        with tempfile.TemporaryDirectory(dir=box.ARCHIVES) as tmp:
            source = Path(tmp) / archive.name
            expected = export_images(source, ids)
            proof = rollback.verify_archive(source, expected, ids)
            (Path(tmp) / "sha256").write_text(expected + "\n")
            (Path(tmp) / "restore-tags").write_text(mapping)
            Path(tmp).rename(folder)
    return archive, proof


def prepare():
    ids = rollback.active_images()
    archive, proof = protect(ids)
    print("Verified rollback", archive.parent.name, "bytes", archive.stat().st_size, flush=True)
    box.backup("release")
    receipt = json.loads((box.STATE / "last-release.json").read_text())
    for path in (archive, archive.parent / "restore-tags", archive.parent / "sha256"):
        box.verify_remote_file(receipt["snapshot"], path)
    if rollback.active_images() != ids:
        raise ValueError("Active release changed during backup")
    proof.update(archive=archive.parent.name, snapshot=receipt["snapshot"])
    with tempfile.NamedTemporaryFile(dir=rollback.PROOF.parent, mode="w", delete=False) as out:
        json.dump(proof, out)
        out.flush()
        os.fsync(out.fileno())
    temp = Path(out.name)
    try:
        temp.chmod(0o644)
        rollback.check_proof(temp, ids, time.time())
        temp.replace(rollback.PROOF)
    finally:
        temp.unlink(missing_ok=True)
    print("Verified release snapshot", receipt["snapshot"][:8], flush=True)


if __name__ == "__main__":
    import fcntl
    if sys.argv[1:] not in ([], ["--estimate"]) or os.geteuid() != 0:
        raise SystemExit("Invalid deployment invocation")
    os.umask(0o077)
    os.chdir("/")
    os.environ.clear()
    os.environ.update(PATH="/usr/sbin:/usr/bin:/sbin:/bin", HOME="/root", LC_ALL="C.UTF-8")
    # stdin duplicates the deployment lock through sudo, so the backup cannot deadlock.
    if not os.path.samestat(os.fstat(0), box.DEPLOY_LOCK.lstat()):
        raise SystemExit("Missing deployment lock")
    fcntl.flock(0, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if sys.argv[1:]:
        print(json.dumps(estimate(), separators=(",", ":")))
    else:
        prepare()
