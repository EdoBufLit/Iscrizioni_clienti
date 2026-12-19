"""Measure the Linux image layers on the build runner, never on the VPS."""
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile


def manifest(ref):
    return json.loads(subprocess.check_output(
        ["docker", "buildx", "imagetools", "inspect", "--raw", ref]))


def measure(ref):
    doc = manifest(ref)
    if "manifests" in doc:
        target, = [m for m in doc["manifests"] if m.get("platform", {}).get("os") == "linux"
                   and m["platform"]["architecture"] == "amd64"]
        doc = manifest(ref.split(":")[0] + "@" + target["digest"])
    subprocess.run(["docker", "pull", "--platform=linux/amd64", ref], check=True)
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "image.tar"
        subprocess.run(["docker", "save", "-o", str(path), ref], check=True)
        with tarfile.open(path) as archive:
            image, = json.load(archive.extractfile("manifest.json"))
            config = json.load(archive.extractfile(image["Config"]))
            layers = []
            for entry, diff, source in zip(image["Layers"], config["rootfs"]["diff_ids"],
                                           doc["layers"], strict=True):
                # Account for block rounding, directories, whiteouts and metadata.
                with tarfile.open(fileobj=archive.extractfile(entry), mode="r|*") as layer:
                    expanded = sum(4096 + ((f.size + 4095) // 4096) * 4096 for f in layer)
                layers.append([source["digest"], source["size"], diff, expanded])
            return layers


if __name__ == "__main__":
    plan = {key: measure(os.environ[key + "_REF"]) for key in ("APP", "VIDEO", "EVOLUTION", "IMPORT")
            if os.environ[key + "_CHANGED"] == "true"}
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print("layers=" + json.dumps(plan, separators=(",", ":")), file=output)
