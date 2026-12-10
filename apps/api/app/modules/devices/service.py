from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import timedelta
from urllib.parse import quote
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import NotFoundError, UnauthorizedError
from app.core.security import generate_token, token_hash
from app.core.time import ensure_utc, from_millis, utcnow
from app.modules.auth.models import User
from app.modules.devices.models import Device, DeviceToken, PairingCode
from app.modules.devices.schemas import (
    DeviceConfigOut,
    DeviceHeartbeat,
    DeviceOut,
    DevicePairRequest,
    DeviceSim,
    DeviceUpdate,
    PairingCodeOut,
    PairingCodeStatus,
)
from app.modules.workspaces.models import Workspace

PAIRING_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
PAIRING_CODE_LENGTH = 8
PAIRING_CODE_PATTERN = re.compile(r"[^A-Z0-9]")
DEFAULT_DEVICE_NAME = "Android gateway"


def normalize_pairing_code(code: str) -> str:
    return PAIRING_CODE_PATTERN.sub("", code.upper())


def _format_pairing_code(raw: str) -> str:
    return f"{raw[:4]}-{raw[4:]}"


def _generate_pairing_code() -> str:
    raw = "".join(secrets.choice(PAIRING_ALPHABET) for _ in range(PAIRING_CODE_LENGTH))
    return _format_pairing_code(raw)


