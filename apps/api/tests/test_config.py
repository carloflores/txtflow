from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def production_settings(**overrides) -> Settings:
    values = {
        "environment": "production",
        "app_secret": "a" * 40,
        "secure_cookies": True,
        "web_base_url": "https://app.example.com",
        "public_base_url": "https://api.example.com",
        "trusted_hosts": "api.example.com",
        "email_backend": "resend",
        "resend_api_key": "re_test",
    }
    values.update(overrides)
    return Settings(**values)


def test_production_rejects_insecure_configuration() -> None:
    with pytest.raises(ValidationError):
        production_settings(secure_cookies=False)
    with pytest.raises(ValidationError):
        production_settings(web_base_url="http://app.example.com")
    with pytest.raises(ValidationError):
        production_settings(email_backend="console")
    with pytest.raises(ValidationError):
        production_settings(trusted_hosts="")


def test_wildcard_cors_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(cors_origins="*")


def test_session_windows_are_sane() -> None:
    with pytest.raises(ValidationError):
        Settings(session_ttl_days=7, session_idle_days=8)


def test_console_email_requires_explicit_opt_in_in_production() -> None:
    with pytest.raises(ValidationError):
        production_settings(email_backend="console")

    allowed = production_settings(email_backend="console", allow_console_email=True)
    assert allowed.allow_console_email is True
