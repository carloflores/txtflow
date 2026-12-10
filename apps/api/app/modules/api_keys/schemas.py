from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.core.schemas import APIModel


class ApiKeyCreate(APIModel):
    name: str = Field(min_length=1, max_length=120)


class ApiKeyCreated(APIModel):
    id: UUID
    name: str
    key: str
    prefix: str
    last_four: str
    scopes: list[str]
    created_at: datetime


class ApiKeyOut(APIModel):
    id: UUID
    name: str
    prefix: str
    last_four: str
    scopes: list[str]
    last_used_at: datetime | None = None
    revoked_at: datetime | None = None
    created_at: datetime
