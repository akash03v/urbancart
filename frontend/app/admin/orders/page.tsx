"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { FormEvent, Suspense, useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { getAdminOrders, getAdminStoreSettings, updateAdminStoreSettings } from "@/lib/admin";
import { formatPaise } from "@/lib/money";
import { paymentMethodLabel, statusLabel } from "@/lib/orders";
import type { AdminOrderListItem, StoreSettings } from "@/lib/types";

function OrdersTable() {
  const searchParams = useSearchParams();
  const [items, setItems] = useState<AdminOrderListItem[]>([]);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState(searchParams.get("status") ?? "");
  const [paymentStatus, setPaymentStatus] = useState(searchParams.get("payment_status") ?? "");
  const [sort, setSort] = useState("newest");
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [settings, setSettings] = useState<StoreSettings | null>(null);
  const [shippingFee, setShippingFee] = useState("99");
  const [freeShipping, setFreeShipping] = useState("2999");
  const [savingSettings, setSavingSettings] = useState(false);
  const [returnsEnabled, setReturnsEnabled] = useState(true);
  const [returnWindow, setReturnWindow] = useState("7");
  const pageSize = 20;

  useEffect(() => {
    void getAdminOrders({ q, status, payment_status: paymentStatus, sort, page, page_size: pageSize })
      .then((response) => {
        setItems(response.items);
        setTotal(response.total);
        setError(null);
      })
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Orders could not be loaded."))
      .finally(() => setLoading(false));
  }, [q, status, paymentStatus, sort, page]);

  useEffect(() => {
    void getAdminStoreSettings()
      .then((data) => {
        setSettings(data);
        setShippingFee(String(data.shipping_fee_paise / 100));
        setFreeShipping(String(data.free_shipping_threshold_paise / 100));
        setReturnsEnabled(data.returns_enabled ?? true);
        setReturnWindow(String(data.return_window_days ?? 7));
      })
      .catch(() => undefined);
  }, []);

  async function saveShipping(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSavingSettings(true);
    try {
      const updated = await updateAdminStoreSettings({
        shipping_fee_paise: Math.round(Number(shippingFee) * 100),
        free_shipping_threshold_paise: Math.round(Number(freeShipping) * 100),
      });
      setSettings(updated);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Shipping settings could not be saved.");
    } finally {
      setSavingSettings(false);
    }
  }

  const pageCount = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-4xl">Orders</h1>
        <p className="mt-2 text-sm text-charcoal-soft">Search, filter and fulfil customer orders. Paid revenue excludes pending and test payments.</p>
      </div>

      <form className="grid gap-3 border border-line bg-white/80 p-4 md:grid-cols-[1fr_1fr_auto]" onSubmit={(event) => void saveShipping(event)}>
        <label className="text-sm">
          Shipping fee (₹)
          <input className="mt-1 w-full border border-line bg-white px-3 py-2" value={shippingFee} onChange={(event) => setShippingFee(event.target.value)} />
        </label>
        <label className="text-sm">
          Free shipping over (₹)
          <input className="mt-1 w-full border border-line bg-white px-3 py-2" value={freeShipping} onChange={(event) => setFreeShipping(event.target.value)} />
        </label>
        <button type="submit" disabled={savingSettings} className="self-end border border-charcoal px-4 py-2 text-sm">
          {savingSettings ? "Saving…" : "Save shipping"}
        </button>
        {settings ? (
          <p className="md:col-span-3 text-xs text-stone">
            Current: {formatPaise(settings.shipping_fee_paise)} unless merchandise is at least {formatPaise(settings.free_shipping_threshold_paise)}.
          </p>
        ) : null}
      </form>

      <form
        className="grid gap-3 border border-line bg-white/80 p-4 md:grid-cols-[1fr_1fr_auto]"
        onSubmit={(event) => {
          event.preventDefault();
          setSavingSettings(true);
          void updateAdminStoreSettings({
            returns_enabled: returnsEnabled,
            return_window_days: Number(returnWindow),
          })
            .then(setSettings)
            .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Return settings could not be saved."))
            .finally(() => setSavingSettings(false));
        }}
      >
        <label className="text-sm">
          Returns enabled
          <select className="mt-1 w-full border border-line bg-white px-3 py-2" value={returnsEnabled ? "yes" : "no"} onChange={(event) => setReturnsEnabled(event.target.value === "yes")}>
            <option value="yes">Yes</option>
            <option value="no">No</option>
          </select>
        </label>
        <label className="text-sm">
          Return window (days)
          <input className="mt-1 w-full border border-line bg-white px-3 py-2" value={returnWindow} onChange={(event) => setReturnWindow(event.target.value)} />
        </label>
        <button type="submit" disabled={savingSettings} className="self-end border border-charcoal px-4 py-2 text-sm">
          Save returns
        </button>
      </form>

      <div className="grid gap-3 md:grid-cols-4">
        <input
          value={q}
          onChange={(event) => {
            setPage(1);
            setQ(event.target.value);
          }}
          placeholder="Search order, name or email"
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
          <option value="">All statuses</option>
          <option value="pending_payment">Pending payment</option>
          <option value="confirmed">Confirmed</option>
          <option value="processing">Processing</option>
          <option value="shipped">Shipped</option>
          <option value="delivered">Delivered</option>
          <option value="cancelled">Cancelled</option>
        </select>
        <select
          value={paymentStatus}
          onChange={(event) => {
            setPage(1);
            setPaymentStatus(event.target.value);
          }}
          className="border border-line bg-white px-3 py-2 text-sm"
        >
          <option value="">All payments</option>
          <option value="pending">Pending</option>
          <option value="paid">Paid</option>
          <option value="failed">Failed</option>
          <option value="partially_refunded">Partially refunded</option>
          <option value="refunded">Refunded</option>
        </select>
        <select
          value={sort}
          onChange={(event) => {
            setPage(1);
            setSort(event.target.value);
          }}
          className="border border-line bg-white px-3 py-2 text-sm"
        >
          <option value="newest">Newest first</option>
          <option value="oldest">Oldest first</option>
          <option value="total_desc">Total high to low</option>
          <option value="total_asc">Total low to high</option>
          <option value="number_asc">Order number A–Z</option>
        </select>
      </div>

      {error ? <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}
      {loading ? <p className="text-sm text-stone">Loading orders…</p> : null}

      <div className="overflow-x-auto border border-line bg-white/80">
        <table className="min-w-full text-left text-sm">
          <thead className="border-b border-line text-xs uppercase tracking-wide text-stone">
            <tr>
              <th className="px-3 py-3">Order</th>
              <th className="px-3 py-3">Customer</th>
              <th className="px-3 py-3">Status</th>
              <th className="px-3 py-3">Payment</th>
              <th className="px-3 py-3">Reference</th>
              <th className="px-3 py-3">Total</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id} className="border-b border-line/70">
                <td className="px-3 py-3">
                  <Link href={`/admin/orders/${item.order_number}`} className="font-medium">
                    {item.order_number}
                  </Link>
                  <span className="block text-xs text-stone">{new Date(item.created_at).toLocaleString()}</span>
                  {item.is_test ? <span className="text-xs text-amber-800">Test order</span> : null}
                </td>
                <td className="px-3 py-3">
                  <span className="block">{item.customer_name}</span>
                  <span className="block text-xs text-stone">{item.customer_email}</span>
                </td>
                <td className="px-3 py-3 capitalize">{statusLabel(item.status)}</td>
                <td className="px-3 py-3">
                  <span className="block">{paymentMethodLabel(item.payment_method)}</span>
                  <span className="block capitalize text-xs text-stone">
                    {statusLabel(item.payment_status)}
                    {item.payment_method === "cod" && item.payment_status === "pending" && item.status !== "cancelled"
                      ? " · Due on delivery"
                      : ""}
                  </span>
                </td>
                <td className="px-3 py-3 text-xs">{item.razorpay_payment_id ?? "—"}</td>
                <td className="px-3 py-3">{formatPaise(item.total_paise)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {!loading && items.length === 0 ? <p className="px-3 py-6 text-sm text-stone">No orders match these filters.</p> : null}
      </div>

      <div className="flex items-center justify-between text-sm">
        <p>
          Page {page} of {pageCount} · {total} orders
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

export default function AdminOrdersPage() {
  return (
    <Suspense fallback={<p className="text-sm text-stone">Loading orders…</p>}>
      <OrdersTable />
    </Suspense>
  );
}
