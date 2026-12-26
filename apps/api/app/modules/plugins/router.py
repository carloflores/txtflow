from __future__ import annotations

import json
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.errors import BadRequestError, NotFoundError
from app.deps import (
    WorkspaceContext,
    enforce_rate_limit,
    get_current_user,
    get_workspace_context,
    require_csrf,
    require_role,
)
from app.modules.auth.models import User
from app.modules.messages.schemas import MessageOut
from app.modules.plugins.bundle import load_runtime_sdk
from app.modules.plugins.models import PluginFile
from app.modules.plugins.schemas import (
    PluginBulkCreate,
    PluginBulkDelete,
    PluginBulkDeleteOut,
    PluginBundle,
    PluginBundleIn,
    PluginDeviceOut,
    PluginEnabledUpdate,
    PluginInstallIn,
    PluginNavOut,
    PluginOut,
    PluginRecordCreate,
    PluginRecordListOut,
    PluginRecordOut,
    PluginRecordUpdate,
    PluginSendIn,
    PluginStoreEntry,
)
from app.modules.plugins.service import (
    bundle_out,
    create_plugin,
    create_record,
    create_records,
    delete_record,
    delete_records,
    get_enabled_plugin,
    get_plugin,
    get_record,
    install_bundled_plugin,
    list_plugins,
    list_records,
    plugin_devices,
    plugin_nav_out,
    plugin_out,
    record_out,
    send_plugin_message,
    set_plugin_enabled,
    store_entries,
    uninstall_plugin,
    update_bundled_plugin,
    update_plugin_bundle,
    update_record,
)

router = APIRouter(prefix="/api/plugins", tags=["plugins"])


def _require_admin(context: WorkspaceContext) -> None:
    require_role(context, {"owner", "admin"})


def _parse_filters(raw: str | None) -> dict[str, Any] | None:
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise BadRequestError("filter must be valid JSON.") from exc
    if not isinstance(parsed, dict):
        raise BadRequestError("filter must be a JSON object.")
    if len(parsed) > 10:
        raise BadRequestError("filter may contain at most 10 fields.")
    for key, value in parsed.items():
        if not isinstance(key, str) or len(key) > 40:
            raise BadRequestError("filter contains an invalid field name.")
        if isinstance(value, (dict, list)):
            raise BadRequestError("filter values must be strings, numbers, booleans, or null.")
    return parsed


def _asset_headers() -> dict[str, str]:
    return {
        "Access-Control-Allow-Origin": "*",
        "Cross-Origin-Resource-Policy": "cross-origin",
        "Cache-Control": "no-cache",
    }


def _sandbox_csp(request: Request) -> str:
    request_origin = f"{request.url.scheme}://{request.url.netloc}"
    public_origin = settings.web_base_url.rstrip("/")
    origins = " ".join(dict.fromkeys([public_origin, request_origin]))
    return (
        "default-src 'none'; "
        f"script-src 'self' {origins} 'unsafe-inline'; "
        f"style-src 'self' {origins} 'unsafe-inline'; "
        f"img-src 'self' {origins} data: blob:; "
        f"font-src 'self' {origins} data:; "
        f"media-src 'self' {origins} data: blob:; "
        "connect-src 'none'; "
        "base-uri 'none'; "
        "form-action 'none'; "
        "frame-ancestors 'self'; "
        "sandbox allow-scripts allow-forms"
    )


