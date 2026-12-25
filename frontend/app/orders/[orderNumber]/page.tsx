"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { ProductImage } from "@/components/catalog/ProductImage";
import { RazorpayPayButton } from "@/components/checkout/RazorpayPayButton";
import { Alert } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";
import { ApiError } from "@/lib/api";
import { formatPaise } from "@/lib/money";
import {
  confirmDevPayment,
  formatAddress,
  getOrder,
  paymentMethodLabel,
  reconcileOrderPayment,
  statusLabel,
} from "@/lib/orders";
import { loginHref } from "@/lib/safeRedirect";
import type { OrderDetail } from "@/lib/types";

function OrderConfirmationView() {
  const params = useParams<{ orderNumber: string }>();
  const router = useRouter();
  const { user, loading } = useAuth();
  const [order, setOrder] = useState<OrderDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<"devpay" | "reconcile" | null>(null);

  useEffect(() => {
    if (!loading && !user) router.replace(loginHref(`/orders/${params.orderNumber}`));
    if (!loading && user && !user.email_verified) router.replace(`/verify-email?next=/orders/${params.orderNumber}`);
  }, [loading, user, router, params.orderNumber]);

  useEffect(() => {
    if (!user?.email_verified || !params.orderNumber) return;
    void getOrder(params.orderNumber)
      .then(setOrder)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "This order could not be loaded."));
  }, [user, params.orderNumber]);

  async function handleDevPay() {
    if (!order) return;
    setBusy("devpay");
    setError(null);
    try {
      setOrder(await confirmDevPayment(order.order_number));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The development payment could not be completed.");
    } finally {
      setBusy(null);
    }
  }

  async function handleReconcile() {
    if (!order) return;
    setBusy("reconcile");
    setError(null);
    try {
      setOrder(await reconcileOrderPayment(order.order_number));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Payment status could not be refreshed.");
    } finally {
      setBusy(null);
    }
  }

  if (loading || !user || !user.email_verified) {
    return (
      <main className="page-shell py-16">
        <p className="text-sm text-stone">Loading your order…</p>
      </main>
    );
  }

  if (error && !order) {
    return (
      <main className="page-shell py-16">
        <Alert>{error}</Alert>
      </main>
    );
  }

  if (!order) {
    return (
      <main className="page-shell py-16">
        <p className="text-sm text-stone">Loading your order…</p>
      </main>
    );
  }

  const confirmed = order.status !== "pending_payment";

  return (
    <main className="page-shell py-10 md:py-14">
      <p className="eyebrow">{confirmed ? "Order confirmed" : "Complete payment"}</p>
      <h1 className="mt-2 font-serif text-4xl md:text-5xl">{confirmed ? "Thank you for your order" : "Your order is reserved"}</h1>
      <p className="mt-3 text-sm text-charcoal-soft">
        {order.order_number} · {statusLabel(order.status)} · {paymentMethodLabel(order.payment_method)}
        {order.is_test ? " · Test order" : ""}
      </p>
      {error ? <div className="mt-4"><Alert>{error}</Alert></div> : null}

      <div className="mt-10 grid gap-10 lg:grid-cols-[minmax(0,1fr)_320px]">
        <section>
          <ul className="divide-y divide-line border-y border-line">
            {order.items.map((item) => (
              <li key={item.id} className="grid gap-4 py-5 sm:grid-cols-[88px_minmax(0,1fr)]">
                <div className="relative aspect-[3/4] overflow-hidden bg-ivory-deep">
                  <ProductImage src={item.image_url} alt={item.product_name} fit="cover" sizes="88px" />
                </div>
                <div>
                  <p className="font-serif text-2xl">{item.product_name}</p>
                  <p className="text-sm text-charcoal-soft">
                    {item.variant_label} · Qty {item.quantity}
                  </p>
                  <p className="mt-1 text-sm">{formatPaise(item.line_total_paise)}</p>
                </div>
              </li>
            ))}
          </ul>
          <div className="mt-8">
            <h2 className="font-serif text-3xl">Delivery</h2>
            <p className="mt-3 text-sm leading-7 text-charcoal-soft">{formatAddress(order.shipping_address).join(" · ")}</p>
          </div>
        </section>

        <aside className="h-fit border border-line bg-paper p-6">
          <h2 className="font-serif text-3xl">Summary</h2>
          <dl className="mt-6 space-y-3 text-sm">
            <div className="flex justify-between">
              <dt>Subtotal</dt>
              <dd>{formatPaise(order.subtotal_paise)}</dd>
            </div>
            <div className="flex justify-between">
              <dt>Discount</dt>
              <dd>{order.discount_paise ? `−${formatPaise(order.discount_paise)}` : formatPaise(0)}</dd>
            </div>
            <div className="flex justify-between">
              <dt>Shipping</dt>
              <dd>{order.shipping_paise ? formatPaise(order.shipping_paise) : "Complimentary"}</dd>
            </div>
            <div className="flex justify-between border-t border-line pt-3 font-medium">
              <dt>Total</dt>
              <dd>{formatPaise(order.total_paise)}</dd>
            </div>
          </dl>
          {order.coupon_code ? <p className="mt-3 text-sm">Coupon {order.coupon_code}</p> : null}
          {order.payment_due_on_delivery ? <p className="mt-3 text-sm">Payment due on delivery</p> : null}

          {order.status === "pending_payment" ? (
            <div className="mt-6 space-y-3">
              <p className="text-sm leading-7 text-charcoal-soft">
                Pay with UPI, card, net banking or wallet. Stock is reserved until{" "}
                {order.reservation_expires_at ? new Date(order.reservation_expires_at).toLocaleString() : "the reservation window ends"}.
              </p>
              {order.can_pay ? (
                <RazorpayPayButton order={order} onPaid={setOrder} onFailed={(message) => setError(message || null)} />
              ) : (
                <p className="border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-950">
                  Razorpay is not configured on the server, so Pay Now is unavailable.
                </p>
              )}
              <button type="button" className="text-sm underline" disabled={busy !== null} onClick={() => void handleReconcile()}>
                {busy === "reconcile" ? "Refreshing payment status…" : "Refresh payment status"}
              </button>
              {order.dev_payment_available ? (
                <div className="border border-amber-200 bg-amber-50 p-4 text-sm text-amber-950">
                  <p>Development only: complete a marked test payment when Razorpay is unavailable. This never runs in production.</p>
                  <button type="button" className="btn-line mt-3" disabled={busy !== null} onClick={() => void handleDevPay()}>
                    {busy === "devpay" ? "Confirming…" : "Complete development payment"}
                  </button>
                </div>
              ) : null}
            </div>
          ) : null}

          <div className="mt-6 flex flex-col gap-3">
            <Link href={`/account/orders/${order.order_number}`} className="btn-solid">
              View order details
            </Link>
            <Link href="/shop" className="btn-line">
              Continue shopping
            </Link>
          </div>
        </aside>
      </div>
    </main>
  );
}

export default function OrderConfirmationPage() {
  return (
    <Suspense
      fallback={
        <main className="page-shell py-16">
          <p className="text-sm text-stone">Loading your order…</p>
        </main>
      }
    >
      <OrderConfirmationView />
    </Suspense>
  );
}