def _pairing_code_hash(raw_code: str) -> str:
    # Pairing codes are short and human-typed. Key the stored hash with the app
    # secret so a database leak cannot be brute-forced offline.
    normalized = normalize_pairing_code(raw_code)
    return hmac.new(
        settings.app_secret.encode("utf-8"),
        normalized.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def generate_device_token() -> str:
    return f"{settings.device_token_prefix}{generate_token(32)}"


def active_device_window() -> timedelta:
    return timedelta(minutes=settings.device_online_window_minutes)


def create_pairing_code(
    db: Session,
    *,
    workspace: Workspace,
    created_by: User,
    device_name: str | None = None,
) -> tuple[PairingCode, str]:
    expires_at = utcnow() + timedelta(minutes=settings.pairing_code_ttl_minutes)
    for _ in range(10):
        code = _generate_pairing_code()
        code_hash = _pairing_code_hash(code)
        existing = db.scalar(select(PairingCode.id).where(PairingCode.code_hash == code_hash))
        if existing is not None:
            continue
        pairing = PairingCode(
            workspace_id=workspace.id,
            created_by_id=created_by.id,
            code_hash=code_hash,
            device_name=(device_name or "").strip() or None,
            expires_at=expires_at,
        )
        db.add(pairing)
        db.commit()
        db.refresh(pairing)
        return pairing, code
    raise RuntimeError("Could not generate a unique pairing code.")


def pairing_code_out(*, pairing: PairingCode, code: str) -> PairingCodeOut:
    expires_at = ensure_utc(pairing.expires_at) or utcnow()
    expires_in = max(0, int((expires_at - utcnow()).total_seconds()))
    qr_payload = (
        "txtflow://pair"
        f"?server={quote(settings.public_base_url.rstrip('/'), safe='')}"
        f"&code={quote(code, safe='')}"
    )
    return PairingCodeOut(
        id=pairing.id,
        code=code,
        qr_payload=qr_payload,
        pairing_url=f"{settings.web_base_url.rstrip('/')}/pair/{code}",
        expires_at=expires_at,
        expires_in_seconds=expires_in,
    )


def get_pairing_code(db: Session, *, workspace: Workspace, pairing_id: UUID) -> PairingCode:
    pairing = db.scalar(
        select(PairingCode)
        .where(PairingCode.id == pairing_id)
        .where(PairingCode.workspace_id == workspace.id)
    )
    if pairing is None:
        raise NotFoundError("Pairing code not found.")
    return pairing


def pairing_code_status(
    db: Session, *, workspace: Workspace, pairing_id: UUID
) -> PairingCodeStatus:
    pairing = get_pairing_code(db, workspace=workspace, pairing_id=pairing_id)
    expires_at = ensure_utc(pairing.expires_at) or utcnow()
    device = db.get(Device, pairing.device_id) if pairing.device_id else None

    if pairing.used_at is not None:
        status = "paired"
    elif expires_at < utcnow():
        status = "expired"
    else:
        status = "pending"

    return PairingCodeStatus(
        id=pairing.id,
        status=status,
        expires_at=expires_at,
        device=serialize_device(device) if device else None,
    )


def pair_device(db: Session, *, payload: DevicePairRequest) -> tuple[Device, str, Workspace]:
    normalized = normalize_pairing_code(payload.code)
    if not normalized:
        raise UnauthorizedError("Pairing code is invalid or expired.")

    now = utcnow()
    pairing = db.scalar(
        select(PairingCode)
        .where(PairingCode.code_hash == _pairing_code_hash(normalized))
        .where(PairingCode.used_at.is_(None))
        .where(PairingCode.expires_at >= now)
        .with_for_update()
    )
    if pairing is None:
        raise UnauthorizedError("Pairing code is invalid or expired.")

    workspace = db.get(Workspace, pairing.workspace_id)
    if workspace is None:
        raise UnauthorizedError("Pairing code is invalid or expired.")

    name = (pairing.device_name or payload.name or DEFAULT_DEVICE_NAME).strip()
    device = Device(
        workspace_id=workspace.id,
        name=name[:120],
        platform=payload.platform,
        app_version=payload.app_version,
        device_info=payload.device_info,
        polling_interval_minutes=settings.default_polling_interval_minutes,
        last_seen_at=now,
        is_online=True,
    )
    db.add(device)
    db.flush()

    raw_token = generate_device_token()
    db.add(
        DeviceToken(
            device_id=device.id,
            token_hash=token_hash(raw_token),
            last_used_at=now,
        )
    )
    pairing.used_at = now
    pairing.device_id = device.id
    db.commit()
    db.refresh(device)
    return device, raw_token, workspace


def authenticate_device(
    db: Session, *, raw_token: str
) -> tuple[Device, Workspace, DeviceToken] | None:
    if not raw_token:
        return None

    now = utcnow()
    token = db.scalar(
        select(DeviceToken)
        .where(DeviceToken.token_hash == token_hash(raw_token))
        .where(DeviceToken.revoked_at.is_(None))
    )
    if token is None:
        return None

    device = db.get(Device, token.device_id)
    if device is None or device.revoked_at is not None:
        return None

    workspace = db.get(Workspace, device.workspace_id)
    if workspace is None:
        return None

    last_used = ensure_utc(token.last_used_at)
    if last_used is None or (now - last_used) > timedelta(seconds=60):
        token.last_used_at = now
        db.commit()

    return device, workspace, token


def list_devices(db: Session, *, workspace: Workspace) -> list[Device]:
    return list(
        db.scalars(
            select(Device)
            .where(Device.workspace_id == workspace.id)
            .where(Device.revoked_at.is_(None))
            .order_by(Device.last_seen_at.desc())
        )
    )


def get_device(
    db: Session, *, workspace: Workspace, device_id: UUID, include_revoked: bool = False
) -> Device:
    query = select(Device).where(Device.id == device_id).where(Device.workspace_id == workspace.id)
    if not include_revoked:
        query = query.where(Device.revoked_at.is_(None))
    device = db.scalar(query)
    if device is None:
        raise NotFoundError("Device not found.")
    return device


def update_device(db: Session, *, device: Device, payload: DeviceUpdate) -> Device:
    changed = False
    fields_set = payload.model_fields_set

    if "name" in fields_set and payload.name is not None:
        cleaned = payload.name.strip()
        if cleaned and cleaned != device.name:
            device.name = cleaned[:120]
            changed = True

    if (
        "polling_interval_minutes" in fields_set
        and payload.polling_interval_minutes is not None
        and payload.polling_interval_minutes != device.polling_interval_minutes
    ):
        device.polling_interval_minutes = payload.polling_interval_minutes
        changed = True

    if (
        "preferred_sim_subscription_id" in fields_set
        and payload.preferred_sim_subscription_id != device.preferred_sim_subscription_id
    ):
        device.preferred_sim_subscription_id = payload.preferred_sim_subscription_id
        changed = True

    if changed:
        device.config_version += 1
        db.commit()
        db.refresh(device)
    return device


def revoke_device(db: Session, *, device: Device) -> None:
    now = utcnow()
    device.revoked_at = now
    db.execute(
        update(DeviceToken)
        .where(DeviceToken.device_id == device.id)
        .where(DeviceToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    db.commit()


def apply_heartbeat(db: Session, *, device: Device, payload: DeviceHeartbeat) -> Device:
    now = utcnow()
    device.last_seen_at = now
    device.is_online = payload.is_online if payload.is_online is not None else True
    device.service_running = payload.service_running
    if payload.app_version:
        device.app_version = payload.app_version
    if payload.phone_number:
        device.phone_number = payload.phone_number
    if payload.battery_level is not None:
        device.battery_level = payload.battery_level
    if payload.network_type:
        device.network_type = payload.network_type
    if payload.permissions is not None:
        device.permissions = payload.permissions
    if payload.sims is not None:
        device.sims = [sim.model_dump(by_alias=True) for sim in payload.sims] or None
    if "selected_sim_subscription_id" in payload.model_fields_set:
        device.selected_sim_subscription_id = payload.selected_sim_subscription_id
    if payload.device_info is not None:
        device.device_info = payload.device_info
    if payload.last_poll_at is not None:
        device.last_poll_at = from_millis(payload.last_poll_at)
    db.commit()
    db.refresh(device)
    return device


def build_config(device: Device, workspace: Workspace) -> DeviceConfigOut:
    return DeviceConfigOut(
        device_id=device.id,
        workspace_id=workspace.id,
        workspace_name=workspace.name,
        device_name=device.name,
        polling_interval_minutes=device.polling_interval_minutes,
        foreground_poll_seconds=60,
        preferred_sim_subscription_id=device.preferred_sim_subscription_id,
        config_version=device.config_version,
        min_polling_interval_minutes=settings.min_polling_interval_minutes,
        max_polling_interval_minutes=settings.max_polling_interval_minutes,
        dashboard_url=settings.web_base_url.rstrip("/"),
        server_time=utcnow(),
    )


def serialize_device(device: Device) -> DeviceOut:
    last_seen = ensure_utc(device.last_seen_at)
    active = (
        device.revoked_at is None
        and last_seen is not None
        and last_seen >= utcnow() - active_device_window()
    )
    sims = [DeviceSim.model_validate(sim) for sim in (device.sims or [])]
    return DeviceOut(
        id=device.id,
        name=device.name,
        platform=device.platform,
        app_version=device.app_version,
        phone_number=device.phone_number,
        service_running=device.service_running,
        is_online=bool(device.is_online and active),
        active=active,
        battery_level=device.battery_level,
        network_type=device.network_type,
        permissions=device.permissions,
        sims=sims or None,
        selected_sim_subscription_id=device.selected_sim_subscription_id,
        preferred_sim_subscription_id=device.preferred_sim_subscription_id,
        polling_interval_minutes=device.polling_interval_minutes,
        config_version=device.config_version,
        last_seen_at=last_seen,
        last_poll_at=ensure_utc(device.last_poll_at),
        revoked_at=ensure_utc(device.revoked_at),
        created_at=device.created_at,
    )
