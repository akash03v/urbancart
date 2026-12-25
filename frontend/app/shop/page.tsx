import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { ActiveFilters } from "@/components/catalog/ActiveFilters";
import { CatalogFilters } from "@/components/catalog/CatalogFilters";
import { CatalogToolbar } from "@/components/catalog/CatalogToolbar";
import { EmptyState } from "@/components/catalog/EmptyState";
import { ErrorState } from "@/components/catalog/ErrorState";
import { ProductGrid } from "@/components/catalog/ProductGrid";
import { ProductGridSkeleton } from "@/components/catalog/ProductGridSkeleton";
import { getCatalogFilters, getCategories, getProducts } from "@/lib/catalog";
import { findCategory, listingHref } from "@/lib/listing";
import { parsePriceParam } from "@/lib/money";
import type { CatalogFilters as CatalogFiltersData, CategoryListResponse, ProductListResponse, ProductQuery } from "@/lib/types";

export const metadata: Metadata = {
  title: "Shop",
  description: "Browse the UrbanCart catalogue with search, category, size, colour and price filters.",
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
    color: first(params.color) ?? first(params.colour),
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

function listingCopy(query: ProductQuery, categories: CategoryListResponse["items"]) {
  const category = findCategory(categories, query.category);
  if (query.q) {
    return { eyebrow: "Search", title: `Results for “${query.q}”`, copy: "Pieces from the live UrbanCart catalogue that match this search." };
  }
  if (query.new_arrival) {
    return { eyebrow: "Catalogue", title: "New arrivals", copy: "Recently added pieces from the current UrbanCart collection." };
  }
  if (query.featured) {
    return { eyebrow: "Catalogue", title: "Featured", copy: "Selected pieces from the current UrbanCart collection." };
  }
  if (category) {
    return {
      eyebrow: "Catalogue",
      title: category.name,
      copy: category.description ?? "Browse this category in the live UrbanCart catalogue.",
    };
  }
  return { eyebrow: "Catalogue", title: "Shop", copy: "Browse clothing, footwear, bags and accessories from the live catalogue." };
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
  const copy = listingCopy(query, categories.items);
  const category = findCategory(categories.items, query.category);

  return (
    <>
      <nav className="text-[11px] tracking-[0.16em] text-stone uppercase" aria-label="Breadcrumb">
        <Link href="/">Home</Link>
        <span className="mx-2">/</span>
        <Link href="/shop">Shop</Link>
        {category ? (
          <>
            <span className="mx-2">/</span>
            <span className="text-charcoal">{category.name}</span>
          </>
        ) : null}
      </nav>
      <p className="eyebrow mt-6">{copy.eyebrow}</p>
      <h1 className="mt-2 font-serif text-4xl md:text-5xl">{copy.title}</h1>
      <p className="mt-3 max-w-2xl text-sm leading-7 text-charcoal-soft">{copy.copy}</p>

      <div className="mt-10 grid gap-10 lg:grid-cols-[240px_1fr]">
        <aside className="hidden lg:block">
          <CatalogFilters categories={categories.items} filters={filters} query={query} />
        </aside>
        <div>
          <CatalogToolbar categories={categories.items} filters={filters} query={query} total={products.total} />
          <ActiveFilters query={query} categories={categories.items} />

          {products.items.length === 0 ? (
            <EmptyState
              title="No pieces match these filters"
              message="Try a broader search, another category, or clear the current filters."
            />
          ) : (
            <ProductGrid products={products.items} />
          )}

          {totalPages > 1 ? (
            <nav className="mt-12 flex items-center justify-center gap-6 text-sm" aria-label="Pagination">
              {query.page && query.page > 1 ? (
                <Link href={listingHref(query, query.page - 1)} className="underline underline-offset-4">
                  Previous
                </Link>
              ) : (
                <span className="text-stone">Previous</span>
              )}
              <span>
                Page {query.page} of {totalPages}
              </span>
              {query.page && query.page < totalPages ? (
                <Link href={listingHref(query, query.page + 1)} className="underline underline-offset-4">
                  Next
                </Link>
              ) : (
                <span className="text-stone">Next</span>
              )}
            </nav>
          ) : null}
        </div>
      </div>
    </>
  );
}

export default async function ShopPage({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  const query = parseQuery(params);

  return (
    <main className="page-shell py-10 md:py-14">
      <Suspense fallback={<ProductGridSkeleton count={12} />}>
        <ShopResults query={query} />
      </Suspense>
    </main>
  );
}
