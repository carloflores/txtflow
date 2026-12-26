from __future__ import annotations

from uuid import UUID

from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.main import app
from app.modules.workspaces.models import Membership

from .helpers import csrf_headers, signup

PHONE = "+639171234567"


def install_contacts(client: TestClient) -> dict:
    response = client.post(
        "/api/plugins/install",
        json={"id": "contacts"},
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text
    return response.json()


def create_contact(client: TestClient, **overrides: str) -> dict:
    payload = {
        "name": "Ada Lovelace",
        "phoneNumber": PHONE,
        "email": "ada@example.com",
        "company": "Analytical Engines",
    }
    payload.update(overrides)
    response = client.post(
        "/api/plugins/contacts/records/contacts",
        json={"data": payload},
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text
    return response.json()


def notes_bundle(version: str = "1.0.0") -> dict:
    return {
        "manifest": {
            "schemaVersion": 1,
            "id": "notes",
            "name": "Notes",
            "version": version,
            "description": "A tiny notebook plugin.",
            "author": "Test",
            "permissions": [],
            "collections": [
                {
                    "name": "notes",
                    "label": "Notes",
                    "fields": [
                        {
                            "key": "title",
                            "label": "Title",
                            "type": "text",
                            "required": True,
                            "searchable": True,
                            "maxLength": 120,
                        },
                        {
                            "key": "body",
                            "label": "Body",
                            "type": "longtext",
                            "maxLength": 2000,
                        },
                    ],
                }
            ],
            "navigation": [{"label": "Notes", "icon": "file-text", "page": "notes"}],
            "ui": {"entry": "ui/index.html"},
        },
        "files": {
            "ui/index.html": "<!doctype html><html><body><h1>Notes</h1></body></html>",
            "ui/app.js": "console.log('notes')",
            "README.md": "# Notes",
        },
        "enabled": True,
    }


def test_store_install_navigation_and_assets(client: TestClient) -> None:
    signup(client)

    store = client.get("/api/plugins/store")
    assert store.status_code == 200, store.text
    entries = store.json()
    assert entries[0]["id"] == "contacts"
    assert entries[0]["installed"] is False
    assert "messages:send" in entries[0]["permissions"]

    plugin = install_contacts(client)
    assert plugin["enabled"] is True
    assert plugin["source"] == "bundled"
    assert plugin["navigation"][0]["page"] == "contacts"
    assert plugin["collections"][0]["name"] == "contacts"

    navigation = client.get("/api/plugins/navigation")
    assert navigation.status_code == 200
    assert [item["id"] for item in navigation.json()] == ["contacts"]

    asset = client.get("/api/plugins/contacts/assets/ui/index.html")
    assert asset.status_code == 200, asset.text
    assert asset.headers["content-type"].startswith("text/html")
    assert "sandbox allow-scripts" in asset.headers["content-security-policy"]
    assert asset.headers["x-frame-options"] == "SAMEORIGIN"
    assert asset.headers["access-control-allow-origin"] == "*"
    assert "Contacts" in asset.text

    script = client.get("/api/plugins/contacts/assets/ui/app.js")
    assert script.status_code == 200
    assert script.headers["content-type"].startswith("text/javascript")

    sdk = client.get("/api/plugins/runtime/sdk.js")
    assert sdk.status_code == 200
    assert "window.TxtFlow" in sdk.text

    duplicate = client.post(
        "/api/plugins/install",
        json={"id": "contacts"},
        headers=csrf_headers(client),
    )
    assert duplicate.status_code == 409

    disabled = client.patch(
        "/api/plugins/contacts",
        json={"enabled": False},
        headers=csrf_headers(client),
    )
    assert disabled.status_code == 200
    assert disabled.json()["enabled"] is False
    assert client.get("/api/plugins/navigation").json() == []
    assert client.get("/api/plugins/contacts/assets/ui/index.html").status_code == 404

    assert client.get("/api/plugins/contacts/assets/..%2Fplugin.json").status_code == 404


def test_records_crud_search_validation_and_isolation(client: TestClient) -> None:
    signup(client)
    install_contacts(client)
    contact = create_contact(client)
    assert contact["data"]["name"] == "Ada Lovelace"

    duplicate = client.post(
        "/api/plugins/contacts/records/contacts",
        json={
            "data": {
                "name": "Ada again",
                "phoneNumber": "+63 (917) 123-4567",
            }
        },
        headers=csrf_headers(client),
    )
    assert duplicate.status_code == 409

    invalid = client.post(
        "/api/plugins/contacts/records/contacts",
        json={"data": {"name": "Bad", "phoneNumber": PHONE, "email": "not-an-email"}},
        headers=csrf_headers(client),
    )
    assert invalid.status_code == 400
    assert "email" in invalid.json()["error"]["message"].lower()

    unknown = client.post(
        "/api/plugins/contacts/records/contacts",
        json={"data": {"name": "Bad", "phoneNumber": "+639171234500", "nickname": "x"}},
        headers=csrf_headers(client),
    )
    assert unknown.status_code == 400
    assert "nickname" in unknown.json()["error"]["message"]

    listed = client.get("/api/plugins/contacts/records/contacts", params={"q": "analytical"})
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    updated = client.patch(
        f"/api/plugins/contacts/records/contacts/{contact['id']}",
        json={"data": {"company": "Engines Ltd."}},
        headers=csrf_headers(client),
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["company"] == "Engines Ltd."
    assert updated.json()["data"]["name"] == "Ada Lovelace"

    refreshed = client.post(
        "/api/plugins/contacts/update",
        headers=csrf_headers(client),
    )
    assert refreshed.status_code == 200, refreshed.text
    assert refreshed.json()["version"] == "1.2.0"
    kept = client.get(f"/api/plugins/contacts/records/contacts/{contact['id']}")
    assert kept.status_code == 200
    assert kept.json()["data"]["name"] == "Ada Lovelace"

    bulk = client.post(
        "/api/plugins/contacts/records/contacts/bulk",
        json={
            "items": [
                {"name": "Grace Hopper", "phoneNumber": "+639171234501"},
                {"name": "Katherine Johnson", "phoneNumber": "+639171234502"},
            ]
        },
        headers=csrf_headers(client),
    )
    assert bulk.status_code == 201, bulk.text
    ids = [item["id"] for item in bulk.json()]
    deleted = client.post(
        "/api/plugins/contacts/records/contacts/bulk-delete",
        json={"ids": ids},
        headers=csrf_headers(client),
    )
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] == 2

    with TestClient(app) as client_b:
        signup(client_b, email="tenant-b@example.com")
        assert (
            client_b.get(f"/api/plugins/contacts/records/contacts/{contact['id']}").status_code
            == 404
        )
        assert client_b.get("/api/plugins/contacts/records/contacts").json()["total"] == 0


def test_groups_membership_and_tenancy(client: TestClient) -> None:
    signup(client)
    install_contacts(client)
    contact = create_contact(client)
    group = client.post(
        "/api/plugins/contacts/records/groups",
        json={"data": {"name": "Family", "description": "People to text"}},
        headers=csrf_headers(client),
    )
    assert group.status_code == 201
    group_id = group.json()["id"]

    membership = client.post(
        "/api/plugins/contacts/records/memberships",
        json={"data": {"groupId": group_id, "contactId": contact["id"]}},
        headers=csrf_headers(client),
    )
    assert membership.status_code == 201

    listed = client.get(
        "/api/plugins/contacts/records/memberships",
        params={"filter": f'{{"groupId":"{group_id}"}}'},
    )
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    with TestClient(app) as client_b:
        signup(client_b, email="tenant-b@example.com")
        assert (
            client_b.get(
                "/api/plugins/contacts/records/memberships",
                params={"filter": f'{{"groupId":"{group_id}"}}'},
            ).json()["total"]
            == 0
        )


def test_contact_directory_capability_must_reference_real_fields(client: TestClient) -> None:
    signup(client)
    bundle = notes_bundle()
    bundle["manifest"]["contactDirectory"] = {
        "collection": "missing",
        "nameField": "title",
        "phoneField": "body",
    }
    response = client.post(
        "/api/plugins",
        json=bundle,
        headers=csrf_headers(client),
    )
    assert response.status_code == 422
    assert "contactDirectory" in response.text


def test_plugin_management_is_admin_only(client: TestClient) -> None:
    owner_payload, _, _ = signup(client)
    workspace_id = owner_payload["workspace"]["id"]
    install_contacts(client)
    create_contact(client)

    with TestClient(app) as member:
        member_payload, _, _ = signup(member, email="member-plugins@example.com")
        with SessionLocal() as db:
            db.add(
                Membership(
                    workspace_id=UUID(workspace_id),
                    user_id=UUID(member_payload["user"]["id"]),
                    role="member",
                )
            )
            db.commit()

        headers = {
            **csrf_headers(member),
            "X-Workspace-Id": workspace_id,
        }
        denied = member.post(
            "/api/plugins/import",
            json=notes_bundle(),
            headers=headers,
        )
        assert denied.status_code == 403

        denied_uninstall = member.delete("/api/plugins/contacts", headers=headers)
        assert denied_uninstall.status_code == 403

        records = member.get(
            "/api/plugins/contacts/records/contacts",
            headers={"X-Workspace-Id": workspace_id},
        )
        assert records.status_code == 200
        assert records.json()["total"] == 1


def test_plugin_send_action_permissions_and_csrf(client: TestClient) -> None:
    signup(client)
    install_contacts(client)

    missing_csrf = client.post(
        "/api/plugins/contacts/actions/send-message",
        json={"to": PHONE, "body": "No csrf"},
    )
    assert missing_csrf.status_code == 403

    response = client.post(
        "/api/plugins/contacts/actions/send-message",
        json={"to": PHONE, "body": "Hello from Contacts"},
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text
    message = response.json()
    assert message["status"] == "queued"
    assert message["phoneNumber"] == PHONE

    devices = client.get("/api/plugins/contacts/actions/devices")
    assert devices.status_code == 200
    assert devices.json() == []

    created = client.post(
        "/api/plugins",
        json=notes_bundle(),
        headers=csrf_headers(client),
    )
    assert created.status_code == 201, created.text
    assert created.json()["source"] == "studio"

    forbidden = client.post(
        "/api/plugins/notes/actions/send-message",
        json={"to": PHONE, "body": "Should fail"},
        headers=csrf_headers(client),
    )
    assert forbidden.status_code == 403


def test_studio_bundle_update_export_import_and_uninstall(client: TestClient) -> None:
    signup(client)
    created = client.post(
        "/api/plugins",
        json=notes_bundle(),
        headers=csrf_headers(client),
    )
    assert created.status_code == 201, created.text

    bundle = client.get("/api/plugins/notes/bundle")
    assert bundle.status_code == 200
    assert bundle.json()["manifest"]["id"] == "notes"
    assert "ui/index.html" in bundle.json()["files"]

    edited = notes_bundle(version="1.1.0")
    edited["files"]["ui/index.html"] = "<!doctype html><h1>Notes v2</h1>"
    saved = client.put(
        "/api/plugins/notes/bundle",
        json=edited,
        headers=csrf_headers(client),
    )
    assert saved.status_code == 200, saved.text
    assert saved.json()["version"] == "1.1.0"
    assert client.get("/api/plugins/notes").json()["version"] == "1.1.0"

    bad_entry = notes_bundle()
    bad_entry["manifest"]["ui"] = {"entry": "ui/missing.html"}
    rejected = client.put(
        "/api/plugins/notes/bundle",
        json=bad_entry,
        headers=csrf_headers(client),
    )
    assert rejected.status_code == 400

    changed_id = notes_bundle()
    changed_id["manifest"]["id"] = "other"
    rejected_id = client.put(
        "/api/plugins/notes/bundle",
        json=changed_id,
        headers=csrf_headers(client),
    )
    assert rejected_id.status_code == 400

    traversal = notes_bundle()
    traversal["manifest"]["id"] = "traversal"
    traversal["files"] = {"ui/index.html": "x", "../evil.js": "x"}
    blocked = client.post(
        "/api/plugins",
        json=traversal,
        headers=csrf_headers(client),
    )
    assert blocked.status_code == 400

    removed = client.delete("/api/plugins/notes", headers=csrf_headers(client))
    assert removed.status_code == 204
    assert client.get("/api/plugins/notes").status_code == 404

    imported = client.post(
        "/api/plugins/import",
        json=notes_bundle(),
        headers=csrf_headers(client),
    )
    assert imported.status_code == 201, imported.text
    assert imported.json()["source"] == "import"
    assert client.get("/api/plugins/notes/assets/ui/index.html").status_code == 200

    not_official = client.post(
        "/api/plugins/notes/update",
        headers=csrf_headers(client),
    )
    assert not_official.status_code == 400
