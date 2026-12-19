"""Verify an offline Docker save archive against the active release before rollout."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import platform
from pathlib import Path
import re
import stat
import subprocess
import tarfile
import time
import zlib


PROOF = Path("/run/assonam-rollback.json")
HEX = re.compile("[0-9a-f]{64}")


def active_images() -> list[str]:
    # Include workers even if a partial deploy left them on a previous runtime.
    output = subprocess.check_output([
        "docker", "ps", "-aq", "--no-trunc", "--filter", "label=com.docker.compose.project=app",
    ], text=True, timeout=15)
    if not output.split():
        raise ValueError("No current Compose release")
    result = subprocess.check_output([
        "docker", "inspect", "--format",
        '{{index .Config.Labels "com.docker.compose.service"}} {{.Image}}', *output.split(),
    ], text=True, timeout=15)
    images = set()
    web = False
    for line in result.splitlines():
        service, image = line.split()
        if service == "db":
            continue
        if not image.startswith("sha256:") or not HEX.fullmatch(image[7:]):
            raise ValueError("Invalid image ID")
        web |= service == "web"
        images.add(image[7:])
    if not web:
        raise ValueError("No web release to protect")
    return sorted(images)


def blob_digests(data) -> tuple[str, str]:
    """Docker save uses raw tar layers or gzip blobs with uncompressed diff IDs."""
    stored = hashlib.sha256()
    unpacked = hashlib.sha256()
    chunk = data.read(1024 * 1024)
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS) if chunk.startswith(b"\x1f\x8b") else None
    while chunk:
        stored.update(chunk)
        if decoder is not None:
            while chunk:
                unpacked.update(decoder.decompress(chunk, 1024 * 1024))
                if decoder.unused_data:
                    raise ValueError("Unexpected trailing layer data")
                chunk = decoder.unconsumed_tail
        chunk = data.read(1024 * 1024)
    if decoder is not None and not decoder.eof:
        raise ValueError("Incomplete gzip layer")
    return stored.hexdigest(), "sha256:" + (unpacked if decoder else stored).hexdigest()


def verified_images(manifest, blobs, metadata, index) -> set[str]:
    """Resolve classic Docker config IDs and containerd manifest/index digests."""
    def blob_path(descriptor):
        algorithm, key = descriptor["digest"].split(":", 1)
        if algorithm != "sha256" or not HEX.fullmatch(key):
            raise ValueError("Invalid descriptor digest")
        return "blobs/sha256/" + key

    configs = {}
    for image in manifest or []:
        config, layers = image["Config"], image["Layers"]
        if (config not in metadata or not isinstance(layers, list) or not layers
                or not set(layers) <= blobs.keys()):
            raise ValueError("Incomplete image")
        expected = metadata[config].get("rootfs", {}).get("diff_ids")
        if not isinstance(expected, list) or [blobs[layer] for layer in layers] != expected:
            raise ValueError("Layer sequence does not match image config")
        configs[config] = layers

    protected = set(configs)
    arch = {"x86_64": "amd64", "aarch64": "arm64"}.get(platform.machine(), platform.machine())
    for descriptor in index.get("manifests", []):
        root = blob_path(descriptor)
        obj = metadata.get(root, {})
        if "manifests" in obj:
            matches = [d for d in obj["manifests"] if d.get("platform", {}).get("os") == "linux"
                       and d["platform"].get("architecture") == arch]
            if len(matches) != 1:
                raise ValueError("No unique local platform in rollback index")
            selected = blob_path(matches[0])
            obj = metadata.get(selected, {})
        else:
            selected = root
        if "config" not in obj or configs.get(blob_path(obj["config"])) != [
            blob_path(layer) for layer in obj["layers"]
        ]:
            raise ValueError("Incomplete or mismatched OCI manifest")
        protected.update((root, selected))
    return {name.split("/")[-1] for name in protected}


def verify_archive(path: Path, expected: str, required: list[str]) -> dict:
    """Hash the compressed archive and every OCI blob without extracting anything."""
    meta = path.lstat()
    if (not stat.S_ISREG(meta.st_mode) or meta.st_mode & 0o077
            or not HEX.fullmatch(expected) or not required):
        raise ValueError("Invalid or unprotected archive")
    blobs = {}
    metadata = {}
    documents = {}
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
        if digest.hexdigest() != expected:
            raise ValueError("Archive checksum mismatch")
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode="r|gz", bufsize=1024 * 1024) as archive:
            for entry in archive:
                if entry.isdir():
                    continue
                if not entry.isfile():
                    raise ValueError("Unexpected archive entry")
                if entry.name in ("manifest.json", "index.json"):
                    if entry.name in documents or entry.size > 2_000_000:
                        raise ValueError("Malformed manifest")
                    documents[entry.name] = json.load(archive.extractfile(entry))
                elif entry.name.startswith("blobs/sha256/"):
                    data = archive.extractfile(entry)
                    if entry.size <= 2_000_000:
                        raw = data.read()
                        if raw.lstrip().startswith(b"{"):
                            metadata[entry.name] = json.loads(raw)
                        data = io.BytesIO(raw)
                    digest_hex, diff_id = blob_digests(data)
                    if entry.name != "blobs/sha256/" + digest_hex or entry.name in blobs:
                        raise ValueError("Broken or duplicate OCI blob")
                    blobs[entry.name] = diff_id
    images = verified_images(documents.get("manifest.json"), blobs, metadata, documents.get("index.json", {}))
    if not set(required) <= images:
        raise ValueError("Missing rollback image")
    final = path.lstat()
    if (meta.st_ino, meta.st_ctime_ns, meta.st_size) != (final.st_ino, final.st_ctime_ns, final.st_size):
        raise ValueError("Archive changed during verification")
    return {"verified": int(time.time()), "sha256": expected, "images": sorted(required)}


def check_proof(path: Path, required: list[str], now: float) -> None:
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0
            or info.st_mode & 0o022 or info.st_size > 8192):
        raise ValueError("Expected protected root-owned proof")
    proof = json.loads(path.read_text(encoding="utf-8"))
    if (not HEX.fullmatch(proof["sha256"]) or not 0 <= now - proof["verified"] <= 86400
            or not required or proof["images"] != sorted(required)):
        raise ValueError("Missing, expired or mismatched rollback protection")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--sha256")
    args = parser.parse_args()
    if args.archive is not None:
        if os.geteuid() != 0 or not args.sha256:
            parser.error("Verification requires root and an independent --sha256")
        print(json.dumps(verify_archive(args.archive, args.sha256, active_images())))
    else:
        check_proof(PROOF, active_images(), time.time())
        print("Rollback archive proof matches the active release")


if __name__ == "__main__":
    main()
