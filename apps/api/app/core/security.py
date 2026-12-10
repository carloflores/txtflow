from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from .config import settings

_hasher = PasswordHasher()
SESSION_TOKEN_BYTES = 32


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def generate_token(size: int = SESSION_TOKEN_BYTES) -> str:
    return secrets.token_urlsafe(size)


def token_hash(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def session_ttl() -> timedelta:
    return timedelta(days=settings.session_ttl_days)


def build_csrf_token(raw_session_token: str | None) -> str:
    if not raw_session_token:
        return ""
    return hmac.new(
        settings.app_secret.encode("utf-8"),
        raw_session_token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def csrf_matches(
    *,
    session_token: str | None,
    csrf_cookie: str | None,
    csrf_header: str | None,
) -> bool:
    expected = build_csrf_token(session_token)
    if not session_token or not csrf_cookie or not csrf_header or not expected:
        return False
    return secrets.compare_digest(csrf_cookie, expected) and secrets.compare_digest(
        csrf_header, expected
    )
