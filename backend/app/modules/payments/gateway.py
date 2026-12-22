from __future__ import annotations

from typing import Any, Protocol

import razorpay
from fastapi import HTTPException, status
from razorpay.errors import SignatureVerificationError

from app.common.errors import error_body
from app.core.config import Settings, get_settings


class RazorpayGateway(Protocol):
    def create_order(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def fetch_payment(self, payment_id: str) -> dict[str, Any]: ...

    def capture_payment(self, payment_id: str, amount_paise: int, currency: str) -> dict[str, Any]: ...

    def fetch_order_payments(self, razorpay_order_id: str) -> list[dict[str, Any]]: ...

    def refund_payment(self, payment_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...

    def fetch_refund(self, refund_id: str) -> dict[str, Any]: ...

    def verify_payment_signature(self, order_id: str, payment_id: str, signature: str) -> None: ...

    def verify_webhook_signature(self, body: str, signature: str, secret: str) -> None: ...


_gateway: RazorpayGateway | None = None


def set_gateway(gateway: RazorpayGateway | None) -> None:
    global _gateway
    _gateway = gateway


def _http_error(status_code: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=error_body(code, message))


def razorpay_ready(settings: Settings | None = None) -> bool:
    current = settings or get_settings()
    return bool(getattr(current, "razorpay_payments_ready", False))


def require_razorpay_ready() -> Settings:
    settings = get_settings()
    if settings.razorpay_mode not in {"test", "live"}:
        raise _http_error(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "PAYMENTS_NOT_CONFIGURED",
            "RAZORPAY_MODE must be test or live.",
        )
    if settings.razorpay_mode == "live" and not settings.razorpay_live_keys:
        raise _http_error(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "PAYMENTS_LIVE_MODE_BLOCKED",
            "Live payments stay disabled until RAZORPAY_MODE=live and live keys are configured.",
        )
    if settings.razorpay_mode == "test" and settings.razorpay_key_id.startswith("rzp_live_"):
        raise _http_error(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "PAYMENTS_MODE_MISMATCH",
            "Live Razorpay keys cannot be used while RAZORPAY_MODE=test.",
        )
    if not settings.razorpay_api_configured:
        raise _http_error(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "PAYMENTS_NOT_CONFIGURED",
            "Razorpay Test Mode credentials are not configured.",
        )
    return settings


class LiveRazorpayGateway:
    def __init__(self) -> None:
        settings = require_razorpay_ready()
        self._client = razorpay.Client(auth=(settings.razorpay_key_id, settings.razorpay_key_secret))

    def create_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return self._client.order.create(payload)
        except Exception as exc:  # noqa: BLE001
            raise _http_error(status.HTTP_502_BAD_GATEWAY, "RAZORPAY_UNAVAILABLE", "Razorpay could not create a payment order.") from exc

    def fetch_payment(self, payment_id: str) -> dict[str, Any]:
        try:
            return self._client.payment.fetch(payment_id)
        except Exception as exc:  # noqa: BLE001
            raise _http_error(status.HTTP_502_BAD_GATEWAY, "RAZORPAY_UNAVAILABLE", "Razorpay could not confirm the payment.") from exc

    def capture_payment(self, payment_id: str, amount_paise: int, currency: str) -> dict[str, Any]:
        try:
            return self._client.payment.capture(payment_id, {"amount": amount_paise, "currency": currency})
        except Exception as exc:  # noqa: BLE001
            raise _http_error(status.HTTP_502_BAD_GATEWAY, "RAZORPAY_UNAVAILABLE", "Razorpay could not capture the payment.") from exc

    def fetch_order_payments(self, razorpay_order_id: str) -> list[dict[str, Any]]:
        try:
            response = self._client.order.payments(razorpay_order_id)
        except Exception as exc:  # noqa: BLE001
            raise _http_error(status.HTTP_502_BAD_GATEWAY, "RAZORPAY_UNAVAILABLE", "Razorpay could not list payments for this order.") from exc
        return list(response.get("items") or [])

    def refund_payment(self, payment_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return self._client.payment.refund(payment_id, payload)
        except Exception as exc:  # noqa: BLE001
            raise _http_error(status.HTTP_502_BAD_GATEWAY, "RAZORPAY_UNAVAILABLE", "Razorpay could not create the refund.") from exc

    def fetch_refund(self, refund_id: str) -> dict[str, Any]:
        try:
            return self._client.refund.fetch(refund_id)
        except Exception as exc:  # noqa: BLE001
            raise _http_error(status.HTTP_502_BAD_GATEWAY, "RAZORPAY_UNAVAILABLE", "Razorpay could not fetch the refund.") from exc

    def verify_payment_signature(self, order_id: str, payment_id: str, signature: str) -> None:
        try:
            self._client.utility.verify_payment_signature(
                {
                    "razorpay_order_id": order_id,
                    "razorpay_payment_id": payment_id,
                    "razorpay_signature": signature,
                }
            )
        except SignatureVerificationError as exc:
            raise _http_error(
                status.HTTP_400_BAD_REQUEST,
                "PAYMENT_SIGNATURE_INVALID",
                "The payment signature is invalid.",
            ) from exc

    def verify_webhook_signature(self, body: str, signature: str, secret: str) -> None:
        try:
            self._client.utility.verify_webhook_signature(body, signature, secret)
        except SignatureVerificationError as exc:
            raise _http_error(
                status.HTTP_400_BAD_REQUEST,
                "WEBHOOK_SIGNATURE_INVALID",
                "The webhook signature is invalid.",
            ) from exc


def get_gateway() -> RazorpayGateway:
    if _gateway is not None:
        return _gateway
    return LiveRazorpayGateway()
