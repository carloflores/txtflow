from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.deps import DeviceContext, get_device_context
from app.modules.messages.schemas import (
    DeviceMessageOut,
    InboundMessageCreate,
    MessageOut,
    MessageStatusUpdate,
)
from app.modules.messages.service import (
    apply_message_status,
    claim_messages,
    create_inbound_message,
    device_message_out,
    serialize_message,
)

router = APIRouter(prefix="/device/v1", tags=["device"])


@router.get("/messages", response_model=list[DeviceMessageOut])
def get_queued_messages(
    context: DeviceContext = Depends(get_device_context),
    db: Session = Depends(get_db),
) -> list[DeviceMessageOut]:
    messages = claim_messages(db, device=context.device)
    return [device_message_out(message) for message in messages]


@router.post("/messages/{message_id}/status", response_model=MessageOut)
def report_message_status(
    message_id: UUID,
    payload: MessageStatusUpdate,
    context: DeviceContext = Depends(get_device_context),
    db: Session = Depends(get_db),
) -> MessageOut:
    message = apply_message_status(
        db,
        device=context.device,
        message_id=message_id,
        payload=payload,
    )
    return serialize_message(message)


@router.post("/inbound", status_code=status.HTTP_201_CREATED, response_model=MessageOut)
def report_inbound_message(
    payload: InboundMessageCreate,
    response: Response,
    context: DeviceContext = Depends(get_device_context),
    db: Session = Depends(get_db),
) -> MessageOut:
    message, created = create_inbound_message(db, device=context.device, payload=payload)
    if not created:
        response.status_code = status.HTTP_200_OK
    return serialize_message(message)
