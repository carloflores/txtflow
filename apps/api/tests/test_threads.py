from __future__ import annotations

from datetime import timedelta
from urllib.parse import quote
from uuid import UUID

from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.core.time import utcnow
from app.modules.messages.models import Message

from .helpers import csrf_headers, signup

PHONE = "+639171234567"
OTHER_PHONE = "+639171234568"


def install_contacts(client: TestClient) -> None:
    response = client.post(
        "/api/plugins/install",
        json={"id": "contacts"},
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text


def add_contact(client: TestClient) -> dict:
    response = client.post(
        "/api/plugins/contacts/records/contacts",
        json={
            "data": {
                "name": "Ada Lovelace",
                "phoneNumber": "09171234567",
            }
        },
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text
    return response.json()


def add_thread_messages(workspace_id: str) -> None:
    now = utcnow()
    with SessionLocal() as db:
        db.add_all(
            [
                Message(
                    workspace_id=UUID(workspace_id),
                    direction="inbound",
                    status="received",
                    phone_number=PHONE,
                    body="Is the order ready?",
                    occurred_at=now - timedelta(minutes=4),
                    created_at=now - timedelta(minutes=4),
                ),
                Message(
                    workspace_id=UUID(workspace_id),
                    direction="outbound",
                    status="delivered",
                    phone_number=PHONE,
                    body="Yes, it ships today.",
                    occurred_at=now - timedelta(minutes=3),
                    created_at=now - timedelta(minutes=3),
                ),
                Message(
                    workspace_id=UUID(workspace_id),
                    direction="inbound",
                    status="received",
                    phone_number=OTHER_PHONE,
                    body="That works, thanks.",
                    occurred_at=now - timedelta(minutes=1),
                    created_at=now - timedelta(minutes=1),
                ),
            ]
        )
        db.commit()


def test_threads_and_contact_directory(client: TestClient) -> None:
    payload, _, _ = signup(client)
    workspace_id = payload["workspace"]["id"]
    install_contacts(client)
    contact = add_contact(client)
    add_thread_messages(workspace_id)

    directory = client.get("/api/messages/contact-directory")
    assert directory.status_code == 200, directory.text
    assert directory.json() == [
        {
            "id": contact["id"],
            "name": "Ada Lovelace",
            "phoneNumber": "09171234567",
        }
    ]

    threads = client.get("/api/messages/threads")
    assert threads.status_code == 200, threads.text
    rows = threads.json()
    assert len(rows) == 2
    assert rows[0]["phoneNumber"] == OTHER_PHONE
    assert rows[0]["contactName"] is None

    ada_thread = next(row for row in rows if row["phoneNumber"] == PHONE)
    assert ada_thread["contactId"] == contact["id"]
    assert ada_thread["contactName"] == "Ada Lovelace"
    assert ada_thread["messageCount"] == 2
    assert ada_thread["lastMessage"]["direction"] == "outbound"
    assert ada_thread["lastMessage"]["body"] == "Yes, it ships today."
    assert ada_thread["lastInboundAt"] is not None
    assert ada_thread["lastOutboundAt"] is not None

    thread = client.get(f"/api/messages/threads/{quote(PHONE, safe='')}")
    assert thread.status_code == 200, thread.text
    messages = thread.json()
    assert [message["direction"] for message in messages] == ["inbound", "outbound"]
    assert [message["body"] for message in messages] == [
        "Is the order ready?",
        "Yes, it ships today.",
    ]

    unknown_thread = client.get(f"/api/messages/threads/{quote('+639170000000', safe='')}")
    assert unknown_thread.status_code == 200
    assert unknown_thread.json() == []


def test_threads_work_without_contacts_plugin(client: TestClient) -> None:
    payload, _, _ = signup(client)
    add_thread_messages(payload["workspace"]["id"])

    threads = client.get("/api/messages/threads").json()
    assert len(threads) == 2
    assert all(thread["contactId"] is None for thread in threads)
    assert all(thread["contactName"] is None for thread in threads)
    assert client.get("/api/messages/contact-directory").json() == []


def test_thread_requires_a_valid_phone_number(client: TestClient) -> None:
    signup(client)
    response = client.get("/api/messages/threads/not-a-phone")
    assert response.status_code == 400


def test_thread_limit_returns_the_newest_messages_in_order(client: TestClient) -> None:
    payload, _, _ = signup(client)
    now = utcnow()
    with SessionLocal() as db:
        for index, body in enumerate(["one", "two", "three"]):
            db.add(
                Message(
                    workspace_id=UUID(payload["workspace"]["id"]),
                    direction="inbound",
                    status="received",
                    phone_number=PHONE,
                    body=body,
                    occurred_at=now - timedelta(minutes=10 - index),
                    created_at=now - timedelta(minutes=10 - index),
                )
            )
        db.commit()

    response = client.get(f"/api/messages/threads/{quote(PHONE, safe='')}?limit=2")
    assert response.status_code == 200, response.text
    assert [message["body"] for message in response.json()] == ["two", "three"]
