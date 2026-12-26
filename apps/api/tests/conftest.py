from __future__ import annotations

import os
import re
import secrets
from pathlib import Path

import pytest

TEST_DB = Path(__file__).parent / ".test.sqlite3"

os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("DATABASE_URL", f"sqlite+pysqlite:///{TEST_DB}")
os.environ.setdefault("APP_SECRET", "test-secret-value-that-is-long-enough")
os.environ.setdefault("EMAIL_BACKEND", "memory")
os.environ.setdefault("SIGNUP_MODE", "open")
os.environ.setdefault("ENABLE_API_DOCS", "false")
os.environ.setdefault("SECURE_COOKIES", "false")
os.environ.setdefault("AUTH_SIGNUP_LIMIT", "1000")
os.environ.setdefault("AUTH_LOGIN_LIMIT", "1000")
os.environ.setdefault("TRUSTED_HOSTS", "testserver,localhost,127.0.0.1")
os.environ.setdefault("CORS_ORIGINS", "")
os.environ.setdefault("WEB_BASE_URL", "http://localhost:5173")
os.environ.setdefault("PUBLIC_BASE_URL", "http://localhost:8000")

from fastapi.testclient import TestClient  # noqa: E402

import app.models  # noqa: E402,F401
from app.core.database import Base, engine  # noqa: E402
from app.core.email import clear_outbox, outbox  # noqa: E402
from app.core.rate_limit import rate_limiter  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_state():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    rate_limiter.reset()
    clear_outbox()
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def device_client():
    with TestClient(app) as test_client:
        yield test_client


def csrf_headers(client: TestClient) -> dict[str, str]:
    token = client.cookies.get("txtflow_csrf")
    assert token
    return {"X-CSRF-Token": token}


def signup(
    client: TestClient,
    *,
    email: str | None = None,
    password: str = "password123",
    name: str = "Test User",
) -> tuple[dict, str, str]:
    email = email or f"user-{secrets.token_hex(4)}@example.com"
    response = client.post(
        "/api/auth/signup",
        json={"name": name, "email": email, "password": password},
    )
    assert response.status_code == 201, response.text
    return response.json(), email, password


def token_from_last_email() -> str:
    assert outbox(), "expected an email to have been sent"
    text = outbox()[-1].text
    match = re.search(r"token=([A-Za-z0-9_\-]+)", text)
    assert match, text
    return match.group(1)
