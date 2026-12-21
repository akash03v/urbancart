"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { FormEvent, Suspense, useEffect, useState } from "react";
import { ConfirmDialog } from "@/components/admin/ConfirmDialog";
import { ApiError } from "@/lib/api";
import {
  adjustAdminInventory,
  getAdminInventory,
  getAdminInventoryMovements,
  getAdminInventorySummary,
  mediaSrc,
  updateAdminInventorySettings,
} from "@/lib/admin";
import type { InventoryItem, InventoryMovement, InventorySummary } from "@/lib/types";

const REASONS = [
  { value: "restock", label: "Restock" },
  { value: "damaged", label: "Damaged stock" },
  { value: "correction", label: "Correction" },
];

function statusLabel(status: string): string {
  return status === "active" ? "published" : status;
}

function InventoryTable() {
  const searchParams = useSearchParams();
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [q, setQ] = useState(searchParams.get("q") ?? "");
  const [lowStock, setLowStock] = useState(searchParams.get("low_stock") === "true");
  const [status, setStatus] = useState(searchParams.get("status") ?? "");
  const [stockStatus, setStockStatus] = useState(searchParams.get("stock_status") ?? "");
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [threshold, setThreshold] = useState(5);
  const [thresholdDraft, setThresholdDraft] = useState("5");
  const [summary, setSummary] = useState<InventorySummary | null>(null);
  const [movements, setMovements] = useState<InventoryMovement[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [adjusting, setAdjusting] = useState<InventoryItem | null>(null);
  const [nextQuantity, setNextQuantity] = useState("");
  const [reason, setReason] = useState("correction");
  const [note, setNote] = useState("");
  const [pendingAdjust, setPendingAdjust] = useState(false);
  const [pendingThreshold, setPendingThreshold] = useState(false);
  const pageSize = 20;

  async function reload() {
    try {
      const [inventory, inventorySummary, history] = await Promise.all([
        getAdminInventory({
          q,
          low_stock: lowStock,
          status: status || undefined,
          stock_status: stockStatus || undefined,
          page,
          page_size: pageSize,
        }),
        getAdminInventorySummary(),
        getAdminInventoryMovements({ page: 1, page_size: 12 }),
      ]);
      setItems(inventory.items);
      setTotal(inventory.total);
      setThreshold(inventory.low_stock_threshold);
      setThresholdDraft(String(inventory.low_stock_threshold));
      setSummary(inventorySummary);
      setMovements(history.items);
      setError(null);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Inventory could not be loaded.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void Promise.all([
      getAdminInventory({
        q,
        low_stock: lowStock,
        status: status || undefined,
        stock_status: stockStatus || undefined,
        page,
        page_size: pageSize,
      }),
      getAdminInventorySummary(),
      getAdminInventoryMovements({ page: 1, page_size: 12 }),
    ])
      .then(([inventory, inventorySummary, history]) => {
        setItems(inventory.items);
        setTotal(inventory.total);
        setThreshold(inventory.low_stock_threshold);
        setThresholdDraft(String(inventory.low_stock_threshold));
        setSummary(inventorySummary);
        setMovements(history.items);
        setError(null);
      })
      .catch((err: unknown) => {
        setError(err instanceof ApiError ? err.message : "Inventory could not be loaded.");
      })
      .finally(() => setLoading(false));
  }, [q, lowStock, status, stockStatus, page]);

  const pageCount = Math.max(1, Math.ceil(total / pageSize));

  function startAdjust(item: InventoryItem) {
    setAdjusting(item);
    setNextQuantity(String(item.stock_quantity));
    setReason("correction");
    setNote("");
  }

  function requestAdjust(event: FormEvent) {
    event.preventDefault();
    if (!adjusting) return;
    const quantity = Number(nextQuantity);
    if (!Number.isInteger(quantity) || quantity < 0) {
      setError("Stock must be a whole number of zero or more.");
      return;
    }
    setPendingAdjust(true);
  }

  async function confirmAdjust() {
    if (!adjusting) return;
    try {
      await adjustAdminInventory(adjusting.variant_id, {
        stock_quantity: Number(nextQuantity),
        reason,
        note: note || undefined,
      });
      setPendingAdjust(false);
      setAdjusting(null);
      setLoading(true);
      await reload();
    } catch (err: unknown) {
      setPendingAdjust(false);
      setError(err instanceof ApiError ? err.message : "Stock could not be updated.");
    }
  }

  async function confirmThreshold() {
    const value = Number(thresholdDraft);
    if (!Number.isInteger(value) || value < 0) {
      setPendingThreshold(false);
      setError("Low-stock threshold must be a whole number of zero or more.");
      return;
    }
    try {
      await updateAdminInventorySettings(value);
      setPendingThreshold(false);
      setLoading(true);
      await reload();
    } catch (err: unknown) {
      setPendingThreshold(false);
      setError(err instanceof ApiError ? err.message : "The low-stock threshold could not be saved.");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-4xl">Inventory</h1>
        <p className="mt-2 text-sm text-charcoal-soft">
          SKU-level stock for every size. Published stock can appear on the storefront. Draft stock stays unpublished.
          Low stock currently means {threshold} or fewer units.
        </p>
      </div>

      {summary ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <div className="border border-line bg-white/80 p-4">
            <p className="text-xs uppercase tracking-[0.18em] text-stone">In-stock sizes</p>
            <p className="mt-2 font-serif text-3xl">{summary.in_stock_variants}</p>
          </div>
          <div className="border border-line bg-white/80 p-4">
            <p className="text-xs uppercase tracking-[0.18em] text-stone">Low-stock sizes</p>
            <p className="mt-2 font-serif text-3xl">{summary.low_stock_variants}</p>
          </div>
          <div className="border border-line bg-white/80 p-4">
            <p className="text-xs uppercase tracking-[0.18em] text-stone">Published units</p>
            <p className="mt-2 font-serif text-3xl">{summary.published_stock_units}</p>
          </div>
          <div className="border border-line bg-white/80 p-4">
            <p className="text-xs uppercase tracking-[0.18em] text-stone">Draft units</p>
            <p className="mt-2 font-serif text-3xl">{summary.draft_stock_units}</p>
          </div>
        </div>
      ) : null}

      <form
        className="flex flex-col gap-3 border border-line bg-white/80 p-4 md:flex-row md:items-end"
        onSubmit={(event) => {
          event.preventDefault();
          setPendingThreshold(true);
        }}
      >
        <label className="text-sm">
          Low-stock threshold
          <input
            value={thresholdDraft}
            onChange={(event) => setThresholdDraft(event.target.value)}
            className="mt-1 block border border-line bg-white px-3 py-2"
            inputMode="numeric"
          />
        </label>
        <button type="submit" className="border border-charcoal px-4 py-2 text-sm">
          Save threshold
        </button>
      </form>

      <div className="grid gap-3 md:grid-cols-4">
        <input
          value={q}
          onChange={(event) => {
            setPage(1);
            setQ(event.target.value);
          }}
          placeholder="Search product or SKU"
          className="border border-line bg-white px-3 py-2 text-sm"
        />
        <select
          value={status}
          onChange={(event) => {
            setPage(1);
            setStatus(event.target.value);
          }}
          className="border border-line bg-white px-3 py-2 text-sm"
        >
          <option value="">All product statuses</option>
          <option value="active">Published</option>
          <option value="draft">Draft</option>
          <option value="archived">Archived</option>
        </select>
        <select
          value={stockStatus}
          onChange={(event) => {
            setPage(1);
            setStockStatus(event.target.value);
          }}
          className="border border-line bg-white px-3 py-2 text-sm"
        >
          <option value="">All stock levels</option>
          <option value="in_stock">In stock</option>
          <option value="low_stock">Low stock</option>
          <option value="out_of_stock">Out of stock</option>
        </select>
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
      {loading ? <p className="text-sm text-stone">Loading inventory…</p> : null}

      <div className="overflow-x-auto border border-line bg-white/80">
        <table className="min-w-full text-left text-sm">
          <thead className="border-b border-line text-xs uppercase tracking-wide text-stone">
            <tr>
              <th className="px-3 py-3">Product</th>
              <th className="px-3 py-3">SKU</th>
              <th className="px-3 py-3">Size</th>
              <th className="px-3 py-3">Stock</th>
              <th className="px-3 py-3">Status</th>
              <th className="px-3 py-3">Adjust</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.variant_id} className="border-b border-line/70">
                <td className="px-3 py-3">
                  <Link href={`/admin/products/${item.product_id}`} className="flex items-center gap-3">
                    <span className="relative h-14 w-11 overflow-hidden bg-ivory-deep">
                      {item.thumbnail_url ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img src={mediaSrc(item.thumbnail_url) ?? ""} alt="" className="h-full w-full object-cover" />
                      ) : null}
                    </span>
                    <span>{item.product_name}</span>
                  </Link>
                </td>
                <td className="px-3 py-3">{item.sku}</td>
                <td className="px-3 py-3">{item.size ?? "—"}</td>
                <td className={`px-3 py-3 ${item.low_stock ? "text-red-800" : ""}`}>
                  {item.stock_quantity}
                  <span className="mt-1 block text-xs capitalize text-stone">{item.stock_status.replaceAll("_", " ")}</span>
                </td>
                <td className="px-3 py-3 capitalize">{statusLabel(item.product_status)}</td>
                <td className="px-3 py-3">
                  <button type="button" className="border border-charcoal px-3 py-1 text-xs" onClick={() => startAdjust(item)}>
                    Adjust
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!loading && items.length === 0 ? <p className="px-3 py-6 text-sm text-stone">No inventory rows match these filters.</p> : null}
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

      {adjusting ? (
        <form className="space-y-3 border border-line bg-white/80 p-4" onSubmit={requestAdjust}>
          <h2 className="font-serif text-2xl">Adjust {adjusting.sku}</h2>
          <p className="text-sm text-charcoal-soft">
            Current stock is {adjusting.stock_quantity}. Stock cannot go below zero. The storefront uses this same SKU quantity.
          </p>
          <div className="grid gap-3 md:grid-cols-3">
            <label className="text-sm">
              New quantity
              <input
                value={nextQuantity}
                onChange={(event) => setNextQuantity(event.target.value)}
                className="mt-1 block w-full border border-line bg-white px-3 py-2"
                inputMode="numeric"
              />
            </label>
            <label className="text-sm">
              Reason
              <select value={reason} onChange={(event) => setReason(event.target.value)} className="mt-1 block w-full border border-line bg-white px-3 py-2">
                {REASONS.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-sm">
              Note
              <input value={note} onChange={(event) => setNote(event.target.value)} className="mt-1 block w-full border border-line bg-white px-3 py-2" />
            </label>
          </div>
          <div className="flex gap-2">
            <button type="submit" className="bg-charcoal px-4 py-2 text-sm text-ivory">
              Review change
            </button>
            <button type="button" className="border border-charcoal px-4 py-2 text-sm" onClick={() => setAdjusting(null)}>
              Cancel
            </button>
          </div>
        </form>
      ) : null}

      <section className="border border-line bg-white/80 p-4">
        <h2 className="font-serif text-2xl">Recent movements</h2>
        {movements.length === 0 ? (
          <p className="mt-3 text-sm text-stone">No inventory movements have been recorded yet.</p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="border-b border-line text-xs uppercase tracking-wide text-stone">
                <tr>
                  <th className="px-3 py-2">When</th>
                  <th className="px-3 py-2">SKU</th>
                  <th className="px-3 py-2">Change</th>
                  <th className="px-3 py-2">Reason</th>
                  <th className="px-3 py-2">Administrator</th>
                </tr>
              </thead>
              <tbody>
                {movements.map((movement) => (
                  <tr key={movement.id} className="border-b border-line/70">
                    <td className="px-3 py-2">{new Date(movement.created_at).toLocaleString()}</td>
                    <td className="px-3 py-2">{movement.sku}</td>
                    <td className="px-3 py-2">
                      {movement.quantity_before} → {movement.quantity_after}
                    </td>
                    <td className="px-3 py-2 capitalize">{movement.reason}</td>
                    <td className="px-3 py-2">{movement.admin_name ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {pendingAdjust && adjusting ? (
        <ConfirmDialog
          title="Confirm stock change"
          message={`Change ${adjusting.sku} from ${adjusting.stock_quantity} to ${nextQuantity} as ${reason}?`}
          confirmLabel="Update stock"
          onCancel={() => setPendingAdjust(false)}
          onConfirm={() => void confirmAdjust()}
        />
      ) : null}
      {pendingThreshold ? (
        <ConfirmDialog
          title="Confirm threshold change"
          message={`Use ${thresholdDraft} as the low-stock threshold for inventory alerts and filters?`}
          confirmLabel="Save threshold"
          onCancel={() => setPendingThreshold(false)}
          onConfirm={() => void confirmThreshold()}
        />
      ) : null}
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
