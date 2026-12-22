import type { OrderEvent, OrderRefund } from "@/lib/types";
import { cancelReasonLabel, refundStatusLabel, statusLabel } from "@/lib/orders";

const STEPS = [
  { status: "pending_payment", label: "Order placed", description: "The order was created and stock was reserved." },
  { status: "confirmed", label: "Confirmed", description: "The order was confirmed. Cash on Delivery orders skip the pending payment step." },
  { status: "processing", label: "Processing", description: "The store is preparing the order." },
  { status: "shipped", label: "Shipped", description: "The order was handed to the courier recorded by the store." },
  { status: "delivered", label: "Delivered", description: "The store marked this order as delivered." },
] as const;

export function OrderTimeline({
  status,
  events,
  cancellationReason,
  cancellationComments,
  cancelledAt,
  refundStatus,
  courierName,
  trackingNumber,
  refunds = [],
}: {
  status: string;
  events: OrderEvent[];
  cancellationReason?: string | null;
  cancellationComments?: string | null;
  cancelledAt?: string | null;
  refundStatus?: string | null;
  courierName?: string | null;
  trackingNumber?: string | null;
  refunds?: OrderRefund[];
}) {
  const cancelled = status === "cancelled";
  const currentIndex = STEPS.findIndex((step) => step.status === status);
  const cancelledEvent = events.find((item) => item.to_status === "cancelled");
  const placedEvent = events[0];

  return (
    <ol className="space-y-4">
      {STEPS.map((step, index) => {
        const reached = !cancelled && (currentIndex >= index || (status === "confirmed" && index === 0));
        const event =
          step.status === "pending_payment"
            ? events.find((item) => item.to_status === "pending_payment") ?? placedEvent
            : [...events].reverse().find((item) => item.to_status === step.status);
        const description = step.status === "pending_payment" ? step.description : event?.note || step.description;
        const showCourier = step.status === "shipped" && (courierName || trackingNumber);
        return (
          <li key={step.status} className="flex gap-3">
            <span className={`mt-1 h-3 w-3 shrink-0 rounded-full ${reached ? "bg-charcoal" : "bg-line"}`} />
            <div>
              <p className={`text-sm ${reached ? "text-charcoal" : "text-stone"}`}>{step.label}</p>
              {reached ? <p className="text-xs text-charcoal-soft">{description}</p> : null}
              {event ? <p className="text-xs text-stone">{new Date(event.created_at).toLocaleString()}</p> : null}
              {showCourier ? (
                <p className="mt-1 text-xs text-charcoal-soft">
                  {courierName ?? "Courier"}
                  {trackingNumber ? ` · ${trackingNumber}` : ""}
                </p>
              ) : null}
            </div>
          </li>
        );
      })}
      {cancelled ? (
        <li className="flex gap-3">
          <span className="mt-1 h-3 w-3 shrink-0 rounded-full bg-red-800" />
          <div>
            <p className="text-sm text-red-800">Cancelled</p>
            <p className="text-xs text-charcoal-soft">{cancelledEvent?.note || "This order was cancelled."}</p>
            {cancelledAt || cancelledEvent ? (
              <p className="text-xs text-stone">{new Date(cancelledAt ?? cancelledEvent!.created_at).toLocaleString()}</p>
            ) : null}
            {cancellationReason ? (
              <p className="mt-1 text-xs text-charcoal-soft">Reason: {cancelReasonLabel(cancellationReason)}</p>
            ) : null}
            {cancellationComments ? <p className="text-xs text-charcoal-soft">{cancellationComments}</p> : null}
          </div>
        </li>
      ) : null}
      {refunds.map((refund) => (
        <li key={refund.id} className="flex gap-3">
          <span className="mt-1 h-3 w-3 shrink-0 rounded-full bg-charcoal" />
          <div>
            <p className="text-sm">{refundStatusLabel(refund.display_status || refund.status)}</p>
            <p className="text-xs text-charcoal-soft">{refund.reason || "A refund was recorded for this order."}</p>
            <p className="text-xs text-stone">{new Date(refund.created_at).toLocaleString()}</p>
          </div>
        </li>
      ))}
      {!refunds.length && refundStatus && refundStatus !== "none" ? (
        <li className="flex gap-3">
          <span className="mt-1 h-3 w-3 shrink-0 rounded-full bg-charcoal" />
          <div>
            <p className="text-sm">{refundStatusLabel(refundStatus)}</p>
          </div>
        </li>
      ) : null}
      {status !== "cancelled" && currentIndex < 0 && statusLabel(status) ? null : null}
    </ol>
  );
}
