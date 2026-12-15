import json
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.spa import SPAStaticFiles


def _assert_javascript_content_type(response) -> None:
    media_type = response.headers["content-type"].split(";", 1)[0]
    assert media_type in {"text/javascript", "application/javascript"}


def _build_spa_client(tmp_path: Path) -> TestClient:
    dist_dir = tmp_path / "dist"
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True)

    (dist_dir / "index.html").write_text(
        '<!doctype html><html><head>'
        '<script type="module" src="/assets/index-currenthash.js"></script>'
        '<link rel="stylesheet" href="/assets/index-currenthash.css">'
        '</head><body>SPA ENTRY</body></html>',
        encoding="utf-8",
    )
    (assets_dir / "main.js").write_text("console.log('ok');", encoding="utf-8")
    (dist_dir / "sw.js").write_text("self.skipWaiting();", encoding="utf-8")
    (assets_dir / "index-currenthash.js").write_text(
        "console.log('current-index-js');",
        encoding="utf-8",
    )
    (assets_dir / "index-currenthash.css").write_text(
        "body { background: #fff; }",
        encoding="utf-8",
    )

    app = FastAPI()
    app.mount("/", SPAStaticFiles(directory=dist_dir, html=True), name="frontend")
    return TestClient(app)


def test_spa_route_falls_back_to_index(tmp_path: Path):
    client = _build_spa_client(tmp_path)
    response = client.get("/pienissimo/thank-you/oasi-2")

    assert response.status_code == 200
    assert "SPA ENTRY" in response.text
    assert response.headers["content-type"].startswith("text/html")
    assert response.headers.get("cache-control") == "no-cache"


def test_missing_asset_returns_404_not_index(tmp_path: Path):
    client = _build_spa_client(tmp_path)
    response = client.get("/assets/chunk-Wjd0D21K.js")

    assert response.status_code == 404


def test_service_worker_revalidates_without_cdn_caching(tmp_path: Path):
    client = _build_spa_client(tmp_path)
    response = client.get("/sw.js?release=check")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-cache, max-age=0, must-revalidate"
    assert response.headers["cdn-cache-control"] == "no-store"
    assert response.headers["cloudflare-cdn-cache-control"] == "no-store"

    conditional = client.get("/sw.js", headers={"If-None-Match": response.headers["etag"]})
    assert conditional.status_code == 304
    assert conditional.headers["cache-control"] == response.headers["cache-control"]
    assert conditional.headers["cdn-cache-control"] == "no-store"


def test_existing_asset_is_served_normally(tmp_path: Path):
    client = _build_spa_client(tmp_path)
    response = client.get("/assets/main.js")

    assert response.status_code == 200
    assert "console.log('ok');" in response.text
    _assert_javascript_content_type(response)
    assert "immutable" in response.headers.get("cache-control", "")


def test_legacy_index_hashed_js_is_served_from_current_index_asset(tmp_path: Path):
    client = _build_spa_client(tmp_path)
    response = client.get("/assets/index-Wjd0D21K.js")

    assert response.status_code == 200
    assert "current-index-js" in response.text
    _assert_javascript_content_type(response)
    assert response.headers.get("x-asset-fallback") == "legacy-index-hash"
    assert response.headers.get("cache-control") == "no-cache"
    assert response.headers.get("cdn-cache-control") == "no-store"


def test_legacy_index_hashed_css_is_served_from_current_index_asset(tmp_path: Path):
    client = _build_spa_client(tmp_path)
    response = client.get("/assets/index-2XkQLQzJ.css")

    assert response.status_code == 200
    assert "background" in response.text
    assert response.headers["content-type"].startswith("text/css")
    assert response.headers.get("x-asset-fallback") == "legacy-index-hash"
    assert response.headers.get("cache-control") == "no-cache"


def test_legacy_fallback_prefers_manifest_entry_over_newer_index_chunks(tmp_path: Path):
    dist_dir = tmp_path / "dist"
    assets_dir = dist_dir / "assets"
    vite_dir = dist_dir / ".vite"
    assets_dir.mkdir(parents=True)
    vite_dir.mkdir()
    (dist_dir / "index.html").write_text(
        '<script type="module" src="/assets/index-ENTRY123.js"></script>',
        encoding="utf-8",
    )
    (assets_dir / "index-ENTRY123.js").write_text("console.log('entry');", encoding="utf-8")
    scanner = assets_dir / "index-SCANNER.js"
    scanner.write_text("console.log('scanner');", encoding="utf-8")
    third = assets_dir / "index-THIRDCHUNK.js"
    third.write_text("console.log('third');", encoding="utf-8")
    css = assets_dir / "index-STYLE123.css"
    css.write_text("body { color: black; }", encoding="utf-8")
    (vite_dir / "manifest.json").write_text(
        json.dumps({
            "index.html": {
                "file": "assets/index-ENTRY123.js",
                "css": ["assets/index-STYLE123.css"],
                "isEntry": True,
            }
        }),
        encoding="utf-8",
    )
    future = 2_000_000_000
    os.utime(assets_dir / "index-ENTRY123.js", (future, future))
    os.utime(third, (future, future))
    os.utime(scanner, (future + 100, future + 100))
    os.utime(css, (future - 100, future - 100))

    app = FastAPI()
    app.mount("/", SPAStaticFiles(directory=dist_dir, html=True), name="frontend")
    client = TestClient(app)
    for ext, expected in (("js", "entry"), ("css", "color: black")):
        response = client.get(f"/assets/index-OLDHASH.{ext}")
        assert response.status_code == 200
        assert expected in response.text
        assert response.headers.get("x-asset-fallback") == "legacy-index-hash"
        assert response.headers.get("cache-control") == "no-cache"


def test_legacy_fallback_reads_entry_from_index_html_without_manifest(tmp_path: Path):
    client = _build_spa_client(tmp_path)
    assets_dir = tmp_path / "dist" / "assets"
    scanner = assets_dir / "index-NEWERCHUNK.js"
    scanner.write_text("console.log('scanner');", encoding="utf-8")
    future = 2_000_000_000
    os.utime(assets_dir / "index-currenthash.js", (future, future))
    os.utime(scanner, (future + 100, future + 100))

    response = client.get("/assets/index-MISSING.js")

    assert response.status_code == 200
    assert "current-index-js" in response.text
    assert "scanner" not in response.text


def test_legacy_fallback_without_deterministic_entry_returns_404(tmp_path: Path):
    dist_dir = tmp_path / "dist"
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text("<html><body><div id='root'></div></body></html>", encoding="utf-8")
    (assets_dir / "index-SCANNER.js").write_text("console.log('scanner');", encoding="utf-8")

    app = FastAPI()
    app.mount("/", SPAStaticFiles(directory=dist_dir, html=True), name="frontend")
    response = TestClient(app).get("/assets/index-OLDHASH.js")

    assert response.status_code == 404
