"use client";

import Link from "next/link";
import { useState } from "react";
import { paiseToRupees } from "@/lib/money";
import type { CatalogFilters as CatalogFiltersData, CategoryNode, ProductQuery } from "@/lib/types";

function flattenCategories(nodes: CategoryNode[]): CategoryNode[] {
  return nodes.flatMap((node) => [node, ...flattenCategories(node.children)]);
}

function hrefFor(query: ProductQuery, updates: Partial<ProductQuery>) {
  const next = { ...query, ...updates, page: 1 };
  const params = new URLSearchParams();
  if (next.q) params.set("q", next.q);
  if (next.category) params.set("category", next.category);
  if (next.size) params.set("size", next.size);
  if (next.size_system) params.set("size_system", next.size_system);
  if (next.min_price_paise !== undefined) params.set("min_price", String(paiseToRupees(next.min_price_paise)));
  if (next.max_price_paise !== undefined) params.set("max_price", String(paiseToRupees(next.max_price_paise)));
  if (next.in_stock) params.set("in_stock", "true");
  if (next.featured) params.set("featured", "true");
  if (next.new_arrival) params.set("new_arrival", "true");
  if (next.sort) params.set("sort", next.sort);
  const encoded = params.toString();
  return encoded ? `/shop?${encoded}` : "/shop";
}

function HiddenQueryFields({
  query,
  omit = [],
}: {
  query: ProductQuery;
  omit?: Array<keyof ProductQuery>;
}) {
  const skip = new Set(omit);
  return (
    <>
      {!skip.has("q") && query.q ? <input type="hidden" name="q" value={query.q} /> : null}
      {!skip.has("category") && query.category ? <input type="hidden" name="category" value={query.category} /> : null}
      {!skip.has("size") && query.size ? <input type="hidden" name="size" value={query.size} /> : null}
      {!skip.has("size_system") && query.size_system ? <input type="hidden" name="size_system" value={query.size_system} /> : null}
      {!skip.has("min_price_paise") && query.min_price_paise !== undefined ? (
        <input type="hidden" name="min_price" value={String(paiseToRupees(query.min_price_paise))} />
      ) : null}
      {!skip.has("max_price_paise") && query.max_price_paise !== undefined ? (
        <input type="hidden" name="max_price" value={String(paiseToRupees(query.max_price_paise))} />
      ) : null}
      {!skip.has("in_stock") && query.in_stock ? <input type="hidden" name="in_stock" value="true" /> : null}
      {!skip.has("featured") && query.featured ? <input type="hidden" name="featured" value="true" /> : null}
      {!skip.has("new_arrival") && query.new_arrival ? <input type="hidden" name="new_arrival" value="true" /> : null}
      {!skip.has("sort") && query.sort ? <input type="hidden" name="sort" value={query.sort} /> : null}
    </>
  );
}

export function CatalogFilters({
  categories,
  filters,
  query,
}: {
  categories: CategoryNode[];
  filters: CatalogFiltersData;
  query: ProductQuery;
}) {
  const flat = flattenCategories(categories);
  const [open, setOpen] = useState(false);

  return (
    <aside>
      <button
        type="button"
        className="mb-4 w-full border border-charcoal px-4 py-2 text-xs tracking-[0.16em] uppercase lg:hidden"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
      >
        {open ? "Hide filters" : "Filter and search"}
      </button>
      <div className={`${open ? "block" : "hidden"} space-y-8 lg:block`}>
        <form action="/shop" method="get" className="space-y-3">
          <HiddenQueryFields query={query} omit={["q"]} />
          <label className="block text-xs tracking-[0.18em] uppercase" htmlFor="listing-search">
            Search
          </label>
          <input
            id="listing-search"
            name="q"
            defaultValue={query.q ?? ""}
            placeholder="Search name, brand or description"
            className="w-full border border-line bg-white px-3 py-2 text-sm outline-none"
          />
          <button type="submit" className="border border-charcoal px-4 py-2 text-xs tracking-[0.16em] uppercase">
            Search
          </button>
        </form>

        <div>
          <h2 className="text-xs tracking-[0.18em] uppercase">Category</h2>
          <ul className="mt-3 space-y-2 text-sm">
            <li>
              <Link
                href={hrefFor(query, { category: undefined, size: undefined, size_system: undefined })}
                className={!query.category ? "text-charcoal" : "text-stone"}
              >
                All
              </Link>
            </li>
            {flat.map((category) => (
              <li key={category.slug}>
                <Link
                  href={hrefFor(query, { category: category.slug, size: undefined, size_system: undefined })}
                  className={query.category === category.slug ? "text-charcoal" : "text-stone"}
                >
                  {category.name}
                </Link>
              </li>
            ))}
          </ul>
        </div>

        {(filters.size_groups?.length ? filters.size_groups : [{ system: "", label: "Size", sizes: filters.sizes }]).map(
          (group) =>
            group.sizes.length > 0 ? (
              <div key={group.system || "size"}>
                <h2 className="text-xs tracking-[0.18em] uppercase">{group.label}</h2>
                <div className="mt-3 flex flex-wrap gap-2">
                  {group.sizes.map((size) => {
                    const selected = query.size === size && (!group.system || query.size_system === group.system);
                    return (
                      <Link
                        key={`${group.system}-${size}`}
                        href={hrefFor(query, {
                          size: selected ? undefined : size,
                          size_system: selected ? undefined : group.system || undefined,
                        })}
                        className={`border px-2 py-1 text-xs ${selected ? "border-charcoal bg-charcoal text-ivory" : "border-line"}`}
                      >
                        {size}
                      </Link>
                    );
                  })}
                </div>
              </div>
            ) : null,
        )}

        <form action="/shop" method="get" className="space-y-3">
          <HiddenQueryFields query={query} omit={["min_price_paise", "max_price_paise", "in_stock"]} />
          <h2 className="text-xs tracking-[0.18em] uppercase">Price (₹)</h2>
          <div className="grid grid-cols-2 gap-2">
            <input
              name="min_price"
              type="number"
              min={0}
              step="1"
              defaultValue={query.min_price_paise !== undefined ? paiseToRupees(query.min_price_paise) : ""}
              placeholder={String(Math.floor(paiseToRupees(filters.min_price_paise)))}
              className="border border-line bg-white px-3 py-2 text-sm"
            />
            <input
              name="max_price"
              type="number"
              min={0}
              step="1"
              defaultValue={query.max_price_paise !== undefined ? paiseToRupees(query.max_price_paise) : ""}
              placeholder={String(Math.ceil(paiseToRupees(filters.max_price_paise)))}
              className="border border-line bg-white px-3 py-2 text-sm"
            />
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" name="in_stock" value="true" defaultChecked={Boolean(query.in_stock)} />
            In stock only
          </label>
          <button type="submit" className="border border-charcoal px-4 py-2 text-xs tracking-[0.16em] uppercase">
            Apply price
          </button>
        </form>

        <p className="text-xs text-stone">
          Price range in the catalogue: ₹{Math.floor(paiseToRupees(filters.min_price_paise))}–₹
          {Math.ceil(paiseToRupees(filters.max_price_paise))}
        </p>
        <Link href="/shop" className="inline-block text-xs tracking-[0.16em] uppercase underline">
          Clear all filters
        </Link>
      </div>
    </aside>
  );
}