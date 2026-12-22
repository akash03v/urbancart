import { apiGet, apiRequest } from "@/lib/api";
import type { Review, ReviewListResponse } from "@/lib/types";

export function getProductReviews(slug: string, page = 1, sort = "newest") {
  return apiGet<ReviewListResponse>(
    `/products/${encodeURIComponent(slug)}/reviews?page=${page}&page_size=5&sort=${encodeURIComponent(sort)}`,
  );
}

export function createProductReview(slug: string, payload: { order_id: string; rating: number; title?: string; body: string }) {
  return apiRequest<Review>(`/products/${encodeURIComponent(slug)}/reviews`, { method: "POST", body: payload });
}

export function getMyReviews() {
  return apiRequest<Review[]>("/users/me/reviews");
}

export function updateReview(id: string, payload: { rating?: number; title?: string; body?: string }) {
  return apiRequest<Review>(`/reviews/${id}`, { method: "PATCH", body: payload });
}

export function deleteReview(id: string) {
  return apiRequest<void>(`/reviews/${id}`, { method: "DELETE" });
}
