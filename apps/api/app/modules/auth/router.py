from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.cookies import (
    clear_session_cookies,
    set_csrf_cookie,
    set_session_cookie,
)
from app.core.database import get_db
from app.core.email import send_password_reset_email, send_verification_email
from app.core.errors import ForbiddenError
from app.core.security import token_hash
from app.deps import (
    client_ip,
    enforce_rate_limit,
    get_current_user,
    require_csrf,
    session_token_from_request,
)
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    AuthPayload,
    ForgotPasswordRequest,
    LoginRequest,
    ResetPasswordRequest,
    SignupRequest,
    VerifyEmailRequest,
    VerifyEmailResponse,
)
from app.modules.auth.service import (
    RESET_PASSWORD,
    VERIFY_EMAIL,
    authenticate_user,
    build_auth_payload,
    consume_email_token,
    create_account,
    create_password_reset_token,
    create_session,
    create_verification_token,
    delete_session,
    delete_user_sessions,
    get_user_by_email,
    mark_email_verified,
    normalize_email,
    signup_open,
    update_password,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["auth"])


def _session_cookies(response: Response, raw_session_token: str) -> None:
    set_session_cookie(response, raw_session_token)
    set_csrf_cookie(response, raw_session_token)


@router.post("/signup", status_code=status.HTTP_201_CREATED, response_model=AuthPayload)
def signup(
    payload: SignupRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthPayload:
    enforce_rate_limit(
        request,
        scope="auth:signup",
        limit=settings.auth_signup_limit,
        window_seconds=settings.auth_signup_window_seconds,
    )
    if not signup_open(db):
        raise ForbiddenError(
            "Signup is closed on this instance.",
            code="signup_closed",
        )
    user, _, _ = create_account(db, payload=payload)
    raw_session = create_session(
        db,
        user=user,
        ip_address=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    raw_verification = create_verification_token(
        db,
        user=user,
        ttl_hours=settings.verification_token_ttl_hours,
    )
    _session_cookies(response, raw_session)
    try:
        send_verification_email(to=user.email, name=user.name, raw_token=raw_verification)
    except Exception:
        logger.exception("Could not send verification email for user %s", user.id)
    return build_auth_payload(db, user=user)


@router.post("/login", response_model=AuthPayload)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthPayload:
    enforce_rate_limit(
        request,
        scope="auth:login",
        limit=settings.auth_login_limit,
        window_seconds=settings.auth_login_window_seconds,
    )
    enforce_rate_limit(
        request,
        scope="auth:login:account",
        limit=settings.auth_login_account_limit,
        window_seconds=settings.auth_login_account_window_seconds,
        identifier=token_hash(normalize_email(payload.email)),
        per_ip=False,
    )
    user = authenticate_user(db, email=payload.email, password=payload.password)
    raw_session = create_session(
        db,
        user=user,
        ip_address=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _session_cookies(response, raw_session)
    return build_auth_payload(db, user=user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> Response:
    delete_session(db, raw_token=session_token_from_request(request))
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_session_cookies(response)
    return response


@router.get("/me", response_model=AuthPayload)
def me(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AuthPayload:
    raw_session = session_token_from_request(request)
    if raw_session:
        set_csrf_cookie(response, raw_session)
    return build_auth_payload(db, user=current_user)


@router.post("/verify-email", response_model=VerifyEmailResponse)
def verify_email(
    payload: VerifyEmailRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> VerifyEmailResponse:
    enforce_rate_limit(
        request,
        scope="auth:verify-email",
        limit=20,
        window_seconds=600,
    )
    user = consume_email_token(db, raw_token=payload.token, purpose=VERIFY_EMAIL)
    mark_email_verified(db, user=user)
    return VerifyEmailResponse(verified=True)


@router.post("/resend-verification", status_code=status.HTTP_204_NO_CONTENT)
def resend_verification(
    request: Request,
    current_user: User = Depends(get_current_user),
    _csrf: None = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> Response:
    if current_user.email_verified_at is not None:
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    enforce_rate_limit(
        request,
        scope="auth:resend-verification",
        limit=5,
        window_seconds=3600,
    )
    raw_token = create_verification_token(
        db,
        user=current_user,
        ttl_hours=settings.verification_token_ttl_hours,
    )
    try:
        send_verification_email(
            to=current_user.email,
            name=current_user.name,
            raw_token=raw_token,
        )
    except Exception:
        logger.exception("Could not resend verification email for user %s", current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/forgot-password", status_code=status.HTTP_204_NO_CONTENT)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    enforce_rate_limit(
        request,
        scope="auth:forgot-password",
        limit=5,
        window_seconds=3600,
    )
    enforce_rate_limit(
        request,
        scope="auth:forgot-password:account",
        limit=5,
        window_seconds=3600,
        identifier=token_hash(normalize_email(payload.email)),
        per_ip=False,
    )
    user = get_user_by_email(db, email=payload.email)
    if user is not None:
        raw_token = create_password_reset_token(
            db,
            user=user,
            ttl_minutes=settings.password_reset_token_ttl_minutes,
        )
        try:
            send_password_reset_email(to=user.email, name=user.name, raw_token=raw_token)
        except Exception:
            logger.exception("Could not send password reset email for user %s", user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    enforce_rate_limit(
        request,
        scope="auth:reset-password",
        limit=20,
        window_seconds=600,
    )
    user = consume_email_token(db, raw_token=payload.token, purpose=RESET_PASSWORD)
    update_password(db, user=user, password=payload.password)
    if user.email_verified_at is None:
        mark_email_verified(db, user=user)
    delete_user_sessions(db, user_id=user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
