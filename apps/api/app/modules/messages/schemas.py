from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import Field, field_validator

from app.core.schemas import APIModel


class MessageCreate(APIModel):
    phone_number: str = Field(min_length=3, max_length=32)
    body: str = Field(min_length=1, max_length=4096)
    device_id: UUID | None = None
    client_message_id: str | None = Field(default=None, max_length=64)
    metadata: dict[str, Any] | None = None

    @field_validator("metadata")
    @classmethod
    def validate_metadata(cls, value: dict[str, Any] | None) -> dict[str, Any] | None:
        return _bounded_metadata(value)


class PublicMessageCreate(APIModel):
    to: str = Field(min_length=3, max_length=32)
    body: str = Field(min_length=1, max_length=4096)
    device_id: UUID | None = None
    metadata: dict[str, Any] | None = None

    @field_validator("metadata")
    @classmethod
    def validate_metadata(cls, value: dict[str, Any] | None) -> dict[str, Any] | None:
        return _bounded_metadata(value)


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

    @field_validator("metadata")
    @classmethod
    def validate_metadata(cls, value: dict[str, Any] | None) -> dict[str, Any] | None:
        return _bounded_metadata(value)

    @field_validator("timestamp", "date")
    @classmethod
    def validate_timestamp(cls, value: int | None) -> int | None:
        if value is not None and (value < 0 or value > 4102444800000):
            raise ValueError("Timestamp is outside the supported range.")
        return value


class MessageListOut(APIModel):
    messages: list[MessageOut]


class ThreadLastMessageOut(APIModel):
    id: UUID
    direction: str
    status: str
    body: str
    occurred_at: datetime


class MessageThreadOut(APIModel):
    phone_number: str
    contact_id: UUID | None = None
    contact_name: str | None = None
    message_count: int
    last_inbound_at: datetime | None = None
    last_outbound_at: datetime | None = None
    last_message: ThreadLastMessageOut


class ContactDirectoryEntryOut(APIModel):
    id: UUID
    name: str
    phone_number: str


def _bounded_metadata(value: dict[str, Any] | None) -> dict[str, Any] | None:
    if value is None:
        return None
    if len(value) > 50:
        raise ValueError("Metadata may contain at most 50 keys.")
    encoded = json.dumps(value, separators=(",", ":"), default=str).encode("utf-8")
    if len(encoded) > 4096:
        raise ValueError("Metadata must be 4 KB or smaller.")
    return value
