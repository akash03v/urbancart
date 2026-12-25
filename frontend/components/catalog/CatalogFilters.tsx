"use client";

import Link from "next/link";
import { paiseToRupees } from "@/lib/money";
import { flattenCategories, listingHref, publishedCategories } from "@/lib/listing";
import type { CatalogFilters as CatalogFiltersData, CategoryNode, ProductQuery } from "@/lib/types";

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
      {!skip.has("color") && query.color ? <input type="hidden" name="color" value={query.color} /> : null}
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
  const visible = publishedCategories(categories);
  const flat = flattenCategories(visible);

  return (
    <div className="space-y-8">
      <form action="/shop" method="get" className="space-y-3">
        <HiddenQueryFields query={query} omit={["q"]} />
        <label className="block text-[11px] tracking-[0.16em] uppercase" htmlFor="listing-search">
          Search
        </label>
        <input
          id="listing-search"
          name="q"
          defaultValue={query.q ?? ""}
          placeholder="Name, brand or description"
          className="w-full border border-line bg-paper px-3 py-2.5 text-sm outline-none focus-visible:ring-2 focus-visible:ring-gold/40"
        />
        <button type="submit" className="btn-line w-full">
          Search
        </button>
      </form>

      <div>
        <h2 className="text-[11px] tracking-[0.16em] uppercase">Category</h2>
        <ul className="mt-3 space-y-2 text-sm">
          <li>
            <Link
              href={listingHref({ ...query, category: undefined, size: undefined, size_system: undefined, page: 1 })}
              className={!query.category ? "text-charcoal" : "text-stone hover:text-charcoal"}
            >
              All pieces
            </Link>
          </li>
          {flat.map((category) => (
            <li key={category.slug} className={category.children.length || visible.some((root) => root.slug === category.slug) ? "pt-1" : "pl-3"}>
              <Link
                href={listingHref({ ...query, category: category.slug, size: undefined, size_system: undefined, page: 1 })}
                className={query.category === category.slug ? "text-charcoal" : "text-stone hover:text-charcoal"}
              >
                {category.name}
                {typeof category.product_count === "number" ? (
                  <span className="ml-2 text-xs text-stone">{category.product_count}</span>
                ) : null}
              </Link>
            </li>
          ))}
        </ul>
      </div>

      {filters.colors.length > 0 ? (
        <div>
          <h2 className="text-[11px] tracking-[0.16em] uppercase">Colour</h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {filters.colors.map((color) => {
              const selected = query.color === color;
              return (
                <Link
                  key={color}
                  href={listingHref({ ...query, color: selected ? undefined : color, page: 1 })}
                  className={`border px-2.5 py-1 text-xs ${selected ? "border-charcoal bg-charcoal text-ivory" : "border-line hover:border-charcoal"}`}
                  aria-pressed={selected}
                >
                  {color}
                </Link>
              );
            })}
          </div>
        </div>
      ) : null}

      {(filters.size_groups?.length ? filters.size_groups : [{ system: "", label: "Size", sizes: filters.sizes }]).map(
        (group) =>
          group.sizes.length > 0 ? (
            <div key={group.system || "size"}>
              <h2 className="text-[11px] tracking-[0.16em] uppercase">{group.label}</h2>
              <div className="mt-3 flex flex-wrap gap-2">
                {group.sizes.map((size) => {
                  const selected = query.size === size && (!group.system || query.size_system === group.system);
                  return (
                    <Link
                      key={`${group.system}-${size}`}
                      href={listingHref({
                        ...query,
                        size: selected ? undefined : size,
                        size_system: selected ? undefined : group.system || undefined,
                        page: 1,
                      })}
                      className={`min-w-10 border px-2 py-1 text-center text-xs ${selected ? "border-charcoal bg-charcoal text-ivory" : "border-line hover:border-charcoal"}`}
                      aria-pressed={selected}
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
        <h2 className="text-[11px] tracking-[0.16em] uppercase">Price (₹)</h2>
        <div className="grid grid-cols-2 gap-2">
          <label className="sr-only" htmlFor="min-price">
            Minimum price
          </label>
          <input
            id="min-price"
            name="min_price"
            type="number"
            min={0}
            step="1"
            defaultValue={query.min_price_paise !== undefined ? paiseToRupees(query.min_price_paise) : ""}
            placeholder={String(Math.floor(paiseToRupees(filters.min_price_paise)))}
            className="border border-line bg-paper px-3 py-2 text-sm"
          />
          <label className="sr-only" htmlFor="max-price">
            Maximum price
          </label>
          <input
            id="max-price"
            name="max_price"
            type="number"
            min={0}
            step="1"
            defaultValue={query.max_price_paise !== undefined ? paiseToRupees(query.max_price_paise) : ""}
            placeholder={String(Math.ceil(paiseToRupees(filters.max_price_paise)))}
            className="border border-line bg-paper px-3 py-2 text-sm"
          />
        </div>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" name="in_stock" value="true" defaultChecked={Boolean(query.in_stock)} />
          In stock only
        </label>
        <button type="submit" className="btn-line w-full">
          Apply price
        </button>
      </form>

      <Link href="/shop" className="inline-block text-[11px] tracking-[0.16em] uppercase underline underline-offset-4">
        Clear all filters
      </Link>
    </div>
  );
}
