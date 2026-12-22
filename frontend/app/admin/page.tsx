"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { getAdminAnalytics, getAdminDashboard } from "@/lib/admin";
import { formatPaise } from "@/lib/money";
import type { AdminDashboardSummary, AnalyticsSummary } from "@/lib/types";

const CARDS: Array<{ key: keyof AdminDashboardSummary; label: string; href?: string; hint?: string }> = [
  { key: "total_products", label: "Total products", href: "/admin/products" },
  { key: "active_products", label: "Published products", href: "/admin/products?status=active" },
  { key: "draft_products", label: "Draft products", href: "/admin/products?status=draft" },
  { key: "total_categories", label: "Total categories", href: "/admin/categories" },
  { key: "registered_customers", label: "Registered customers", href: "/admin/customers", hint: "Customer accounts only. Administrators are excluded." },
  { key: "verified_customers", label: "Verified customers", href: "/admin/customers?verified=true" },
  { key: "in_stock_products", label: "In-stock products", href: "/admin/inventory?stock_status=in_stock", hint: "Any product with at least one active size above zero." },
  { key: "out_of_stock_products", label: "Out-of-stock products", href: "/admin/inventory?stock_status=out_of_stock" },
  { key: "low_stock_products", label: "Low-stock products", href: "/admin/inventory?low_stock=true" },
  { key: "published_stock_units", label: "Published stock units", href: "/admin/inventory?status=active", hint: "Units on published products. These can appear on the storefront." },
  { key: "draft_stock_units", label: "Draft stock units", href: "/admin/inventory?status=draft", hint: "Units on draft products. These are not sold on the storefront." },
];

function formatWhen(value: string): string {
  return new Date(value).toLocaleString();
}

function SalesChart({ series }: { series: AnalyticsSummary["series"] }) {
  const max = Math.max(
    ...series.map((row) => Math.max(row.paid_revenue_paise, row.test_revenue_paise, row.refunded_paise, row.uncollected_cod_paise)),
    1,
  );
  if (series.length === 0) {
    return <p className="text-sm text-stone">No sales were recorded in this date range.</p>;
  }
  return (
    <div>
      <p className="text-xs uppercase tracking-[0.14em] text-stone">Sales chart</p>
      <div className="mt-3 flex h-44 items-end gap-2 overflow-x-auto">
        {series.map((row) => (
          <div key={row.period} className="flex min-w-10 flex-1 flex-col items-center gap-1">
            <div className="flex h-32 w-full items-end justify-center gap-0.5">
              <span className="w-1/4 bg-charcoal" style={{ height: `${(row.paid_revenue_paise / max) * 100}%` }} title={`Paid ${formatPaise(row.paid_revenue_paise)}`} />
              <span className="w-1/4 bg-stone" style={{ height: `${(row.test_revenue_paise / max) * 100}%` }} title={`Test ${formatPaise(row.test_revenue_paise)}`} />
              <span className="w-1/4 bg-amber-800" style={{ height: `${(row.refunded_paise / max) * 100}%` }} title={`Refunded ${formatPaise(row.refunded_paise)}`} />
              <span className="w-1/4 bg-line" style={{ height: `${(row.uncollected_cod_paise / max) * 100}%` }} title={`Uncollected COD ${formatPaise(row.uncollected_cod_paise)}`} />
            </div>
            <span className="max-w-16 truncate text-[10px] text-stone">{row.period}</span>
          </div>
        ))}
      </div>
      <p className="mt-2 text-xs text-stone">Bars show paid revenue, test revenue, refunds and uncollected Cash on Delivery from PostgreSQL.</p>
    </div>
  );
}

