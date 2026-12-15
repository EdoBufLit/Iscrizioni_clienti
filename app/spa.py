"""
SPA static file server with client-side routing fallback.

Any GET request under the mount path that does not match a real file
on disk is answered with ``index.html`` so that the React router can
handle the route on the client side.
"""

import json
import re
from pathlib import Path, PurePosixPath

from starlette.exceptions import HTTPException
from starlette.staticfiles import StaticFiles


class SPAStaticFiles(StaticFiles):
    """StaticFiles subclass that falls back to index.html for SPA routing."""

    _LEGACY_INDEX_ASSET_RE = re.compile(r"^assets/index-[A-Za-z0-9_-]+\.(js|css)$")
    _INDEX_ASSET_PATH_RE = re.compile(r"assets/index-[A-Za-z0-9_-]+\.(js|css)")

    @staticmethod
    def _looks_like_asset_path(path: str) -> bool:
        # Keep real assets strict: /assets/*.js, *.css, *.png, etc.
        # Only extension-less paths should fall back to index.html.
        filename = PurePosixPath(path).name
        return bool(filename and "." in filename)

    def _current_index_entry(self, ext: str) -> str | None:
        if not self.directory:
            return None
        directory = Path(self.directory)
        suffix = f".{ext}"

        manifest_path = directory / ".vite" / "manifest.json"
        if manifest_path.is_file():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                manifest = None
            if isinstance(manifest, dict):
                entry = manifest.get("index.html")
                if isinstance(entry, dict):
                    candidates = [entry.get("file")]
                    css_entries = entry.get("css")
                    if isinstance(css_entries, list):
                        candidates.extend(css_entries)
                    for raw_candidate in candidates:
                        candidate = str(raw_candidate or "").lstrip("/").replace("\\", "/")
                        if (
                            self._LEGACY_INDEX_ASSET_RE.match(candidate)
                            and candidate.endswith(suffix)
                            and (directory / candidate).is_file()
                        ):
                            return candidate

        index_html = directory / "index.html"
        if not index_html.is_file():
            return None
        try:
            html = index_html.read_text(encoding="utf-8")
        except OSError:
            return None
        for match in self._INDEX_ASSET_PATH_RE.finditer(html):
            candidate = match.group(0)
            if candidate.endswith(suffix) and (directory / candidate).is_file():
                return candidate
        return None

    def _resolve_legacy_index_asset(self, path: str) -> str | None:
        normalized_path = path.lstrip("/").replace("\\", "/")
        match = self._LEGACY_INDEX_ASSET_RE.match(normalized_path)
        if not match:
            return None
        ext = match.group(1)
        entry = self._current_index_entry(ext)
        if not entry or entry == normalized_path:
            return None
        return entry

    @staticmethod
    def _set_cache_headers(path: str, response) -> None:
        filename = PurePosixPath(path).name
        normalized_path = path.lstrip("/").replace("\\", "/")
        if normalized_path == "sw.js":
            # A stable worker URL must revalidate on every update check.
            # CDN/browser defaults for JavaScript otherwise delay new releases.
            response.headers["Cache-Control"] = "no-cache, max-age=0, must-revalidate"
            response.headers["CDN-Cache-Control"] = "no-store"
            response.headers["Cloudflare-CDN-Cache-Control"] = "no-store"
            return
        if path == "index.html" or not filename or "." not in filename:
            response.headers["Cache-Control"] = "no-cache"
            return
        if normalized_path.startswith("assets/"):
            response.headers.setdefault(
                "Cache-Control", "public, max-age=31536000, immutable"
            )
        else:
            response.headers.setdefault("Cache-Control", "public, max-age=3600")

    async def get_response(self, path: str, scope):
        try:
            response = await super().get_response(path, scope)
            self._set_cache_headers(path, response)
            return response
        except HTTPException as exc:
            if exc.status_code == 404:
                method = (scope.get("method") or "GET").upper()
                if method not in {"GET", "HEAD"}:
                    raise
                if self._looks_like_asset_path(path):
                    fallback_asset = self._resolve_legacy_index_asset(path)
                    if fallback_asset:
                        response = await super().get_response(fallback_asset, scope)
                        self._set_cache_headers(fallback_asset, response)
                        # A substitute response must never be cached as immutable.
                        response.headers["Cache-Control"] = "no-cache"
                        response.headers["CDN-Cache-Control"] = "no-store"
                        response.headers["Cloudflare-CDN-Cache-Control"] = "no-store"
                        response.headers["X-Asset-Fallback"] = "legacy-index-hash"
                        return response
                    # Do not mask missing JS/CSS/images with index.html.
                    raise
                # Let the SPA client-side router handle the path
                response = await super().get_response("index.html", scope)
                self._set_cache_headers("index.html", response)
                return response
            raise
