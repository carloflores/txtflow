from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import ConfigDict, Field
from pydantic.alias_generators import to_camel

from app.core.schemas import APIModel


class DeviceSim(APIModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="ignore",
    )

    subscription_id: int
    slot_index: int | None = None
    label: str | None = Field(default=None, max_length=120)
    carrier_name: str | None = Field(default=None, max_length=120)
    phone_number: str | None = Field(default=None, max_length=32)


class DeviceOut(APIModel):
    id: UUID
    name: str
    platform: str
    app_version: str | None = None
    phone_number: str | None = None
    service_running: bool
    is_online: bool
    active: bool
    battery_level: int | None = None
    network_type: str | None = None
    permissions: dict[str, bool] | None = None
    sims: list[DeviceSim] | None = None
    selected_sim_subscription_id: int | None = None
    preferred_sim_subscription_id: int | None = None
    polling_interval_minutes: int
    config_version: int
    last_seen_at: datetime | None = None
    last_poll_at: datetime | None = None
    revoked_at: datetime | None = None
    created_at: datetime


class DeviceConfigOut(APIModel):
    device_id: UUID
    workspace_id: UUID
    workspace_name: str
    device_name: str
    polling_interval_minutes: int
    foreground_poll_seconds: int
    preferred_sim_subscription_id: int | None = None
    config_version: int
    min_polling_interval_minutes: int
    max_polling_interval_minutes: int
    dashboard_url: str
    server_time: datetime


class PairingCodeCreate(APIModel):
    device_name: str | None = Field(default=None, min_length=1, max_length=120)


class PairingCodeOut(APIModel):
    id: UUID
    code: str
    qr_payload: str
    pairing_url: str
    expires_at: datetime
    expires_in_seconds: int


class PairingCodeStatus(APIModel):
    id: UUID
    status: Literal["pending", "paired", "expired"]
    expires_at: datetime
    device: DeviceOut | None = None


class DevicePairRequest(APIModel):
    code: str = Field(min_length=6, max_length=32)
    name: str | None = Field(default=None, max_length=120)
    platform: str = Field(default="android", max_length=32)
    app_version: str | None = Field(default=None, max_length=32)
    device_info: dict[str, Any] | None = None


class DevicePairResponse(APIModel):
    device_id: UUID
    device_token: str
    workspace_id: UUID
    workspace_name: str
    config: DeviceConfigOut


class DeviceHeartbeat(APIModel):
    app_version: str | None = Field(default=None, max_length=32)
    service_running: bool = False
    is_online: bool | None = None
    phone_number: str | None = Field(default=None, max_length=32)
    battery_level: int | None = Field(default=None, ge=0, le=100)
    network_type: str | None = Field(default=None, max_length=32)
    permissions: dict[str, bool] | None = None
    sims: list[DeviceSim] | None = None
    selected_sim_subscription_id: int | None = None
    last_poll_at: int | None = None
    device_info: dict[str, Any] | None = None
    config_version: int | None = None


class DeviceUpdate(APIModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    polling_interval_minutes: int | None = Field(default=None, ge=15, le=1440)
    preferred_sim_subscription_id: int | None = None
