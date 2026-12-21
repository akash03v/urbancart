"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { getAdminInventory } from "@/lib/admin";
import type { InventoryItem } from "@/lib/types";

function InventoryTable() {
  const searchParams = useSearchParams();
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [q, setQ] = useState("");
  const [lowStock, setLowStock] = useState(searchParams.get("low_stock") === "true");
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [threshold, setThreshold] = useState(5);
  const [error, setError] = useState<string | null>(null);
  const pageSize = 20;

  useEffect(() => {
    void getAdminInventory({ q, low_stock: lowStock, page, page_size: pageSize })
      .then((response) => {
        setItems(response.items);
        setTotal(response.total);
        setThreshold(response.low_stock_threshold);
        setError(null);
      })
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Inventory could not be loaded."));
  }, [q, lowStock, page]);

  const pageCount = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-4xl">Inventory</h1>
        <p className="mt-2 text-sm text-charcoal-soft">Stock quantities for every size. Low stock means {threshold} or fewer units.</p>
      </div>
      <div className="flex flex-col gap-3 md:flex-row">
        <input
          value={q}
          onChange={(event) => {
            setPage(1);
            setQ(event.target.value);
          }}
          placeholder="Search product or SKU"
          className="border border-line bg-white px-3 py-2 text-sm md:w-80"
        />
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={lowStock}
            onChange={(event) => {
              setPage(1);
              setLowStock(event.target.checked);
            }}
          />
          Low stock only
        </label>
      </div>
      {error ? <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}
      <div className="overflow-x-auto border border-line bg-white/80">
        <table className="min-w-full text-left text-sm">
          <thead className="border-b border-line text-xs uppercase tracking-wide text-stone">
            <tr>
              <th className="px-3 py-3">Product</th>
              <th className="px-3 py-3">SKU</th>
              <th className="px-3 py-3">Size</th>
              <th className="px-3 py-3">Stock</th>
              <th className="px-3 py-3">Status</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.variant_id} className="border-b border-line/70">
                <td className="px-3 py-3">
                  <Link href={`/admin/products/${item.product_id}`}>{item.product_name}</Link>
                </td>
                <td className="px-3 py-3">{item.sku}</td>
                <td className="px-3 py-3">{item.size ?? "—"}</td>
                <td className={`px-3 py-3 ${item.low_stock ? "text-red-800" : ""}`}>{item.stock_quantity}</td>
                <td className="px-3 py-3 capitalize">{item.product_status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex items-center justify-between text-sm">
        <p>
          Page {page} of {pageCount} · {total} variants
        </p>
        <div className="flex gap-2">
          <button type="button" className="border border-line px-3 py-1 disabled:opacity-50" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>
            Previous
          </button>
          <button type="button" className="border border-line px-3 py-1 disabled:opacity-50" disabled={page >= pageCount} onClick={() => setPage((value) => value + 1)}>
            Next
          </button>
        </div>
      </div>
    </div>
  );
}

export default function AdminInventoryPage() {
  return (
    <Suspense fallback={<p className="text-sm text-stone">Loading inventory…</p>}>
      <InventoryTable />
    </Suspense>
  );
}
