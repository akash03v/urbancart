import { apiGet } from "@/lib/api";
import type {
  CatalogFilters,
  CategoryListResponse,
  ProductDetail,
  ProductListItem,
  ProductListResponse,
  ProductQuery,
} from "@/lib/types";

function toSearchParams(query: ProductQuery): string {
  const params = new URLSearchParams();
  if (query.q) params.set("q", query.q);
  if (query.category) params.set("category", query.category);
  if (query.size) params.set("size", query.size);
  if (query.size_system) params.set("size_system", query.size_system);
  if (query.color) params.set("color", query.color);
  if (query.min_price_paise !== undefined) params.set("min_price_paise", String(query.min_price_paise));
  if (query.max_price_paise !== undefined) params.set("max_price_paise", String(query.max_price_paise));
  if (query.in_stock !== undefined) params.set("in_stock", String(query.in_stock));
  if (query.featured !== undefined) params.set("featured", String(query.featured));
  if (query.new_arrival !== undefined) params.set("new_arrival", String(query.new_arrival));
  if (query.sort) params.set("sort", query.sort);
  if (query.page) params.set("page", String(query.page));
  if (query.page_size) params.set("page_size", String(query.page_size));
  const encoded = params.toString();
  return encoded ? `?${encoded}` : "";
}

export function getCategories() {
  return apiGet<CategoryListResponse>("/categories");
}

export function getCatalogFilters(category?: string) {
  const encoded = category ? `?category=${encodeURIComponent(category)}` : "";
  return apiGet<CatalogFilters>(`/catalog/filters${encoded}`);
}

export function getProducts(query: ProductQuery = {}) {
  return apiGet<ProductListResponse>(`/products${toSearchParams(query)}`);
}

export function getProduct(slug: string) {
  return apiGet<ProductDetail>(`/products/${slug}`);
}

export async function getRelatedProducts(slug: string) {
  const response = await apiGet<{ items: ProductListItem[] }>(`/products/${slug}/related?limit=8`);
  return response.items;
}
