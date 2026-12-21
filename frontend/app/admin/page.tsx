"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { getAdminDashboard } from "@/lib/admin";
import type { AdminDashboardSummary } from "@/lib/types";

const CARDS: Array<{ key: keyof AdminDashboardSummary; label: string; href?: string }> = [
  { key: "total_products", label: "Total products", href: "/admin/products" },
  { key: "active_products", label: "Active products", href: "/admin/products?status=active" },
  { key: "draft_products", label: "Draft products", href: "/admin/products?status=draft" },
  { key: "total_categories", label: "Total categories", href: "/admin/categories" },
  { key: "in_stock_products", label: "In-stock products", href: "/admin/inventory" },
  { key: "out_of_stock_products", label: "Out-of-stock products", href: "/admin/inventory" },
  { key: "low_stock_products", label: "Low-stock products", href: "/admin/inventory?low_stock=true" },
];

export default function AdminHomePage() {
  const [summary, setSummary] = useState<AdminDashboardSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void getAdminDashboard()
      .then(setSummary)
      .catch((err: unknown) => {
        setError(err instanceof ApiError ? err.message : "Dashboard statistics could not be loaded.");
      });
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-4xl">Dashboard</h1>
        <p className="mt-2 text-sm text-charcoal-soft">
          Catalogue and inventory figures come from the live store database. Sales and customer totals will appear in a later milestone.
        </p>
      </div>
      {error ? <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}
      {summary ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {CARDS.map((card) => (
            <Link key={card.key} href={card.href ?? "/admin"} className="border border-line bg-white/80 p-5 hover:border-charcoal">
              <p className="text-xs uppercase tracking-[0.18em] text-stone">{card.label}</p>
              <p className="mt-3 font-serif text-4xl">{summary[card.key]}</p>
              {card.key === "low_stock_products" ? (
                <p className="mt-2 text-xs text-stone">Stock of {summary.low_stock_threshold} or fewer</p>
              ) : null}
            </Link>
          ))}
        </div>
      ) : (
        <p className="text-sm text-stone">Loading catalogue statistics…</p>
      )}
    </div>
  );
}
