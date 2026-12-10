from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.time import utcnow
from app.deps import DeviceContext, enforce_rate_limit, get_device_context
from app.modules.devices.schemas import (
    DeviceConfigOut,
    DeviceHeartbeat,
    DevicePairRequest,
    DevicePairResponse,
)
from app.modules.devices.service import (
    apply_heartbeat,
    build_config,
    pair_device,
)

router = APIRouter(prefix="/device/v1", tags=["device"])


@router.post("/pair", status_code=status.HTTP_201_CREATED, response_model=DevicePairResponse)
def pair(
    payload: DevicePairRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> DevicePairResponse:
    enforce_rate_limit(
        request,
        scope="device:pair",
        limit=settings.device_pair_limit,
        window_seconds=settings.device_pair_window_seconds,
    )
    device, raw_token, workspace = pair_device(db, payload=payload)
    return DevicePairResponse(
        device_id=device.id,
        device_token=raw_token,
        workspace_id=workspace.id,
        workspace_name=workspace.name,
        config=build_config(device, workspace),
    )


@router.get("/config", response_model=DeviceConfigOut)
def get_config(
    context: DeviceContext = Depends(get_device_context),
    db: Session = Depends(get_db),
) -> DeviceConfigOut:
    context.device.last_seen_at = utcnow()
    db.commit()
    db.refresh(context.device)
    return build_config(context.device, context.workspace)


@router.post("/heartbeat", response_model=DeviceConfigOut)
def heartbeat(
    payload: DeviceHeartbeat,
    context: DeviceContext = Depends(get_device_context),
    db: Session = Depends(get_db),
) -> DeviceConfigOut:
    device = apply_heartbeat(db, device=context.device, payload=payload)
    return build_config(device, context.workspace)
