from __future__ import annotations

import hashlib
import hmac
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, status

from app.common.errors import error_body
from razorpay.errors import SignatureVerificationError


class FakeRazorpayGateway:
    def __init__(self, *, key_secret: str = "test_razorpay_secret", webhook_secret: str = "test_webhook_secret") -> None:
        self.key_secret = key_secret
        self.webhook_secret = webhook_secret
        self.orders: dict[str, dict[str, Any]] = {}
        self.payments: dict[str, dict[str, Any]] = {}
        self.refunds: dict[str, dict[str, Any]] = {}
        self.created_amounts: list[int] = []
        self.refund_status = "processed"
        self.fail_refunds = False

    def create_order(self, payload: dict[str, Any]) -> dict[str, Any]:
        order_id = f"order_{uuid4().hex[:14]}"
        amount = int(payload["amount"])
        self.created_amounts.append(amount)
        record = {
            "id": order_id,
            "amount": amount,
            "currency": payload.get("currency", "INR"),
            "receipt": payload.get("receipt"),
            "status": "created",
            "notes": payload.get("notes") or {},
        }
        self.orders[order_id] = record
        return record

    def add_payment(
        self,
        *,
        order_id: str,
        amount: int,
        status_value: str = "captured",
        currency: str = "INR",
        method: str = "upi",
        payment_id: str | None = None,
    ) -> dict[str, Any]:
        payment_id = payment_id or f"pay_{uuid4().hex[:14]}"
        record = {
            "id": payment_id,
            "order_id": order_id,
            "amount": amount,
            "currency": currency,
            "status": status_value,
            "captured": status_value == "captured",
            "method": method,
            "amount_refunded": 0,
        }
        self.payments[payment_id] = record
        if order_id in self.orders and status_value == "captured":
            self.orders[order_id]["status"] = "paid"
        return record

    def sign_payment(self, order_id: str, payment_id: str) -> str:
        message = f"{order_id}|{payment_id}".encode()
        return hmac.new(self.key_secret.encode(), message, hashlib.sha256).hexdigest()

    def sign_webhook(self, body: bytes) -> str:
        return hmac.new(self.webhook_secret.encode(), body, hashlib.sha256).hexdigest()

    def fetch_payment(self, payment_id: str) -> dict[str, Any]:
        if payment_id not in self.payments:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=error_body("RAZORPAY_UNAVAILABLE", "missing"))
        return dict(self.payments[payment_id])

    def capture_payment(self, payment_id: str, amount_paise: int, currency: str) -> dict[str, Any]:
        payment = self.payments[payment_id]
        if int(payment["amount"]) != amount_paise or payment["currency"] != currency:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error_body("PAYMENT_AMOUNT_MISMATCH", "amount"))
        payment["status"] = "captured"
        payment["captured"] = True
        return dict(payment)

    def fetch_order_payments(self, razorpay_order_id: str) -> list[dict[str, Any]]:
        return [dict(item) for item in self.payments.values() if item["order_id"] == razorpay_order_id]

    def refund_payment(self, payment_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        if self.fail_refunds:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=error_body("RAZORPAY_UNAVAILABLE", "Razorpay could not create the refund."),
            )
        payment = self.payments[payment_id]
        amount = int(payload["amount"])
        refund_id = f"rfnd_{uuid4().hex[:14]}"
        record = {
            "id": refund_id,
            "payment_id": payment_id,
            "amount": amount,
            "currency": "INR",
            "status": self.refund_status,
        }
        self.refunds[refund_id] = record
        if self.refund_status == "processed":
            payment["amount_refunded"] = int(payment.get("amount_refunded") or 0) + amount
        return record

    def fetch_refund(self, refund_id: str) -> dict[str, Any]:
        return dict(self.refunds[refund_id])

    def verify_payment_signature(self, order_id: str, payment_id: str, signature: str) -> None:
        expected = self.sign_payment(order_id, payment_id)
        if not hmac.compare_digest(expected, signature):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_body("PAYMENT_SIGNATURE_INVALID", "The payment signature is invalid."),
            )

    def verify_webhook_signature(self, body: str, signature: str, secret: str) -> None:
        expected = hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()
        if secret != self.webhook_secret or not hmac.compare_digest(expected, signature):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_body("WEBHOOK_SIGNATURE_INVALID", "The webhook signature is invalid."),
            )


# Imported so tests fail fast if the SDK error type disappears.
_ = SignatureVerificationError
