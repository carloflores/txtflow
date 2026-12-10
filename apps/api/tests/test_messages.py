from __future__ import annotations

from datetime import timedelta
from uuid import UUID

from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.core.time import utcnow
from app.main import app
from app.modules.messages.models import Message

from .helpers import (
    auth_headers,
    create_pairing_code,
    csrf_headers,
    pair_device,
    signup,
)

PHONE = "+639171234567"


def setup_device(client: TestClient, device_client: TestClient) -> dict:
    signup(client)
    pairing = create_pairing_code(client)
    return pair_device(device_client, pairing["code"])


def send_web(
    client: TestClient,
    pair: dict,
    *,
    body: str = "Hello from the web",
    device_id: str | None = None,
) -> dict:
    response = client.post(
        "/api/messages",
        json={
            "phoneNumber": PHONE,
            "body": body,
            "deviceId": device_id or pair["deviceId"],
        },
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text
    return response.json()


def claim(device_client: TestClient, token: str) -> list[dict]:
    response = device_client.get("/device/v1/messages", headers=auth_headers(token))
    assert response.status_code == 200, response.text
    return response.json()


def report(
    device_client: TestClient,
    token: str,
    message_id: str,
    status: str,
    *,
    failure_code: str | None = None,
    error_message: str | None = None,
) -> dict:
    payload: dict = {"status": status}
    if failure_code:
        payload["failureCode"] = failure_code
    if error_message:
        payload["errorMessage"] = error_message
    response = device_client.post(
        f"/device/v1/messages/{message_id}/status",
        headers=auth_headers(token),
        json=payload,
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_web_send_claim_and_delivered(client: TestClient, device_client: TestClient) -> None:
    pair = setup_device(client, device_client)
    token = pair["deviceToken"]
    message = send_web(client, pair)
    assert message["status"] == "queued"
    assert message["deviceId"] == pair["deviceId"]

    queued = claim(device_client, token)
    assert len(queued) == 1
    assert queued[0]["id"] == message["id"]
    assert queued[0]["address"] == PHONE
    assert queued[0]["attempt"] == 1

    assert claim(device_client, token) == []

    sent = report(device_client, token, message["id"], "sent")
    assert sent["status"] == "sent"
    assert sent["sentAt"] is not None

    delivered = report(device_client, token, message["id"], "delivered")
    assert delivered["status"] == "delivered"
    assert delivered["deliveredAt"] is not None
    assert delivered["attempts"] == 1

    detail = client.get(f"/api/messages/{message['id']}")
    assert detail.status_code == 200
    assert detail.json()["status"] == "delivered"


def test_web_send_requires_csrf(client: TestClient, device_client: TestClient) -> None:
    pair = setup_device(client, device_client)
    response = client.post(
        "/api/messages",
        json={"phoneNumber": PHONE, "body": "No csrf", "deviceId": pair["deviceId"]},
    )
    assert response.status_code == 403


def test_lease_expiry_marks_message_unconfirmed(
    client: TestClient, device_client: TestClient
) -> None:
    pair = setup_device(client, device_client)
    token = pair["deviceToken"]
    message = send_web(client, pair)
    assert len(claim(device_client, token)) == 1

    with SessionLocal() as db:
        stored = db.get(Message, UUID(message["id"]))
        assert stored is not None
        stored.lease_expires_at = utcnow() - timedelta(minutes=1)
        db.commit()

    # The web list runs the lease reaper.
    listed = client.get("/api/messages").json()
    assert listed[0]["id"] == message["id"]
    assert listed[0]["status"] == "failed"
    assert listed[0]["failureCode"] == "lease_expired"

    # At-most-once: the message is not claimable again.
    assert claim(device_client, token) == []


def test_retryable_failure_requeues(client: TestClient, device_client: TestClient) -> None:
    pair = setup_device(client, device_client)
    token = pair["deviceToken"]
    message = send_web(client, pair)
    assert len(claim(device_client, token)) == 1

    failed = report(
        device_client,
        token,
        message["id"],
        "failed",
        failure_code="no_service",
        error_message="No service",
    )
    assert failed["status"] == "queued"
    assert failed["failureCode"] == "no_service"

    # The retry has a backoff window; it is not immediately claimable.
    assert claim(device_client, token) == []
    with SessionLocal() as db:
        stored = db.get(Message, UUID(message["id"]))
        assert stored is not None
        stored.next_attempt_at = utcnow() - timedelta(seconds=1)
        db.commit()

    again = claim(device_client, token)
    assert len(again) == 1
    assert again[0]["attempt"] == 2

    sent = report(device_client, token, message["id"], "sent")
    assert sent["status"] == "sent"
    assert sent["failureCode"] is None


def test_manual_retry_creates_new_message(client: TestClient, device_client: TestClient) -> None:
    pair = setup_device(client, device_client)
    token = pair["deviceToken"]
    message = send_web(client, pair)
    assert len(claim(device_client, token)) == 1

    failed = report(
        device_client,
        token,
        message["id"],
        "failed",
        failure_code="generic_failure",
        error_message="Radio rejected the message",
    )
    assert failed["status"] == "failed"

    retry = client.post(
        f"/api/messages/{message['id']}/retry",
        headers=csrf_headers(client),
    )
    assert retry.status_code == 201, retry.text
    retry_data = retry.json()
    assert retry_data["id"] != message["id"]
    assert retry_data["retryOfId"] == message["id"]
    assert retry_data["status"] == "queued"

    old = client.get(f"/api/messages/{message['id']}").json()
    assert old["status"] == "failed"

    again = claim(device_client, token)
    assert len(again) == 1
    assert again[0]["id"] == retry_data["id"]


def test_wrong_device_cannot_report(client: TestClient, device_client: TestClient) -> None:
    pair_a = setup_device(client, device_client)
    token_a = pair_a["deviceToken"]
    message = send_web(client, pair_a)
    assert len(claim(device_client, token_a)) == 1

    pairing_b = create_pairing_code(client, "Second phone")
    pair_b = pair_device(device_client, pairing_b["code"], name="Second phone")
    response = device_client.post(
        f"/device/v1/messages/{message['id']}/status",
        headers=auth_headers(pair_b["deviceToken"]),
        json={"status": "sent"},
    )
    assert response.status_code == 409


def test_inbound_message_is_idempotent(client: TestClient, device_client: TestClient) -> None:
    pair = setup_device(client, device_client)
    token = pair["deviceToken"]
    payload = {
        "address": PHONE,
        "body": "Inbound hello",
        "timestamp": 1765000000000,
        "externalId": "sms-001",
    }

    first = device_client.post(
        "/device/v1/inbound",
        headers=auth_headers(token),
        json=payload,
    )
    assert first.status_code == 201, first.text

    second = device_client.post(
        "/device/v1/inbound",
        headers=auth_headers(token),
        json=payload,
    )
    assert second.status_code == 200, second.text
    assert second.json()["id"] == first.json()["id"]

    inbound = client.get("/api/messages", params={"direction": "inbound"}).json()
    assert len(inbound) == 1
    assert inbound[0]["body"] == "Inbound hello"
    assert inbound[0]["status"] == "received"


def test_api_key_send_read_idempotency_and_revoke(
    client: TestClient, device_client: TestClient
) -> None:
    pair = setup_device(client, device_client)
    key_response = client.post(
        "/api/api-keys",
        json={"name": "Test key"},
        headers=csrf_headers(client),
    )
    assert key_response.status_code == 201, key_response.text
    key = key_response.json()["key"]
    assert key.startswith("tf_live_")

    with TestClient(app) as public:
        unauthorized = public.post("/v1/messages", json={"to": PHONE, "body": "No key"})
        assert unauthorized.status_code == 401

        headers = {"Authorization": f"Bearer {key}", "Idempotency-Key": "idem-001"}
        first = public.post(
            "/v1/messages",
            headers=headers,
            json={"to": PHONE, "body": "Hello from the API", "deviceId": pair["deviceId"]},
        )
        assert first.status_code == 201, first.text
        message = first.json()

        second = public.post(
            "/v1/messages",
            headers=headers,
            json={"to": PHONE, "body": "Hello from the API", "deviceId": pair["deviceId"]},
        )
        assert second.status_code == 200, second.text
        assert second.json()["id"] == message["id"]

        read = public.get(
            f"/v1/messages/{message['id']}",
            headers={"Authorization": f"Bearer {key}"},
        )
        assert read.status_code == 200
        assert read.json()["id"] == message["id"]

    web_messages = client.get("/api/messages").json()
    matches = [item for item in web_messages if item["body"] == "Hello from the API"]
    assert len(matches) == 1

    revoke = client.delete(
        f"/api/api-keys/{key_response.json()['id']}",
        headers=csrf_headers(client),
    )
    assert revoke.status_code == 204

    with TestClient(app) as public:
        revoked = public.get(
            f"/v1/messages/{message['id']}",
            headers={"Authorization": f"Bearer {key}"},
        )
        assert revoked.status_code == 401


def test_message_tenant_isolation(client: TestClient, device_client: TestClient) -> None:
    pair = setup_device(client, device_client)
    message = send_web(client, pair)

    with TestClient(app) as client_b:
        signup(client_b, email="tenant-b@example.com")
        assert client_b.get(f"/api/messages/{message['id']}").status_code == 404

        key_b = client_b.post(
            "/api/api-keys",
            json={"name": "Tenant B key"},
            headers=csrf_headers(client_b),
        ).json()["key"]
        with TestClient(app) as public_b:
            response = public_b.get(
                f"/v1/messages/{message['id']}",
                headers={"Authorization": f"Bearer {key_b}"},
            )
            assert response.status_code == 404


def test_message_metadata_is_bounded(client: TestClient, device_client: TestClient) -> None:
    pair = setup_device(client, device_client)
    oversized = {"payload": "x" * 5000}
    response = client.post(
        "/api/messages",
        json={
            "phoneNumber": PHONE,
            "body": "Metadata test",
            "deviceId": pair["deviceId"],
            "metadata": oversized,
        },
        headers=csrf_headers(client),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert "x" * 100 not in response.text
