from __future__ import annotations

import math
import re
from datetime import date, datetime
from typing import Any
from urllib.parse import urlparse
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.core.time import ensure_utc, utcnow
from app.modules.auth.models import User
from app.modules.devices.service import list_devices, serialize_device
from app.modules.messages.schemas import MessageOut
from app.modules.messages.service import create_outbound_message, serialize_message
from app.modules.plugins.bundle import (
    bundled_catalog,
    content_type_for,
    dumps_manifest,
    read_bundled_plugin,
    validate_bundle,
)
from app.modules.plugins.models import Plugin, PluginFile, PluginRecord
from app.modules.plugins.schemas import (
    PluginBundle,
    PluginCollection,
    PluginDeviceOut,
    PluginField,
    PluginManifest,
    PluginNavOut,
    PluginOut,
    PluginRecordListOut,
    PluginRecordOut,
    PluginSendIn,
    PluginStoreEntry,
)
from app.modules.workspaces.models import Workspace

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[0-9+().\-\s]{3,32}$")
TEXT_TYPES = {"text", "longtext", "email", "phone", "url", "select"}


def _utc(value: datetime) -> datetime:
    return ensure_utc(value) or value


def manifest_of(plugin: Plugin) -> PluginManifest:
    return PluginManifest.model_validate(plugin.manifest)


def get_plugin(db: Session, *, slug: str) -> Plugin:
    plugin = db.scalar(select(Plugin).where(Plugin.slug == slug))
    if plugin is None:
        raise NotFoundError("Plugin not found.")
    return plugin


def get_enabled_plugin(db: Session, *, slug: str) -> Plugin:
    plugin = get_plugin(db, slug=slug)
    if not plugin.enabled:
        raise NotFoundError("Plugin not found.")
    return plugin


def list_plugins(db: Session) -> list[Plugin]:
    return list(db.scalars(select(Plugin).order_by(Plugin.created_at.asc())))


def plugin_out(plugin: Plugin) -> PluginOut:
    manifest = manifest_of(plugin)
    return PluginOut(
        id=plugin.slug,
        name=plugin.name,
        version=plugin.version,
        description=plugin.description,
        author=plugin.author,
        icon=plugin.icon,
        homepage=manifest.homepage,
        source=plugin.source,
        enabled=plugin.enabled,
        permissions=list(manifest.permissions),
        navigation=manifest.navigation,
        collections=manifest.collections,
        contact_directory=manifest.contact_directory,
        ui=manifest.ui,
        installed_at=_utc(plugin.created_at),
        updated_at=_utc(plugin.updated_at),
    )


def plugin_nav_out(plugin: Plugin) -> PluginNavOut:
    manifest = manifest_of(plugin)
    return PluginNavOut(
        id=plugin.slug,
        name=plugin.name,
        icon=plugin.icon,
        navigation=manifest.navigation,
    )


def bundle_out(db: Session, *, plugin: Plugin) -> PluginBundle:
    files = db.scalars(
        select(PluginFile).where(PluginFile.plugin_id == plugin.id).order_by(PluginFile.path.asc())
    )
    return PluginBundle(
        manifest=manifest_of(plugin),
        files={file.path: file.content for file in files},
    )


def create_plugin(
    db: Session,
    *,
    manifest: PluginManifest,
    files: dict[str, str],
    source: str,
    enabled: bool,
    user: User,
) -> Plugin:
    existing = db.scalar(select(Plugin.id).where(Plugin.slug == manifest.id))
    if existing is not None:
        raise ConflictError("A plugin with that id is already installed.")
    clean_files = validate_bundle(manifest, files)

    plugin = Plugin(
        slug=manifest.id,
        name=manifest.name,
        version=manifest.version,
        description=manifest.description,
        author=manifest.author,
        icon=manifest.icon,
        manifest=dumps_manifest(manifest),
        source=source,
        enabled=enabled,
        installed_by_id=user.id,
    )
    db.add(plugin)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("A plugin with that id is already installed.") from exc
    for path, content in clean_files.items():
        db.add(
            PluginFile(
                plugin_id=plugin.id,
                path=path,
                content=content,
                content_type=content_type_for(path),
            )
        )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("A plugin with that id is already installed.") from exc
    db.refresh(plugin)
    return plugin


