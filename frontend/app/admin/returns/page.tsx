"use client";

import { useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { getAdminReturns, updateAdminReturn } from "@/lib/admin";
import { formatPaise } from "@/lib/money";
import { paymentMethodLabel } from "@/lib/orders";
import { returnReasonLabel, returnStatusLabel } from "@/lib/returns";
import type { ReturnRequest } from "@/lib/types";

export default function AdminReturnsPage() {
  const [items, setItems] = useState<ReturnRequest[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState("");

  function reload() {
    void getAdminReturns()
      .then((response) => setItems(response.items))
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Returns could not be loaded."));
  }

  useEffect(() => {
    reload();
  }, []);

  async function act(id: string, action: string) {
    setError(null);
    try {
      await updateAdminReturn(id, action, note || undefined);
      setNote("");
      reload();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The return could not be updated.");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-4xl">Returns</h1>
        <p className="mt-2 text-sm text-charcoal-soft">Approve, reject, inspect and complete returns. Cash on Delivery refunds stay local and never call Razorpay.</p>
      </div>
      {error ? <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}
      <label className="block text-sm">
        Admin note
        <input className="mt-1 w-full max-w-xl border border-line bg-paper px-3 py-2" value={note} onChange={(event) => setNote(event.target.value)} />
      </label>
      {items.length === 0 ? <p className="border border-line bg-paper px-4 py-8 text-sm text-stone">No return requests have been submitted.</p> : null}
      {items.map((item) => (
        <article key={item.id} className="border border-line bg-paper p-5">
          <p className="font-serif text-2xl">{item.order_number}</p>
          <p className="mt-2 text-sm">
            {item.customer_name} · {item.customer_email} · {paymentMethodLabel(item.payment_method)}
          </p>
          <p className="mt-1 text-sm capitalize">{returnStatusLabel(item.status)} · {returnReasonLabel(item.reason)} · {formatPaise(item.refund_amount_paise)}</p>
          <ol className="mt-3 space-y-1 text-xs text-stone">
            {item.audit.map((event) => (
              <li key={`${item.id}-${event.created_at}-${event.action}`}>{event.action} · {new Date(event.created_at).toLocaleString()}{event.note ? ` · ${event.note}` : ""}</li>
            ))}
          </ol>
          <div className="mt-4 flex flex-wrap gap-2">
            {item.status === "requested" ? <button type="button" className="border border-charcoal px-3 py-1.5 text-sm" onClick={() => void act(item.id, "approve")}>Approve</button> : null}
            {["requested", "approved", "inspecting"].includes(item.status) ? <button type="button" className="border border-charcoal px-3 py-1.5 text-sm" onClick={() => void act(item.id, "reject")}>Reject</button> : null}
            {item.status === "approved" ? <button type="button" className="border border-charcoal px-3 py-1.5 text-sm" onClick={() => void act(item.id, "inspect")}>Start inspection</button> : null}
            {item.status === "inspecting" ? <button type="button" className="border border-charcoal px-3 py-1.5 text-sm" onClick={() => void act(item.id, "complete")}>Complete and refund</button> : null}
          </div>
        </article>
      ))}
    </div>
  );
}
