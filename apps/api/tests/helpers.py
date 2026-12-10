"""Shared test helpers."""

from __future__ import annotations

import re
import secrets

from fastapi.testclient import TestClient

from app.core.email import outbox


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
