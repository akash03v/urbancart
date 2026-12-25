"use client";

import { useEffect, useId, useState } from "react";
import { useRouter } from "next/navigation";
import { CatalogFilters } from "@/components/catalog/CatalogFilters";
import { listingHref } from "@/lib/listing";
import type { CatalogFilters as CatalogFiltersData, CategoryNode, ProductQuery } from "@/lib/types";

const SORTS = [
  { value: "newest", label: "Newest" },
  { value: "price_asc", label: "Price: low to high" },
  { value: "price_desc", label: "Price: high to low" },
  { value: "name_asc", label: "Name" },
];

export function CatalogToolbar({
  categories,
  filters,
  query,
  total,
}: {
  categories: CategoryNode[];
  filters: CatalogFiltersData;
  query: ProductQuery;
  total: number;
}) {
  const router = useRouter();
  const [panel, setPanel] = useState<"filters" | "sort" | null>(null);
  const titleId = useId();

  useEffect(() => {
    if (!panel) return;
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") setPanel(null);
    }
    document.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [panel]);

  return (
    <>
      <div className="mb-8 flex flex-col gap-4 border-b border-line pb-4 sm:flex-row sm:items-center sm:justify-between">
        <p className="text-sm text-charcoal-soft">
          {total} {total === 1 ? "piece" : "pieces"}
        </p>
        <div className="flex items-center gap-3">
          <button type="button" className="btn-line lg:hidden" onClick={() => setPanel("filters")}>
            Filter
          </button>
          <button type="button" className="btn-line lg:hidden" onClick={() => setPanel("sort")}>
            Sort
          </button>
          <label className="hidden items-center gap-2 text-[11px] tracking-[0.16em] uppercase lg:flex" htmlFor="desktop-sort">
            Sort
            <select
              id="desktop-sort"
              value={query.sort ?? "newest"}
              onChange={(event) => router.push(listingHref({ ...query, sort: event.target.value, page: 1 }))}
              className="border border-line bg-paper px-3 py-2 text-sm tracking-normal normal-case"
            >
              {SORTS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      {panel ? (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-labelledby={titleId}>
          <button type="button" className="absolute inset-0 bg-charcoal/40" aria-label="Close panel" onClick={() => setPanel(null)} />
          <div className="absolute inset-y-0 right-0 flex w-full max-w-sm flex-col bg-paper shadow-xl">
            <div className="flex items-center justify-between border-b border-line px-5 py-4">
              <h2 id={titleId} className="font-serif text-2xl">
                {panel === "filters" ? "Filter" : "Sort"}
              </h2>
              <button type="button" className="text-[11px] tracking-[0.16em] uppercase" onClick={() => setPanel(null)}>
                Close
              </button>
            </div>
            <div className="flex-1 overflow-y-auto px-5 py-6">
              {panel === "filters" ? (
                <CatalogFilters categories={categories} filters={filters} query={query} />
              ) : (
                <ul className="space-y-2">
                  {SORTS.map((option) => {
                    const selected = (query.sort ?? "newest") === option.value;
                    return (
                      <li key={option.value}>
                        <button
                          type="button"
                          className={`w-full border px-4 py-3 text-left text-sm ${selected ? "border-charcoal bg-charcoal text-ivory" : "border-line"}`}
                          onClick={() => {
                            setPanel(null);
                            router.push(listingHref({ ...query, sort: option.value, page: 1 }));
                          }}
                        >
                          {option.label}
                        </button>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          </div>
        </div>
      ) : null}
    </>
  );
}
