"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ProductImage } from "@/components/catalog/ProductImage";
import { useAuth } from "@/features/auth/AuthProvider";
import { ApiError } from "@/lib/api";
import { formatPaise } from "@/lib/money";
import { getOrders, paymentMethodLabel, statusLabel } from "@/lib/orders";
import { loginHref } from "@/lib/safeRedirect";
import type { OrderSummary } from "@/lib/types";

export default function OrdersPage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [items, setItems] = useState<OrderSummary[]>([]);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!loading && !user) router.replace(loginHref("/account/orders"));
    if (!loading && user && !user.email_verified) router.replace("/verify-email?next=/account/orders");
  }, [loading, user, router]);

  useEffect(() => {
    if (!user?.email_verified) return;
    void getOrders()
      .then((response) => setItems(response.items))
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Orders could not be loaded."))
      .finally(() => setReady(true));
  }, [user]);

  if (loading || !user || !user.email_verified || !ready) {
    return (
      <main>
        <p className="text-sm text-charcoal-soft">Loading your orders…</p>
      </main>
    );
  }

  return (
    <main className="flex flex-col gap-8">
      <div>
        <p className="eyebrow">Orders</p>
        <h1 className="mt-2 font-serif text-4xl md:text-5xl">My orders</h1>
        <p className="mt-3 text-sm text-charcoal-soft">Track payment, fulfilment and delivery from the live order record.</p>
      </div>
      {error ? <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}
      {items.length === 0 ? (
        <div className="panel py-12 text-center">
          <p className="font-serif text-3xl">No orders yet</p>
          <p className="mt-3 text-sm text-charcoal-soft">When you place an order, it will appear here with tracking updates.</p>
          <Link href="/shop" className="btn-line mt-6">
            Continue shopping
          </Link>
        </div>
      ) : (
        <ul className="space-y-4">
          {items.map((order) => (
            <li key={order.id} className="panel">
              <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
                <div className="relative aspect-[3/4] w-20 overflow-hidden bg-ivory-deep">
                  <ProductImage src={order.preview_image_url} alt={order.preview_name ?? order.order_number} fit="contain" sizes="80px" />
                </div>
                <div className="flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="font-serif text-2xl">{order.order_number}</p>
                    <span className="border border-line px-2 py-0.5 text-[11px] tracking-[0.12em] uppercase">{statusLabel(order.status)}</span>
                    <span className="border border-line px-2 py-0.5 text-[11px] tracking-[0.12em] uppercase">Payment {statusLabel(order.payment_status)}</span>
                  </div>
                  <p className="mt-1 text-sm text-charcoal-soft">
                    {new Date(order.created_at).toLocaleString()} · {order.item_count} item{order.item_count === 1 ? "" : "s"}
                  </p>
                  <p className="mt-1 text-sm text-charcoal-soft">
                    {paymentMethodLabel(order.payment_method)}
                    {order.payment_method === "cod" && order.payment_status === "pending" && order.status !== "cancelled"
                      ? " · Payment due on delivery"
                      : ""}
                    {order.razorpay_payment_id ? ` · ${order.razorpay_payment_id}` : ""}
                    {order.is_test ? " · Test order" : ""}
                  </p>
                </div>
                <div className="text-left sm:text-right">
                  <p className="text-sm">{formatPaise(order.total_paise)}</p>
                  <Link href={`/account/orders/${order.order_number}`} className="mt-2 inline-block text-[11px] tracking-[0.14em] uppercase underline underline-offset-4">
                    View order
                  </Link>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
