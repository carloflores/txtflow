from __future__ import annotations

import json
import logging
import re
from pathlib import Path

from app.core.config import settings
from app.core.errors import BadRequestError, NotFoundError
from app.modules.plugins.schemas import PluginManifest

logger = logging.getLogger(__name__)

BUNDLED_DIR = Path(__file__).parent / "bundled"
RUNTIME_DIR = Path(__file__).parent / "runtime"

FILE_PATH_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,159}$")
CONTENT_TYPES = {
    ".css": "text/css; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".txt": "text/plain; charset=utf-8",
    ".webmanifest": "application/manifest+json; charset=utf-8",
    ".xml": "application/xml; charset=utf-8",
}


def content_type_for(path: str) -> str:
    suffix = Path(path).suffix.lower()
    return CONTENT_TYPES.get(suffix, "application/octet-stream")


def _validate_path(path: str) -> None:
    if not isinstance(path, str) or not path:
        raise BadRequestError("Plugin file paths cannot be empty.")
    if path.strip() != path:
        raise BadRequestError(f"Invalid plugin file path: {path!r}.")
    if not FILE_PATH_RE.match(path):
        raise BadRequestError(f"Invalid plugin file path: {path!r}.")
    if path.startswith("/") or "\\" in path:
        raise BadRequestError(f"Invalid plugin file path: {path!r}.")
    parts = path.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise BadRequestError(f"Invalid plugin file path: {path!r}.")
    if path == "plugin.json":
        raise BadRequestError("The manifest is stored separately from plugin files.")


def validate_bundle(manifest: PluginManifest, files: dict[str, str]) -> dict[str, str]:
    if not isinstance(files, dict) or not files:
        raise BadRequestError("A plugin needs at least one file.")
    if len(files) > 40:
        raise BadRequestError("A plugin may contain at most 40 files.")

    total_bytes = 0
    for path, content in files.items():
        _validate_path(path)
        if not isinstance(content, str):
            raise BadRequestError(f"Plugin file {path!r} must be text.")
        size = len(content.encode("utf-8"))
        if size > settings.max_plugin_file_bytes:
            raise BadRequestError(
                f"Plugin file {path!r} is larger than the "
                f"{settings.max_plugin_file_bytes // 1024} KB limit."
            )
        total_bytes += size

    if total_bytes > settings.max_plugin_bundle_bytes:
        raise BadRequestError(
            f"Plugin bundle is larger than the {settings.max_plugin_bundle_bytes // 1024} KB limit."
        )
    if manifest.ui.entry not in files:
        raise BadRequestError("The UI entry file is missing from the plugin bundle.")
    return dict(files)


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise RuntimeError(f"Bundled plugin file is not UTF-8 text: {path}") from exc


def read_bundled_plugin(slug: str) -> tuple[PluginManifest, dict[str, str]]:
    if not re.match(r"^[a-z][a-z0-9-]{1,40}$", slug):
        raise NotFoundError("Plugin not found.")
    base = BUNDLED_DIR / slug
    manifest_path = base / "plugin.json"
    if not base.is_dir() or not manifest_path.is_file():
        raise NotFoundError("Plugin not found.")

    try:
        manifest = PluginManifest.model_validate_json(_read_text(manifest_path))
    except Exception as exc:
        logger.exception("Invalid bundled plugin manifest: %s", manifest_path)
        raise RuntimeError(f"Bundled plugin {slug!r} is invalid.") from exc
    if manifest.id != slug:
        raise RuntimeError(f"Bundled plugin directory {slug!r} has a mismatched manifest id.")

    files: dict[str, str] = {}
    for path in sorted(base.rglob("*")):
        if not path.is_file() or path.name == "plugin.json":
            continue
        relative = path.relative_to(base).as_posix()
        files[relative] = _read_text(path)
    return manifest, validate_bundle(manifest, files)


def bundled_catalog() -> list[PluginManifest]:
    manifests: list[PluginManifest] = []
    if not BUNDLED_DIR.is_dir():
        return manifests
    for child in sorted(BUNDLED_DIR.iterdir()):
        manifest_path = child / "plugin.json"
        if not child.is_dir() or not manifest_path.is_file():
            continue
        try:
            manifest = PluginManifest.model_validate_json(_read_text(manifest_path))
        except Exception:
            logger.exception("Skipping invalid bundled plugin manifest: %s", manifest_path)
            continue
        if manifest.id == child.name:
            manifests.append(manifest)
        else:
            logger.warning("Skipping bundled plugin with mismatched id: %s", manifest_path)
    return manifests


def load_runtime_sdk() -> str:
    path = RUNTIME_DIR / "sdk.js"
    if not path.is_file():
        raise RuntimeError("Plugin runtime SDK is missing.")
    return _read_text(path)


def dumps_manifest(manifest: PluginManifest) -> dict:
    return json.loads(manifest.model_dump_json(by_alias=True, exclude_none=True))
