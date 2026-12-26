from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from app.core.schemas import APIModel

PLUGIN_ID_RE = re.compile(r"^[a-z][a-z0-9-]{1,40}$")
RESERVED_PLUGIN_IDS = {
    "actions",
    "api",
    "assets",
    "import",
    "install",
    "navigation",
    "plugins",
    "records",
    "runtime",
    "store",
    "studio",
}

FIELD_TYPE = Literal[
    "text",
    "longtext",
    "phone",
    "email",
    "url",
    "number",
    "boolean",
    "date",
    "select",
]
PERMISSION = Literal["messages:send", "devices:read"]


class PluginField(APIModel):
    key: str = Field(min_length=1, max_length=40, pattern=r"^[a-z][a-zA-Z0-9]*$")
    label: str = Field(min_length=1, max_length=60)
    type: FIELD_TYPE = "text"
    required: bool = False
    searchable: bool = False
    unique: bool = False
    max_length: int | None = Field(default=None, ge=1, le=10000)
    options: list[str] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def _validate_type_options(self) -> PluginField:
        cleaned = [option.strip() for option in self.options]
        if any(not option for option in cleaned):
            raise ValueError("Select options cannot be empty.")
        if len({option.casefold() for option in cleaned}) != len(cleaned):
            raise ValueError("Select options must be unique.")
        if any(len(option) > 60 for option in cleaned):
            raise ValueError("Select options must be 60 characters or fewer.")
        self.options = cleaned

        if self.type == "select":
            if not self.options:
                raise ValueError("Select fields need at least one option.")
        elif self.options:
            raise ValueError("Only select fields can define options.")

        if self.unique and self.type not in {"text", "phone", "email"}:
            raise ValueError("Unique is only supported for text, phone, and email fields.")
        return self


class PluginCollection(APIModel):
    name: str = Field(pattern=r"^[a-z][a-zA-Z0-9]{0,39}$")
    label: str | None = Field(default=None, max_length=60)
    fields: list[PluginField] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def _validate_fields(self) -> PluginCollection:
        keys = [field.key for field in self.fields]
        if len(set(keys)) != len(keys):
            raise ValueError(f"Collection '{self.name}' has duplicate field keys.")
        return self


class PluginNavigationItem(APIModel):
    label: str = Field(min_length=1, max_length=40)
    icon: str = Field(default="puzzle", pattern=r"^[a-z][a-z0-9-]{0,31}$")
    page: str = Field(default="", pattern=r"^(?:[a-z][a-z0-9-]{0,39})?$")


class PluginUI(APIModel):
    entry: str = Field(
        min_length=6,
        max_length=160,
        pattern=r"^[A-Za-z0-9._/-]+\.html$",
    )


class PluginContactDirectory(APIModel):
    collection: str = Field(pattern=r"^[a-z][a-zA-Z0-9]{0,39}$")
    name_field: str = Field(default="name", pattern=r"^[a-z][a-zA-Z0-9]{0,39}$", max_length=40)
    phone_field: str = Field(
        default="phoneNumber", pattern=r"^[a-z][a-zA-Z0-9]{0,39}$", max_length=40
    )


