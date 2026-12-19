"""Measure local rendering and file sizes with synthetic data only."""

import os
import sys
from io import BytesIO
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZipFile

from test_env import ROOT, postgres_test_env


def measure():
    # Set the same environment as QA before importing settings. No DB calls.
    os.environ.update(postgres_test_env())
    sys.path.insert(0, str(ROOT))
    from pypdf import PdfReader

    from app.routes.modulistica_catalog import _sample_logo
    from app.services.modulistica.catalog_v1 import catalogue
    from app.services.modulistica.render import render
    from app.services.modulistica.schemas import Spec
    from app.services.modulistica.storage import zip_stream
    from app.services.modulistica.variables import synthetic

    specs = [Spec(**entry) for entry in catalogue()]
    logo = _sample_logo()
    with TemporaryDirectory() as folder:
        root = Path(folder)
        for scenario, models in (
            ("catalogue", specs),
            ("individual", [specs[1]] * 100),
            ("attendance", [specs[15]]),
        ):
            times = []
            sizes = []
            pages = 0
            files = []
            for i, spec in enumerate(models, 1):
                data = synthetic(spec)
                if scenario == "individual":
                    data["values"]["socio.nome_completo"] = f"Giulia Esempio {i}"
                elif scenario == "attendance":
                    data["rows"] = [
                        [str(j), f"Socio Esempio {j}", str(500 + j), ""]
                        for j in range(1, 501)
                    ]
                path = root / f"{scenario}-{i}.pdf"
                started = perf_counter()
                pdf = render(spec, data, logo)
                path.write_bytes(pdf)
                times.append((perf_counter() - started) * 1000)
                pages += len(PdfReader(BytesIO(pdf)).pages)
                sizes.append(path.stat().st_size)
                files.append((i, path))
            print(
                f"{scenario} files={len(files)} pages={pages} bytes={sum(sizes)} "
                f"min={min(sizes)} max={max(sizes)} "
                f"total_ms={sum(times):.1f} median_ms={median(times):.1f}"
            )
            if scenario == "individual":
                bundle = root / "documents.zip"
                with bundle.open("wb") as output:
                    for chunk in zip_stream(files):
                        output.write(chunk)
                with ZipFile(bundle) as archive:
                    assert len(archive.namelist()) == len(files)
                    assert archive.testzip() is None
                print(f"zip bytes={bundle.stat().st_size}")


if __name__ == "__main__":
    measure()
