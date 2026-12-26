from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.plugins.models import Plugin, PluginRecord
from app.modules.plugins.schemas import PluginManifest
from app.modules.workspaces.models import Workspace

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ContactDirectoryEntry:
    id: UUID
    name: str
    phone_number: str
    data: dict[str, Any] = field(default_factory=dict)


def phone_match_key(value: str | None) -> str:
    """Return a country-code-tolerant key for matching SMS numbers to contacts.

    SMS rows store normalized numbers such as ``+639171234567`` while contacts
    often use local formats such as ``09171234567``. Comparing the last ten
    digits handles both without requiring a country-code field.
    """
    digits = re.sub(r"\D", "", value or "")
    if len(digits) > 10:
        return digits[-10:]
    return digits


def contact_directory(
    db: Session,
    *,
    workspace: Workspace,
    limit: int = 2000,
) -> list[ContactDirectoryEntry]:
    plugins = db.scalars(
        select(Plugin).where(Plugin.enabled.is_(True)).order_by(Plugin.created_at.asc())
    ).all()

    for plugin in plugins:
        try:
            manifest = PluginManifest.model_validate(plugin.manifest)
        except Exception:
            logger.warning(
                "Skipping plugin with invalid manifest while reading contacts: %s", plugin.slug
            )
            continue
        directory = manifest.contact_directory
        if directory is None:
            continue

        records = db.scalars(
            select(PluginRecord)
            .where(PluginRecord.workspace_id == workspace.id)
            .where(PluginRecord.plugin_id == plugin.id)
            .where(PluginRecord.collection == directory.collection)
            .order_by(PluginRecord.created_at.asc())
            .limit(limit)
        ).all()

        entries: list[ContactDirectoryEntry] = []
        for record in records:
            data = record.data or {}
            name = str(data.get(directory.name_field) or "").strip()
            phone = str(data.get(directory.phone_field) or "").strip()
            if not name or not phone:
                continue
            entries.append(
                ContactDirectoryEntry(
                    id=record.id,
                    name=name,
                    phone_number=phone,
                    data=dict(data),
                )
            )
        return entries

    return []


def contact_index(
    db: Session,
    *,
    workspace: Workspace,
) -> dict[str, ContactDirectoryEntry]:
    index: dict[str, ContactDirectoryEntry] = {}
    for entry in contact_directory(db, workspace=workspace):
        key = phone_match_key(entry.phone_number)
        if key and key not in index:
            index[key] = entry
    return index
