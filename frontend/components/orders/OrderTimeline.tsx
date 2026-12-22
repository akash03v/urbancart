import type { OrderEvent } from "@/lib/types";
import { cancelReasonLabel, refundStatusLabel, statusLabel } from "@/lib/orders";

const STEPS = ["pending_payment", "confirmed", "processing", "shipped", "delivered"] as const;

export function OrderTimeline({
  status,
  events,
  cancellationReason,
  cancellationComments,
  cancelledAt,
  refundStatus,
}: {
  status: string;
  events: OrderEvent[];
  cancellationReason?: string | null;
  cancellationComments?: string | null;
  cancelledAt?: string | null;
  refundStatus?: string | null;
}) {
  const cancelled = status === "cancelled";
  const currentIndex = STEPS.indexOf(status as (typeof STEPS)[number]);
  const cancelledEvent = events.find((item) => item.to_status === "cancelled");

  return (
    <ol className="space-y-4">
      {STEPS.map((step, index) => {
        const reached = !cancelled && currentIndex >= index;
        const event = [...events].reverse().find((item) => item.to_status === step);
        return (
          <li key={step} className="flex gap-3">
            <span className={`mt-1 h-3 w-3 shrink-0 rounded-full ${reached ? "bg-charcoal" : "bg-line"}`} />
            <div>
              <p className={`text-sm capitalize ${reached ? "text-charcoal" : "text-stone"}`}>{statusLabel(step)}</p>
              {event ? <p className="text-xs text-stone">{new Date(event.created_at).toLocaleString()}</p> : null}
            </div>
          </li>
        );
      })}
      {cancelled ? (
        <li className="flex gap-3">
          <span className="mt-1 h-3 w-3 shrink-0 rounded-full bg-red-800" />
          <div>
            <p className="text-sm text-red-800">Cancelled</p>
            {cancelledAt || cancelledEvent ? (
              <p className="text-xs text-stone">{new Date(cancelledAt ?? cancelledEvent!.created_at).toLocaleString()}</p>
            ) : null}
            {cancellationReason ? (
              <p className="mt-1 text-xs text-charcoal-soft">Reason: {cancelReasonLabel(cancellationReason)}</p>
            ) : null}
            {cancellationComments ? <p className="text-xs text-charcoal-soft">{cancellationComments}</p> : null}
            {refundStatus && refundStatus !== "none" ? (
              <p className="mt-1 text-xs text-charcoal-soft">{refundStatusLabel(refundStatus)}</p>
            ) : null}
          </div>
        </li>
      ) : null}
    </ol>
  );
}
