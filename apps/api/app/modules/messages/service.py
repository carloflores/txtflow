from __future__ import annotations

import hashlib
import re
from datetime import timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import case, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import BadRequestError, ConflictError, NotFoundError, TooManyRequestsError
from app.core.time import ensure_utc, from_millis, utcnow
from app.modules.devices.models import Device
from app.modules.messages.models import Message
from app.modules.messages.schemas import (
    ContactDirectoryEntryOut,
    DeviceMessageOut,
    InboundMessageCreate,
    MessageOut,
    MessageStatusUpdate,
    MessageThreadOut,
    ThreadLastMessageOut,
)
from app.modules.messages.templates import render_sms_template
from app.modules.plugins.contacts import contact_directory, contact_index, phone_match_key
from app.modules.workspaces.models import Workspace

RETRYABLE_FAILURES = {"no_service", "radio_off", "null_pdu"}
TERMINAL_FAILURES = {"send_error", "generic_failure", "app_restarted", "unknown"}
LEASE_EXPIRED = "lease_expired"
PHONE_ALLOWED = re.compile(r"[^\d+]")


def normalize_phone_number(value: str) -> str:
    cleaned = value.strip()
    candidate = PHONE_ALLOWED.sub("", cleaned)
    if candidate.count("+") > 1:
        candidate = candidate.replace("+", "")
    digits = re.sub(r"\D", "", candidate)
    if len(digits) < 7 or len(digits) > 15:
        raise BadRequestError("Enter a valid phone number.")
    prefix = "+" if candidate.startswith("+") else ""
    return f"{prefix}{digits}"


def _clean_body(body: str) -> str:
    cleaned = body.strip()
    if not cleaned:
        raise BadRequestError("Message body is required.")
    return cleaned


def _resolve_device(db: Session, *, workspace: Workspace, device_id: UUID | None) -> Device | None:
    if device_id is None:
        return None
    device = db.scalar(
        select(Device)
        .where(Device.id == device_id)
        .where(Device.workspace_id == workspace.id)
        .where(Device.revoked_at.is_(None))
    )
    if device is None:
        raise NotFoundError("Device not found.")
    return device


def get_message(db: Session, *, workspace: Workspace, message_id: UUID) -> Message:
    message = db.scalar(
        select(Message).where(Message.id == message_id).where(Message.workspace_id == workspace.id)
    )
    if message is None:
        raise NotFoundError("Message not found.")
    return message


def get_message_by_client_id(
    db: Session, *, workspace: Workspace, client_message_id: str
) -> Message | None:
    return db.scalar(
        select(Message)
        .where(Message.workspace_id == workspace.id)
        .where(Message.client_message_id == client_message_id)
    )


def _pending_count(db: Session, *, workspace: Workspace) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(Message)
            .where(Message.workspace_id == workspace.id)
            .where(Message.direction == "outbound")
            .where(Message.status.in_(["queued", "fetched"]))
        )
        or 0
    )


def create_outbound_message(
    db: Session,
    *,
    workspace: Workspace,
    phone_number: str,
    body: str,
    device_id: UUID | None = None,
    client_message_id: str | None = None,
    metadata: dict[str, Any] | None = None,
    source: str = "web",
) -> tuple[Message, bool]:
    if client_message_id:
        existing = get_message_by_client_id(
            db, workspace=workspace, client_message_id=client_message_id
        )
        if existing is not None:
            return existing, False

    if _pending_count(db, workspace=workspace) >= settings.pending_message_limit:
        raise TooManyRequestsError("The message queue is full. Try again later.")

    normalized_phone = normalize_phone_number(phone_number)
    contact = contact_index(db, workspace=workspace).get(phone_match_key(normalized_phone))
    rendered_body = render_sms_template(
        body,
        workspace=workspace,
        contact=contact,
        metadata=metadata,
    )
    cleaned_body = _clean_body(rendered_body)
    device = _resolve_device(db, workspace=workspace, device_id=device_id)
    now = utcnow()
    payload = dict(metadata or {})
    payload["source"] = source
    message = Message(
        workspace_id=workspace.id,
        device_id=device.id if device else None,
        direction="outbound",
        status="queued",
        phone_number=normalized_phone,
        body=cleaned_body,
        attempts=0,
        occurred_at=now,
        queued_at=now,
        client_message_id=client_message_id,
        payload=payload,
    )
    db.add(message)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if client_message_id:
            existing = get_message_by_client_id(
                db, workspace=workspace, client_message_id=client_message_id
            )
            if existing is not None:
                return existing, False
        raise
    db.refresh(message)
    return message, True


