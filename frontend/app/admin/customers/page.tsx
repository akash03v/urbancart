"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { getAdminCustomers } from "@/lib/admin";
import type { AdminCustomer } from "@/lib/types";

function CustomersTable() {
  const searchParams = useSearchParams();
  const [items, setItems] = useState<AdminCustomer[]>([]);
  const [q, setQ] = useState("");
  const [verified, setVerified] = useState(searchParams.get("verified") ?? "");
  const [sort, setSort] = useState("newest");
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [registered, setRegistered] = useState(0);
  const [verifiedCount, setVerifiedCount] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const pageSize = 20;

  useEffect(() => {
    const emailVerified = verified === "true" ? true : verified === "false" ? false : undefined;
    void getAdminCustomers({ q, email_verified: emailVerified, sort, page, page_size: pageSize })
      .then((response) => {
        setItems(response.items);
        setTotal(response.total);
        setRegistered(response.registered_customers);
        setVerifiedCount(response.verified_customers);
        setError(null);
      })
      .catch((err: unknown) => {
        setError(err instanceof ApiError ? err.message : "Customers could not be loaded.");
      })
      .finally(() => setLoading(false));
  }, [q, verified, sort, page]);

  const pageCount = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-4xl">Customers</h1>
        <p className="mt-2 text-sm text-charcoal-soft">
          Registered customer accounts only. Administrator accounts are excluded. Order history and spending totals will appear after the order module exists.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="border border-line bg-white/80 p-4">
          <p className="text-xs uppercase tracking-[0.18em] text-stone">Registered customers</p>
          <p className="mt-2 font-serif text-3xl">{registered}</p>
        </div>
        <div className="border border-line bg-white/80 p-4">
          <p className="text-xs uppercase tracking-[0.18em] text-stone">Verified customers</p>
          <p className="mt-2 font-serif text-3xl">{verifiedCount}</p>
        </div>
      </div>

      <div className="grid gap-3 md:grid-cols-3">
        <input
          value={q}
          onChange={(event) => {
            setPage(1);
            setQ(event.target.value);
          }}
          placeholder="Search name or email"
          className="border border-line bg-white px-3 py-2 text-sm"
        />
        <select
          value={verified}
          onChange={(event) => {
            setPage(1);
            setVerified(event.target.value);
          }}
          className="border border-line bg-white px-3 py-2 text-sm"
        >
          <option value="">All verification states</option>
          <option value="true">Verified</option>
          <option value="false">Unverified</option>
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
          <option value="name_asc">Name A–Z</option>
          <option value="name_desc">Name Z–A</option>
          <option value="email_asc">Email A–Z</option>
          <option value="email_desc">Email Z–A</option>
        </select>
      </div>

      {error ? <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}
      {loading ? <p className="text-sm text-stone">Loading customers…</p> : null}

      <div className="overflow-x-auto border border-line bg-white/80">
        <table className="min-w-full text-left text-sm">
          <thead className="border-b border-line text-xs uppercase tracking-wide text-stone">
            <tr>
              <th className="px-3 py-3">Customer</th>
              <th className="px-3 py-3">Registered</th>
              <th className="px-3 py-3">Email</th>
              <th className="px-3 py-3">Account</th>
              <th className="px-3 py-3">Sign-in</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id} className="border-b border-line/70">
                <td className="px-3 py-3">
                  <Link href={`/admin/customers/${item.id}`}>
                    <span className="block font-medium">{item.full_name}</span>
                    <span className="block text-xs text-stone">{item.email}</span>
                  </Link>
                </td>
                <td className="px-3 py-3">{new Date(item.created_at).toLocaleDateString()}</td>
                <td className="px-3 py-3">{item.email_verified ? "Verified" : "Unverified"}</td>
                <td className="px-3 py-3">{item.is_active ? "Active" : "Disabled"}</td>
                <td className="px-3 py-3 capitalize">{item.auth_providers.join(", ") || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {!loading && items.length === 0 ? <p className="px-3 py-6 text-sm text-stone">No customers match these filters.</p> : null}
      </div>

      <div className="flex items-center justify-between text-sm">
        <p>
          Page {page} of {pageCount} · {total} customers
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

export default function AdminCustomersPage() {
  return (
    <Suspense fallback={<p className="text-sm text-stone">Loading customers…</p>}>
      <CustomersTable />
    </Suspense>
  );
}
