from __future__ import annotations

from dataclasses import dataclass, field

import httpx

from app.core.config import get_settings


class EmailDeliveryError(Exception):
    """Raised when a transactional email cannot be delivered."""


class EmailNotConfiguredError(EmailDeliveryError):
    """Raised when Resend credentials are missing."""


@dataclass
class OutboundEmail:
    to: str
    subject: str
    text: str
    html: str


@dataclass
class MemoryEmailSender:
    messages: list[OutboundEmail] = field(default_factory=list)

    def send(self, message: OutboundEmail) -> None:
        self.messages.append(message)

    @property
    def last_message(self) -> OutboundEmail | None:
        return self.messages[-1] if self.messages else None


class ResendEmailSender:
    def send(self, message: OutboundEmail) -> None:
        settings = get_settings()
        if not settings.email_delivery_configured:
            raise EmailNotConfiguredError(
                "Email delivery is not configured. Set RESEND_API_KEY and RESEND_FROM_EMAIL."
            )

        try:
            response = httpx.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {settings.resend_api_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "UrbanCart/0.1",
                },
                json={
                    "from": settings.resend_from_email,
                    "to": [message.to],
                    "subject": message.subject,
                    "text": message.text,
                    "html": message.html,
                },
                timeout=15.0,
            )
        except httpx.HTTPError as exc:
            raise EmailDeliveryError("Unable to reach the email provider.") from exc

        if response.status_code >= 400:
            detail = "The email provider rejected the message."
            try:
                payload = response.json()
            except ValueError:
                payload = None
            if isinstance(payload, dict):
                message = payload.get("message") or payload.get("name")
                if isinstance(message, str) and message.strip():
                    detail = f"The email provider rejected the message: {message.strip()[:180]}"
            raise EmailDeliveryError(detail)


_override_sender: MemoryEmailSender | ResendEmailSender | None = None


def set_email_sender(sender: MemoryEmailSender | ResendEmailSender | None) -> None:
    global _override_sender
    _override_sender = sender


def get_email_sender() -> MemoryEmailSender | ResendEmailSender:
    if _override_sender is not None:
        return _override_sender
    return ResendEmailSender()


def send_email(*, to: str, subject: str, text: str, html: str) -> None:
    get_email_sender().send(OutboundEmail(to=to, subject=subject, text=text, html=html))