class PluginManifest(APIModel):
    schema_version: Literal[1] = 1
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{1,40}$")
    name: str = Field(min_length=1, max_length=80)
    version: str = Field(pattern=r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
    description: str = Field(default="", max_length=600)
    author: str = Field(default="", max_length=80)
    icon: str = Field(default="puzzle", pattern=r"^[a-z][a-z0-9-]{0,31}$")
    homepage: str | None = Field(default=None, max_length=200)
    permissions: list[PERMISSION] = Field(default_factory=list, max_length=10)
    collections: list[PluginCollection] = Field(default_factory=list, max_length=20)
    contact_directory: PluginContactDirectory | None = None
    navigation: list[PluginNavigationItem] = Field(min_length=1, max_length=8)
    ui: PluginUI

    @field_validator("id")
    @classmethod
    def _validate_id(cls, value: str) -> str:
        if value in RESERVED_PLUGIN_IDS:
            raise ValueError("This plugin id is reserved.")
        return value

    @field_validator("homepage")
    @classmethod
    def _validate_homepage(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned.startswith(("https://", "http://")):
            raise ValueError("Homepage must be an http(s) URL.")
        return cleaned

    @model_validator(mode="after")
    def _validate_manifest(self) -> PluginManifest:
        if len(set(self.permissions)) != len(self.permissions):
            raise ValueError("Permissions must be unique.")
        names = [collection.name for collection in self.collections]
        if len(set(names)) != len(names):
            raise ValueError("Collection names must be unique.")
        pages = [item.page for item in self.navigation if item.page]
        if len(set(pages)) != len(pages):
            raise ValueError("Navigation page names must be unique.")
        if self.ui.entry.startswith("/") or ".." in self.ui.entry.split("/"):
            raise ValueError("The UI entry must be a relative path inside the plugin.")
        if self.contact_directory is not None:
            directory = self.contact_directory
            collection = next(
                (item for item in self.collections if item.name == directory.collection),
                None,
            )
            if collection is None:
                raise ValueError("contactDirectory.collection must refer to a declared collection.")
            fields = {field.key: field for field in collection.fields}
            name_field = fields.get(directory.name_field)
            phone_field = fields.get(directory.phone_field)
            if name_field is None or name_field.type not in {"text", "longtext"}:
                raise ValueError("contactDirectory.nameField must be a text or longtext field.")
            if phone_field is None or phone_field.type not in {"phone", "text"}:
                raise ValueError("contactDirectory.phoneField must be a phone or text field.")
        return self


class PluginOut(APIModel):
    id: str
    name: str
    version: str
    description: str
    author: str
    icon: str
    homepage: str | None = None
    source: str
    enabled: bool
    permissions: list[str]
    navigation: list[PluginNavigationItem]
    collections: list[PluginCollection]
    contact_directory: PluginContactDirectory | None = None
    ui: PluginUI
    installed_at: datetime
    updated_at: datetime


class PluginNavOut(APIModel):
    id: str
    name: str
    icon: str
    navigation: list[PluginNavigationItem]


class PluginStoreEntry(APIModel):
    id: str
    name: str
    version: str
    description: str
    author: str
    icon: str
    permissions: list[str]
    installed: bool = False
    installed_version: str | None = None
    update_available: bool = False


class PluginBundle(APIModel):
    manifest: PluginManifest
    files: dict[str, str]

    @field_validator("files")
    @classmethod
    def _validate_file_map(cls, value: dict[str, str]) -> dict[str, str]:
        if not value:
            raise ValueError("A plugin needs at least one file.")
        return value


class PluginBundleIn(PluginBundle):
    enabled: bool = True


class PluginEnabledUpdate(APIModel):
    enabled: bool


class PluginInstallIn(APIModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{1,40}$")


class PluginRecordCreate(APIModel):
    data: dict[str, Any] = Field(default_factory=dict)


class PluginRecordUpdate(APIModel):
    data: dict[str, Any] = Field(default_factory=dict)


class PluginRecordOut(APIModel):
    id: UUID
    collection: str
    data: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class PluginRecordListOut(APIModel):
    items: list[PluginRecordOut]
    total: int
    limit: int
    offset: int


class PluginBulkCreate(APIModel):
    items: list[dict[str, Any]] = Field(min_length=1, max_length=500)


class PluginBulkDelete(APIModel):
    ids: list[UUID] = Field(min_length=1, max_length=500)


class PluginBulkDeleteOut(APIModel):
    deleted: int


class PluginSendIn(APIModel):
    to: str = Field(min_length=3, max_length=32)
    body: str = Field(min_length=1, max_length=4096)
    device_id: UUID | None = None
    client_message_id: str | None = Field(default=None, max_length=64)


class PluginDeviceOut(APIModel):
    id: UUID
    name: str
    phone_number: str | None = None
    active: bool
