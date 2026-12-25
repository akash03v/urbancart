"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { useAuth } from "@/features/auth/AuthProvider";
import { apiRequest } from "@/lib/api";
import type { User } from "@/lib/types";

const NAV = [
  { href: "/admin", label: "Overview" },
  { href: "/admin/products", label: "Products" },
  { href: "/admin/categories", label: "Categories" },
  { href: "/admin/inventory", label: "Inventory" },
  { href: "/admin/customers", label: "Customers" },
  { href: "/admin/orders", label: "Orders" },
  { href: "/admin/coupons", label: "Coupons" },
  { href: "/admin/reviews", label: "Reviews" },
  { href: "/admin/returns", label: "Returns" },
];

export function AdminShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [admin, setAdmin] = useState<User | null>(null);
  const [denied, setDenied] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    if (loading) return;
    if (!user) {
      router.replace(`/login?next=${encodeURIComponent(pathname || "/admin")}`);
      return;
    }
    void apiRequest<User>("/admin/session")
      .then((session) => {
        setAdmin(session);
        setDenied(false);
      })
      .catch(() => {
        setAdmin(null);
        setDenied(true);
      });
  }, [loading, user, router, pathname]);

  useEffect(() => {
    if (!mobileOpen) return;
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") setMobileOpen(false);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [mobileOpen]);

  async function handleLogout() {
    await logout();
    router.replace("/login");
  }

  if (loading || (!admin && !denied && user)) {
    return <main className="flex min-h-screen items-center justify-center bg-paper text-sm text-stone">Checking admin access…</main>;
  }

  if (!user) {
    return <main className="flex min-h-screen items-center justify-center bg-paper text-sm text-stone">Redirecting to sign in…</main>;
  }

  if (denied || !admin) {
    return (
      <main className="flex min-h-screen flex-col items-center justify-center gap-4 bg-paper px-6 text-center">
        <h1 className="font-serif text-3xl">Admin access required</h1>
        <p className="max-w-md text-sm text-charcoal-soft">This area is only available to the store administrator.</p>
        <Link href="/" className="btn-line">
          Return to the store
        </Link>
      </main>
    );
  }

  return (
    <div className="flex min-h-screen bg-paper text-charcoal">
      <aside
        className={`${collapsed ? "w-[4.5rem]" : "w-60"} hidden shrink-0 border-r border-line bg-ivory md:flex md:flex-col`}
      >
        <div className="flex items-center justify-between gap-2 px-4 py-5">
          {!collapsed ? (
            <div>
              <p className="font-serif text-2xl">UrbanCart</p>
              <p className="text-[10px] tracking-[0.16em] text-stone uppercase">Admin</p>
            </div>
          ) : (
            <p className="font-serif text-xl">UC</p>
          )}
          <button
            type="button"
            className="text-[10px] tracking-[0.14em] text-stone uppercase"
            onClick={() => setCollapsed((value) => !value)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? "Open" : "Hide"}
          </button>
        </div>
        <nav className="flex flex-1 flex-col gap-1 px-3 pb-6" aria-label="Admin">
          {NAV.map((item) => {
            const active = item.href === "/admin" ? pathname === "/admin" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`px-3 py-2 text-sm ${active ? "bg-charcoal text-ivory" : "text-charcoal-soft hover:bg-ivory-deep"}`}
                title={item.label}
              >
                {collapsed ? item.label.slice(0, 1) : item.label}
              </Link>
            );
          })}
        </nav>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-line bg-paper px-4 py-3 md:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="inline-flex min-h-10 items-center border border-charcoal px-3 text-[11px] tracking-[0.16em] uppercase md:hidden"
              onClick={() => setMobileOpen(true)}
              aria-expanded={mobileOpen}
            >
              Menu
            </button>
            <div>
              <p className="text-[10px] tracking-[0.18em] text-stone uppercase">Store administration</p>
              <p className="text-sm">{admin.full_name}</p>
            </div>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <Link href="/" className="hidden text-charcoal-soft underline underline-offset-4 sm:inline">
              View store
            </Link>
            <span className="hidden text-charcoal-soft md:inline">{admin.email}</span>
            <button type="button" className="btn-line min-h-10 px-3" onClick={() => void handleLogout()}>
              Log out
            </button>
          </div>
        </header>

        {mobileOpen ? (
          <div className="fixed inset-0 z-50 md:hidden" role="dialog" aria-modal="true" aria-label="Admin navigation">
            <button type="button" className="absolute inset-0 bg-charcoal/40" aria-label="Close menu" onClick={() => setMobileOpen(false)} />
            <div className="absolute inset-y-0 left-0 flex w-72 flex-col bg-paper">
              <div className="flex items-center justify-between border-b border-line px-4 py-4">
                <p className="font-serif text-2xl">Admin</p>
                <button type="button" className="text-[11px] tracking-[0.14em] uppercase" onClick={() => setMobileOpen(false)}>
                  Close
                </button>
              </div>
              <nav className="flex flex-col gap-1 p-3" aria-label="Admin">
                {NAV.map((item) => {
                  const active = item.href === "/admin" ? pathname === "/admin" : pathname.startsWith(item.href);
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      className={`px-3 py-2 text-sm ${active ? "bg-charcoal text-ivory" : "text-charcoal-soft"}`}
                      onClick={() => setMobileOpen(false)}
                    >
                      {item.label}
                    </Link>
                  );
                })}
              </nav>
            </div>
          </div>
        ) : null}

        <main className="flex-1 overflow-x-auto px-4 py-6 md:px-6">{children}</main>
      </div>
    </div>
  );
}
