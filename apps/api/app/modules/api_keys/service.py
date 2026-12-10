from __future__ import annotations

from datetime import timedelta
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import ForbiddenError, NotFoundError
from app.core.security import generate_token, token_hash
from app.core.time import ensure_utc, utcnow
from app.modules.api_keys.models import ApiKey
from app.modules.api_keys.schemas import ApiKeyCreated, ApiKeyOut
from app.modules.auth.models import User
from app.modules.workspaces.models import Workspace

DEFAULT_SCOPES = ["messages:write", "messages:read"]


def _raw_key() -> str:
    return f"{settings.api_key_prefix}{generate_token(32)}"


def create_api_key(
    db: Session, *, workspace: Workspace, created_by: User, name: str
) -> tuple[ApiKey, str]:
    raw = _raw_key()
    key = ApiKey(
        workspace_id=workspace.id,
        created_by_id=created_by.id,
        name=name.strip(),
        prefix=raw[:12],
        last_four=raw[-4:],
        key_hash=token_hash(raw),
        scopes=list(DEFAULT_SCOPES),
    )
    db.add(key)
    db.commit()
    db.refresh(key)
    return key, raw


def list_api_keys(db: Session, *, workspace: Workspace) -> list[ApiKey]:
    return list(
        db.scalars(
            select(ApiKey)
            .where(ApiKey.workspace_id == workspace.id)
            .where(ApiKey.revoked_at.is_(None))
            .order_by(ApiKey.created_at.desc())
        )
    )


def get_api_key(db: Session, *, workspace: Workspace, key_id: UUID) -> ApiKey:
    key = db.scalar(
        select(ApiKey).where(ApiKey.id == key_id).where(ApiKey.workspace_id == workspace.id)
    )
    if key is None:
        raise NotFoundError("API key not found.")
    return key


def revoke_api_key(db: Session, *, key: ApiKey) -> None:
    key.revoked_at = utcnow()
    db.commit()


def authenticate_api_key(db: Session, *, raw_key: str) -> tuple[ApiKey, Workspace] | None:
    if not raw_key:
        return None
    key = db.scalar(
        select(ApiKey)
        .where(ApiKey.key_hash == token_hash(raw_key))
        .where(ApiKey.revoked_at.is_(None))
    )
    if key is None:
        return None
    workspace = db.get(Workspace, key.workspace_id)
    if workspace is None:
        return None

    now = utcnow()
    last_used = ensure_utc(key.last_used_at)
    if last_used is None or (now - last_used) > timedelta(seconds=60):
        db.execute(update(ApiKey).where(ApiKey.id == key.id).values(last_used_at=now))
        db.commit()
    return key, workspace


def require_scope(key: ApiKey, scope: str) -> None:
    if scope not in (key.scopes or []):
        raise ForbiddenError("This API key does not have the required scope.")


def api_key_created(key: ApiKey, raw: str) -> ApiKeyCreated:
    return ApiKeyCreated(
        id=key.id,
        name=key.name,
        key=raw,
        prefix=key.prefix,
        last_four=key.last_four,
        scopes=key.scopes or [],
        created_at=key.created_at,
    )


def api_key_out(key: ApiKey) -> ApiKeyOut:
    return ApiKeyOut(
        id=key.id,
        name=key.name,
        prefix=key.prefix,
        last_four=key.last_four,
        scopes=key.scopes or [],
        last_used_at=ensure_utc(key.last_used_at),
        revoked_at=ensure_utc(key.revoked_at),
        created_at=key.created_at,
    )
