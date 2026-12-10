from __future__ import annotations

from fastapi import Response

from .config import settings
from .security import build_csrf_token


def set_session_cookie(response: Response, raw_session_token: str) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_session_token,
        httponly=True,
        samesite="lax",
        secure=settings.secure_cookies,
        max_age=settings.session_ttl_days * 24 * 60 * 60,
        path="/",
    )


def set_csrf_cookie(response: Response, raw_session_token: str) -> None:
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=build_csrf_token(raw_session_token),
        httponly=False,
        samesite="lax",
        secure=settings.secure_cookies,
        max_age=settings.session_ttl_days * 24 * 60 * 60,
        path="/",
    )


def clear_session_cookies(response: Response) -> None:
    response.delete_cookie(key=settings.session_cookie_name, path="/")
    response.delete_cookie(key=settings.csrf_cookie_name, path="/")
