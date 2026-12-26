from __future__ import annotations

import re
from typing import Any

from app.modules.plugins.contacts import ContactDirectoryEntry
from app.modules.workspaces.models import Workspace

TEMPLATE_VARIABLE_PATTERN = re.compile(
    r"\{\{\s*([A-Za-z0-9_\.]+)\s*\}\}|\{\s*([A-Za-z0-9_\.]+)\s*\}|\[\s*([A-Za-z0-9_\.]+)\s*\]"
)


def _to_snake(name: str) -> str:
    first = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", first).lower()


def _keys_for(name: str) -> set[str]:
    raw = name.strip()
    if not raw:
        return set()
    snake = _to_snake(raw.replace(".", "_").replace("-", "_").replace(" ", "_"))
    compact = snake.replace("_", "")
    keys = {
        raw,
        raw.lower(),
        snake,
        snake.replace("_", "."),
        compact,
    }
    return {key for key in keys if key}


def template_values(
    *,
    workspace: Workspace,
    contact: ContactDirectoryEntry | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, str]:
    values: dict[str, str] = {}

    def put(name: str, value: Any) -> None:
        if value is None:
            return
        text = str(value)
        for key in _keys_for(name):
            values[key] = text

    clinic = workspace.name
    for alias in (
        "clinic_name",
        "clinic.name",
        "owner_name",
        "owner.name",
        "user_name",
        "user.name",
        "sender_name",
        "workspace_name",
    ):
        put(alias, clinic)

    if contact is not None:
        data = contact.data or {}
        for alias in ("client_name", "client.name", "contact_name", "contact.name", "name"):
            put(alias, contact.name)

        phone = str(data.get("phoneNumber") or contact.phone_number or "")
        for alias in (
            "client_phone",
            "client.phone",
            "contact_phone",
            "contact.phone",
            "phone_number",
            "phone",
        ):
            put(alias, phone)

        for field_name, aliases in (
            ("email", ("client_email", "client.email", "contact_email", "contact.email", "email")),
            ("company", ("client_company", "client.company", "company", "organization")),
            ("notes", ("client_notes", "client.notes", "notes")),
        ):
            value = data.get(field_name, "")
            for alias in aliases:
                put(alias, value)

        for key, value in data.items():
            put(key, value)

        for key, aliases in (
            (
                ("appointmentDate", "appointment_date", "appointment.date", "appt_date", "date"),
                ("appointment_date", "appointment.date"),
            ),
            (
                ("appointmentTime", "appointment_time", "appointment.time", "appt_time", "time"),
                ("appointment_time", "appointment.time"),
            ),
            (
                ("doctorName", "doctor_name", "doctor.name", "doctor", "provider"),
                ("doctor_name", "doctor.name"),
            ),
        ):
            value = next((data.get(item) for item in key if data.get(item) is not None), None)
            if value is not None:
                for alias in aliases:
                    put(alias, value)

    if metadata:
        for key, value in metadata.items():
            put(str(key), value)

    return values


def render_sms_template(
    body: str,
    *,
    workspace: Workspace,
    contact: ContactDirectoryEntry | None = None,
    metadata: dict[str, Any] | None = None,
) -> str:
    if not body or not TEMPLATE_VARIABLE_PATTERN.search(body):
        return body
    values = template_values(workspace=workspace, contact=contact, metadata=metadata)
    lowered = {key.lower(): value for key, value in values.items()}

    def replace(match: re.Match[str]) -> str:
        key = match.group(1) or match.group(2) or match.group(3) or ""
        if not key:
            return match.group(0)
        if key in values:
            return values[key]
        return lowered.get(key.lower(), match.group(0))

    return TEMPLATE_VARIABLE_PATTERN.sub(replace, body)