def install_bundled_plugin(db: Session, *, slug: str, user: User) -> Plugin:
    manifest, files = read_bundled_plugin(slug)
    return create_plugin(
        db,
        manifest=manifest,
        files=files,
        source="bundled",
        enabled=True,
        user=user,
    )


def update_bundled_plugin(db: Session, *, plugin: Plugin) -> Plugin:
    if plugin.source != "bundled":
        raise BadRequestError("Only official plugins can be updated from the store.")
    manifest, files = read_bundled_plugin(plugin.slug)
    return update_plugin_bundle(db, plugin=plugin, manifest=manifest, files=files)


def update_plugin_bundle(
    db: Session,
    *,
    plugin: Plugin,
    manifest: PluginManifest,
    files: dict[str, str],
) -> Plugin:
    if manifest.id != plugin.slug:
        raise BadRequestError("The manifest id cannot be changed after installation.")
    clean_files = validate_bundle(manifest, files)

    plugin.name = manifest.name
    plugin.version = manifest.version
    plugin.description = manifest.description
    plugin.author = manifest.author
    plugin.icon = manifest.icon
    plugin.manifest = dumps_manifest(manifest)
    plugin.updated_at = utcnow()

    db.execute(delete(PluginFile).where(PluginFile.plugin_id == plugin.id))
    for path, content in clean_files.items():
        db.add(
            PluginFile(
                plugin_id=plugin.id,
                path=path,
                content=content,
                content_type=content_type_for(path),
            )
        )
    db.commit()
    db.refresh(plugin)
    return plugin


def set_plugin_enabled(db: Session, *, plugin: Plugin, enabled: bool) -> Plugin:
    plugin.enabled = enabled
    plugin.updated_at = utcnow()
    db.commit()
    db.refresh(plugin)
    return plugin


def uninstall_plugin(db: Session, *, plugin: Plugin) -> None:
    db.execute(delete(PluginRecord).where(PluginRecord.plugin_id == plugin.id))
    db.execute(delete(PluginFile).where(PluginFile.plugin_id == plugin.id))
    db.delete(plugin)
    db.commit()


def store_entries(db: Session) -> list[PluginStoreEntry]:
    installed = {plugin.slug: plugin for plugin in list_plugins(db)}
    entries: list[PluginStoreEntry] = []
    for manifest in bundled_catalog():
        plugin = installed.get(manifest.id)
        entries.append(
            PluginStoreEntry(
                id=manifest.id,
                name=manifest.name,
                version=manifest.version,
                description=manifest.description,
                author=manifest.author,
                icon=manifest.icon,
                permissions=list(manifest.permissions),
                installed=plugin is not None,
                installed_version=plugin.version if plugin is not None else None,
                update_available=(plugin is not None and plugin.version != manifest.version),
            )
        )
    return entries


def get_collection(manifest: PluginManifest, collection_name: str) -> PluginCollection:
    for collection in manifest.collections:
        if collection.name == collection_name:
            return collection
    raise NotFoundError("Collection not found.")


def _field_map(collection: PluginCollection) -> dict[str, PluginField]:
    return {field.key: field for field in collection.fields}


def _max_length(field: PluginField) -> int:
    if field.max_length is not None:
        return field.max_length
    if field.type == "longtext":
        return 10000
    if field.type == "email":
        return 254
    if field.type == "phone":
        return 32
    if field.type == "url":
        return 2000
    return 500


