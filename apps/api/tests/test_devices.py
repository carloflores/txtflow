from __future__ import annotations

import re
from datetime import timedelta
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.time import utcnow
from app.main import app
from app.modules.devices.models import PairingCode

from .helpers import csrf_headers, signup


def create_pairing_code(client: TestClient, device_name: str | None = None) -> dict:
    payload = {"deviceName": device_name} if device_name else {}
    response = client.post(
        "/api/devices/pairing-codes",
        json=payload,
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text
    return response.json()


def pair_device(
    device_client: TestClient,
    code: str,
    *,
    name: str = "Pixel 8",
) -> dict:
    response = device_client.post(
        "/device/v1/pair",
        json={
            "code": code,
            "name": name,
            "platform": "android",
            "appVersion": "1.0.0",
            "deviceInfo": {"model": name, "manufacturer": "Google"},
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_pairing_code_requires_csrf_and_returns_qr(client: TestClient) -> None:
    signup(client)

    no_csrf = client.post("/api/devices/pairing-codes", json={})
    assert no_csrf.status_code == 403

    response = client.post(
        "/api/devices/pairing-codes",
        json={"deviceName": "Kitchen phone"},
        headers=csrf_headers(client),
    )
    assert response.status_code == 201
    data = response.json()
    assert re.fullmatch(r"[A-HJ-NP-Z2-9]{4}-[A-HJ-NP-Z2-9]{4}", data["code"])
    assert data["qrPayload"].startswith("txtflow://pair?")
    assert data["pairingUrl"].endswith(data["code"])
    assert data["expiresInSeconds"] > 0


def test_pair_device_and_fetch_config(client: TestClient, device_client: TestClient) -> None:
    signup(client)
    pairing = create_pairing_code(client)

    pair = pair_device(device_client, pairing["code"], name="Pixel 8")
    token = pair["deviceToken"]
    assert token.startswith("tfd_")
    assert pair["config"]["pollingIntervalMinutes"] == 15
    assert pair["config"]["foregroundPollSeconds"] == 60

    devices = client.get("/api/devices")
    assert devices.status_code == 200
    assert len(devices.json()) == 1
    device = devices.json()[0]
    assert device["id"] == pair["deviceId"]
    assert device["active"] is True
    assert device["name"] == "Pixel 8"

    status = client.get(f"/api/devices/pairing-codes/{pairing['id']}")
    assert status.status_code == 200
    assert status.json()["status"] == "paired"
    assert status.json()["device"]["id"] == pair["deviceId"]

    config = device_client.get("/device/v1/config", headers=auth_headers(token))
    assert config.status_code == 200
    assert config.json()["deviceId"] == pair["deviceId"]
    assert config.json()["workspaceName"] == "Test User's workspace"


def test_pairing_code_is_single_use(client: TestClient, device_client: TestClient) -> None:
    signup(client)
    pairing = create_pairing_code(client)

    pair_device(device_client, pairing["code"])
    second = device_client.post(
        "/device/v1/pair",
        json={"code": pairing["code"], "name": "Second phone"},
    )
    assert second.status_code == 401


def test_heartbeat_updates_device_state(client: TestClient, device_client: TestClient) -> None:
    signup(client)
    pairing = create_pairing_code(client)
    pair = pair_device(device_client, pairing["code"])
    token = pair["deviceToken"]
    device_id = pair["deviceId"]

    now_ms = int(utcnow().timestamp() * 1000)
    heartbeat = device_client.post(
        "/device/v1/heartbeat",
        headers=auth_headers(token),
        json={
            "appVersion": "1.0.1",
            "serviceRunning": True,
            "isOnline": True,
            "phoneNumber": "+639171234567",
            "batteryLevel": 87,
            "networkType": "wifi",
            "permissions": {"sendSms": True, "receiveSms": True},
            "sims": [
                {
                    "subscriptionId": 1,
                    "slotIndex": 0,
                    "label": "SIM 1",
                    "carrierName": "Globe",
                    "phoneNumber": "+639171234567",
                }
            ],
            "selectedSimSubscriptionId": 1,
            "lastPollAt": now_ms,
            "deviceInfo": {"model": "Pixel 8"},
            "configVersion": 1,
        },
    )
    assert heartbeat.status_code == 200, heartbeat.text

    device = client.get(f"/api/devices/{device_id}")
    assert device.status_code == 200
    data = device.json()
    assert data["serviceRunning"] is True
    assert data["batteryLevel"] == 87
    assert data["networkType"] == "wifi"
    assert data["phoneNumber"] == "+639171234567"
    assert data["selectedSimSubscriptionId"] == 1
    assert data["permissions"]["sendSms"] is True
    assert data["sims"][0]["label"] == "SIM 1"
    assert data["lastPollAt"] is not None
    assert data["appVersion"] == "1.0.1"
    assert data["active"] is True


def test_device_config_update_and_csrf(client: TestClient, device_client: TestClient) -> None:
    signup(client)
    pairing = create_pairing_code(client)
    pair = pair_device(device_client, pairing["code"])
    token = pair["deviceToken"]
    device_id = pair["deviceId"]

    no_csrf = client.patch(
        f"/api/devices/{device_id}",
        json={"pollingIntervalMinutes": 30},
    )
    assert no_csrf.status_code == 403

    update = client.patch(
        f"/api/devices/{device_id}",
        json={
            "name": "Front desk",
            "pollingIntervalMinutes": 30,
            "preferredSimSubscriptionId": 2,
        },
        headers=csrf_headers(client),
    )
    assert update.status_code == 200, update.text
    assert update.json()["name"] == "Front desk"
    assert update.json()["pollingIntervalMinutes"] == 30
    assert update.json()["configVersion"] == 2

    config = device_client.get("/device/v1/config", headers=auth_headers(token))
    assert config.status_code == 200
    assert config.json()["deviceName"] == "Front desk"
    assert config.json()["pollingIntervalMinutes"] == 30
    assert config.json()["preferredSimSubscriptionId"] == 2


def test_revoke_device_blocks_requests(client: TestClient, device_client: TestClient) -> None:
    signup(client)
    pairing = create_pairing_code(client)
    pair = pair_device(device_client, pairing["code"])
    token = pair["deviceToken"]
    device_id = pair["deviceId"]

    delete = client.delete(
        f"/api/devices/{device_id}",
        headers=csrf_headers(client),
    )
    assert delete.status_code == 204

    config = device_client.get("/device/v1/config", headers=auth_headers(token))
    assert config.status_code == 401
    assert client.get("/api/devices").json() == []

    detail = client.get(f"/api/devices/{device_id}")
    assert detail.status_code == 200
    assert detail.json()["revokedAt"] is not None


def test_expired_pairing_code_is_rejected(client: TestClient, device_client: TestClient) -> None:
    signup(client)
    pairing = create_pairing_code(client)

    with SessionLocal() as db:
        code = db.scalar(select(PairingCode).order_by(PairingCode.created_at.desc()).limit(1))
        assert code is not None
        code.expires_at = utcnow() - timedelta(minutes=1)
        db.commit()

    response = device_client.post(
        "/device/v1/pair",
        json={"code": pairing["code"], "name": "Late phone"},
    )
    assert response.status_code == 401

    status = client.get(f"/api/devices/pairing-codes/{pairing['id']}")
    assert status.status_code == 200
    assert status.json()["status"] == "expired"


def test_cross_tenant_device_isolation(client: TestClient, device_client: TestClient) -> None:
    signup(client, email="owner-a@example.com")
    pairing = create_pairing_code(client)
    pair = pair_device(device_client, pairing["code"])
    device_id = pair["deviceId"]

    assert len(client.get("/api/devices").json()) == 1

    with TestClient(app) as client_b:
        signup(client_b, email="owner-b@example.com")
        assert client_b.get("/api/devices").json() == []
        assert client_b.get(f"/api/devices/{device_id}").status_code == 404
        assert (
            client_b.patch(
                f"/api/devices/{device_id}",
                json={"name": "Stolen"},
                headers=csrf_headers(client_b),
            ).status_code
            == 404
        )
        assert (
            client_b.delete(
                f"/api/devices/{device_id}",
                headers=csrf_headers(client_b),
            ).status_code
            == 404
        )

    assert UUID(pair["deviceId"]) == UUID(device_id)
