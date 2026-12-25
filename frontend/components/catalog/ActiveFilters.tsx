import Link from "next/link";
import { paiseToRupees } from "@/lib/money";
import { findCategory, hasActiveFilters, listingHref } from "@/lib/listing";
import type { CategoryNode, ProductQuery } from "@/lib/types";

export function ActiveFilters({ query, categories }: { query: ProductQuery; categories: CategoryNode[] }) {
  if (!hasActiveFilters(query)) return null;
  const category = findCategory(categories, query.category);
  const chips: Array<{ key: string; label: string; href: string }> = [];

  if (query.q) chips.push({ key: "q", label: `Search: ${query.q}`, href: listingHref({ ...query, q: undefined, page: 1 }) });
  if (query.category) {
    chips.push({
      key: "category",
      label: category?.name ?? query.category,
      href: listingHref({ ...query, category: undefined, size: undefined, size_system: undefined, page: 1 }),
    });
  }
  if (query.color) chips.push({ key: "color", label: query.color, href: listingHref({ ...query, color: undefined, page: 1 }) });
  if (query.size) {
    chips.push({
      key: "size",
      label: `Size ${query.size}`,
      href: listingHref({ ...query, size: undefined, size_system: undefined, page: 1 }),
    });
  }
  if (query.min_price_paise !== undefined || query.max_price_paise !== undefined) {
    const min = query.min_price_paise !== undefined ? `₹${paiseToRupees(query.min_price_paise)}` : "Any";
    const max = query.max_price_paise !== undefined ? `₹${paiseToRupees(query.max_price_paise)}` : "Any";
    chips.push({
      key: "price",
      label: `${min}–${max}`,
      href: listingHref({ ...query, min_price_paise: undefined, max_price_paise: undefined, page: 1 }),
    });
  }
  if (query.in_stock) chips.push({ key: "stock", label: "In stock", href: listingHref({ ...query, in_stock: undefined, page: 1 }) });
  if (query.featured) chips.push({ key: "featured", label: "Featured", href: listingHref({ ...query, featured: undefined, page: 1 }) });
  if (query.new_arrival) chips.push({ key: "new", label: "New arrivals", href: listingHref({ ...query, new_arrival: undefined, page: 1 }) });

  return (
    <div className="mb-6 flex flex-wrap items-center gap-2">
      {chips.map((chip) => (
        <Link key={chip.key} href={chip.href} className="border border-charcoal px-3 py-1 text-xs tracking-[0.08em]">
          {chip.label}
          <span className="ml-2" aria-hidden="true">
            ×
          </span>
          <span className="sr-only">Remove filter</span>
        </Link>
      ))}
      <Link href="/shop" className="text-[11px] tracking-[0.16em] uppercase underline underline-offset-4">
        Clear all
      </Link>
    </div>
  );
}
