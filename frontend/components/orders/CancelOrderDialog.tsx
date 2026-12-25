"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { Button } from "@/components/ui";
import { formatPaise } from "@/lib/money";
import { cancelReasonLabel } from "@/lib/orders";
import type { OrderDetail } from "@/lib/types";

const REASONS = ["changed_mind", "ordered_by_mistake", "found_better_price", "delivery_too_slow", "other"] as const;

export function CancelOrderDialog({
  order,
  submitting,
  error,
  onKeep,
  onConfirm,
}: {
  order: OrderDetail;
  submitting: boolean;
  error: string | null;
  onKeep: () => void;
  onConfirm: (payload: { reason: string; comments?: string }) => void;
}) {
  const [reason, setReason] = useState("");
  const [comments, setComments] = useState("");
  const commentsRequired = reason === "other";
  const canSubmit = Boolean(reason) && (!commentsRequired || comments.trim().length > 0) && !submitting;

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape" && !submitting) onKeep();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onKeep, submitting]);

  const refundCopy = useMemo(() => {
    if (order.cancel_refund_required) {
      return `A refund of ${formatPaise(order.cancel_refund_amount_paise)} will be requested from Razorpay. The order page will show Refund Initiated, Processing, Refunded or Failed only after the payment provider status is verified.`;
    }
    if (order.payment_status === "paid" || order.payment.status === "captured") {
      return "This payment cannot be refunded through Razorpay. Cancelling restores stock and does not claim that money has been returned.";
    }
    return "No payment has been captured. Cancelling releases the reserved items, and you will not be charged.";
  }, [order]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSubmit) return;
    onConfirm({
      reason,
      comments: comments.trim() || undefined,
    });
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-charcoal/40 px-4" role="dialog" aria-modal="true" aria-labelledby="cancel-order-title">
      <form className="w-full max-w-lg border border-line bg-ivory p-6 shadow-lg" onSubmit={handleSubmit}>
        <p className="text-xs tracking-[0.2em] text-stone uppercase">Cancel order</p>
        <h2 id="cancel-order-title" className="mt-2 font-serif text-3xl text-charcoal">
          Confirm cancellation
        </h2>
        <p className="mt-3 text-sm leading-6 text-charcoal-soft">
          Order {order.order_number} will be cancelled only after you confirm. This cannot be undone from your account.
        </p>
        <div className="mt-4 border border-line bg-paper p-4 text-sm text-charcoal-soft">
          <p className="font-medium text-charcoal">Refund information</p>
          <p className="mt-2 leading-6">{refundCopy}</p>
        </div>
        <fieldset className="mt-5 space-y-2">
          <legend className="text-sm font-medium text-charcoal">Reason for cancellation</legend>
          {REASONS.map((value) => (
            <label key={value} className="flex items-center gap-2 text-sm text-charcoal-soft">
              <input
                type="radio"
                name="cancellation-reason"
                value={value}
                checked={reason === value}
                disabled={submitting}
                onChange={() => setReason(value)}
              />
              {cancelReasonLabel(value)}
            </label>
          ))}
        </fieldset>
        <label className="mt-4 flex flex-col gap-2 text-sm font-medium text-charcoal-soft">
          Comments {commentsRequired ? "(required)" : "(optional)"}
          <textarea
            className="min-h-24 border border-line bg-paper px-3 py-2 text-base text-charcoal outline-none ring-gold/40 focus:ring-2"
            maxLength={300}
            value={comments}
            disabled={submitting}
            onChange={(event) => setComments(event.target.value)}
          />
        </label>
        {error ? <p className="mt-3 border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}
        <div className="mt-6 flex flex-wrap justify-end gap-3">
          <Button type="button" variant="secondary" disabled={submitting} onClick={onKeep}>
            Keep order
          </Button>
          <Button type="submit" disabled={!canSubmit}>
            {submitting ? "Cancelling…" : "Confirm cancellation"}
          </Button>
        </div>
      </form>
    </div>
  );
}