def _normalize_value(field: PluginField, value: Any) -> Any:
    if value is None:
        if field.required:
            raise BadRequestError(f"{field.label} is required.")
        return None

    if field.type == "boolean":
        if not isinstance(value, bool):
            raise BadRequestError(f"{field.label} must be true or false.")
        return value

    if field.type == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise BadRequestError(f"{field.label} must be a number.")
        if not math.isfinite(float(value)):
            raise BadRequestError(f"{field.label} must be a finite number.")
        return value

    if not isinstance(value, str):
        raise BadRequestError(f"{field.label} must be text.")
    cleaned = value.strip()
    if not cleaned:
        if field.required:
            raise BadRequestError(f"{field.label} is required.")
        return None

    if field.type in {"text", "longtext"}:
        limit = _max_length(field)
        if len(cleaned) > limit:
            raise BadRequestError(f"{field.label} must be {limit} characters or fewer.")
        return cleaned

    if field.type == "phone":
        if len(cleaned) > 32 or not PHONE_RE.match(cleaned):
            raise BadRequestError(f"{field.label} is not a valid phone number.")
        digits = re.sub(r"\D", "", cleaned)
        if not 7 <= len(digits) <= 15:
            raise BadRequestError(f"{field.label} is not a valid phone number.")
        return cleaned

    if field.type == "email":
        if len(cleaned) > 254 or not EMAIL_RE.match(cleaned):
            raise BadRequestError(f"{field.label} is not a valid email address.")
        return cleaned

    if field.type == "url":
        parsed = urlparse(cleaned)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise BadRequestError(f"{field.label} must be an http(s) URL.")
        if len(cleaned) > 2000:
            raise BadRequestError(f"{field.label} is too long.")
        return cleaned

    if field.type == "date":
        try:
            parsed_date = date.fromisoformat(cleaned)
        except ValueError:
            try:
                parsed_date = datetime.fromisoformat(cleaned.replace("Z", "+00:00")).date()
            except ValueError as exc:
                raise BadRequestError(f"{field.label} must be a date (YYYY-MM-DD).") from exc
        return parsed_date.isoformat()

    if field.type == "select":
        if cleaned not in field.options:
            raise BadRequestError(f"{field.label} must be one of the allowed options.")
        return cleaned

    raise BadRequestError(f"{field.label} has an unsupported type.")


