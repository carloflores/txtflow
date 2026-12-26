from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field

from app.core.schemas import APIModel
from app.modules.workspaces.schemas import WorkspaceOut


class SignupRequest(APIModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(APIModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class VerifyEmailRequest(APIModel):
    token: str = Field(min_length=16, max_length=256)


class ForgotPasswordRequest(APIModel):
    email: EmailStr


class ResetPasswordRequest(APIModel):
    token: str = Field(min_length=16, max_length=256)
    password: str = Field(min_length=8, max_length=128)


class UserOut(APIModel):
    id: UUID
    name: str
    email: EmailStr
    email_verified: bool = False
    email_verified_at: datetime | None = None
    created_at: datetime


class AuthPayload(APIModel):
    user: UserOut
    workspace: WorkspaceOut
    workspaces: list[WorkspaceOut]


class VerifyEmailResponse(APIModel):
    verified: bool


class InstanceOut(APIModel):
    name: str
    version: str
    signup_open: bool
