"""Only server-issued keys under the non-public uploads subtree."""

import re
from io import BytesIO
from tempfile import TemporaryFile
from uuid import uuid4
from zipfile import ZipFile

from fastapi import HTTPException
from fastapi.responses import StreamingResponse

from app.config import settings
from app.services.file_deletion import UPLOADS_ROOT, resolve_storage_target

HEADERS = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}


def relative(org_id, key):
    if not re.fullmatch("[0-9a-f]{32}", key or ""):
        raise HTTPException(404, "PDF non disponibile")
    return f"modulistica/{int(org_id)}/{key}.pdf"


def path(org_id, key):
    return resolve_storage_target(
        storage_root=UPLOADS_ROOT, relative_path=relative(org_id, key)
    )


def save(org_id, pdf, created):
    key = uuid4().hex
    target = path(org_id, key)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as output:
        created.append(target)
        try:
            output.write(pdf)
            output.flush()
        except OSError:
            output.close()
            target.unlink(missing_ok=True)
            raise
    return key


class Sink:
    def __init__(self):
        self.buf = BytesIO()

    def write(self, data):
        return self.buf.write(data)

    def flush(self):
        pass

    def drain(self):
        chunk = self.buf.getvalue()
        self.buf = BytesIO()
        return chunk


def zip_stream(files):
    sink = Sink()
    with ZipFile(sink, "w") as bundle:
        for key, target in files:
            with (
                target.open("rb") as source,
                bundle.open(f"documento-{key}.pdf", "w") as dest,
            ):
                while chunk := source.read(65536):
                    dest.write(chunk)
                    yield sink.drain()
    yield sink.drain()


def bundle(files, fmt):
    if fmt == "zip":
        stream = zip_stream(files)
    else:
        from pypdf import PdfWriter

        if (
            sum(p.stat().st_size for _, p in files)
            > settings.DOCUMENT_MERGE_MB * 1048576
            or len(files) > 250
        ):
            raise HTTPException(
                422, "Unione troppo grande. Scarica lo ZIP o seleziona meno documenti."
            )
        temp = TemporaryFile()  # noqa: SIM115 - ownership passes to the streaming response
        try:
            with PdfWriter() as writer:
                for _, target in files:
                    with target.open("rb") as source:
                        writer.append(source, import_outline=False)
                writer.write(temp)
            temp.seek(0)
        except Exception:
            temp.close()
            raise

        def read():
            with temp:
                while chunk := temp.read(65536):
                    yield chunk

        stream = read()
    return StreamingResponse(
        stream,
        media_type="application/" + fmt,
        headers={
            **HEADERS,
            "Content-Disposition": f'attachment; filename="documenti.{fmt}"',
        },
    )
