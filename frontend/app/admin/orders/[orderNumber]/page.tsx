"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, Suspense, useEffect, useState } from "react";
import { OrderTimeline } from "@/components/orders/OrderTimeline";
import { ApiError } from "@/lib/api";
import { collectAdminCod, getAdminOrder, reconcileAdminPayment, refundAdminOrder, updateAdminOrderFulfillment } from "@/lib/admin";
import { formatPaise } from "@/lib/money";
import { cancelReasonLabel, formatAddress, paymentMethodLabel, refundStatusLabel, statusLabel } from "@/lib/orders";
import type { OrderDetail } from "@/lib/types";

const NEXT: Record<string, string[]> = {
  confirmed: ["processing", "cancelled"],
  processing: ["shipped", "cancelled"],
  shipped: ["delivered"],
  pending_payment: ["cancelled"],
};

function AdminOrderDetailView() {
  const params = useParams<{ orderNumber: string }>();
  const [order, setOrder] = useState<OrderDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [courier, setCourier] = useState("");
  const [tracking, setTracking] = useState("");
  const [busy, setBusy] = useState(false);
  const [refundAmount, setRefundAmount] = useState("");
  const [refundReason, setRefundReason] = useState("");

  useEffect(() => {
    if (!params.orderNumber) return;
    void getAdminOrder(params.orderNumber)
      .then((data) => {
        setOrder(data);
        setCourier(data.courier_name ?? "");
        setTracking(data.tracking_number ?? "");
      })
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Order details could not be loaded."));
  }, [params.orderNumber]);

  async function updateStatus(fulfillment_status: string) {
    if (!order) return;
    setBusy(true);
    setError(null);
    try {
      const updated = await updateAdminOrderFulfillment(order.order_number, {
        fulfillment_status,
        courier_name: courier || undefined,
        tracking_number: tracking || undefined,
      });
      setOrder(updated);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The order could not be updated.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRefund(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!order) return;
    setBusy(true);
    setError(null);
    try {
      const amount = refundAmount.trim() ? Math.round(Number(refundAmount) * 100) : undefined;
      const updated = await refundAdminOrder(
        order.order_number,
        { amount_paise: amount, reason: refundReason.trim() || undefined, cancel_order: amount === undefined },
        crypto.randomUUID(),
      );
      setOrder(updated);
      setRefundAmount("");
      setRefundReason("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The refund could not be requested.");
    } finally {
      setBusy(false);
    }
  }

  async function handleReconcile() {
    if (!order) return;
    setBusy(true);
    setError(null);
    try {
      setOrder(await reconcileAdminPayment(order.order_number));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Payment reconciliation failed.");
    } finally {
      setBusy(false);
    }
  }

  async function saveShipment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!order) return;
    setBusy(true);
    try {
      const updated = await updateAdminOrderFulfillment(order.order_number, {
        fulfillment_status: order.fulfillment_status,
        courier_name: courier || undefined,
        tracking_number: tracking || undefined,
      });
      setOrder(updated);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Shipment details could not be saved.");
    } finally {
      setBusy(false);
    }
  }

  if (error && !order) {
    return (
      <div className="space-y-4">
        <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p>
        <Link href="/admin/orders" className="text-sm underline">
          Back to orders
        </Link>
      </div>
    );
  }

  if (!order) return <p className="text-sm text-stone">Loading order…</p>;

  return (
    <div className="space-y-6">
      <div>
        <Link href="/admin/orders" className="text-sm underline">
          Back to orders
        </Link>
        <h1 className="mt-3 font-serif text-4xl">{order.order_number}</h1>
        <p className="mt-2 text-sm text-charcoal-soft">
          {order.customer_name} · {order.customer_email} · <span className="capitalize">{statusLabel(order.status)}</span> · Payment{" "}
          <span className="capitalize">{statusLabel(order.payment_status)}</span>
          {` · ${paymentMethodLabel(order.payment_method)}`}
          {order.payment_due_on_delivery ? " · Payment due on delivery" : ""}
          {order.is_test ? " · Test order" : ""}
        </p>
      </div>
      {error ? <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}

      {order.status === "cancelled" ? (
        <section className="border border-line bg-white/80 p-5">
          <h2 className="font-serif text-2xl">Cancellation</h2>
          <dl className="mt-4 grid gap-2 text-sm md:grid-cols-2">
            <div>Cancelled at: {order.cancelled_at ? new Date(order.cancelled_at).toLocaleString() : "—"}</div>
            <div>Reason: {order.cancellation_reason ? cancelReasonLabel(order.cancellation_reason) : "—"}</div>
            <div className="md:col-span-2">Comments: {order.cancellation_comments ?? "—"}</div>
            <div>Refund: {order.refund_status === "none" ? "No refund required" : refundStatusLabel(order.refund_status)}</div>
          </dl>
        </section>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="border border-line bg-white/80 p-5">
          <h2 className="font-serif text-2xl">Items</h2>
          <ul className="mt-4 space-y-3 text-sm">
            {order.items.map((item) => (
              <li key={item.id} className="flex justify-between gap-3">
                <span>
                  {item.product_name} · {item.variant_label} · Qty {item.quantity}
                </span>
                <span>{formatPaise(item.line_total_paise)}</span>
              </li>
            ))}
          </ul>
          <p className="mt-4 text-sm font-medium">Total {formatPaise(order.total_paise)}</p>
        </section>
        <section className="border border-line bg-white/80 p-5">
          <h2 className="font-serif text-2xl">Delivery</h2>
          <div className="mt-3 space-y-1 text-sm text-charcoal-soft">
            {formatAddress(order.shipping_address).map((line, index) => (
              <p key={`${order.order_number}-${index}`}>{line}</p>
            ))}
          </div>
          <div className="mt-5">
              <OrderTimeline
                status={order.status}
                events={order.events}
                courierName={order.courier_name}
                trackingNumber={order.tracking_number}
                refunds={order.refunds}
              cancellationReason={order.cancellation_reason}
              cancellationComments={order.cancellation_comments}
              cancelledAt={order.cancelled_at}
              refundStatus={order.refund_status}
            />
          </div>
        </section>
      </div>

      <section className="border border-line bg-white/80 p-5">
        <h2 className="font-serif text-2xl">Payment</h2>
        <dl className="mt-4 grid gap-2 text-sm md:grid-cols-2">
          <div>Status: <span className="capitalize">{statusLabel(order.payment_status)}</span></div>
          <div>Method: {paymentMethodLabel(order.payment_method)}</div>
          <div>Amount: {formatPaise(order.payment.amount_paise)}</div>
          <div>
            Provider: {order.payment.provider}
            {order.payment_method === "cod"
              ? order.payment.status === "captured"
                ? " · COD collected"
                : " · COD due"
              : order.payment.is_test
                ? " · Test"
                : order.payment.status === "captured"
                  ? " · Live"
                  : " · Unpaid"}
          </div>
          <div>Instrument: {order.payment.method ?? "—"}</div>
          <div>Razorpay order: {order.payment.razorpay_order_id ?? "—"}</div>
          <div>Transaction: {order.payment.razorpay_payment_id ?? "—"}</div>
          <div>Refunded: {formatPaise(order.payment.amount_refunded_paise)}</div>
          <div>Refundable: {formatPaise(order.refundable_amount_paise)}</div>
        </dl>
        {order.refunds.length ? (
          <ul className="mt-4 space-y-1 text-sm text-charcoal-soft">
            {order.refunds.map((refund) => (
              <li key={refund.id}>
                {formatPaise(refund.amount_paise)} · {refundStatusLabel(refund.display_status || refund.status)}
                {refund.razorpay_refund_id ? ` · ${refund.razorpay_refund_id}` : ""}
                {refund.reason ? ` · ${refund.reason}` : ""}
              </li>
            ))}
          </ul>
        ) : null}
        {order.payment_method !== "cod" ? (
          <div className="mt-4 flex flex-wrap gap-2">
            <button type="button" className="border border-charcoal px-4 py-2 text-sm" disabled={busy} onClick={() => void handleReconcile()}>
              Reconcile Razorpay payment
            </button>
          </div>
        ) : null}
        {order.can_collect_cod ? (
          <div className="mt-4 border border-line bg-ivory p-4">
            <p className="text-sm text-charcoal-soft">
              This Cash on Delivery order is delivered and still unpaid. Recording collection is separate from Razorpay verification.
            </p>
            <button
              type="button"
              className="mt-3 border border-charcoal px-4 py-2 text-sm"
              disabled={busy}
              onClick={() => {
                setBusy(true);
                setError(null);
                void collectAdminCod(order.order_number, "Collected on delivery")
                  .then(setOrder)
                  .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "COD collection could not be recorded."))
                  .finally(() => setBusy(false));
              }}
            >
              Record COD collection
            </button>
          </div>
        ) : null}
        {order.refundable_amount_paise > 0 ? (
          <form className="mt-4 grid gap-3 md:grid-cols-2" onSubmit={(event) => void handleRefund(event)}>
            <label className="text-sm">
              Refund amount (₹, blank for remaining)
              <input className="mt-1 w-full border border-line px-3 py-2" value={refundAmount} onChange={(event) => setRefundAmount(event.target.value)} />
            </label>
            <label className="text-sm">
              Reason
              <input className="mt-1 w-full border border-line px-3 py-2" value={refundReason} onChange={(event) => setRefundReason(event.target.value)} />
            </label>
            <button type="submit" disabled={busy} className="w-fit border border-charcoal px-4 py-2 text-sm">
              Request refund
            </button>
          </form>
        ) : null}
        {order.payment_audit.length ? (
          <ul className="mt-4 space-y-1 text-xs text-stone">
            {order.payment_audit.map((event) => (
              <li key={event.id}>
                {new Date(event.created_at).toLocaleString()} · {event.action}
                {event.amount_paise ? ` · ${formatPaise(event.amount_paise)}` : ""}
                {event.note ? ` · ${event.note}` : ""}
              </li>
            ))}
          </ul>
        ) : null}
      </section>

      <section className="border border-line bg-white/80 p-5">
        <h2 className="font-serif text-2xl">Fulfilment</h2>
        <p className="mt-2 text-sm text-charcoal-soft">Payment status cannot be changed here. Online payments are confirmed only by the payment provider.</p>
        <form className="mt-4 grid gap-3 md:grid-cols-2" onSubmit={(event) => void saveShipment(event)}>
          <label className="text-sm">
            Courier
            <input className="mt-1 w-full border border-line px-3 py-2" value={courier} onChange={(event) => setCourier(event.target.value)} />
          </label>
          <label className="text-sm">
            Tracking number
            <input className="mt-1 w-full border border-line px-3 py-2" value={tracking} onChange={(event) => setTracking(event.target.value)} />
          </label>
          <button type="submit" disabled={busy || order.status === "pending_payment"} className="w-fit border border-charcoal px-4 py-2 text-sm">
            Save shipment details
          </button>
        </form>
        <div className="mt-4 flex flex-wrap gap-2">
          {(NEXT[order.status] ?? []).map((status) => (
            <button
              key={status}
              type="button"
              disabled={busy}
              className="border border-charcoal px-4 py-2 text-sm capitalize"
              onClick={() => void updateStatus(status)}
            >
              Mark {statusLabel(status)}
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}

export default function AdminOrderDetailPage() {
  return (
    <Suspense fallback={<p className="text-sm text-stone">Loading order…</p>}>
      <AdminOrderDetailView />
    </Suspense>
  );
}
