"use client";

import Link from "next/link";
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
    return <main className="mx-auto w-full max-w-5xl px-4 py-16 md:px-8"><p className="text-sm text-charcoal-soft">Loading returns…</p></main>;
  }

  return (
    <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-6 px-4 py-12 md:px-8">
      <div>
        <Link href="/account" className="text-sm underline">Back to account</Link>
        <h1 className="mt-4 font-serif text-4xl">Returns</h1>
        <p className="mt-2 text-sm text-charcoal-soft">Request a return from a delivered order. Status updates come from store actions, not courier estimates.</p>
      </div>
      {error ? <Alert>{error}</Alert> : null}
      {items.length === 0 ? <p className="text-sm text-stone">You have no return requests.</p> : null}
      {items.map((item) => (
        <article key={item.id} className="border border-line bg-white/75 p-5">
          <p className="font-serif text-2xl">{item.order_number}</p>
          <p className="mt-2 text-sm capitalize">{returnStatusLabel(item.status)} · {returnReasonLabel(item.reason)}</p>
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
