from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.deps import (
    WorkspaceContext,
    enforce_rate_limit,
    get_current_user,
    get_workspace_context,
    require_csrf,
    require_role,
)
from app.modules.api_keys.schemas import ApiKeyCreate, ApiKeyCreated, ApiKeyOut
from app.modules.api_keys.service import (
    api_key_created,
    api_key_out,
    create_api_key,
    get_api_key,
    list_api_keys,
    revoke_api_key,
)
from app.modules.auth.models import User

router = APIRouter(prefix="/api/api-keys", tags=["api-keys"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ApiKeyCreated)
def create_key(
    payload: ApiKeyCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> ApiKeyCreated:
    require_role(context, {"owner", "admin"})
    enforce_rate_limit(
        request,
        scope="api-keys:create",
        limit=settings.api_key_create_limit,
        window_seconds=settings.api_key_create_window_seconds,
        identifier=str(context.workspace.id),
        per_ip=False,
    )
    key, raw = create_api_key(
        db,
        workspace=context.workspace,
        created_by=current_user,
        name=payload.name,
    )
    return api_key_created(key, raw)


@router.get("", response_model=list[ApiKeyOut])
def get_keys(
    context: WorkspaceContext = Depends(get_workspace_context),
    db: Session = Depends(get_db),
) -> list[ApiKeyOut]:
    return [api_key_out(key) for key in list_api_keys(db, workspace=context.workspace)]


@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_key(
    key_id: UUID,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> Response:
    require_role(context, {"owner", "admin"})
    key = get_api_key(db, workspace=context.workspace, key_id=key_id)
    revoke_api_key(db, key=key)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
