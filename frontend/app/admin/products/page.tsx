"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { getAdminCategories, getAdminProducts, mediaSrc } from "@/lib/admin";
import { formatPaise } from "@/lib/money";
import type { AdminCategory, AdminProductListItem } from "@/lib/types";

function ProductsTable() {
  const searchParams = useSearchParams();
  const [items, setItems] = useState<AdminProductListItem[]>([]);
  const [categories, setCategories] = useState<AdminCategory[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState(searchParams.get("status") ?? "");
  const [categoryId, setCategoryId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const pageSize = 12;

  useEffect(() => {
    void getAdminCategories()
      .then((response) => setCategories(response.items))
      .catch(() => setCategories([]));
  }, []);

  useEffect(() => {
    void getAdminProducts({ q, status: status || undefined, category_id: categoryId || undefined, page, page_size: pageSize })
      .then((response) => {
        setItems(response.items);
        setTotal(response.total);
        setError(null);
      })
      .catch((err: unknown) => {
        setError(err instanceof ApiError ? err.message : "Products could not be loaded.");
      });
  }, [q, status, categoryId, page]);

  const pageCount = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <h1 className="font-serif text-4xl">Products</h1>
          <p className="mt-2 text-sm text-charcoal-soft">Search, publish, archive and edit the catalogue.</p>
        </div>
        <Link href="/admin/products/new" className="bg-charcoal px-4 py-2 text-sm text-ivory">
          Add product
        </Link>
      </div>

      <div className="grid gap-3 md:grid-cols-3">
        <input
          value={q}
          onChange={(event) => {
            setPage(1);
            setQ(event.target.value);
          }}
          placeholder="Search name, brand or SKU"
          className="border border-line bg-white px-3 py-2 text-sm"
        />
        <select
          value={categoryId}
          onChange={(event) => {
            setPage(1);
            setCategoryId(event.target.value);
          }}
          className="border border-line bg-white px-3 py-2 text-sm"
        >
          <option value="">All categories</option>
          {categories.map((category) => (
            <option key={category.id} value={category.id}>
              {category.name}
            </option>
          ))}
        </select>
        <select
          value={status}
          onChange={(event) => {
            setPage(1);
            setStatus(event.target.value);
          }}
          className="border border-line bg-white px-3 py-2 text-sm"
        >
          <option value="">All statuses</option>
          <option value="active">Published</option>
          <option value="draft">Draft</option>
          <option value="archived">Archived</option>
        </select>
      </div>

      {error ? <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}

      <div className="overflow-x-auto border border-line bg-white/80">
        <table className="min-w-full text-left text-sm">
          <thead className="border-b border-line text-xs uppercase tracking-wide text-stone">
            <tr>
              <th className="px-3 py-3">Product</th>
              <th className="px-3 py-3">Category</th>
              <th className="px-3 py-3">Status</th>
              <th className="px-3 py-3">Price</th>
              <th className="px-3 py-3">Stock</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id} className="border-b border-line/70">
                <td className="px-3 py-3">
                  <Link href={`/admin/products/${item.id}`} className="flex items-center gap-3">
                    <span className="relative h-14 w-11 overflow-hidden bg-ivory-deep">
                      {item.thumbnail_url ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img src={mediaSrc(item.thumbnail_url) ?? ""} alt="" className="h-full w-full object-cover" />
                      ) : null}
                    </span>
                    <span>
                      <span className="block font-medium">{item.name}</span>
                      <span className="block text-xs text-stone">{item.brand}</span>
                    </span>
                  </Link>
                </td>
                <td className="px-3 py-3">{item.category_name}</td>
                <td className="px-3 py-3 capitalize">{item.status === "active" ? "published" : item.status}</td>
                <td className="px-3 py-3">
                  {item.sale_price_paise ? formatPaise(item.sale_price_paise) : formatPaise(item.regular_price_paise)}
                </td>
                <td className="px-3 py-3">{item.total_stock}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 ? <p className="px-3 py-6 text-sm text-stone">No products match these filters.</p> : null}
      </div>

      <div className="flex items-center justify-between text-sm">
        <p>
          Page {page} of {pageCount} · {total} products
        </p>
        <div className="flex gap-2">
          <button type="button" className="border border-line px-3 py-1 disabled:opacity-50" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>
            Previous
          </button>
          <button
            type="button"
            className="border border-line px-3 py-1 disabled:opacity-50"
            disabled={page >= pageCount}
            onClick={() => setPage((value) => value + 1)}
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}

export default function AdminProductsPage() {
  return (
    <Suspense fallback={<p className="text-sm text-stone">Loading products…</p>}>
      <ProductsTable />
    </Suspense>
  );
}
