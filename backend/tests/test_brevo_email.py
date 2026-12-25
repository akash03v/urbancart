from __future__ import annotations

import httpx
import pytest

from app.core.config import get_settings
from app.core.email import (
    BREVO_SEND_URL,
    BrevoEmailSender,
    EmailDeliveryError,
    EmailNotConfiguredError,
    OutboundEmail,
)


MESSAGE = OutboundEmail(
    to="customer@example.com",
    subject="UrbanCart test",
    text="Plain body",
    html="<p>Plain body</p>",
)


class FakeResponse:
    def __init__(self, status_code: int, payload: object | None = None, *, invalid_json: bool = False) -> None:
        self.status_code = status_code
        self._payload = payload
        self._invalid_json = invalid_json

    def json(self) -> object:
        if self._invalid_json:
            raise ValueError("invalid json")
        return self._payload


def _configure_brevo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BREVO_API_KEY", "test-brevo-key")
    monkeypatch.setenv("BREVO_SENDER_EMAIL", "sender@example.com")
    monkeypatch.setenv("BREVO_SENDER_NAME", "UrbanCart")
    get_settings.cache_clear()


def test_brevo_send_posts_transactional_email(monkeypatch: pytest.MonkeyPatch) -> None:
    _configure_brevo(monkeypatch)
    captured: dict[str, object] = {}

    def fake_post(url: str, **kwargs):
        captured["url"] = url
        captured["headers"] = kwargs["headers"]
        captured["json"] = kwargs["json"]
        captured["timeout"] = kwargs["timeout"]
        return FakeResponse(201, {"messageId": "<msg@brevo>"})

    monkeypatch.setattr(httpx, "post", fake_post)
    BrevoEmailSender().send(MESSAGE)

    assert captured["url"] == BREVO_SEND_URL
    headers = captured["headers"]
    assert isinstance(headers, dict)
    assert headers["api-key"] == "test-brevo-key"
    assert "Authorization" not in headers
    body = captured["json"]
    assert isinstance(body, dict)
    assert body["sender"] == {"name": "UrbanCart", "email": "sender@example.com"}
    assert body["to"] == [{"email": "customer@example.com"}]
    assert body["htmlContent"] == "<p>Plain body</p>"
    assert body["textContent"] == "Plain body"
    assert captured["timeout"] == 15.0
    get_settings.cache_clear()


def test_brevo_send_requires_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BREVO_API_KEY", "")
    monkeypatch.setenv("BREVO_SENDER_EMAIL", "")
    get_settings.cache_clear()
    with pytest.raises(EmailNotConfiguredError):
        BrevoEmailSender().send(MESSAGE)
    get_settings.cache_clear()


@pytest.mark.parametrize(
    ("status_code", "payload", "expected"),
    [
        (401, {"message": "Key not found"}, "credentials"),
        (403, {"message": "Permission denied"}, "permission"),
        (429, {"message": "Too many requests"}, "rate limit"),
        (400, {"message": "Invalid sender"}, "Invalid sender"),
        (500, {"message": "upstream"}, "temporarily unavailable"),
    ],
)
def test_brevo_send_maps_provider_errors(
    monkeypatch: pytest.MonkeyPatch, status_code: int, payload: dict[str, str], expected: str
) -> None:
    _configure_brevo(monkeypatch)
    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: FakeResponse(status_code, payload))
    with pytest.raises(EmailDeliveryError, match=expected):
        BrevoEmailSender().send(MESSAGE)
    get_settings.cache_clear()


def test_brevo_send_rejects_success_without_message_id(monkeypatch: pytest.MonkeyPatch) -> None:
    _configure_brevo(monkeypatch)
    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: FakeResponse(201, {}))
    with pytest.raises(EmailDeliveryError, match="message id"):
        BrevoEmailSender().send(MESSAGE)
    get_settings.cache_clear()


def test_brevo_send_handles_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    _configure_brevo(monkeypatch)

    def boom(*args, **kwargs):
        raise httpx.TimeoutException("timed out")

    monkeypatch.setattr(httpx, "post", boom)
    with pytest.raises(EmailDeliveryError, match="timed out"):
        BrevoEmailSender().send(MESSAGE)
    get_settings.cache_clear()


def test_brevo_send_handles_network_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    _configure_brevo(monkeypatch)

    def boom(*args, **kwargs):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx, "post", boom)
    with pytest.raises(EmailDeliveryError, match="Unable to reach"):
        BrevoEmailSender().send(MESSAGE)
    get_settings.cache_clear()


def test_brevo_errors_do_not_include_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    _configure_brevo(monkeypatch)
    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: FakeResponse(401, {"message": "Key not found"}))
    with pytest.raises(EmailDeliveryError) as exc:
        BrevoEmailSender().send(MESSAGE)
    assert "test-brevo-key" not in str(exc.value)
    get_settings.cache_clear()