def normalize_record(collection: PluginCollection, data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise BadRequestError("Record data must be an object.")
    fields = _field_map(collection)
    unknown = sorted(set(data) - set(fields))
    if unknown:
        raise BadRequestError(f"Unknown field(s): {', '.join(unknown)}.")

    normalized: dict[str, Any] = {}
    for field in collection.fields:
        value = _normalize_value(field, data.get(field.key))
        if value is not None:
            normalized[field.key] = value
    return normalized


def _search_text(collection: PluginCollection, data: dict[str, Any]) -> str:
    fields = [field for field in collection.fields if field.searchable]
    if not fields:
        fields = [field for field in collection.fields if field.type in TEXT_TYPES]
    parts: list[str] = []
    for field in fields:
        value = data.get(field.key)
        if value is None or value == "":
            continue
        parts.append(str(value))
        if field.type == "phone":
            digits = re.sub(r"\D", "", str(value))
            if digits:
                parts.append(digits)
    return " ".join(parts).casefold()


def _unique_value(field: PluginField, value: Any) -> str:
    if field.type == "phone":
        return re.sub(r"\D", "", str(value))
    if field.type == "email":
        return str(value).strip().casefold()
    return str(value).strip().casefold()


def _existing_uniques(
    db: Session,
    *,
    plugin: Plugin,
    workspace: Workspace,
    collection: PluginCollection,
    exclude_id: UUID | None = None,
) -> dict[str, set[str]]:
    unique_fields = [field for field in collection.fields if field.unique]
    index: dict[str, set[str]] = {field.key: set() for field in unique_fields}
    if not unique_fields:
        return index

    stmt = (
        select(PluginRecord.id, PluginRecord.data)
        .where(PluginRecord.workspace_id == workspace.id)
        .where(PluginRecord.plugin_id == plugin.id)
        .where(PluginRecord.collection == collection.name)
    )
    if exclude_id is not None:
        stmt = stmt.where(PluginRecord.id != exclude_id)
    for record_id, data in db.execute(stmt).all():
        del record_id
        for field in unique_fields:
            value = (data or {}).get(field.key)
            if value is not None:
                index[field.key].add(_unique_value(field, value))
    return index


def _check_unique(
    collection: PluginCollection,
    data: dict[str, Any],
    uniques: dict[str, set[str]],
) -> None:
    for field in collection.fields:
        if not field.unique:
            continue
        value = data.get(field.key)
        if value is None:
            continue
        key = _unique_value(field, value)
        if key in uniques[field.key]:
            raise ConflictError(f"{field.label} is already in use.")
        uniques[field.key].add(key)


def _check_record_limit(
    db: Session,
    *,
    plugin: Plugin,
    workspace: Workspace,
    adding: int = 1,
) -> None:
    count = (
        db.scalar(
            select(func.count())
            .select_from(PluginRecord)
            .where(PluginRecord.workspace_id == workspace.id)
            .where(PluginRecord.plugin_id == plugin.id)
        )
        or 0
    )
    if count + adding > settings.max_plugin_records:
        raise BadRequestError(
            "This plugin has reached its record limit. Remove some records and try again."
        )


def record_out(record: PluginRecord) -> PluginRecordOut:
    return PluginRecordOut(
        id=record.id,
        collection=record.collection,
        data=record.data or {},
        created_at=_utc(record.created_at),
        updated_at=_utc(record.updated_at),
    )


def get_record(
    db: Session,
    *,
    plugin: Plugin,
    workspace: Workspace,
    collection_name: str,
    record_id: UUID,
) -> PluginRecord:
    record = db.scalar(
        select(PluginRecord)
        .where(PluginRecord.id == record_id)
        .where(PluginRecord.workspace_id == workspace.id)
        .where(PluginRecord.plugin_id == plugin.id)
        .where(PluginRecord.collection == collection_name)
    )
    if record is None:
        raise NotFoundError("Record not found.")
    return record


def create_record(
    db: Session,
    *,
    plugin: Plugin,
    workspace: Workspace,
    user: User,
    collection_name: str,
    data: dict[str, Any],
) -> PluginRecord:
    manifest = manifest_of(plugin)
    collection = get_collection(manifest, collection_name)
    normalized = normalize_record(collection, data)
    _check_record_limit(db, plugin=plugin, workspace=workspace)
    uniques = _existing_uniques(db, plugin=plugin, workspace=workspace, collection=collection)
    _check_unique(collection, normalized, uniques)

    record = PluginRecord(
        workspace_id=workspace.id,
        plugin_id=plugin.id,
        collection=collection.name,
        data=normalized,
        search_text=_search_text(collection, normalized),
        created_by_id=user.id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def create_records(
    db: Session,
    *,
    plugin: Plugin,
    workspace: Workspace,
    user: User,
    collection_name: str,
    items: list[dict[str, Any]],
) -> list[PluginRecord]:
    manifest = manifest_of(plugin)
    collection = get_collection(manifest, collection_name)
    if len(items) > 500:
        raise BadRequestError("At most 500 records can be created at once.")
    normalized_items = [normalize_record(collection, item) for item in items]
    _check_record_limit(db, plugin=plugin, workspace=workspace, adding=len(items))
    uniques = _existing_uniques(db, plugin=plugin, workspace=workspace, collection=collection)

    records: list[PluginRecord] = []
    for normalized in normalized_items:
        _check_unique(collection, normalized, uniques)
        records.append(
            PluginRecord(
                workspace_id=workspace.id,
                plugin_id=plugin.id,
                collection=collection.name,
                data=normalized,
                search_text=_search_text(collection, normalized),
                created_by_id=user.id,
            )
        )
    db.add_all(records)
    db.commit()
    for record in records:
        db.refresh(record)
    return records


def update_record(
    db: Session,
    *,
    plugin: Plugin,
    workspace: Workspace,
    collection_name: str,
    record_id: UUID,
    data: dict[str, Any],
) -> PluginRecord:
    record = get_record(
        db,
        plugin=plugin,
        workspace=workspace,
        collection_name=collection_name,
        record_id=record_id,
    )
    manifest = manifest_of(plugin)
    collection = get_collection(manifest, collection_name)
    merged = {**(record.data or {}), **data}
    normalized = normalize_record(collection, merged)
    uniques = _existing_uniques(
        db,
        plugin=plugin,
        workspace=workspace,
        collection=collection,
        exclude_id=record.id,
    )
    _check_unique(collection, normalized, uniques)

    record.data = normalized
    record.search_text = _search_text(collection, normalized)
    record.updated_at = utcnow()
    db.commit()
    db.refresh(record)
    return record


def delete_record(
    db: Session,
    *,
    plugin: Plugin,
    workspace: Workspace,
    collection_name: str,
    record_id: UUID,
) -> None:
    record = get_record(
        db,
        plugin=plugin,
        workspace=workspace,
        collection_name=collection_name,
        record_id=record_id,
    )
    db.delete(record)
    db.commit()


def delete_records(
    db: Session,
    *,
    plugin: Plugin,
    workspace: Workspace,
    collection_name: str,
    record_ids: list[UUID],
) -> int:
    get_collection(manifest_of(plugin), collection_name)
    result = db.execute(
        delete(PluginRecord)
        .where(PluginRecord.workspace_id == workspace.id)
        .where(PluginRecord.plugin_id == plugin.id)
        .where(PluginRecord.collection == collection_name)
        .where(PluginRecord.id.in_(record_ids))
    )
    db.commit()
    return int(result.rowcount or 0)


def _matches_filter(value: Any, expected: Any) -> bool:
    if value is None:
        return expected is None
    if isinstance(expected, bool):
        return value is expected
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        try:
            return float(value) == float(expected)
        except (TypeError, ValueError):
            return False
    return str(value).casefold() == str(expected).casefold()


def _sort_key(record: PluginRecord, field_name: str) -> Any:
    if field_name == "createdAt":
        return _utc(record.created_at)
    if field_name == "updatedAt":
        return _utc(record.updated_at)
    value = (record.data or {}).get(field_name)
    if value is None:
        return (1, "")
    if isinstance(value, bool):
        return (0, value)
    if isinstance(value, (int, float)):
        return (0, float(value))
    return (0, str(value).casefold())


def list_records(
    db: Session,
    *,
    plugin: Plugin,
    workspace: Workspace,
    collection_name: str,
    query: str | None = None,
    filters: dict[str, Any] | None = None,
    sort: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> PluginRecordListOut:
    manifest = manifest_of(plugin)
    collection = get_collection(manifest, collection_name)
    fields = _field_map(collection)

    cleaned_query = (query or "").strip()[:100]
    stmt = (
        select(PluginRecord)
        .where(PluginRecord.workspace_id == workspace.id)
        .where(PluginRecord.plugin_id == plugin.id)
        .where(PluginRecord.collection == collection.name)
    )
    if cleaned_query:
        stmt = stmt.where(PluginRecord.search_text.ilike(f"%{cleaned_query.casefold()}%"))
    rows = list(db.scalars(stmt))

    if filters:
        unknown = sorted(set(filters) - set(fields))
        if unknown:
            raise BadRequestError(f"Unknown filter field(s): {', '.join(unknown)}.")
        rows = [
            record
            for record in rows
            if all(
                _matches_filter((record.data or {}).get(key), value)
                for key, value in filters.items()
            )
        ]

    sort_name = (sort or "-createdAt").strip()
    descending = sort_name.startswith("-")
    field_name = sort_name[1:] if descending else sort_name
    if field_name not in {"createdAt", "updatedAt"} and field_name not in fields:
        raise BadRequestError("Unsupported sort field.")
    rows.sort(key=lambda record: _sort_key(record, field_name), reverse=descending)

    safe_limit = max(1, min(limit, 200))
    safe_offset = max(0, min(offset, 100000))
    total = len(rows)
    page = rows[safe_offset : safe_offset + safe_limit]
    return PluginRecordListOut(
        items=[record_out(record) for record in page],
        total=total,
        limit=safe_limit,
        offset=safe_offset,
    )


def require_permission(plugin: Plugin, permission: str) -> None:
    if not plugin.enabled:
        raise NotFoundError("Plugin not found.")
    if permission not in manifest_of(plugin).permissions:
        raise ForbiddenError("This plugin does not have permission to use that capability.")


def send_plugin_message(
    db: Session,
    *,
    plugin: Plugin,
    workspace: Workspace,
    payload: PluginSendIn,
) -> MessageOut:
    require_permission(plugin, "messages:send")
    message, _ = create_outbound_message(
        db,
        workspace=workspace,
        phone_number=payload.to,
        body=payload.body,
        device_id=payload.device_id,
        client_message_id=(payload.client_message_id or "").strip() or None,
        metadata={"pluginId": plugin.slug},
        source=f"plugin:{plugin.slug}",
    )
    return serialize_message(message)


def plugin_devices(db: Session, *, plugin: Plugin, workspace: Workspace) -> list[PluginDeviceOut]:
    require_permission(plugin, "devices:read")
    devices = [serialize_device(device) for device in list_devices(db, workspace=workspace)]
    devices.sort(key=lambda device: (not device.active, device.name.casefold()))
    return [
        PluginDeviceOut(
            id=device.id,
            name=device.name,
            phone_number=device.phone_number,
            active=device.active,
        )
        for device in devices
    ]