def list_messages(
    db: Session,
    *,
    workspace: Workspace,
    direction: str | None = None,
    status: str | None = None,
    limit: int = 50,
) -> list[Message]:
    reap_expired_leases(db, workspace_id=workspace.id)
    query = select(Message).where(Message.workspace_id == workspace.id)
    if direction:
        query = query.where(Message.direction == direction)
    if status:
        query = query.where(Message.status == status)
    query = query.order_by(Message.created_at.desc()).limit(min(max(limit, 1), 100))
    return list(db.scalars(query))


def list_threads(
    db: Session,
    *,
    workspace: Workspace,
    limit: int = 100,
) -> list[MessageThreadOut]:
    reap_expired_leases(db, workspace_id=workspace.id)
    ranked = (
        select(
            Message.id.label("id"),
            Message.phone_number.label("phone_number"),
            Message.direction.label("direction"),
            Message.status.label("status"),
            Message.body.label("body"),
            Message.occurred_at.label("occurred_at"),
            Message.created_at.label("created_at"),
            func.count().over(partition_by=Message.phone_number).label("message_count"),
            func.row_number()
            .over(
                partition_by=Message.phone_number,
                order_by=(Message.occurred_at.desc(), Message.created_at.desc()),
            )
            .label("row_number"),
            func.max(case((Message.direction == "inbound", Message.occurred_at), else_=None))
            .over(partition_by=Message.phone_number)
            .label("last_inbound_at"),
            func.max(case((Message.direction == "outbound", Message.occurred_at), else_=None))
            .over(partition_by=Message.phone_number)
            .label("last_outbound_at"),
        )
        .where(Message.workspace_id == workspace.id)
        .subquery()
    )
    rows = db.execute(
        select(ranked)
        .where(ranked.c.row_number == 1)
        .order_by(ranked.c.occurred_at.desc(), ranked.c.created_at.desc())
        .limit(max(1, min(limit, 200)))
    ).all()

    directory = contact_index(db, workspace=workspace)
    threads: list[MessageThreadOut] = []
    for row in rows:
        contact = directory.get(phone_match_key(row.phone_number))
        occurred_at = ensure_utc(row.occurred_at) or row.occurred_at
        threads.append(
            MessageThreadOut(
                phone_number=row.phone_number,
                contact_id=contact.id if contact else None,
                contact_name=contact.name if contact else None,
                message_count=int(row.message_count or 0),
                last_inbound_at=ensure_utc(row.last_inbound_at),
                last_outbound_at=ensure_utc(row.last_outbound_at),
                last_message=ThreadLastMessageOut(
                    id=row.id,
                    direction=row.direction,
                    status=row.status,
                    body=row.body,
                    occurred_at=occurred_at,
                ),
            )
        )
    return threads


def list_thread_messages(
    db: Session,
    *,
    workspace: Workspace,
    phone_number: str,
    limit: int = 200,
) -> list[Message]:
    reap_expired_leases(db, workspace_id=workspace.id)
    normalized = normalize_phone_number(phone_number)
    query = (
        select(Message)
        .where(Message.workspace_id == workspace.id)
        .where(Message.phone_number == normalized)
        .order_by(Message.occurred_at.desc(), Message.created_at.desc())
        .limit(max(1, min(limit, 500)))
    )
    return list(reversed(list(db.scalars(query))))


