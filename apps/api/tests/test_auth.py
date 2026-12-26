from __future__ import annotations

from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.time import utcnow
from app.modules.auth.models import UserSession

from .helpers import csrf_headers, signup, token_from_last_email


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert client.get("/health-check").text == "OK"


def test_signup_creates_personal_workspace_and_session(client: TestClient) -> None:
    payload, email, _ = signup(client)

    assert payload["user"]["email"] == email
    assert payload["user"]["emailVerified"] is False
    assert payload["workspace"]["isPersonal"] is True
    assert payload["workspace"]["role"] == "owner"
    assert len(payload["workspaces"]) == 1
    assert client.cookies.get("txtflow_session")
    assert client.cookies.get("txtflow_csrf")

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["workspace"]["id"] == payload["workspace"]["id"]


def test_signup_rejects_duplicate_email(client: TestClient) -> None:
    _, email, _ = signup(client)
    response = client.post(
        "/api/auth/signup",
        json={"name": "Other User", "email": email, "password": "password456"},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_login_and_logout_require_csrf(client: TestClient) -> None:
    _, email, password = signup(client)

    no_csrf = client.post("/api/auth/logout")
    assert no_csrf.status_code == 403

    logout = client.post("/api/auth/logout", headers=csrf_headers(client))
    assert logout.status_code == 204
    assert client.get("/api/auth/me").status_code == 401

    bad_login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    assert login.json()["user"]["email"] == email


def test_email_verification(client: TestClient) -> None:
    signup(client)
    assert client.get("/api/auth/me").json()["user"]["emailVerified"] is False

    token = token_from_last_email()
    response = client.post("/api/auth/verify-email", json={"token": token})
    assert response.status_code == 200
    assert response.json()["verified"] is True

    me = client.get("/api/auth/me")
    assert me.json()["user"]["emailVerified"] is True


def test_password_reset_revokes_sessions(client: TestClient) -> None:
    _, email, _ = signup(client)
    assert client.get("/api/auth/me").status_code == 200

    reset_request = client.post("/api/auth/forgot-password", json={"email": email})
    assert reset_request.status_code == 204
    token = token_from_last_email()

    reset = client.post(
        "/api/auth/reset-password",
        json={"token": token, "password": "new-password-123"},
    )
    assert reset.status_code == 204
    assert client.get("/api/auth/me").status_code == 401

    old_login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "password123"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "new-password-123"},
    )
    assert new_login.status_code == 200


def test_workspace_rename_requires_csrf(client: TestClient) -> None:
    signup(client)

    no_csrf = client.patch("/api/workspace", json={"name": "Renamed"})
    assert no_csrf.status_code == 403

    response = client.patch(
        "/api/workspace",
        json={"name": "Renamed"},
        headers=csrf_headers(client),
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Renamed"


def test_workspace_isolation(client: TestClient) -> None:
    payload_a, _, _ = signup(client, email="a@example.com")
    workspace_a = payload_a["workspace"]["id"]

    with TestClient(client.app) as client_b:
        signup(client_b, email="b@example.com")
        response = client_b.get(
            "/api/workspace",
            headers={"X-Workspace-Id": workspace_a},
        )
        assert response.status_code == 404

        rename = client_b.patch(
            "/api/workspace",
            json={"name": "Stolen"},
            headers={
                **csrf_headers(client_b),
                "X-Workspace-Id": workspace_a,
            },
        )
        assert rename.status_code == 404

    own = client.get("/api/workspace", headers={"X-Workspace-Id": workspace_a})
    assert own.status_code == 200
    assert own.json()["id"] == workspace_a


def test_create_workspace(client: TestClient) -> None:
    signup(client)
    response = client.post(
        "/api/workspaces",
        json={"name": "Second Workspace"},
        headers=csrf_headers(client),
    )
    assert response.status_code == 201
    assert response.json()["isPersonal"] is False
    assert response.json()["role"] == "owner"

    listed = client.get("/api/workspaces")
    assert listed.status_code == 200
    assert len(listed.json()) == 2


def test_health_does_not_reveal_deployment_details(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "environment" not in response.text
    assert "version" not in response.text


def test_validation_errors_do_not_echo_submitted_values(client: TestClient) -> None:
    secret = "tiny123"
    response = client.post(
        "/api/auth/signup",
        json={"name": "A", "email": "not-an-email", "password": secret},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert secret not in response.text
    assert '"input"' not in response.text


def test_oversized_request_body_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        content=b"x" * (settings.max_request_body_bytes + 1),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "payload_too_large"


def test_idle_sessions_expire(client: TestClient) -> None:
    signup(client)

    with SessionLocal() as db:
        session = db.scalar(select(UserSession))
        assert session is not None
        session.last_used_at = utcnow() - timedelta(days=settings.session_idle_days + 1)
        db.commit()

    assert client.get("/api/auth/me").status_code == 401


def test_api_responses_have_security_headers(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]


def test_instance_reports_signup_state(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "signup_mode", "first_user")

    before = client.get("/api/instance")
    assert before.status_code == 200
    assert before.json()["signupOpen"] is True

    signup(client)

    after = client.get("/api/instance")
    assert after.status_code == 200
    assert after.json()["signupOpen"] is False


def test_first_user_signup_closes_public_signup(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "signup_mode", "first_user")
    signup(client, email="owner@example.com")

    response = client.post(
        "/api/auth/signup",
        json={"name": "Second User", "email": "second@example.com", "password": "password456"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "signup_closed"


def test_closed_signup_rejects_everyone(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "signup_mode", "closed")

    response = client.post(
        "/api/auth/signup",
        json={"name": "First User", "email": "first@example.com", "password": "password123"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "signup_closed"
