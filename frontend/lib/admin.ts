import { apiRequest, apiUpload } from "@/lib/api";
import type {
  AdminCategory,
  AdminCategoryListResponse,
  AdminDashboardSummary,
  AdminProductDetail,
  AdminProductListResponse,
  AdminProductWrite,
  InventoryListResponse,
} from "@/lib/types";

export function getAdminDashboard() {
  return apiRequest<AdminDashboardSummary>("/admin/dashboard");
}

export function getAdminCategories() {
  return apiRequest<AdminCategoryListResponse>("/admin/categories");
}

export function createAdminCategory(payload: Record<string, unknown>) {
  return apiRequest<AdminCategory>("/admin/categories", { method: "POST", body: payload });
}

export function updateAdminCategory(id: string, payload: Record<string, unknown>) {
  return apiRequest<AdminCategory>(`/admin/categories/${id}`, { method: "PATCH", body: payload });
}

export function deleteAdminCategory(id: string) {
  return apiRequest<void>(`/admin/categories/${id}`, { method: "DELETE" });
}

export function getAdminProducts(query: {
  q?: string;
  category_id?: string;
  status?: string;
  page?: number;
  page_size?: number;
}) {
  const params = new URLSearchParams();
  if (query.q) params.set("q", query.q);
  if (query.category_id) params.set("category_id", query.category_id);
  if (query.status) params.set("status", query.status);
  if (query.page) params.set("page", String(query.page));
  if (query.page_size) params.set("page_size", String(query.page_size));
  const encoded = params.toString();
  return apiRequest<AdminProductListResponse>(`/admin/products${encoded ? `?${encoded}` : ""}`);
}

export function getAdminProduct(id: string) {
  return apiRequest<AdminProductDetail>(`/admin/products/${id}`);
}

export function createAdminProduct(payload: AdminProductWrite) {
  return apiRequest<AdminProductDetail>("/admin/products", { method: "POST", body: payload });
}

export function updateAdminProduct(id: string, payload: AdminProductWrite) {
  return apiRequest<AdminProductDetail>(`/admin/products/${id}`, { method: "PATCH", body: payload });
}

export function archiveAdminProduct(id: string) {
  return apiRequest<AdminProductDetail>(`/admin/products/${id}/archive`, { method: "POST" });
}

export function restoreAdminProduct(id: string) {
  return apiRequest<AdminProductDetail>(`/admin/products/${id}/restore`, { method: "POST" });
}

export function uploadAdminProductImage(productId: string, file: File, altText: string, viewKind: string) {
  const form = new FormData();
  form.set("file", file);
  form.set("alt_text", altText);
  form.set("view_kind", viewKind);
  return apiUpload<AdminProductDetail>(`/admin/products/${productId}/images`, form);
}

export function replaceAdminProductImage(productId: string, imageId: string, file: File) {
  const form = new FormData();
  form.set("file", file);
  return apiUpload<AdminProductDetail>(`/admin/products/${productId}/images/${imageId}/replace`, form);
}

export function updateAdminProductImage(
  productId: string,
  imageId: string,
  payload: { alt_text?: string; is_primary?: boolean; view_kind?: string },
) {
  return apiRequest<AdminProductDetail>(`/admin/products/${productId}/images/${imageId}`, {
    method: "PATCH",
    body: payload,
  });
}

export function reorderAdminProductImages(productId: string, imageIds: string[]) {
  return apiRequest<AdminProductDetail>(`/admin/products/${productId}/images/order`, {
    method: "PATCH",
    body: { image_ids: imageIds },
  });
}

export function deleteAdminProductImage(productId: string, imageId: string) {
  return apiRequest<AdminProductDetail>(`/admin/products/${productId}/images/${imageId}`, { method: "DELETE" });
}

export function getAdminInventory(query: { q?: string; low_stock?: boolean; page?: number; page_size?: number }) {
  const params = new URLSearchParams();
  if (query.q) params.set("q", query.q);
  if (query.low_stock) params.set("low_stock", "true");
  if (query.page) params.set("page", String(query.page));
  if (query.page_size) params.set("page_size", String(query.page_size));
  const encoded = params.toString();
  return apiRequest<InventoryListResponse>(`/admin/inventory${encoded ? `?${encoded}` : ""}`);
}

export function mediaSrc(url: string | null): string | null {
  return url;
}
