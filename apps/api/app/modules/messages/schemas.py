from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import Field

from app.core.schemas import APIModel


class MessageCreate(APIModel):
    phone_number: str = Field(min_length=3, max_length=32)
    body: str = Field(min_length=1, max_length=4096)
    device_id: UUID | None = None
    client_message_id: str | None = Field(default=None, max_length=64)
    metadata: dict[str, Any] | None = None


class PublicMessageCreate(APIModel):
    to: str = Field(min_length=3, max_length=32)
    body: str = Field(min_length=1, max_length=4096)
    device_id: UUID | None = None
    metadata: dict[str, Any] | None = None


class MessageOut(APIModel):
    id: UUID
    direction: str
    status: str
    phone_number: str
    body: str
    device_id: UUID | None = None
    device_name: str | None = None
    failure_code: str | None = None
    error_message: str | None = None
    attempts: int
    occurred_at: datetime
    queued_at: datetime | None = None
    sent_at: datetime | None = None
    delivered_at: datetime | None = None
    failed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    retry_of_id: UUID | None = None
    metadata: dict[str, Any] | None = None


class DeviceMessageOut(APIModel):
    id: UUID
    address: str
    body: str
    attempt: int


class MessageStatusUpdate(APIModel):
    status: Literal["sent", "delivered", "failed"]
    failure_code: str | None = Field(default=None, max_length=64)
    error_message: str | None = Field(default=None, max_length=255)


class InboundMessageCreate(APIModel):
    address: str | None = Field(default=None, max_length=32)
    phone_number: str | None = Field(default=None, max_length=32)
    body: str = Field(min_length=1, max_length=4096)
    timestamp: int | None = None
    date: int | None = None
    external_id: str | None = Field(default=None, max_length=128)
    metadata: dict[str, Any] | None = None


class MessageListOut(APIModel):
    messages: list[MessageOut]