def message_contact_directory(
    db: Session,
    *,
    workspace: Workspace,
) -> list[ContactDirectoryEntryOut]:
    return [
        ContactDirectoryEntryOut(
            id=entry.id,
            name=entry.name,
            phone_number=entry.phone_number,
        )
        for entry in contact_directory(db, workspace=workspace)
    ]


def reap_expired_leases(db: Session, *, workspace_id: UUID | None = None) -> int:
    now = utcnow()
    query = (
        select(Message)
        .where(Message.direction == "outbound")
        .where(Message.status == "fetched")
        .where(Message.lease_expires_at.is_not(None))
        .where(Message.lease_expires_at < now)
        .with_for_update(skip_locked=True)
    )
    if workspace_id is not None:
        query = query.where(Message.workspace_id == workspace_id)
    expired = list(db.scalars(query.limit(200)))
    for message in expired:
        message.status = "failed"
        message.failure_code = LEASE_EXPIRED
        message.error_message = (
            "The gateway did not report a delivery result before the lease expired."
        )
        message.failed_at = now
        message.claimed_at = None
        message.lease_expires_at = None
        message.next_attempt_at = None
        message.updated_at = now
    if expired:
        db.commit()
    return len(expired)


def claim_messages(db: Session, *, device: Device, limit: int | None = None) -> list[Message]:
    reap_expired_leases(db, workspace_id=device.workspace_id)
    now = utcnow()
    device.last_seen_at = now
    device.last_poll_at = now
    device.is_online = True
    batch = min(limit or settings.message_batch_size, settings.message_batch_size)
    messages = list(
        db.scalars(
            select(Message)
            .where(Message.workspace_id == device.workspace_id)
            .where(Message.direction == "outbound")
            .where(Message.status == "queued")
            .where(Message.attempts < settings.max_delivery_attempts)
            .where(or_(Message.next_attempt_at.is_(None), Message.next_attempt_at <= now))
            .where(or_(Message.device_id.is_(None), Message.device_id == device.id))
            .order_by(Message.queued_at.asc(), Message.created_at.asc())
            .limit(batch)
            .with_for_update(skip_locked=True)
        )
    )
    for message in messages:
        message.status = "fetched"
        message.device_id = device.id
        message.claimed_at = now
        message.lease_expires_at = now + timedelta(seconds=settings.message_lease_seconds)
        message.next_attempt_at = None
        message.attempts += 1
        message.updated_at = now
    db.commit()
    return messages


def apply_message_status(
    db: Session,
    *,
    device: Device,
    message_id: UUID,
    payload: MessageStatusUpdate,
) -> Message:
    message = db.scalar(
        select(Message)
        .where(Message.id == message_id)
        .where(Message.workspace_id == device.workspace_id)
    )
    if message is None:
        raise NotFoundError("Message not found.")
    if message.direction != "outbound":
        raise ConflictError("Only outbound messages can be updated.")
    if message.device_id != device.id:
        raise ConflictError("This message is assigned to another device.")

    now = utcnow()
    new_status = payload.status
    if new_status == message.status:
        return message

    allowed = {
        "fetched": {"sent", "delivered", "failed"},
        "sent": {"delivered", "failed"},
    }
    if message.status == "failed" and message.failure_code == LEASE_EXPIRED:
        allowed["failed"] = {"sent", "delivered"}
    if new_status not in allowed.get(message.status, set()):
        raise ConflictError(f"Cannot change message status from {message.status} to {new_status}.")

    device.last_seen_at = now
    device.is_online = True

    if new_status == "sent":
        message.status = "sent"
        message.sent_at = message.sent_at or now
        message.failure_code = None
        message.error_message = None
        message.failed_at = None
        message.claimed_at = None
        message.lease_expires_at = None
        message.next_attempt_at = None
    elif new_status == "delivered":
        message.status = "delivered"
        message.sent_at = message.sent_at or now
        message.delivered_at = now
        message.failure_code = None
        message.error_message = None
        message.failed_at = None
        message.claimed_at = None
        message.lease_expires_at = None
        message.next_attempt_at = None
    elif new_status == "failed":
        failure_code = payload.failure_code or "send_error"
        message.failure_code = failure_code
        message.error_message = payload.error_message
        message.failed_at = now
        message.claimed_at = None
        message.lease_expires_at = None
        if failure_code in RETRYABLE_FAILURES and message.attempts < settings.max_delivery_attempts:
            message.status = "queued"
            message.next_attempt_at = now + timedelta(
                seconds=settings.retry_backoff_seconds * max(message.attempts, 1)
            )
        else:
            message.status = "failed"
            message.next_attempt_at = None

    message.updated_at = now
    db.commit()
    db.refresh(message)
    return message


