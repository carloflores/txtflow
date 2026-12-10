from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.core.schemas import APIModel


class WorkspaceOut(APIModel):
    id: UUID
    name: str
    slug: str
    is_personal: bool = False
    role: str | None = None
    created_at: datetime


class WorkspaceUpdate(APIModel):
    name: str = Field(min_length=1, max_length=120)


class WorkspaceCreate(APIModel):
    name: str = Field(min_length=1, max_length=120)
