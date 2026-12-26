from __future__ import annotations

from fastapi.testclient import TestClient

from .helpers import create_pairing_code, csrf_headers, pair_device, signup

PHONE = "+639171234567"


def test_message_template_renders_contact_and_workspace_values(
    client: TestClient,
    device_client: TestClient,
) -> None:
    signup(client)
    renamed = client.patch(
        "/api/workspace",
        json={"name": "VetOps Clinic"},
        headers=csrf_headers(client),
    )
    assert renamed.status_code == 200, renamed.text

    installed = client.post(
        "/api/plugins/install",
        json={"id": "contacts"},
        headers=csrf_headers(client),
    )
    assert installed.status_code == 201, installed.text
    contact = client.post(
        "/api/plugins/contacts/records/contacts",
        json={
            "data": {
                "name": "Dr. Maya Santos",
                "phoneNumber": "+639171234567",
                "email": "maya@example.com",
                "company": "Santos Veterinary",
                "appointmentDate": "2026-12-27",
                "appointmentTime": "10:00 AM",
                "doctorName": "Dr. Reyes",
            }
        },
        headers=csrf_headers(client),
    )
    assert contact.status_code == 201, contact.text

    pairing = create_pairing_code(client)
    device = pair_device(device_client, pairing["code"])

    response = client.post(
        "/api/messages",
        json={
            "phoneNumber": PHONE,
            "body": (
                "Hi {{ client_name }}, your visit at {clinic_name} with "
                "[doctor_name] is {{ appointment_date }} at {{ appointment_time }}. "
                "Contact {{ client_phone }} or {{ client_email }}. "
                "Room: {{ room }}. Missing: {{ unknown_value }}."
            ),
            "deviceId": device["deviceId"],
            "metadata": {"room": "Room 2"},
        },
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text
    assert response.json()["body"] == (
        "Hi Dr. Maya Santos, your visit at VetOps Clinic with Dr. Reyes is "
        "2026-12-27 at 10:00 AM. Contact +639171234567 or maya@example.com. "
        "Room: Room 2. Missing: {{ unknown_value }}."
    )


def test_message_template_leaves_unknown_values_untouched(
    client: TestClient,
    device_client: TestClient,
) -> None:
    signup(client)
    pairing = create_pairing_code(client)
    device = pair_device(device_client, pairing["code"])

    response = client.post(
        "/api/messages",
        json={
            "phoneNumber": PHONE,
            "body": "Hello {{ client_name }} from {{ clinic_name }}. {{ untouched }}",
            "deviceId": device["deviceId"],
        },
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text
    body = response.json()["body"]
    assert body.startswith("Hello {{ client_name }} from ")
    assert body.endswith(". {{ untouched }}")
