"""The application dependency graph includes local imports inside function bodies."""
from pathlib import Path

from scripts.audit_architecture_metrics import import_cycles, is_source


def test_no_backend_import_cycles():
    sources = {
        path.as_posix(): path.read_bytes()
        for path in Path("app").rglob("*.py")
        if is_source(path.as_posix())
    }
    assert "app/models.py" in sources
    assert import_cycles(sources)["strongly_connected_components"] == []
