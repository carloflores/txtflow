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
    session_idle_days: int = 7
    session_cookie_name: str = "txtflow_session"
    csrf_cookie_name: str = "txtflow_csrf"
    max_request_body_bytes: int = 65536

    trusted_hosts: str = "localhost,127.0.0.1"
    cors_origins: str = ""
    trust_proxy_headers: bool = False
    trusted_proxy_hops: int = 1

    email_backend: Literal["console", "memory", "resend"] = "console"
    email_from: str = "TxtFlow <hello@carlodflores.me>"
    resend_api_key: str = ""
    verification_token_ttl_hours: int = 24
    password_reset_token_ttl_minutes: int = 60

    auth_login_limit: int = 10
    auth_login_window_seconds: int = 600
    auth_login_account_limit: int = 100
    auth_login_account_window_seconds: int = 3600
    auth_signup_limit: int = 5
    auth_signup_window_seconds: int = 3600
    public_send_limit: int = 60
    public_send_window_seconds: int = 60
    web_send_limit: int = 60
    web_send_window_seconds: int = 60
    pairing_create_limit: int = 30
    pairing_create_window_seconds: int = 3600
    api_key_create_limit: int = 20
    api_key_create_window_seconds: int = 3600
    workspace_create_limit: int = 5
    workspace_create_window_seconds: int = 3600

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
        if "*" in self.cors_origin_list:
            raise ValueError("CORS_ORIGINS must list explicit origins; '*' is not allowed.")
        if "*" in self.trusted_host_list:
            raise ValueError("TRUSTED_HOSTS must list explicit hostnames; '*' is not allowed.")
        if self.session_idle_days < 1 or self.session_idle_days > self.session_ttl_days:
            raise ValueError("SESSION_IDLE_DAYS must be between 1 and SESSION_TTL_DAYS.")
        if self.max_request_body_bytes < 1024:
            raise ValueError("MAX_REQUEST_BODY_BYTES must be at least 1024.")
        if self.trusted_proxy_hops < 1:
            raise ValueError("TRUSTED_PROXY_HOPS must be at least 1.")

        if self.environment == "production":
            if self.app_secret == DEV_SECRET or len(self.app_secret) < 32:
                raise ValueError("APP_SECRET must be set to a strong value in production.")
            if not self.secure_cookies:
                raise ValueError("SECURE_COOKIES must be true in production.")
            if not self.web_base_url.startswith("https://"):
                raise ValueError("WEB_BASE_URL must use HTTPS in production.")
            if not self.public_base_url.startswith("https://"):
                raise ValueError("PUBLIC_BASE_URL must use HTTPS in production.")
            if not self.trusted_host_list:
                raise ValueError("TRUSTED_HOSTS must be set in production.")
            if any(not origin.startswith("https://") for origin in self.cors_origin_list):
                raise ValueError("CORS_ORIGINS must use HTTPS in production.")
            if self.email_backend == "console":
                raise ValueError(
                    "EMAIL_BACKEND=console would print verification and reset tokens "
                    "to production logs. Configure a real email backend."
                )
            if self.email_backend == "resend" and not self.resend_api_key:
                raise ValueError("RESEND_API_KEY is required when EMAIL_BACKEND=resend.")
            if "txtflow:txtflow" in self.database_url:
                warnings.warn(
                    "The default development database credentials are in use in production.",
                    stacklevel=2,
                )
            if self.enable_api_docs:
                warnings.warn(
                    "ENABLE_API_DOCS is true in production; the OpenAPI schema is public.",
                    stacklevel=2,
                )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
