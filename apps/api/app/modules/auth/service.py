from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import ConflictError, UnauthorizedError
from app.core.security import (
    generate_token,
    hash_password,
    session_ttl,
    token_hash,
    verify_password,
)
from app.core.time import ensure_utc, utcnow
from app.modules.auth.models import EmailToken, User, UserSession
from app.modules.auth.schemas import AuthPayload, SignupRequest, UserOut
from app.modules.workspaces.service import (
    create_personal_workspace,
    list_workspaces,
    workspace_out,
)

if TYPE_CHECKING:
    from app.modules.workspaces.models import Membership, Workspace

VERIFY_EMAIL = "verify_email"
RESET_PASSWORD = "reset_password"

# A real Argon2 hash used to equalize login timing when the email is unknown.
DUMMY_PASSWORD_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$38A3RInCSm8rGRWE1uAcEA"
    "$F5xIuhXZr80s1ItuzM9xaRt8YVspK0pDVHSwHHe6F/8"
)


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_user_by_email(db: Session, *, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == normalize_email(email)))


def has_users(db: Session) -> bool:
    return db.scalar(select(User.id).limit(1)) is not None


def signup_open(db: Session) -> bool:
    if settings.signup_mode == "open":
        return True
    if settings.signup_mode == "closed":
        return False
    return not has_users(db)


def create_account(db: Session, *, payload: SignupRequest) -> tuple[User, Workspace, Membership]:
    email = normalize_email(payload.email)
    if get_user_by_email(db, email=email) is not None:
        raise ConflictError("An account with that email already exists.")

    user = User(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.flush()

    try:
        workspace, membership = create_personal_workspace(db, user=user)
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(user)
    db.refresh(workspace)
    return user, workspace, membership


def authenticate_user(db: Session, *, email: str, password: str) -> User:
    user = get_user_by_email(db, email=email)
    password_hash = user.password_hash if user is not None else DUMMY_PASSWORD_HASH
    password_ok = verify_password(password, password_hash)
    if user is None or not password_ok:
        raise UnauthorizedError("Incorrect email or password.")
    return user


def create_session(
    db: Session,
    *,
    user: User,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> str:
    raw_token = generate_token()
    session = UserSession(
        user_id=user.id,
        token_hash=token_hash(raw_token),
        expires_at=utcnow() + session_ttl(),
        last_used_at=utcnow(),
        ip_address=(ip_address or "")[:64] or None,
        user_agent=(user_agent or "")[:255] or None,
    )
    db.add(session)
    db.commit()
    return raw_token


def get_user_by_session_token(db: Session, raw_token: str | None) -> User | None:
    if not raw_token:
        return None

    now = utcnow()
    session = db.scalar(
        select(UserSession)
        .where(UserSession.token_hash == token_hash(raw_token))
        .where(UserSession.expires_at >= now)
    )
    if session is None:
        return None

    last_used = ensure_utc(session.last_used_at)
    if last_used is None or (now - last_used) > timedelta(days=settings.session_idle_days):
        db.delete(session)
        db.commit()
        return None

    if (now - last_used) > timedelta(seconds=60):
        session.last_used_at = now
        db.commit()

    return db.get(User, session.user_id)


def delete_session(db: Session, *, raw_token: str | None) -> None:
    if not raw_token:
        return
    session = db.scalar(select(UserSession).where(UserSession.token_hash == token_hash(raw_token)))
    if session is None:
        return
    db.delete(session)
    db.commit()


def delete_user_sessions(db: Session, *, user_id: UUID) -> None:
    db.execute(delete(UserSession).where(UserSession.user_id == user_id))
    db.commit()


def create_email_token(db: Session, *, user: User, purpose: str, ttl: timedelta) -> str:
    now = utcnow()
    db.execute(
        update(EmailToken)
        .where(EmailToken.user_id == user.id)
        .where(EmailToken.purpose == purpose)
        .where(EmailToken.used_at.is_(None))
        .values(used_at=now)
    )
    raw_token = generate_token()
    db.add(
        EmailToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=token_hash(raw_token),
            expires_at=now + ttl,
        )
    )
    db.commit()
    return raw_token


def create_verification_token(db: Session, *, user: User, ttl_hours: int) -> str:
    return create_email_token(
        db,
        user=user,
        purpose=VERIFY_EMAIL,
        ttl=timedelta(hours=ttl_hours),
    )


def create_password_reset_token(db: Session, *, user: User, ttl_minutes: int) -> str:
    return create_email_token(
        db,
        user=user,
        purpose=RESET_PASSWORD,
        ttl=timedelta(minutes=ttl_minutes),
    )


def consume_email_token(db: Session, *, raw_token: str, purpose: str) -> User:
    now = utcnow()
    row = db.execute(
        select(EmailToken, User)
        .join(User, EmailToken.user_id == User.id)
        .where(EmailToken.token_hash == token_hash(raw_token))
        .where(EmailToken.purpose == purpose)
        .where(EmailToken.used_at.is_(None))
        .where(EmailToken.expires_at >= now)
    ).first()
    if row is None:
        raise UnauthorizedError("This link is invalid or has expired.")

    token, user = row
    token.used_at = now
    db.commit()
    return user


def mark_email_verified(db: Session, *, user: User) -> User:
    user.email_verified_at = utcnow()
    db.commit()
    db.refresh(user)
    return user


def update_password(db: Session, *, user: User, password: str) -> None:
    user.password_hash = hash_password(password)
    db.commit()


def build_auth_payload(db: Session, *, user: User) -> AuthPayload:
    rows = list_workspaces(db, user=user)
    if not rows:
        raise UnauthorizedError("This account has no workspace.")

    personal = next(((workspace, role) for workspace, role in rows if workspace.is_personal), None)
    active_workspace, active_role = personal or rows[0]

    return AuthPayload(
        user=UserOut(
            id=user.id,
            name=user.name,
            email=user.email,
            email_verified=user.email_verified_at is not None,
            email_verified_at=user.email_verified_at,
            created_at=user.created_at,
        ),
        workspace=workspace_out(active_workspace, active_role),
        workspaces=[workspace_out(workspace, role) for workspace, role in rows],
    )
