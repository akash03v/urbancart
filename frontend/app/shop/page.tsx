import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { CatalogFilters } from "@/components/catalog/CatalogFilters";
import { EmptyState } from "@/components/catalog/EmptyState";
import { ErrorState } from "@/components/catalog/ErrorState";
import { ProductGrid } from "@/components/catalog/ProductGrid";
import { ProductGridSkeleton } from "@/components/catalog/ProductGridSkeleton";
import { getCatalogFilters, getCategories, getProducts } from "@/lib/catalog";
import { parsePriceParam } from "@/lib/money";
import type { CatalogFilters as CatalogFiltersData, CategoryListResponse, ProductListResponse, ProductQuery } from "@/lib/types";

export const metadata: Metadata = {
  title: "Shop",
  description: "Browse the UrbanCart catalogue with search, category, size and price filters.",
};

type SearchParams = Promise<Record<string, string | string[] | undefined>>;

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

function parseQuery(params: Record<string, string | string[] | undefined>): ProductQuery {
  const page = Number(first(params.page) ?? "1");
  return {
    q: first(params.q),
    category: first(params.category),
    size: first(params.size),
    size_system: first(params.size_system),
    min_price_paise: parsePriceParam(first(params.min_price)),
    max_price_paise: parsePriceParam(first(params.max_price)),
    in_stock: first(params.in_stock) === "true" ? true : undefined,
    featured: first(params.featured) === "true" ? true : undefined,
    new_arrival: first(params.new_arrival) === "true" ? true : undefined,
    sort: first(params.sort) ?? "newest",
    page: Number.isFinite(page) && page > 0 ? page : 1,
    page_size: 12,
  };
}

function listingHref(query: ProductQuery, page: number) {
  const params = new URLSearchParams();
  if (query.q) params.set("q", query.q);
  if (query.category) params.set("category", query.category);
  if (query.size) params.set("size", query.size);
  if (query.size_system) params.set("size_system", query.size_system);
  if (query.min_price_paise !== undefined) params.set("min_price", String(query.min_price_paise / 100));
  if (query.max_price_paise !== undefined) params.set("max_price", String(query.max_price_paise / 100));
  if (query.in_stock) params.set("in_stock", "true");
  if (query.featured) params.set("featured", "true");
  if (query.new_arrival) params.set("new_arrival", "true");
  if (query.sort) params.set("sort", query.sort);
  if (page > 1) params.set("page", String(page));
  const encoded = params.toString();
  return encoded ? `/shop?${encoded}` : "/shop";
}

async function ShopResults({ query }: { query: ProductQuery }) {
  let categories: CategoryListResponse | undefined;
  let filters: CatalogFiltersData | undefined;
  let products: ProductListResponse | undefined;
  let loadError: string | null = null;

  try {
    [categories, filters, products] = await Promise.all([
      getCategories(),
      getCatalogFilters(query.category),
      getProducts(query),
    ]);
  } catch (error) {
    loadError = error instanceof Error ? error.message : "Unable to load the catalogue.";
  }

  if (loadError || !categories || !filters || !products) {
    return <ErrorState message={loadError ?? "Unable to load the catalogue."} />;
  }

  const totalPages = Math.max(1, Math.ceil(products.total / (query.page_size ?? 12)));

  return (
    <div className="grid gap-10 lg:grid-cols-[240px_1fr]">
      <CatalogFilters categories={categories.items} filters={filters} query={query} />
      <div>
        <div className="mb-8 flex flex-col gap-4 border-b border-line pb-4 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-sm text-charcoal-soft">
            {products.total} {products.total === 1 ? "piece" : "pieces"}
          </p>
          <form action="/shop" method="get" className="flex items-center gap-2">
            {query.q ? <input type="hidden" name="q" value={query.q} /> : null}
            {query.category ? <input type="hidden" name="category" value={query.category} /> : null}
            {query.size ? <input type="hidden" name="size" value={query.size} /> : null}
            {query.size_system ? <input type="hidden" name="size_system" value={query.size_system} /> : null}
            {query.min_price_paise !== undefined ? <input type="hidden" name="min_price" value={String(query.min_price_paise / 100)} /> : null}
            {query.max_price_paise !== undefined ? <input type="hidden" name="max_price" value={String(query.max_price_paise / 100)} /> : null}
            {query.in_stock ? <input type="hidden" name="in_stock" value="true" /> : null}
            {query.featured ? <input type="hidden" name="featured" value="true" /> : null}
            {query.new_arrival ? <input type="hidden" name="new_arrival" value="true" /> : null}
            <label htmlFor="sort" className="text-xs tracking-[0.16em] uppercase">
              Sort
            </label>
            <select id="sort" name="sort" defaultValue={query.sort} className="border border-line bg-white px-3 py-2 text-sm">
              <option value="newest">Newest</option>
              <option value="price_asc">Price: low to high</option>
              <option value="price_desc">Price: high to low</option>
              <option value="name_asc">Name</option>
            </select>
            <button type="submit" className="border border-charcoal px-3 py-2 text-xs tracking-[0.16em] uppercase">
              Apply
            </button>
          </form>
        </div>

        {products.items.length === 0 ? (
          <EmptyState
            title="No pieces match these filters"
            message="Try a broader search, another category, or clear the current filters."
          />
        ) : (
          <ProductGrid products={products.items} />
        )}

        {totalPages > 1 ? (
          <nav className="mt-12 flex items-center justify-center gap-4 text-sm" aria-label="Pagination">
            {query.page && query.page > 1 ? (
              <Link href={listingHref(query, query.page - 1)} className="underline">
                Previous
              </Link>
            ) : (
              <span className="text-stone">Previous</span>
            )}
            <span>
              Page {query.page} of {totalPages}
            </span>
            {query.page && query.page < totalPages ? (
              <Link href={listingHref(query, query.page + 1)} className="underline">
                Next
              </Link>
            ) : (
              <span className="text-stone">Next</span>
            )}
          </nav>
        ) : null}
      </div>
    </div>
  );
}

export default async function ShopPage({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  const query = parseQuery(params);

  return (
    <main className="mx-auto w-full max-w-7xl px-4 py-12 md:px-8">
      <p className="text-xs tracking-[0.2em] text-stone uppercase">Catalogue</p>
      <h1 className="mt-2 font-serif text-5xl">Shop</h1>
      <p className="mt-3 max-w-2xl text-sm leading-7 text-charcoal-soft">
        Search the live UrbanCart catalogue, then refine by category, size and price.
      </p>
      <div className="mt-10">
        <Suspense fallback={<ProductGridSkeleton count={12} />}>
          <ShopResults query={query} />
        </Suspense>
      </div>
    </main>
  );
}
