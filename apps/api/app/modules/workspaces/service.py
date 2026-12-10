from __future__ import annotations

import re
import secrets
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import BadRequestError, NotFoundError
from app.modules.auth.models import User
from app.modules.workspaces.models import Membership, Workspace
from app.modules.workspaces.schemas import WorkspaceOut, WorkspaceUpdate

PERSONAL_WORKSPACE_SUFFIX = "'s workspace"


def slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
    return base[:60] or "workspace"


def _unique_slug(db: Session, name: str) -> str:
    base = slugify(name)
    for _ in range(5):
        candidate = f"{base}-{secrets.token_hex(3)}"
        exists = db.scalar(select(Workspace.id).where(Workspace.slug == candidate))
        if exists is None:
            return candidate
    raise RuntimeError("Could not generate a unique workspace slug.")


def create_personal_workspace(
    db: Session, *, user: User, name: str | None = None
) -> tuple[Workspace, Membership]:
    workspace_name = (name or f"{user.name.strip()}{PERSONAL_WORKSPACE_SUFFIX}").strip()
    if not workspace_name:
        workspace_name = "Personal workspace"
    workspace = Workspace(
        name=workspace_name[:120],
        slug=_unique_slug(db, workspace_name),
        is_personal=True,
        created_by_id=user.id,
    )
    db.add(workspace)
    db.flush()

    membership = Membership(
        workspace_id=workspace.id,
        user_id=user.id,
        role="owner",
    )
    db.add(membership)
    db.flush()
    return workspace, membership


def list_workspaces(db: Session, *, user: User) -> list[tuple[Workspace, str]]:
    rows = db.execute(
        select(Workspace, Membership.role)
        .join(Membership, Membership.workspace_id == Workspace.id)
        .where(Membership.user_id == user.id)
        .order_by(Membership.created_at.asc(), Workspace.created_at.asc())
    ).all()
    return [(workspace, role) for workspace, role in rows]


def get_default_workspace(db: Session, *, user: User) -> tuple[Workspace, str]:
    rows = list_workspaces(db, user=user)
    if not rows:
        raise NotFoundError("No workspace found for this account.")
    personal = next(((workspace, role) for workspace, role in rows if workspace.is_personal), None)
    return personal or rows[0]


def resolve_workspace(
    db: Session, *, user: User, workspace_id: UUID | None = None
) -> tuple[Workspace, str]:
    if workspace_id is None:
        return get_default_workspace(db, user=user)

    row = db.execute(
        select(Workspace, Membership.role)
        .join(Membership, Membership.workspace_id == Workspace.id)
        .where(Workspace.id == workspace_id)
        .where(Membership.user_id == user.id)
    ).first()
    if row is None:
        raise NotFoundError("Workspace not found.")
    workspace, role = row
    return workspace, role


def create_workspace(db: Session, *, user: User, name: str) -> tuple[Workspace, str]:
    cleaned = name.strip()
    if not cleaned:
        raise BadRequestError("Workspace name is required.")

    workspace = Workspace(
        name=cleaned[:120],
        slug=_unique_slug(db, cleaned),
        is_personal=False,
        created_by_id=user.id,
    )
    db.add(workspace)
    db.flush()
    membership = Membership(workspace_id=workspace.id, user_id=user.id, role="owner")
    db.add(membership)
    db.commit()
    db.refresh(workspace)
    return workspace, membership.role


def update_workspace(db: Session, *, workspace: Workspace, payload: WorkspaceUpdate) -> Workspace:
    cleaned = payload.name.strip()
    if not cleaned:
        raise BadRequestError("Workspace name is required.")
    workspace.name = cleaned[:120]
    db.commit()
    db.refresh(workspace)
    return workspace


def workspace_out(workspace: Workspace, role: str | None = None) -> WorkspaceOut:
    return WorkspaceOut.model_validate(workspace).model_copy(update={"role": role})