export default function AdminHomePage() {
  const [summary, setSummary] = useState<AdminDashboardSummary | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [granularity, setGranularity] = useState("day");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void getAdminDashboard()
      .then(setSummary)
      .catch((err: unknown) => {
        setError(err instanceof ApiError ? err.message : "Dashboard statistics could not be loaded.");
      });
  }, []);

  useEffect(() => {
    void getAdminAnalytics({ start: start || undefined, end: end || undefined, granularity })
      .then(setAnalytics)
      .catch((err: unknown) => {
        setError(err instanceof ApiError ? err.message : "Analytics could not be loaded.");
      });
  }, [start, end, granularity]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-4xl">Dashboard</h1>
        <p className="mt-2 text-sm text-charcoal-soft">
          Catalogue, inventory, customer and order figures come from the live store database. Paid revenue excludes pending payments, uncollected Cash on Delivery, and Razorpay Test Mode or development test orders.
        </p>
      </div>
      {error ? <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}
      {summary ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Link href="/admin/orders" className="border border-line bg-white/80 p-5 hover:border-charcoal">
              <p className="text-xs uppercase tracking-[0.18em] text-stone">Orders</p>
              <p className="mt-3 font-serif text-4xl">{summary.order_count}</p>
            </Link>
            <Link href="/admin/orders?status=pending_payment" className="border border-line bg-white/80 p-5 hover:border-charcoal">
              <p className="text-xs uppercase tracking-[0.18em] text-stone">Pending payments</p>
              <p className="mt-3 font-serif text-4xl">{summary.pending_payment_count}</p>
              <p className="mt-2 text-xs text-stone">{formatPaise(summary.pending_payment_amount_paise)} awaiting payment</p>
            </Link>
            <Link href="/admin/orders?payment_status=paid" className="border border-line bg-white/80 p-5 hover:border-charcoal">
              <p className="text-xs uppercase tracking-[0.18em] text-stone">Paid revenue</p>
              <p className="mt-3 font-serif text-4xl">{formatPaise(summary.paid_revenue_paise)}</p>
              <p className="mt-2 text-xs text-stone">{summary.paid_order_count} collected payments, excluding test, cancelled and uncollected COD. Refunded amounts are listed separately in analytics.</p>
            </Link>
            <Link href="/admin/orders" className="border border-line bg-white/80 p-5 hover:border-charcoal">
              <p className="text-xs uppercase tracking-[0.18em] text-stone">Test order revenue</p>
              <p className="mt-3 font-serif text-4xl">{formatPaise(summary.test_paid_revenue_paise)}</p>
              <p className="mt-2 text-xs text-stone">{summary.test_order_count} test orders, excluded from live revenue</p>
            </Link>
            {CARDS.map((card) => (
              <Link key={card.key} href={card.href ?? "/admin"} className="border border-line bg-white/80 p-5 hover:border-charcoal">
                <p className="text-xs uppercase tracking-[0.18em] text-stone">{card.label}</p>
                <p className="mt-3 font-serif text-4xl">{String(summary[card.key])}</p>
                {card.key === "low_stock_products" ? (
                  <p className="mt-2 text-xs text-stone">Active sizes with stock of {summary.low_stock_threshold} or fewer</p>
                ) : card.hint ? (
                  <p className="mt-2 text-xs text-stone">{card.hint}</p>
                ) : null}
              </Link>
            ))}
          </div>

          {analytics ? (
            <section className="space-y-4 border border-line bg-white/80 p-5">
              <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
                <div>
                  <h2 className="font-serif text-2xl">Sales analytics</h2>
                  <p className="mt-1 text-xs text-stone">Figures come from PostgreSQL. Paid revenue excludes test orders and uncollected Cash on Delivery.</p>
                </div>
                <div className="flex flex-wrap gap-2 text-sm">
                  <input type="date" className="border border-line px-2 py-1" value={start} onChange={(event) => setStart(event.target.value)} />
                  <input type="date" className="border border-line px-2 py-1" value={end} onChange={(event) => setEnd(event.target.value)} />
                  <select className="border border-line px-2 py-1" value={granularity} onChange={(event) => setGranularity(event.target.value)}>
                    <option value="day">Daily</option>
                    <option value="week">Weekly</option>
                    <option value="month">Monthly</option>
                  </select>
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
                <div className="border border-line p-4"><p className="text-xs uppercase tracking-[0.16em] text-stone">Orders</p><p className="mt-2 font-serif text-3xl">{analytics.total_orders}</p></div>
                <div className="border border-line p-4"><p className="text-xs uppercase tracking-[0.16em] text-stone">Paid revenue</p><p className="mt-2 font-serif text-3xl">{formatPaise(analytics.paid_revenue_paise)}</p></div>
                <div className="border border-line p-4"><p className="text-xs uppercase tracking-[0.16em] text-stone">Cancelled</p><p className="mt-2 font-serif text-3xl">{analytics.cancelled_orders}</p></div>
                <div className="border border-line p-4"><p className="text-xs uppercase tracking-[0.16em] text-stone">Refunded</p><p className="mt-2 font-serif text-3xl">{formatPaise(analytics.refunded_paise)}</p></div>
                <div className="border border-line p-4"><p className="text-xs uppercase tracking-[0.16em] text-stone">Customers</p><p className="mt-2 font-serif text-3xl">{analytics.customers}</p></div>
                <div className="border border-line p-4"><p className="text-xs uppercase tracking-[0.16em] text-stone">Low-stock products</p><p className="mt-2 font-serif text-3xl">{analytics.low_stock_products}</p></div>
                <div className="border border-line p-4"><p className="text-xs uppercase tracking-[0.16em] text-stone">Test revenue</p><p className="mt-2 font-serif text-3xl">{formatPaise(analytics.test_revenue_paise)}</p></div>
                <div className="border border-line p-4"><p className="text-xs uppercase tracking-[0.16em] text-stone">Uncollected COD</p><p className="mt-2 font-serif text-3xl">{formatPaise(analytics.uncollected_cod_paise)}</p></div>
              </div>
              <SalesChart series={analytics.series} />
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-sm">
                  <thead><tr className="border-b border-line text-xs uppercase tracking-[0.14em] text-stone"><th className="py-2">Period</th><th>Orders</th><th>Paid</th><th>Test</th><th>Refunded</th><th>Uncollected COD</th></tr></thead>
                  <tbody>
                    {analytics.series.map((row) => (
                      <tr key={row.period} className="border-b border-line/70">
                        <td className="py-2">{row.period}</td>
                        <td>{row.order_count}</td>
                        <td>{formatPaise(row.paid_revenue_paise)}</td>
                        <td>{formatPaise(row.test_revenue_paise)}</td>
                        <td>{formatPaise(row.refunded_paise)}</td>
                        <td>{formatPaise(row.uncollected_cod_paise)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="grid gap-4 lg:grid-cols-2">
                <div>
                  <h3 className="font-serif text-xl">Best-selling products</h3>
                  <ul className="mt-3 space-y-1 text-sm">
                    {analytics.best_sellers.map((item) => (
                      <li key={`${item.product_id}-${item.product_name}`}>{item.product_name} · {item.quantity} · {formatPaise(item.revenue_paise)}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h3 className="font-serif text-xl">Category sales</h3>
                  <ul className="mt-3 space-y-1 text-sm">
                    {analytics.categories.map((item) => (
                      <li key={item.category_name}>{item.category_name} · {item.quantity} · {formatPaise(item.revenue_paise)}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </section>
          ) : null}

          <section className="grid gap-4 lg:grid-cols-2">
            <div className="border border-line bg-white/80 p-5">
              <div className="flex items-center justify-between gap-3">
                <h2 className="font-serif text-2xl">Low-stock alerts</h2>
                <Link href="/admin/inventory?low_stock=true" className="text-sm underline">
                  View inventory
                </Link>
              </div>
              <p className="mt-2 text-xs text-stone">Published sizes at or below the low-stock threshold of {summary.low_stock_threshold}.</p>
              {summary.low_stock_alerts.length === 0 ? (
                <p className="mt-4 text-sm text-stone">No published sizes are currently low in stock.</p>
              ) : (
                <ul className="mt-4 divide-y divide-line/70 text-sm">
                  {summary.low_stock_alerts.map((alert) => (
                    <li key={alert.variant_id} className="flex items-center justify-between gap-3 py-2">
                      <Link href={`/admin/inventory?q=${encodeURIComponent(alert.sku)}`}>
                        {alert.product_name} · {alert.size ?? "One size"} · {alert.sku}
                      </Link>
                      <span className="text-red-800">{alert.stock_quantity}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div className="border border-line bg-white/80 p-5">
              <h2 className="font-serif text-2xl">Recent inventory adjustments</h2>
              {summary.recent_movements.length === 0 ? (
                <p className="mt-4 text-sm text-stone">No stock adjustments have been recorded yet.</p>
              ) : (
                <ul className="mt-4 divide-y divide-line/70 text-sm">
                  {summary.recent_movements.map((movement) => (
                    <li key={movement.id} className="py-2">
                      <p>
                        {movement.product_name} · {movement.sku} · {movement.reason.replace("_", " ")}
                      </p>
                      <p className="text-xs text-stone">
                        {movement.quantity_before} → {movement.quantity_after} ({movement.quantity_delta > 0 ? "+" : ""}
                        {movement.quantity_delta}) · {movement.admin_name ?? (movement.reason === "sale" || movement.reason === "cancellation" ? "Order system" : "Unknown administrator")} · {formatWhen(movement.created_at)}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </section>
        </>
      ) : (
        <p className="text-sm text-stone">Loading catalogue statistics…</p>
      )}
    </div>
  );
}
