"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";
import { ApiError } from "@/lib/api";
import { formatPaise } from "@/lib/money";
import { getReturns, returnReasonLabel, returnStatusLabel } from "@/lib/returns";
import { loginHref } from "@/lib/safeRedirect";
import type { ReturnRequest } from "@/lib/types";

export default function AccountReturnsPage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [items, setItems] = useState<ReturnRequest[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!loading && !user) router.replace(loginHref("/account/returns"));
    if (!loading && user && !user.email_verified) router.replace("/verify-email?next=/account/returns");
  }, [loading, user, router]);

  useEffect(() => {
    if (!user?.email_verified) return;
    void getReturns()
      .then((response) => setItems(response.items))
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Returns could not be loaded."));
  }, [user]);

  if (loading || !user?.email_verified) {
    return <main><p className="text-sm text-charcoal-soft">Loading returns…</p></main>;
  }

  return (
    <main className="flex flex-col gap-6">
      <div>
        <p className="eyebrow">Returns</p>
        <h1 className="mt-2 font-serif text-4xl md:text-5xl">Returns</h1>
        <p className="mt-3 text-sm text-charcoal-soft">Request a return from a delivered order. Status updates come from store actions, not courier estimates.</p>
      </div>
      {error ? <Alert>{error}</Alert> : null}
      {items.length === 0 ? (
        <div className="panel py-12 text-center">
          <p className="font-serif text-3xl">No return requests</p>
          <p className="mt-3 text-sm text-charcoal-soft">Eligible delivered orders can be returned from the order page.</p>
        </div>
      ) : null}
      {items.map((item) => (
        <article key={item.id} className="panel">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <p className="font-serif text-2xl">{item.order_number}</p>
            <span className="border border-line px-2.5 py-1 text-[11px] tracking-[0.12em] uppercase">{returnStatusLabel(item.status)}</span>
          </div>
          <p className="mt-2 text-sm">{returnReasonLabel(item.reason)}</p>
          <p className="mt-1 text-sm text-charcoal-soft">Refund amount {formatPaise(item.refund_amount_paise)}</p>
          <ul className="mt-3 space-y-1 text-sm text-charcoal-soft">
            {item.items.map((line) => (
              <li key={line.order_item_id}>{line.product_name} · Qty {line.quantity}</li>
            ))}
          </ul>
          <ol className="mt-4 space-y-1 text-xs text-stone">
            {item.audit.map((event) => (
              <li key={`${item.id}-${event.created_at}-${event.action}`}>
                {event.action} · {new Date(event.created_at).toLocaleString()}
                {event.note ? ` · ${event.note}` : ""}
              </li>
            ))}
          </ol>
        </article>
      ))}
    </main>
  );
}
