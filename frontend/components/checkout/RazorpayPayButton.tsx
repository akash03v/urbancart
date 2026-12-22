"use client";

import { useState } from "react";
import { Button } from "@/components/ui";
import { ApiError, apiErrorMessage } from "@/lib/api";
import { recordPaymentFailure, retryOrderPayment, startOrderPayment, verifyOrderPayment } from "@/lib/orders";
import type { OrderDetail, PaymentStartResponse } from "@/lib/types";

type RazorpaySuccess = {
  razorpay_payment_id: string;
  razorpay_order_id: string;
  razorpay_signature: string;
};

type RazorpayCheckout = {
  open: () => void;
  on: (event: string, handler: (response: { error?: { description?: string; metadata?: { payment_id?: string; order_id?: string } } }) => void) => void;
};

declare global {
  interface Window {
    Razorpay?: new (options: Record<string, unknown>) => RazorpayCheckout;
  }
}

async function loadCheckoutScript(): Promise<void> {
  if (window.Razorpay) return;
  await new Promise<void>((resolve, reject) => {
    const existing = document.querySelector<HTMLScriptElement>("script[data-urbancart-razorpay]");
    if (existing) {
      existing.addEventListener("load", () => resolve());
      existing.addEventListener("error", () => reject(new Error("Razorpay checkout could not be loaded.")));
      return;
    }
    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.async = true;
    script.dataset.urbancartRazorpay = "true";
    script.onload = () => resolve();
    script.onerror = () => reject(new Error("Razorpay checkout could not be loaded."));
    document.body.appendChild(script);
  });
}

export function RazorpayPayButton({
  order,
  onPaid,
  onFailed,
}: {
  order: OrderDetail;
  onPaid: (order: OrderDetail) => void;
  onFailed: (message: string) => void;
}) {
  const [phase, setPhase] = useState<"idle" | "starting" | "checkout" | "verifying">("idle");

  async function openCheckout(retry: boolean) {
    setPhase("starting");
    onFailed("");
    try {
      const session: PaymentStartResponse = retry ? await retryOrderPayment(order.order_number) : await startOrderPayment(order.order_number);
      await loadCheckoutScript();
      if (!window.Razorpay) throw new Error("Razorpay checkout could not be loaded.");
      setPhase("checkout");
      const checkout = new window.Razorpay({
        key: session.razorpay_key_id,
        amount: session.amount_paise,
        currency: session.currency,
        name: session.name,
        description: session.description,
        order_id: session.razorpay_order_id,
        prefill: {
          name: session.prefill_name,
          email: session.prefill_email,
          contact: session.prefill_contact,
        },
        theme: { color: "#2c2a26" },
        handler: async (response: RazorpaySuccess) => {
          setPhase("verifying");
          try {
            const paid = await verifyOrderPayment({
              order_number: order.order_number,
              razorpay_order_id: response.razorpay_order_id,
              razorpay_payment_id: response.razorpay_payment_id,
              razorpay_signature: response.razorpay_signature,
            });
            onPaid(paid);
          } catch (err) {
            onFailed(apiErrorMessage(err, "The payment could not be verified."));
          } finally {
            setPhase("idle");
          }
        },
        modal: {
          ondismiss: () => setPhase("idle"),
        },
      });
      checkout.on("payment.failed", (response) => {
        const reason = response.error?.description ?? "The payment failed.";
        void recordPaymentFailure({
          order_number: order.order_number,
          razorpay_order_id: response.error?.metadata?.order_id ?? session.razorpay_order_id,
          razorpay_payment_id: response.error?.metadata?.payment_id,
          reason,
        }).catch(() => undefined);
        onFailed(reason);
        setPhase("idle");
      });
      checkout.open();
    } catch (err) {
      onFailed(err instanceof ApiError ? err.message : apiErrorMessage(err, "Payment could not be started."));
      setPhase("idle");
    }
  }

  const busy = phase !== "idle";
  const label =
    phase === "starting"
      ? "Preparing payment…"
      : phase === "checkout"
        ? "Waiting for Razorpay…"
        : phase === "verifying"
          ? "Verifying payment…"
          : order.payment.status === "failed"
            ? "Retry payment"
            : "Pay now";

  return (
    <Button disabled={busy} onClick={() => void openCheckout(order.payment.status === "failed" || order.can_retry_payment)}>
      {label}
    </Button>
  );
}
