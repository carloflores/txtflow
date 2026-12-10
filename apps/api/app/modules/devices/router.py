from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.deps import (
    WorkspaceContext,
    enforce_rate_limit,
    get_current_user,
    get_workspace_context,
    require_csrf,
    require_role,
)
from app.modules.auth.models import User
from app.modules.devices.schemas import (
    DeviceOut,
    DeviceUpdate,
    PairingCodeCreate,
    PairingCodeOut,
    PairingCodeStatus,
)
from app.modules.devices.service import (
    create_pairing_code,
    get_device,
    list_devices,
    pairing_code_out,
    pairing_code_status,
    revoke_device,
    serialize_device,
    update_device,
)

router = APIRouter(prefix="/api/devices", tags=["devices"])


@router.post("/pairing-codes", status_code=status.HTTP_201_CREATED, response_model=PairingCodeOut)
def create_device_pairing_code(
    payload: PairingCodeCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> PairingCodeOut:
    require_role(context, {"owner", "admin"})
    enforce_rate_limit(
        request,
        scope="devices:pairing-create",
        limit=settings.pairing_create_limit,
        window_seconds=settings.pairing_create_window_seconds,
        identifier=str(context.workspace.id),
        per_ip=False,
    )
    pairing, code = create_pairing_code(
        db,
        workspace=context.workspace,
        created_by=current_user,
        device_name=payload.device_name,
    )
    return pairing_code_out(pairing=pairing, code=code)


@router.get("/pairing-codes/{pairing_id}", response_model=PairingCodeStatus)
def get_device_pairing_code(
    pairing_id: UUID,
    context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> PairingCodeStatus:
    return pairing_code_status(db, workspace=context.workspace, pairing_id=pairing_id)


@router.get("", response_model=list[DeviceOut])
def get_devices(
    context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> list[DeviceOut]:
    return [serialize_device(device) for device in list_devices(db, workspace=context.workspace)]


@router.get("/{device_id}", response_model=DeviceOut)
def get_device_detail(
    device_id: UUID,
    context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> DeviceOut:
    device = get_device(
        db,
        workspace=context.workspace,
        device_id=device_id,
        include_revoked=True,
    )
    return serialize_device(device)


@router.patch("/{device_id}", response_model=DeviceOut)
def patch_device(
    device_id: UUID,
    payload: DeviceUpdate,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> DeviceOut:
    require_role(context, {"owner", "admin"})
    device = get_device(db, workspace=context.workspace, device_id=device_id)
    device = update_device(db, device=device, payload=payload)
    return serialize_device(device)


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_device(
    device_id: UUID,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> Response:
    require_role(context, {"owner", "admin"})
    device = get_device(
        db,
        workspace=context.workspace,
        device_id=device_id,
        include_revoked=True,
    )
    if device.revoked_at is None:
        revoke_device(db, device=device)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
