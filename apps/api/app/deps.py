from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, Request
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
from app.modules.auth.models import User
from app.modules.auth.service import get_user_by_session_token
from app.modules.workspaces.models import Workspace
from app.modules.workspaces.service import resolve_workspace


@dataclass(frozen=True)
class WorkspaceContext:
    workspace: Workspace
    role: str


def client_ip(request: Request) -> str:
    if settings.trust_proxy_headers:
        forwarded_for = request.headers.get("x-forwarded-for", "")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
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


def enforce_rate_limit(
    request: Request,
    *,
    scope: str,
    limit: int,
    window_seconds: int,
) -> None:
    retry_after = rate_limiter.hit(
        f"{scope}:{client_ip(request)}",
        limit=limit,
        window_seconds=window_seconds,
    )
    if retry_after is not None:
        raise TooManyRequestsError(
            "Too many requests. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )
