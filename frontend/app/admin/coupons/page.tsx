"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { getAdminCoupons, updateAdminCoupon } from "@/lib/admin";
import { formatPaise } from "@/lib/money";
import type { AdminCoupon } from "@/lib/types";

export default function AdminCouponsPage() {
  const [items, setItems] = useState<AdminCoupon[]>([]);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const pageSize = 20;

  useEffect(() => {
    const isActive = status === "true" ? true : status === "false" ? false : undefined;
    void getAdminCoupons({ q, is_active: isActive, page, page_size: pageSize })
      .then((response) => {
        setItems(response.items);
        setTotal(response.total);
        setError(null);
      })
      .catch((err: unknown) => {
        setError(err instanceof ApiError ? err.message : "Coupons could not be loaded.");
      })
      .finally(() => setLoading(false));
  }, [q, status, page]);

  async function toggleActive(coupon: AdminCoupon) {
    try {
      const updated = await updateAdminCoupon(coupon.id, { is_active: !coupon.is_active });
      setItems((current) => current.map((item) => (item.id === updated.id ? updated : item)));
      setMessage(`${updated.code} is now ${updated.is_active ? "active" : "inactive"}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The coupon could not be updated.");
    }
  }

  const pageCount = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-serif text-4xl">Coupons</h1>
          <p className="mt-2 text-sm text-charcoal-soft">Create percentage and fixed discounts. Final redemption is enforced at checkout.</p>
        </div>
        <Link href="/admin/coupons/new" className="bg-charcoal px-4 py-2 text-sm text-ivory">
          New coupon
        </Link>
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        <input
          value={q}
          onChange={(event) => {
            setPage(1);
            setQ(event.target.value);
          }}
          placeholder="Search code"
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
          <option value="true">Active</option>
          <option value="false">Inactive</option>
        </select>
      </div>
      {error ? <p className="text-sm text-red-800">{error}</p> : null}
      {message ? <p className="text-sm text-charcoal">{message}</p> : null}
      {loading ? <p className="text-sm text-stone">Loading coupons…</p> : null}
      {!loading && items.length === 0 ? <p className="text-sm text-charcoal-soft">No coupons yet.</p> : null}
      <div className="overflow-x-auto border border-line bg-white/80">
        <table className="min-w-full text-left text-sm">
          <thead className="border-b border-line text-xs uppercase tracking-[0.14em] text-stone">
            <tr>
              <th className="px-4 py-3">Code</th>
              <th className="px-4 py-3">Discount</th>
              <th className="px-4 py-3">Minimum</th>
              <th className="px-4 py-3">Uses</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Actions</th>
            </tr>
          </thead>
          <tbody>
            {items.map((coupon) => (
              <tr key={coupon.id} className="border-b border-line last:border-0">
                <td className="px-4 py-3 font-medium">{coupon.code}</td>
                <td className="px-4 py-3">
                  {coupon.discount_type === "percent" ? `${coupon.percent_off}%` : formatPaise(coupon.amount_off_paise ?? 0)}
                </td>
                <td className="px-4 py-3">{formatPaise(coupon.min_order_paise)}</td>
                <td className="px-4 py-3">
                  {coupon.times_used}
                  {coupon.usage_limit ? ` / ${coupon.usage_limit}` : ""}
                </td>
                <td className="px-4 py-3">{coupon.is_active ? "Active" : "Inactive"}</td>
                <td className="px-4 py-3">
                  <div className="flex flex-wrap gap-3">
                    <Link href={`/admin/coupons/${coupon.id}`} className="underline">
                      Edit
                    </Link>
                    <button type="button" className="underline" onClick={() => void toggleActive(coupon)}>
                      {coupon.is_active ? "Deactivate" : "Activate"}
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex items-center gap-3 text-sm">
        <button type="button" disabled={page <= 1} onClick={() => setPage((value) => value - 1)} className="border border-line px-3 py-1 disabled:opacity-40">
          Previous
        </button>
        <span>
          Page {page} of {pageCount}
        </span>
        <button
          type="button"
          disabled={page >= pageCount}
          onClick={() => setPage((value) => value + 1)}
          className="border border-line px-3 py-1 disabled:opacity-40"
        >
          Next
        </button>
      </div>
    </div>
  );
}
