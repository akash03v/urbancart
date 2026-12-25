"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { ProductImage } from "@/components/catalog/ProductImage";
import { RazorpayPayButton } from "@/components/checkout/RazorpayPayButton";
import { CancelOrderDialog } from "@/components/orders/CancelOrderDialog";
import { OrderTimeline } from "@/components/orders/OrderTimeline";
import { Alert, Button } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";
import { ApiError, apiDownload } from "@/lib/api";
import { formatPaise } from "@/lib/money";
import { createProductReview } from "@/lib/reviews";
import { createReturn, returnReasonLabel } from "@/lib/returns";
import {
  cancelOrder,
  confirmDevPayment,
  formatAddress,
  getOrder,
  reconcileOrderPayment,
  paymentMethodLabel,
  refundStatusLabel,
  statusLabel,
} from "@/lib/orders";
import { loginHref } from "@/lib/safeRedirect";
import type { OrderDetail } from "@/lib/types";

function OrderDetailView() {
  const params = useParams<{ orderNumber: string }>();
  const router = useRouter();
  const { user, loading } = useAuth();
  const [order, setOrder] = useState<OrderDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<"cancel" | "devpay" | "reconcile" | null>(null);
  const [cancelOpen, setCancelOpen] = useState(false);
  const [cancelError, setCancelError] = useState<string | null>(null);
  const [cancelKey, setCancelKey] = useState<string | null>(null);
  const [reviewBody, setReviewBody] = useState("");
  const [reviewRating, setReviewRating] = useState(5);
  const [reviewSlug, setReviewSlug] = useState("");
  const [returnReason, setReturnReason] = useState("changed_mind");
  const [returnComments, setReturnComments] = useState("");
  const [returnQty, setReturnQty] = useState<Record<string, number>>({});

  useEffect(() => {
    if (!loading && !user) router.replace(loginHref(`/account/orders/${params.orderNumber}`));
    if (!loading && user && !user.email_verified) router.replace(`/verify-email?next=/account/orders/${params.orderNumber}`);
  }, [loading, user, router, params.orderNumber]);

  useEffect(() => {
    if (!user?.email_verified || !params.orderNumber) return;
    void getOrder(params.orderNumber)
      .then(setOrder)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "This order could not be loaded."));
  }, [user, params.orderNumber]);

  function openCancelDialog() {
    if (!order || busy !== null) return;
    setCancelError(null);
    setCancelKey(crypto.randomUUID());
    setCancelOpen(true);
  }

  async function handleCancel(payload: { reason: string; comments?: string }) {
    if (!order || busy === "cancel") return;
    setBusy("cancel");
    setCancelError(null);
    setError(null);
    try {
      setOrder(await cancelOrder(order.order_number, payload, cancelKey ?? crypto.randomUUID()));
      setCancelOpen(false);
    } catch (err) {
      setCancelError(err instanceof ApiError ? err.message : "The order could not be cancelled.");
    } finally {
      setBusy(null);
    }
  }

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

  async function handleReceipt() {
    if (!order) return;
    setBusy("reconcile");
    setError(null);
    try {
      const blob = await apiDownload(`/orders/${order.order_number}/receipt`);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `${order.order_number}-demo-receipt.pdf`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The receipt could not be downloaded.");
    } finally {
      setBusy(null);
    }
  }

  async function handleReview(event: React.FormEvent) {
    event.preventDefault();
    if (!order || !reviewSlug) return;
    setBusy("reconcile");
    setError(null);
    try {
      await createProductReview(reviewSlug, { order_id: order.id, rating: reviewRating, body: reviewBody });
      setReviewBody("");
      setOrder(await getOrder(order.order_number));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The review could not be saved.");
    } finally {
      setBusy(null);
    }
  }

  async function handleReturn(event: React.FormEvent) {
    event.preventDefault();
    if (!order) return;
    const items = Object.entries(returnQty)
      .filter(([, quantity]) => quantity > 0)
      .map(([order_item_id, quantity]) => ({ order_item_id, quantity }));
    if (!items.length) {
      setError("Choose at least one item and quantity to return.");
      return;
    }
    setBusy("reconcile");
    setError(null);
    try {
      await createReturn({
        order_number: order.order_number,
        reason: returnReason,
        comments: returnComments || undefined,
        items,
      });
      setOrder(await getOrder(order.order_number));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The return could not be requested.");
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

  if (loading || !user || !user.email_verified || (!order && !error)) {
    return (
      <main>
        <p className="text-sm text-charcoal-soft">Loading order…</p>
      </main>
    );
  }

  if (!order) {
    return (
      <main>
        <Alert>{error ?? "Order not found."}</Alert>
        <Link href="/account/orders" className="mt-4 inline-block text-sm underline">
          Back to orders
        </Link>
      </main>
    );
  }

  return (
    <main className="flex flex-col gap-8">
      <div>
        <Link href="/account/orders" className="text-[11px] tracking-[0.16em] uppercase underline underline-offset-4">
          Back to orders
        </Link>
        <p className="eyebrow mt-6">Order</p>
        <h1 className="mt-2 font-serif text-4xl md:text-5xl">{order.order_number}</h1>
        <div className="mt-3 flex flex-wrap gap-2">
          <span className="border border-line px-2.5 py-1 text-[11px] tracking-[0.12em] uppercase">{statusLabel(order.status)}</span>
          <span className="border border-line px-2.5 py-1 text-[11px] tracking-[0.12em] uppercase">Payment {statusLabel(order.payment_status)}</span>
          <span className="border border-line px-2.5 py-1 text-[11px] tracking-[0.12em] uppercase">{paymentMethodLabel(order.payment_method)}</span>
          {order.payment_due_on_delivery ? (
            <span className="border border-amber-200 bg-amber-50 px-2.5 py-1 text-[11px] tracking-[0.12em] text-amber-950 uppercase">Due on delivery</span>
          ) : null}
          {order.is_test ? (
            <span className="border border-line px-2.5 py-1 text-[11px] tracking-[0.12em] uppercase">Test order</span>
          ) : null}
        </div>
      </div>
      {error ? <Alert>{error}</Alert> : null}

      <section className="panel md:p-6">
        <h2 className="font-serif text-3xl">Payment</h2>
        <p className="mt-3 text-sm text-charcoal-soft">
          {paymentMethodLabel(order.payment_method)} · Status {statusLabel(order.payment_status)}
          {order.payment.method ? ` · ${order.payment.method}` : ""}
          {order.payment.is_test ? " · Test transaction" : ""}
        </p>
        {order.payment_due_on_delivery ? <p className="mt-2 text-sm">Payment due on delivery</p> : null}
        {order.payment.razorpay_payment_id ? (
          <p className="mt-2 text-sm">Transaction reference {order.payment.razorpay_payment_id}</p>
        ) : order.payment.razorpay_order_id ? (
          <p className="mt-2 text-sm">Razorpay order {order.payment.razorpay_order_id}</p>
        ) : null}
        {order.payment.failure_reason ? <p className="mt-2 text-sm text-red-800">{order.payment.failure_reason}</p> : null}
        {order.refunds.length ? (
          <ul className="mt-3 space-y-1 text-sm text-charcoal-soft">
            {order.refunds.map((refund) => (
              <li key={refund.id}>
                Refund {formatPaise(refund.amount_paise)} · {refundStatusLabel(refund.display_status || refund.status)}
                {refund.razorpay_refund_id ? ` · ${refund.razorpay_refund_id}` : ""}
              </li>
            ))}
          </ul>
        ) : null}
        {order.status === "pending_payment" ? (
          <div className="mt-4 space-y-3">
            <p className="text-sm text-charcoal-soft">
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
                <Button className="mt-3" variant="secondary" disabled={busy !== null} onClick={() => void handleDevPay()}>
                  {busy === "devpay" ? "Confirming…" : "Complete development payment"}
                </Button>
              </div>
            ) : null}
          </div>
        ) : null}
      </section>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_280px]">
        <section className="space-y-4">
          {order.items.map((item) => (
            <article key={item.id} className="grid gap-4 panel sm:grid-cols-[88px_minmax(0,1fr)]">
              <div className="relative aspect-[3/4] overflow-hidden bg-ivory-deep">
                <ProductImage src={item.image_url} alt={item.product_name} fit="contain" sizes="88px" />
              </div>
              <div>
                <p className="font-serif text-2xl">{item.product_name}</p>
                <p className="text-sm text-charcoal-soft">
                  {item.variant_label} · Qty {item.quantity}
                </p>
                <p className="mt-1 text-sm">{formatPaise(item.line_total_paise)}</p>
              </div>
            </article>
          ))}
        </section>
        <aside className="space-y-6">
          <section className="panel">
            <h2 className="font-serif text-2xl">Tracking</h2>
            <div className="mt-4">
              <OrderTimeline
                status={order.status}
                events={order.events}
                cancellationReason={order.cancellation_reason}
                cancellationComments={order.cancellation_comments}
                cancelledAt={order.cancelled_at}
                refundStatus={order.refund_status}
                courierName={order.courier_name}
                trackingNumber={order.tracking_number}
                refunds={order.refunds}
              />
            </div>
            {order.courier_name || order.tracking_number ? (
              <p className="mt-4 text-sm text-charcoal-soft">
                {order.courier_name ?? "Courier"} {order.tracking_number ? `· ${order.tracking_number}` : ""}
              </p>
            ) : (
              <p className="mt-4 text-xs text-stone">Courier and tracking numbers appear here when the store records them.</p>
            )}
          </section>
          <section className="panel text-sm">
            <h2 className="font-serif text-2xl">Delivery</h2>
            <div className="mt-3 space-y-1 text-charcoal-soft">
              {formatAddress(order.shipping_address).map((line, index) => (
                <p key={`${order.order_number}-${index}`}>{line}</p>
              ))}
            </div>
          </section>
          <section className="panel text-sm">
            <h2 className="font-serif text-2xl">Totals</h2>
            <dl className="mt-3 space-y-2">
              <div className="flex justify-between"><dt>Subtotal</dt><dd>{formatPaise(order.subtotal_paise)}</dd></div>
              <div className="flex justify-between"><dt>Discount</dt><dd>{order.discount_paise ? `−${formatPaise(order.discount_paise)}` : formatPaise(0)}</dd></div>
              <div className="flex justify-between"><dt>Shipping</dt><dd>{formatPaise(order.shipping_paise)}</dd></div>
              <div className="flex justify-between border-t border-line pt-2 font-medium"><dt>Total</dt><dd>{formatPaise(order.total_paise)}</dd></div>
            </dl>
          </section>
          {order.can_download_receipt !== false && order.status !== "pending_payment" ? (
            <Button variant="secondary" disabled={busy !== null} onClick={() => void handleReceipt()}>
              Download demo receipt
            </Button>
          ) : null}
          {order.can_cancel ? (
            <Button variant="secondary" disabled={busy !== null} onClick={openCancelDialog}>
              Cancel order
            </Button>
          ) : null}
        </aside>
      </div>
      {order.review_eligibility?.some((item) => item.can_review) ? (
        <form className="panel" onSubmit={(event) => void handleReview(event)}>
          <h2 className="font-serif text-2xl">Review a delivered product</h2>
          <p className="mt-2 text-sm text-charcoal-soft">Reviews are accepted only after delivery and only once per purchased product.</p>
          <label className="mt-4 block text-sm">
            Product
            <select
              className="mt-1 w-full border border-line bg-paper px-3 py-2"
              value={reviewSlug}
              onChange={(event) => setReviewSlug(event.target.value)}
              required
            >
              <option value="">Choose a product</option>
              {order.review_eligibility.filter((item) => item.can_review).map((item) => (
                <option key={item.product_id} value={item.product_slug}>{item.product_slug}</option>
              ))}
            </select>
          </label>
          <label className="mt-3 block text-sm">
            Rating
            <select className="mt-1 w-full border border-line bg-paper px-3 py-2" value={reviewRating} onChange={(event) => setReviewRating(Number(event.target.value))}>
              {[5, 4, 3, 2, 1].map((value) => <option key={value} value={value}>{value}</option>)}
            </select>
          </label>
          <label className="mt-3 block text-sm">
            Review
            <textarea className="mt-1 w-full border border-line bg-paper px-3 py-2" minLength={10} required value={reviewBody} onChange={(event) => setReviewBody(event.target.value)} />
          </label>
          <Button className="mt-4" type="submit" disabled={busy !== null}>Submit review</Button>
        </form>
      ) : null}
      {order.return_eligibility?.can_request_return ? (
        <form className="panel" onSubmit={(event) => void handleReturn(event)}>
          <h2 className="font-serif text-2xl">Request a return</h2>
          <p className="mt-2 text-sm text-charcoal-soft">
            Returns are available for {order.return_eligibility.return_window_days} days after delivery.
          </p>
          <div className="mt-4 space-y-2">
            {order.items.map((item) => {
              const remaining = order.return_eligibility?.items.find((row) => row.order_item_id === item.id)?.returnable_quantity ?? 0;
              return (
                <label key={item.id} className="flex items-center justify-between gap-3 text-sm">
                  <span>{item.product_name} · {item.variant_label} · up to {remaining}</span>
                  <input
                    type="number"
                    min={0}
                    max={remaining}
                    className="w-20 border border-line bg-paper px-2 py-1"
                    value={returnQty[item.id] ?? 0}
                    onChange={(event) => setReturnQty((current) => ({ ...current, [item.id]: Number(event.target.value) }))}
                  />
                </label>
              );
            })}
          </div>
          <label className="mt-3 block text-sm">
            Reason
            <select className="mt-1 w-full border border-line bg-paper px-3 py-2" value={returnReason} onChange={(event) => setReturnReason(event.target.value)}>
              {["changed_mind", "wrong_size", "damaged", "not_as_described", "other"].map((reason) => (
                <option key={reason} value={reason}>{returnReasonLabel(reason)}</option>
              ))}
            </select>
          </label>
          <label className="mt-3 block text-sm">
            Comments
            <textarea className="mt-1 w-full border border-line bg-paper px-3 py-2" value={returnComments} onChange={(event) => setReturnComments(event.target.value)} />
          </label>
          <Button className="mt-4" type="submit" disabled={busy !== null}>Submit return request</Button>
        </form>
      ) : null}
      {cancelOpen ? (
        <CancelOrderDialog
          order={order}
          submitting={busy === "cancel"}
          error={cancelError}
          onKeep={() => {
            if (busy === "cancel") return;
            setCancelOpen(false);
          }}
          onConfirm={(payload) => void handleCancel(payload)}
        />
      ) : null}
    </main>
  );
}

export default function OrderDetailPage() {
  return (
    <Suspense
      fallback={
        <main>
          <p className="text-sm text-charcoal-soft">Loading order…</p>
        </main>
      }
    >
      <OrderDetailView />
    </Suspense>
  );
}
