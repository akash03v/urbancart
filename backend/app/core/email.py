from __future__ import annotations

from dataclasses import dataclass, field

import httpx

from app.core.config import get_settings

BREVO_SEND_URL = "https://api.brevo.com/v3/smtp/email"
BREVO_TIMEOUT_SECONDS = 15.0


class EmailDeliveryError(Exception):
    """Raised when a transactional email cannot be delivered."""


class EmailNotConfiguredError(EmailDeliveryError):
    """Raised when Brevo credentials are missing."""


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


def _provider_error_detail(status_code: int, payload: object) -> str:
    if status_code == 401:
        return "The email provider rejected the API credentials."
    if status_code == 403:
        return "The email provider denied permission to send this message."
    if status_code == 429:
        return "The email provider rate limit was exceeded."
    if status_code >= 500:
        return "The email provider is temporarily unavailable."

    detail = "The email provider rejected the message."
    if isinstance(payload, dict):
        message = payload.get("message") or payload.get("code")
        if isinstance(message, str) and message.strip():
            detail = f"The email provider rejected the message: {message.strip()[:180]}"
    return detail


class BrevoEmailSender:
    def send(self, message: OutboundEmail) -> None:
        settings = get_settings()
        if not settings.email_delivery_configured:
            raise EmailNotConfiguredError(
                "Email delivery is not configured. Set BREVO_API_KEY and BREVO_SENDER_EMAIL."
            )

        sender_name = settings.brevo_sender_name.strip() or "UrbanCart"
        try:
            response = httpx.post(
                BREVO_SEND_URL,
                headers={
                    "api-key": settings.brevo_api_key,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "User-Agent": "UrbanCart/0.1",
                },
                json={
                    "sender": {
                        "name": sender_name,
                        "email": settings.brevo_sender_email.strip(),
                    },
                    "to": [{"email": message.to}],
                    "subject": message.subject,
                    "htmlContent": message.html,
                    "textContent": message.text,
                },
                timeout=BREVO_TIMEOUT_SECONDS,
            )
        except httpx.TimeoutException as exc:
            raise EmailDeliveryError("The email provider request timed out.") from exc
        except httpx.HTTPError as exc:
            raise EmailDeliveryError("Unable to reach the email provider.") from exc

        payload: object
        try:
            payload = response.json()
        except ValueError:
            payload = None

        if response.status_code != 201:
            raise EmailDeliveryError(_provider_error_detail(response.status_code, payload))

        if not isinstance(payload, dict) or not str(payload.get("messageId") or "").strip():
            raise EmailDeliveryError("The email provider accepted the request without a message id.")


_override_sender: MemoryEmailSender | BrevoEmailSender | None = None


def set_email_sender(sender: MemoryEmailSender | BrevoEmailSender | None) -> None:
    global _override_sender
    _override_sender = sender


def get_email_sender() -> MemoryEmailSender | BrevoEmailSender:
    if _override_sender is not None:
        return _override_sender
    return BrevoEmailSender()


def send_email(*, to: str, subject: str, text: str, html: str) -> None:
    get_email_sender().send(OutboundEmail(to=to, subject=subject, text=text, html=html))
