from __future__ import annotations

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.deps import WorkspaceContext, enforce_rate_limit, get_workspace_context, require_csrf
from app.modules.messages.schemas import (
    ContactDirectoryEntryOut,
    MessageCreate,
    MessageOut,
    MessageThreadOut,
)
from app.modules.messages.service import (
    create_outbound_message,
    get_message,
    list_messages,
    list_thread_messages,
    list_threads,
    message_contact_directory,
    retry_message,
    serialize_message,
)

router = APIRouter(prefix="/api/messages", tags=["messages"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=MessageOut)
def send_message(
    payload: MessageCreate,
    request: Request,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> MessageOut:
    enforce_rate_limit(
        request,
        scope="messages:web",
        limit=settings.web_send_limit,
        window_seconds=settings.web_send_window_seconds,
        identifier=str(context.workspace.id),
        per_ip=False,
    )
    message, _ = create_outbound_message(
        db,
        workspace=context.workspace,
        phone_number=payload.phone_number,
        body=payload.body,
        device_id=payload.device_id,
        client_message_id=payload.client_message_id,
        metadata=payload.metadata,
        source="web",
    )
    return serialize_message(message)


@router.get("", response_model=list[MessageOut])
def get_messages(
    direction: Literal["inbound", "outbound"] | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=100),
    context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> list[MessageOut]:
    messages = list_messages(
        db,
        workspace=context.workspace,
        direction=direction,
        status=status_filter,
        limit=limit,
    )
    return [serialize_message(message) for message in messages]


@router.get("/threads", response_model=list[MessageThreadOut])
def get_threads(
    limit: int = Query(default=100, ge=1, le=200),
    context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> list[MessageThreadOut]:
    return list_threads(db, workspace=context.workspace, limit=limit)


@router.get("/threads/{phone_number}", response_model=list[MessageOut])
def get_thread(
    phone_number: str,
    limit: int = Query(default=200, ge=1, le=500),
    context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> list[MessageOut]:
    messages = list_thread_messages(
        db,
        workspace=context.workspace,
        phone_number=phone_number,
        limit=limit,
    )
    return [serialize_message(message) for message in messages]


@router.get("/contact-directory", response_model=list[ContactDirectoryEntryOut])
def get_contact_directory(
    context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> list[ContactDirectoryEntryOut]:
    return message_contact_directory(db, workspace=context.workspace)


@router.get("/{message_id}", response_model=MessageOut)
def get_message_detail(
    message_id: UUID,
    context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> MessageOut:
    message = get_message(db, workspace=context.workspace, message_id=message_id)
    return serialize_message(message)


@router.post("/{message_id}/retry", status_code=status.HTTP_201_CREATED, response_model=MessageOut)
def retry_failed_message(
    message_id: UUID,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> MessageOut:
    message = get_message(db, workspace=context.workspace, message_id=message_id)
    retry = retry_message(db, message=message)
    return serialize_message(retry)
