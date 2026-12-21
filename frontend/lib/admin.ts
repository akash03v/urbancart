import { apiRequest, apiUpload } from "@/lib/api";
import type {
  AdminCategory,
  AdminCategoryListResponse,
  AdminCoupon,
  AdminCouponListResponse,
  AdminCouponWrite,
  AdminCustomer,
  AdminCustomerListResponse,
  AdminDashboardSummary,
  AdminProductDetail,
  AdminProductListResponse,
  AdminProductWrite,
  InventoryItem,
  InventoryListResponse,
  InventoryMovementListResponse,
  InventorySummary,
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

export function getAdminInventory(query: {
  q?: string;
  low_stock?: boolean;
  status?: string;
  stock_status?: string;
  page?: number;
  page_size?: number;
}) {
  const params = new URLSearchParams();
  if (query.q) params.set("q", query.q);
  if (query.low_stock) params.set("low_stock", "true");
  if (query.status) params.set("status", query.status);
  if (query.stock_status) params.set("stock_status", query.stock_status);
  if (query.page) params.set("page", String(query.page));
  if (query.page_size) params.set("page_size", String(query.page_size));
  const encoded = params.toString();
  return apiRequest<InventoryListResponse>(`/admin/inventory${encoded ? `?${encoded}` : ""}`);
}

export function getAdminInventorySummary() {
  return apiRequest<InventorySummary>("/admin/inventory/summary");
}

export function getAdminInventoryMovements(query: { variant_id?: string; page?: number; page_size?: number }) {
  const params = new URLSearchParams();
  if (query.variant_id) params.set("variant_id", query.variant_id);
  if (query.page) params.set("page", String(query.page));
  if (query.page_size) params.set("page_size", String(query.page_size));
  const encoded = params.toString();
  return apiRequest<InventoryMovementListResponse>(`/admin/inventory/movements${encoded ? `?${encoded}` : ""}`);
}

export function adjustAdminInventory(
  variantId: string,
  payload: { stock_quantity: number; reason: string; note?: string },
) {
  return apiRequest<InventoryItem>(`/admin/inventory/variants/${variantId}/adjust`, {
    method: "POST",
    body: payload,
  });
}

export function updateAdminInventorySettings(lowStockThreshold: number) {
  return apiRequest<{ low_stock_threshold: number }>("/admin/inventory/settings", {
    method: "PATCH",
    body: { low_stock_threshold: lowStockThreshold },
  });
}

export function getAdminCustomers(query: {
  q?: string;
  email_verified?: boolean;
  is_active?: boolean;
  sort?: string;
  page?: number;
  page_size?: number;
}) {
  const params = new URLSearchParams();
  if (query.q) params.set("q", query.q);
  if (query.email_verified !== undefined) params.set("email_verified", String(query.email_verified));
  if (query.is_active !== undefined) params.set("is_active", String(query.is_active));
  if (query.sort) params.set("sort", query.sort);
  if (query.page) params.set("page", String(query.page));
  if (query.page_size) params.set("page_size", String(query.page_size));
  const encoded = params.toString();
  return apiRequest<AdminCustomerListResponse>(`/admin/customers${encoded ? `?${encoded}` : ""}`);
}

export function getAdminCustomer(id: string) {
  return apiRequest<AdminCustomer>(`/admin/customers/${id}`);
}

export function getAdminCoupons(query: { q?: string; is_active?: boolean; page?: number; page_size?: number } = {}) {
  const params = new URLSearchParams();
  if (query.q) params.set("q", query.q);
  if (query.is_active !== undefined) params.set("is_active", String(query.is_active));
  if (query.page) params.set("page", String(query.page));
  if (query.page_size) params.set("page_size", String(query.page_size));
  const encoded = params.toString();
  return apiRequest<AdminCouponListResponse>(`/admin/coupons${encoded ? `?${encoded}` : ""}`);
}

export function getAdminCoupon(id: string) {
  return apiRequest<AdminCoupon>(`/admin/coupons/${id}`);
}

export function createAdminCoupon(payload: AdminCouponWrite) {
  return apiRequest<AdminCoupon>("/admin/coupons", { method: "POST", body: payload });
}

export function updateAdminCoupon(id: string, payload: Partial<AdminCouponWrite>) {
  return apiRequest<AdminCoupon>(`/admin/coupons/${id}`, { method: "PATCH", body: payload });
}

export function mediaSrc(url: string | null): string | null {
  return url;
}