def create_inbound_message(
    db: Session, *, device: Device, payload: InboundMessageCreate
) -> tuple[Message, bool]:
    address = payload.address or payload.phone_number
    if not address:
        raise BadRequestError("A sender address is required.")
    normalized_phone = normalize_phone_number(address)
    body = _clean_body(payload.body)
    occurred_at = from_millis(payload.timestamp or payload.date) or utcnow()
    external_id = (payload.external_id or "").strip()
    key_source = (
        f"{device.id}:{external_id}"
        if external_id
        else f"{device.id}:{normalized_phone}:{int(occurred_at.timestamp() * 1000)}:{body}"
    )
    inbound_key = hashlib.sha256(key_source.encode("utf-8")).hexdigest()

    existing = db.scalar(
        select(Message)
        .where(Message.workspace_id == device.workspace_id)
        .where(Message.inbound_key == inbound_key)
    )
    if existing is not None:
        return existing, False

    device.last_seen_at = utcnow()
    device.is_online = True
    metadata = dict(payload.metadata or {})
    if external_id:
        metadata["externalId"] = external_id
    message = Message(
        workspace_id=device.workspace_id,
        device_id=device.id,
        direction="inbound",
        status="received",
        phone_number=normalized_phone,
        body=body,
        occurred_at=occurred_at,
        inbound_key=inbound_key,
        payload=metadata or None,
    )
    db.add(message)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(Message)
            .where(Message.workspace_id == device.workspace_id)
            .where(Message.inbound_key == inbound_key)
        )
        if existing is not None:
            return existing, False
        raise
    db.refresh(message)
    return message, True


def retry_message(db: Session, *, message: Message) -> Message:
    if message.status != "failed":
        raise BadRequestError("Only failed messages can be retried.")
    device = db.get(Device, message.device_id) if message.device_id else None
    device_id = message.device_id if device is not None and device.revoked_at is None else None
    now = utcnow()
    retry = Message(
        workspace_id=message.workspace_id,
        device_id=device_id,
        direction="outbound",
        status="queued",
        phone_number=message.phone_number,
        body=message.body,
        occurred_at=now,
        queued_at=now,
        retry_of_id=message.id,
        payload={"source": "manual-retry", "retryOfId": str(message.id)},
    )
    db.add(retry)
    db.commit()
    db.refresh(retry)
    return retry


def serialize_message(message: Message) -> MessageOut:
    device = message.device
    return MessageOut(
        id=message.id,
        direction=message.direction,
        status=message.status,
        phone_number=message.phone_number,
        body=message.body,
        device_id=message.device_id,
        device_name=device.name if device else None,
        failure_code=message.failure_code,
        error_message=message.error_message,
        attempts=message.attempts,
        occurred_at=message.occurred_at,
        queued_at=ensure_utc(message.queued_at),
        sent_at=ensure_utc(message.sent_at),
        delivered_at=ensure_utc(message.delivered_at),
        failed_at=ensure_utc(message.failed_at),
        created_at=message.created_at,
        updated_at=message.updated_at,
        retry_of_id=message.retry_of_id,
        metadata=message.payload,
    )


def device_message_out(message: Message) -> DeviceMessageOut:
    return DeviceMessageOut(
        id=message.id,
        address=message.phone_number,
        body=message.body,
        attempt=message.attempts,
    )
