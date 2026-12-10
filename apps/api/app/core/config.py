from __future__ import annotations

import warnings
from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET = "dev-insecure-secret-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    environment: Literal["development", "test", "production"] = "development"
    app_name: str = "TxtFlow API"
    app_secret: str = DEV_SECRET

    database_url: str = "postgresql+psycopg://txtflow:txtflow@127.0.0.1:55432/txtflow"

    public_base_url: str = "http://localhost:8000"
    web_base_url: str = "http://localhost:5173"
    enable_api_docs: bool = True
    secure_cookies: bool = False
    session_ttl_days: int = 14
    session_cookie_name: str = "txtflow_session"
    csrf_cookie_name: str = "txtflow_csrf"

    trusted_hosts: str = "localhost,127.0.0.1"
    cors_origins: str = ""
    trust_proxy_headers: bool = False

    email_backend: Literal["console", "memory"] = "console"
    email_from: str = "TxtFlow <no-reply@txtflow.local>"
    resend_api_key: str = ""
    verification_token_ttl_hours: int = 24
    password_reset_token_ttl_minutes: int = 60

    auth_login_limit: int = 10
    auth_login_window_seconds: int = 600
    auth_signup_limit: int = 5
    auth_signup_window_seconds: int = 3600
    public_send_limit: int = 60
    public_send_window_seconds: int = 60

    pairing_code_ttl_minutes: int = 10
    device_pair_limit: int = 20
    device_pair_window_seconds: int = 3600
    default_polling_interval_minutes: int = 15
    min_polling_interval_minutes: int = 15
    max_polling_interval_minutes: int = 1440
    device_online_window_minutes: int = 20
    device_token_prefix: str = "tfd_"
    api_key_prefix: str = "tf_live_"

    message_lease_seconds: int = 1800
    max_delivery_attempts: int = 3
    message_batch_size: int = 50
    max_message_length: int = 4096
    pending_message_limit: int = 1000
    retry_backoff_seconds: int = 60

    @property
    def trusted_host_list(self) -> list[str]:
        return [item.strip() for item in self.trusted_hosts.split(",") if item.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @model_validator(mode="after")
    def _validate_secrets(self) -> Settings:
        if self.environment == "production":
            if self.app_secret == DEV_SECRET or len(self.app_secret) < 32:
                raise ValueError("APP_SECRET must be set to a strong value in production.")
            if not self.secure_cookies:
                warnings.warn("SECURE_COOKIES should be true in production.", stacklevel=2)
            if self.email_backend == "console":
                warnings.warn("EMAIL_BACKEND=console is not suitable for production.", stacklevel=2)
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
