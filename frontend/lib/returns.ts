import { apiRequest } from "@/lib/api";
import type { ReturnListResponse, ReturnRequest } from "@/lib/types";

export function createReturn(payload: {
  order_number: string;
  reason: string;
  comments?: string;
  items: Array<{ order_item_id: string; quantity: number }>;
}) {
  return apiRequest<ReturnRequest>("/returns", { method: "POST", body: payload });
}

export function getReturns(page = 1) {
  return apiRequest<ReturnListResponse>(`/returns?page=${page}&page_size=10`);
}

export function getReturn(id: string) {
  return apiRequest<ReturnRequest>(`/returns/${id}`);
}

export function returnReasonLabel(reason: string): string {
  const labels: Record<string, string> = {
    changed_mind: "Changed my mind",
    wrong_size: "Wrong size",
    damaged: "Damaged",
    not_as_described: "Not as described",
    other: "Other",
  };
  return labels[reason] ?? reason.replaceAll("_", " ");
}

export function returnStatusLabel(status: string): string {
  return status.replaceAll("_", " ");
}
