from __future__ import annotations

from fastapi import APIRouter, Depends, Request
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
from app.modules.auth.models import User
from app.modules.workspaces.schemas import (
    WorkspaceCreate,
    WorkspaceOut,
    WorkspaceUpdate,
)
from app.modules.workspaces.service import (
    create_workspace,
    list_workspaces,
    update_workspace,
    workspace_out,
)

router = APIRouter(prefix="/api", tags=["workspaces"])


@router.get("/workspaces", response_model=list[WorkspaceOut])
def list_my_workspaces(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[WorkspaceOut]:
    rows = list_workspaces(db, user=current_user)
    return [workspace_out(workspace, role) for workspace, role in rows]


@router.get("/workspace", response_model=WorkspaceOut)
def get_workspace(
    context: WorkspaceContext = Depends(get_workspace_context),
) -> WorkspaceOut:
    return workspace_out(context.workspace, context.role)


@router.patch("/workspace", response_model=WorkspaceOut)
def rename_workspace(
    payload: WorkspaceUpdate,
    context: WorkspaceContext = Depends(get_workspace_context),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> WorkspaceOut:
    require_role(context, {"owner", "admin"})
    workspace = update_workspace(db, workspace=context.workspace, payload=payload)
    return workspace_out(workspace, context.role)


@router.post("/workspaces", status_code=201, response_model=WorkspaceOut)
def add_workspace(
    payload: WorkspaceCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> WorkspaceOut:
    enforce_rate_limit(
        request,
        scope="workspaces:create",
        limit=settings.workspace_create_limit,
        window_seconds=settings.workspace_create_window_seconds,
        identifier=str(current_user.id),
        per_ip=False,
    )
    workspace, role = create_workspace(db, user=current_user, name=payload.name)
    return workspace_out(workspace, role)
