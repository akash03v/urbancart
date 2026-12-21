"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { getAdminCustomer } from "@/lib/admin";
import type { AdminCustomer } from "@/lib/types";

export default function AdminCustomerDetailPage() {
  const params = useParams<{ id: string }>();
  const [customer, setCustomer] = useState<AdminCustomer | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!params.id) return;
    void getAdminCustomer(params.id)
      .then(setCustomer)
      .catch((err: unknown) => {
        setError(err instanceof ApiError ? err.message : "Customer details could not be loaded.");
      });
  }, [params.id]);

  if (error) {
    return (
      <div className="space-y-4">
        <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p>
        <Link href="/admin/customers" className="text-sm underline">
          Back to customers
        </Link>
      </div>
    );
  }

  if (!customer) {
    return <p className="text-sm text-stone">Loading customer…</p>;
  }

  return (
    <div className="space-y-6">
      <div>
        <Link href="/admin/customers" className="text-sm underline">
          Back to customers
        </Link>
        <h1 className="mt-3 font-serif text-4xl">{customer.full_name}</h1>
        <p className="mt-2 text-sm text-charcoal-soft">Store-management details only. Passwords, tokens and session credentials are never shown.</p>
      </div>
      <dl className="grid gap-4 border border-line bg-white/80 p-5 sm:grid-cols-2">
        <div>
          <dt className="text-xs uppercase tracking-[0.18em] text-stone">Email</dt>
          <dd className="mt-1 text-sm">{customer.email}</dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-[0.18em] text-stone">Phone</dt>
          <dd className="mt-1 text-sm">{customer.phone || "—"}</dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-[0.18em] text-stone">Registered</dt>
          <dd className="mt-1 text-sm">{new Date(customer.created_at).toLocaleString()}</dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-[0.18em] text-stone">Email verification</dt>
          <dd className="mt-1 text-sm">{customer.email_verified ? "Verified" : "Unverified"}</dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-[0.18em] text-stone">Account status</dt>
          <dd className="mt-1 text-sm">{customer.is_active ? "Active" : "Disabled"}</dd>
        </div>
        <div>
          <dt className="text-xs uppercase tracking-[0.18em] text-stone">Authentication</dt>
          <dd className="mt-1 text-sm capitalize">{customer.auth_providers.join(", ") || "—"}</dd>
        </div>
      </dl>
      <p className="text-sm text-charcoal-soft">Order history and spending totals are not available until the order module is implemented.</p>
    </div>
  );
}
