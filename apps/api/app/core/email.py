from __future__ import annotations

from dataclasses import dataclass

from .config import settings


@dataclass(frozen=True)
class EmailMessage:
    to: str
    subject: str
    text: str


class EmailBackend:
    def send(self, message: EmailMessage) -> None:  # pragma: no cover - interface
        raise NotImplementedError


class ConsoleEmailBackend(EmailBackend):
    def send(self, message: EmailMessage) -> None:
        print("\n" + "=" * 72)
        print(f"EMAIL TO: {message.to}")
        print(f"SUBJECT:  {message.subject}")
        print("-" * 72)
        print(message.text)
        print("=" * 72 + "\n")


class MemoryEmailBackend(EmailBackend):
    def __init__(self) -> None:
        self.messages: list[EmailMessage] = []

    def send(self, message: EmailMessage) -> None:
        self.messages.append(message)

    def clear(self) -> None:
        self.messages.clear()


console_backend = ConsoleEmailBackend()
memory_backend = MemoryEmailBackend()


def get_email_backend() -> EmailBackend:
    if settings.email_backend == "memory":
        return memory_backend
    return console_backend


def send_email(message: EmailMessage) -> None:
    get_email_backend().send(message)


def outbox() -> list[EmailMessage]:
    return memory_backend.messages


def clear_outbox() -> None:
    memory_backend.clear()


def send_verification_email(*, to: str, name: str, raw_token: str) -> None:
    link = f"{settings.web_base_url.rstrip('/')}/verify-email?token={raw_token}"
    send_email(
        EmailMessage(
            to=to,
            subject="Verify your TxtFlow email",
            text=(
                f"Hi {name},\n\n"
                "Confirm your email address to finish setting up your TxtFlow workspace.\n\n"
                f"{link}\n\n"
                f"This link expires in {settings.verification_token_ttl_hours} hours.\n"
                "If you did not create a TxtFlow account, you can ignore this email."
            ),
        )
    )


def send_password_reset_email(*, to: str, name: str, raw_token: str) -> None:
    link = f"{settings.web_base_url.rstrip('/')}/reset-password?token={raw_token}"
    send_email(
        EmailMessage(
            to=to,
            subject="Reset your TxtFlow password",
            text=(
                f"Hi {name},\n\n"
                "Use the link below to choose a new password.\n\n"
                f"{link}\n\n"
                f"This link expires in {settings.password_reset_token_ttl_minutes} minutes.\n"
                "If you did not request a reset, no action is needed."
            ),
        )
    )