@router.get("/store", response_model=list[PluginStoreEntry])
def get_store(
    _context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> list[PluginStoreEntry]:
    return store_entries(db)


@router.get("/navigation", response_model=list[PluginNavOut])
def get_navigation(
    _context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> list[PluginNavOut]:
    return [plugin_nav_out(plugin) for plugin in list_plugins(db) if plugin.enabled]


@router.get("/runtime/sdk.js", include_in_schema=False)
def get_runtime_sdk() -> Response:
    headers = _asset_headers()
    headers["Content-Type"] = "text/javascript; charset=utf-8"
    return Response(load_runtime_sdk(), headers=headers)


@router.post("/install", status_code=status.HTTP_201_CREATED, response_model=PluginOut)
def install_plugin(
    payload: PluginInstallIn,
    current_user: User = Depends(get_current_user),
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> PluginOut:
    _require_admin(context)
    plugin = install_bundled_plugin(db, slug=payload.id, user=current_user)
    return plugin_out(plugin)


@router.post("/import", status_code=status.HTTP_201_CREATED, response_model=PluginOut)
def import_plugin(
    payload: PluginBundleIn,
    current_user: User = Depends(get_current_user),
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> PluginOut:
    _require_admin(context)
    plugin = create_plugin(
        db,
        manifest=payload.manifest,
        files=payload.files,
        source="import",
        enabled=payload.enabled,
        user=current_user,
    )
    return plugin_out(plugin)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=PluginOut)
def create_draft_plugin(
    payload: PluginBundleIn,
    current_user: User = Depends(get_current_user),
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> PluginOut:
    _require_admin(context)
    plugin = create_plugin(
        db,
        manifest=payload.manifest,
        files=payload.files,
        source="studio",
        enabled=payload.enabled,
        user=current_user,
    )
    return plugin_out(plugin)


@router.get("", response_model=list[PluginOut])
def get_plugins(
    _context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> list[PluginOut]:
    return [plugin_out(plugin) for plugin in list_plugins(db)]


@router.get("/{plugin_id}/bundle", response_model=PluginBundle)
def get_plugin_bundle(
    plugin_id: str,
    context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> PluginBundle:
    _require_admin(context)
    return bundle_out(db, plugin=get_plugin(db, slug=plugin_id))


@router.put("/{plugin_id}/bundle", response_model=PluginOut)
def save_plugin_bundle(
    plugin_id: str,
    payload: PluginBundleIn,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> PluginOut:
    _require_admin(context)
    plugin = get_plugin(db, slug=plugin_id)
    updated = update_plugin_bundle(
        db,
        plugin=plugin,
        manifest=payload.manifest,
        files=payload.files,
    )
    return plugin_out(updated)


@router.post("/{plugin_id}/update", response_model=PluginOut)
def update_official_plugin(
    plugin_id: str,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> PluginOut:
    _require_admin(context)
    plugin = get_plugin(db, slug=plugin_id)
    return plugin_out(update_bundled_plugin(db, plugin=plugin))


@router.get("/{plugin_id}", response_model=PluginOut)
def get_plugin_detail(
    plugin_id: str,
    _context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> PluginOut:
    return plugin_out(get_plugin(db, slug=plugin_id))


@router.patch("/{plugin_id}", response_model=PluginOut)
def update_plugin(
    plugin_id: str,
    payload: PluginEnabledUpdate,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> PluginOut:
    _require_admin(context)
    plugin = get_plugin(db, slug=plugin_id)
    return plugin_out(set_plugin_enabled(db, plugin=plugin, enabled=payload.enabled))


@router.delete("/{plugin_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_plugin(
    plugin_id: str,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> Response:
    _require_admin(context)
    uninstall_plugin(db, plugin=get_plugin(db, slug=plugin_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{plugin_id}/records/{collection}", response_model=PluginRecordListOut)
def get_records(
    plugin_id: str,
    collection: str,
    q: str | None = Query(default=None, max_length=100),
    filter: str | None = Query(default=None),
    sort: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=100000),
    context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> PluginRecordListOut:
    plugin = get_enabled_plugin(db, slug=plugin_id)
    return list_records(
        db,
        plugin=plugin,
        workspace=context.workspace,
        collection_name=collection,
        query=q,
        filters=_parse_filters(filter),
        sort=sort,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/{plugin_id}/records/{collection}",
    status_code=status.HTTP_201_CREATED,
    response_model=PluginRecordOut,
)
def create_plugin_record(
    plugin_id: str,
    collection: str,
    payload: PluginRecordCreate,
    current_user: User = Depends(get_current_user),
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> PluginRecordOut:
    plugin = get_enabled_plugin(db, slug=plugin_id)
    record = create_record(
        db,
        plugin=plugin,
        workspace=context.workspace,
        user=current_user,
        collection_name=collection,
        data=payload.data,
    )
    return record_out(record)


@router.post(
    "/{plugin_id}/records/{collection}/bulk",
    status_code=status.HTTP_201_CREATED,
    response_model=list[PluginRecordOut],
)
def create_plugin_records(
    plugin_id: str,
    collection: str,
    payload: PluginBulkCreate,
    current_user: User = Depends(get_current_user),
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> list[PluginRecordOut]:
    plugin = get_enabled_plugin(db, slug=plugin_id)
    records = create_records(
        db,
        plugin=plugin,
        workspace=context.workspace,
        user=current_user,
        collection_name=collection,
        items=payload.items,
    )
    return [record_out(record) for record in records]


@router.post(
    "/{plugin_id}/records/{collection}/bulk-delete",
    response_model=PluginBulkDeleteOut,
)
def delete_plugin_records(
    plugin_id: str,
    collection: str,
    payload: PluginBulkDelete,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> PluginBulkDeleteOut:
    plugin = get_enabled_plugin(db, slug=plugin_id)
    deleted = delete_records(
        db,
        plugin=plugin,
        workspace=context.workspace,
        collection_name=collection,
        record_ids=payload.ids,
    )
    return PluginBulkDeleteOut(deleted=deleted)


@router.get(
    "/{plugin_id}/records/{collection}/{record_id}",
    response_model=PluginRecordOut,
)
def get_plugin_record(
    plugin_id: str,
    collection: str,
    record_id: UUID,
    context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> PluginRecordOut:
    plugin = get_enabled_plugin(db, slug=plugin_id)
    record = get_record(
        db,
        plugin=plugin,
        workspace=context.workspace,
        collection_name=collection,
        record_id=record_id,
    )
    return record_out(record)


@router.patch(
    "/{plugin_id}/records/{collection}/{record_id}",
    response_model=PluginRecordOut,
)
def update_plugin_record(
    plugin_id: str,
    collection: str,
    record_id: UUID,
    payload: PluginRecordUpdate,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> PluginRecordOut:
    plugin = get_enabled_plugin(db, slug=plugin_id)
    record = update_record(
        db,
        plugin=plugin,
        workspace=context.workspace,
        collection_name=collection,
        record_id=record_id,
        data=payload.data,
    )
    return record_out(record)


@router.delete(
    "/{plugin_id}/records/{collection}/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_plugin_record(
    plugin_id: str,
    collection: str,
    record_id: UUID,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> Response:
    plugin = get_enabled_plugin(db, slug=plugin_id)
    delete_record(
        db,
        plugin=plugin,
        workspace=context.workspace,
        collection_name=collection,
        record_id=record_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{plugin_id}/actions/send-message",
    status_code=status.HTTP_201_CREATED,
    response_model=MessageOut,
)
def plugin_send_message(
    plugin_id: str,
    payload: PluginSendIn,
    request: Request,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> MessageOut:
    plugin = get_enabled_plugin(db, slug=plugin_id)
    enforce_rate_limit(
        request,
        scope=f"plugins:send:{plugin.slug}",
        limit=settings.plugin_send_limit,
        window_seconds=settings.plugin_send_window_seconds,
        identifier=str(context.workspace.id),
        per_ip=False,
    )
    return send_plugin_message(
        db,
        plugin=plugin,
        workspace=context.workspace,
        payload=payload,
    )


@router.get(
    "/{plugin_id}/actions/devices",
    response_model=list[PluginDeviceOut],
)
def plugin_list_devices(
    plugin_id: str,
    context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> list[PluginDeviceOut]:
    plugin = get_enabled_plugin(db, slug=plugin_id)
    return plugin_devices(db, plugin=plugin, workspace=context.workspace)


@router.get("/{plugin_id}/assets/{file_path:path}", include_in_schema=False)
def get_plugin_asset(
    plugin_id: str,
    file_path: str,
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    plugin = get_enabled_plugin(db, slug=plugin_id)
    if (
        not file_path
        or file_path.startswith("/")
        or "\\" in file_path
        or any(part in {"", ".", ".."} for part in file_path.split("/"))
    ):
        raise NotFoundError("Asset not found.")

    file = db.scalar(
        select(PluginFile)
        .where(PluginFile.plugin_id == plugin.id)
        .where(PluginFile.path == file_path)
    )
    if file is None:
        raise NotFoundError("Asset not found.")

    headers = _asset_headers()
    media_type = file.content_type or "application/octet-stream"
    base_media = media_type.split(";")[0].strip().lower()
    if base_media in {"text/html", "image/svg+xml"}:
        headers["Content-Security-Policy"] = _sandbox_csp(request)
        headers["X-Frame-Options"] = "SAMEORIGIN"
        return HTMLResponse(
            content=file.content,
            status_code=200,
            media_type=media_type,
            headers=headers,
        )
    return Response(content=file.content, media_type=media_type, headers=headers)
