import { apiRequest } from "@/lib/api";
import type {
  Address,
  AddressListResponse,
  AddressWrite,
  CheckoutPreview,
  OrderDetail,
  OrderListResponse,
} from "@/lib/types";

export function getAddresses() {
  return apiRequest<AddressListResponse>("/users/me/addresses");
}

export function createAddress(payload: AddressWrite) {
  return apiRequest<Address>("/users/me/addresses", { method: "POST", body: payload });
}

export function updateAddress(id: string, payload: Partial<AddressWrite>) {
  return apiRequest<Address>(`/users/me/addresses/${id}`, { method: "PATCH", body: payload });
}

export function setDefaultAddress(id: string) {
  return apiRequest<Address>(`/users/me/addresses/${id}/default`, { method: "POST" });
}

export function deleteAddress(id: string) {
  return apiRequest<void>(`/users/me/addresses/${id}`, { method: "DELETE" });
}

export function getCheckoutPreview() {
  return apiRequest<CheckoutPreview>("/checkout/preview");
}

export function placeCheckout(
  payload: { address_id: string; notes?: string; expected_total_paise: number; payment_method: "razorpay" | "cod" },
  idempotencyKey: string,
) {
  return apiRequest<OrderDetail>("/checkout", {
    method: "POST",
    body: payload,
    headers: { "Idempotency-Key": idempotencyKey },
  });
}

export function getOrders(page = 1) {
  return apiRequest<OrderListResponse>(`/orders?page=${page}&page_size=10`);
}

export function getOrder(orderNumber: string) {
  return apiRequest<OrderDetail>(`/orders/${orderNumber}`);
}

export function cancelOrder(
  orderNumber: string,
  payload: { reason: string; comments?: string },
  idempotencyKey: string,
) {
  return apiRequest<OrderDetail>(`/orders/${orderNumber}/cancel`, {
    method: "POST",
    body: payload,
    headers: { "Idempotency-Key": idempotencyKey },
  });
}

export function confirmDevPayment(orderNumber: string) {
  return apiRequest<OrderDetail>(`/dev/orders/${orderNumber}/confirm-payment`, { method: "POST" });
}

export function startOrderPayment(orderNumber: string) {
  return apiRequest<import("@/lib/types").PaymentStartResponse>(`/orders/${orderNumber}/pay`, { method: "POST" });
}

export function retryOrderPayment(orderNumber: string) {
  return apiRequest<import("@/lib/types").PaymentStartResponse>(`/orders/${orderNumber}/retry-payment`, { method: "POST" });
}

export function verifyOrderPayment(payload: {
  order_number: string;
  razorpay_order_id: string;
  razorpay_payment_id: string;
  razorpay_signature: string;
}) {
  return apiRequest<OrderDetail>("/payments/verify", { method: "POST", body: payload });
}

export function recordPaymentFailure(payload: {
  order_number: string;
  razorpay_order_id?: string;
  razorpay_payment_id?: string;
  reason?: string;
}) {
  return apiRequest<OrderDetail>("/payments/failure", { method: "POST", body: payload });
}

export function reconcileOrderPayment(orderNumber: string) {
  return apiRequest<OrderDetail>(`/orders/${orderNumber}/reconcile-payment`, { method: "POST" });
}

export function formatAddress(address: {
  recipient_name: string;
  phone: string;
  line1: string;
  line2?: string | null;
  landmark?: string | null;
  city: string;
  state: string;
  postal_code: string;
  country: string;
}): string[] {
  return [
    address.recipient_name,
    address.line1,
    address.line2,
    address.landmark ? `Landmark: ${address.landmark}` : null,
    `${address.city}, ${address.state} ${address.postal_code}`,
    address.country === "IN" ? "India" : address.country,
    address.phone,
  ].filter((line): line is string => Boolean(line));
}

export function statusLabel(status: string): string {
  return status.replaceAll("_", " ");
}

export function cancelReasonLabel(reason: string): string {
  const labels: Record<string, string> = {
    changed_mind: "Changed my mind",
    ordered_by_mistake: "Ordered by mistake",
    found_better_price: "Found a better price",
    delivery_too_slow: "Delivery is too slow",
    other: "Other",
    administrator: "Cancelled by administrator",
    reservation_expired: "Payment reservation expired",
  };
  return labels[reason] ?? statusLabel(reason);
}

export function paymentMethodLabel(method: string): string {
  return method === "cod" ? "Cash on Delivery" : "Online Payment";
}

export function refundStatusLabel(status: string): string {
  const labels: Record<string, string> = {
    initiated: "Refund Initiated",
    processing: "Processing",
    refunded: "Refunded",
    failed: "Failed",
    pending: "Processing",
    processed: "Refunded",
  };
  return labels[status] ?? statusLabel(status);
}
