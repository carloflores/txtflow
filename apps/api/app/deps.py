from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.errors import (
    ForbiddenError,
    NotFoundError,
    TooManyRequestsError,
    UnauthorizedError,
)
from app.core.rate_limit import rate_limiter
from app.core.security import csrf_matches
from app.modules.api_keys.models import ApiKey
from app.modules.api_keys.service import authenticate_api_key, require_scope
from app.modules.auth.models import User
from app.modules.auth.service import get_user_by_session_token
from app.modules.devices.models import Device, DeviceToken
from app.modules.devices.service import authenticate_device
from app.modules.workspaces.models import Workspace
from app.modules.workspaces.service import resolve_workspace


@dataclass(frozen=True)
class WorkspaceContext:
    workspace: Workspace
    role: str


@dataclass(frozen=True)
class DeviceContext:
    device: Device
    workspace: Workspace
    token: DeviceToken


@dataclass(frozen=True)
class ApiKeyContext:
    api_key: ApiKey
    workspace: Workspace


def client_ip(request: Request) -> str:
    if settings.trust_proxy_headers:
        # Read from the right: entries to the left of our trusted proxies are
        # attacker-controlled. Set TRUSTED_PROXY_HOPS to the number of reverse
        # proxies between the client and the API.
        forwarded_for = request.headers.get("x-forwarded-for", "")
        hops = forwarded_for.split(",")
        if len(hops) >= settings.trusted_proxy_hops:
            candidate = hops[-settings.trusted_proxy_hops].strip()
            if candidate:
                return candidate
    if request.client is not None:
        return request.client.host
    return "unknown"


def session_token_from_request(request: Request) -> str | None:
    return request.cookies.get(settings.session_cookie_name)


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    user = get_user_by_session_token(db, session_token_from_request(request))
    if user is None:
        raise UnauthorizedError("Not authenticated.")
    return user


def require_csrf(request: Request) -> None:
    session_token = request.cookies.get(settings.session_cookie_name)
    csrf_cookie = request.cookies.get(settings.csrf_cookie_name)
    csrf_header = request.headers.get("X-CSRF-Token")
    if not csrf_matches(
        session_token=session_token,
        csrf_cookie=csrf_cookie,
        csrf_header=csrf_header,
    ):
        raise ForbiddenError("CSRF validation failed.")


def get_workspace_context(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkspaceContext:
    raw_workspace_id = request.headers.get("X-Workspace-Id")
    workspace_id: UUID | None = None
    if raw_workspace_id:
        try:
            workspace_id = UUID(raw_workspace_id)
        except ValueError as exc:
            raise NotFoundError("Workspace not found.") from exc

    workspace, role = resolve_workspace(db, user=current_user, workspace_id=workspace_id)
    return WorkspaceContext(workspace=workspace, role=role)


def require_role(context: WorkspaceContext, allowed: set[str]) -> None:
    if context.role not in allowed:
        raise ForbiddenError("You do not have permission to do that.")


def get_device_context(
    authorization: str | None = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
) -> DeviceContext:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise UnauthorizedError("Device authentication failed.")
    raw_token = authorization[7:].strip()
    result = authenticate_device(db, raw_token=raw_token)
    if result is None:
        raise UnauthorizedError("Device authentication failed.")
    device, workspace, token = result
    return DeviceContext(device=device, workspace=workspace, token=token)


def get_api_key_context(
    authorization: str | None = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
) -> ApiKeyContext:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise UnauthorizedError("API key authentication failed.")
    raw_key = authorization[7:].strip()
    result = authenticate_api_key(db, raw_key=raw_key)
    if result is None:
        raise UnauthorizedError("API key authentication failed.")
    api_key, workspace = result
    return ApiKeyContext(api_key=api_key, workspace=workspace)


def require_api_scope(context: ApiKeyContext, scope: str) -> None:
    require_scope(context.api_key, scope)


def enforce_rate_limit(
    request: Request,
    *,
    scope: str,
    limit: int,
    window_seconds: int,
    identifier: str | None = None,
    per_ip: bool = True,
) -> None:
    bucket = f"{scope}:{client_ip(request)}" if per_ip else scope
    if identifier:
        bucket = f"{bucket}:{identifier}"
    retry_after = rate_limiter.hit(
        bucket,
        limit=limit,
        window_seconds=window_seconds,
    )
    if retry_after is not None:
        raise TooManyRequestsError(
            "Too many requests. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )
