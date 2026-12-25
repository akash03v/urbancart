import { paiseToRupees } from "@/lib/money";
import type { CategoryNode, ProductQuery } from "@/lib/types";

export function listingHref(query: ProductQuery, page = query.page ?? 1) {
  const params = new URLSearchParams();
  if (query.q) params.set("q", query.q);
  if (query.category) params.set("category", query.category);
  if (query.size) params.set("size", query.size);
  if (query.size_system) params.set("size_system", query.size_system);
  if (query.color) params.set("color", query.color);
  if (query.min_price_paise !== undefined) params.set("min_price", String(paiseToRupees(query.min_price_paise)));
  if (query.max_price_paise !== undefined) params.set("max_price", String(paiseToRupees(query.max_price_paise)));
  if (query.in_stock) params.set("in_stock", "true");
  if (query.featured) params.set("featured", "true");
  if (query.new_arrival) params.set("new_arrival", "true");
  if (query.sort && query.sort !== "newest") params.set("sort", query.sort);
  if (page > 1) params.set("page", String(page));
  const encoded = params.toString();
  return encoded ? `/shop?${encoded}` : "/shop";
}

export function flattenCategories(nodes: CategoryNode[]): CategoryNode[] {
  return nodes.flatMap((node) => [node, ...flattenCategories(node.children)]);
}

export function findCategory(nodes: CategoryNode[], slug?: string): CategoryNode | undefined {
  if (!slug) return undefined;
  return flattenCategories(nodes).find((node) => node.slug === slug);
}

export function publishedCategories(nodes: CategoryNode[]): CategoryNode[] {
  return nodes
    .map((node) => ({ ...node, children: publishedCategories(node.children) }))
    .filter((node) => (node.product_count ?? 1) > 0 || node.children.length > 0);
}

export function hasActiveFilters(query: ProductQuery) {
  return Boolean(
    query.q ||
      query.category ||
      query.size ||
      query.color ||
      query.min_price_paise !== undefined ||
      query.max_price_paise !== undefined ||
      query.in_stock ||
      query.featured ||
      query.new_arrival,
  );
}
