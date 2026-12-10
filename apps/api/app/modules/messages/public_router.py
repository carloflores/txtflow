from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.errors import BadRequestError, TooManyRequestsError
from app.core.rate_limit import rate_limiter
from app.deps import ApiKeyContext, get_api_key_context, require_api_scope
from app.modules.messages.schemas import MessageOut, PublicMessageCreate
from app.modules.messages.service import (
    create_outbound_message,
    get_message,
    serialize_message,
)

router = APIRouter(prefix="/v1/messages", tags=["public"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=MessageOut)
def send_message(
    payload: PublicMessageCreate,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    context: ApiKeyContext = Depends(get_api_key_context),
    db: Session = Depends(get_db),
) -> MessageOut:
    require_api_scope(context, "messages:write")

    retry_after = rate_limiter.hit(
        f"api:send:{context.api_key.id}",
        limit=settings.public_send_limit,
        window_seconds=settings.public_send_window_seconds,
    )
    if retry_after is not None:
        raise TooManyRequestsError(
            "Rate limit exceeded. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    client_message_id = (idempotency_key or "").strip() or None
    if client_message_id and len(client_message_id) > 64:
        raise BadRequestError("Idempotency-Key must be 64 characters or fewer.")

    message, created = create_outbound_message(
        db,
        workspace=context.workspace,
        phone_number=payload.to,
        body=payload.body,
        device_id=payload.device_id,
        client_message_id=client_message_id,
        metadata=payload.metadata,
        source="api",
    )
    if not created:
        response.status_code = status.HTTP_200_OK
    return serialize_message(message)


@router.get("/{message_id}", response_model=MessageOut)
def get_message_detail(
    message_id: UUID,
    context: ApiKeyContext = Depends(get_api_key_context),
    db: Session = Depends(get_db),
) -> MessageOut:
    require_api_scope(context, "messages:read")
    message = get_message(db, workspace=context.workspace, message_id=message_id)
    return serialize_message(message)
