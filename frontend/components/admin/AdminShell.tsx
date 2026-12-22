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

  async function handleLogout() {
    await logout();
    router.replace("/login");
  }

  if (loading || (!admin && !denied && user)) {
    return <main className="flex min-h-screen items-center justify-center bg-ivory text-sm text-stone">Checking admin access…</main>;
  }

  if (!user) {
    return <main className="flex min-h-screen items-center justify-center bg-ivory text-sm text-stone">Redirecting to sign in…</main>;
  }

  if (denied || !admin) {
    return (
      <main className="flex min-h-screen flex-col items-center justify-center gap-4 bg-ivory px-6 text-center">
        <h1 className="font-serif text-3xl">Admin access required</h1>
        <p className="max-w-md text-sm text-charcoal-soft">This area is only available to the store administrator.</p>
        <Link href="/" className="border border-charcoal px-4 py-2 text-sm">
          Return to the store
        </Link>
      </main>
    );
  }

  return (
    <div className="flex min-h-screen bg-ivory text-charcoal">
      <aside
        className={`${collapsed ? "w-20" : "w-64"} hidden shrink-0 border-r border-line bg-white/80 md:flex md:flex-col`}
      >
        <div className="flex items-center justify-between px-4 py-5">
          {!collapsed ? (
            <div>
              <p className="font-serif text-2xl">UrbanCart</p>
              <p className="text-xs tracking-[0.16em] text-stone uppercase">Demo store</p>
            </div>
          ) : (
            <p className="font-serif text-xl">UC</p>
          )}
          <button type="button" className="text-xs uppercase tracking-wide text-stone" onClick={() => setCollapsed((value) => !value)}>
            {collapsed ? "Open" : "Hide"}
          </button>
        </div>
        <nav className="flex flex-1 flex-col gap-1 px-3">
          {NAV.map((item) => {
            const active = item.href === "/admin" ? pathname === "/admin" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`px-3 py-2 text-sm ${active ? "bg-charcoal text-ivory" : "text-charcoal-soft hover:bg-ivory-deep"}`}
              >
                {collapsed ? item.label.slice(0, 1) : item.label}
              </Link>
            );
          })}
        </nav>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-line bg-white/80 px-4 py-3 md:px-8">
          <div className="flex items-center gap-3">
            <button type="button" className="border border-line px-3 py-1 text-sm md:hidden" onClick={() => setMobileOpen(true)}>
              Menu
            </button>
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-stone">Store admin</p>
              <p className="text-sm">{admin.full_name}</p>
            </div>
          </div>
          <div className="flex items-center gap-3 text-sm">
            <span className="hidden text-charcoal-soft sm:inline">{admin.email}</span>
            <button type="button" className="border border-charcoal px-3 py-1.5" onClick={() => void handleLogout()}>
              Log out
            </button>
          </div>
        </header>

        {mobileOpen ? (
          <div className="border-b border-line bg-white px-4 py-3 md:hidden">
            <div className="mb-2 flex justify-end">
              <button type="button" className="text-sm" onClick={() => setMobileOpen(false)}>
                Close
              </button>
            </div>
            <nav className="flex flex-col gap-1">
              {NAV.map((item) => (
                <Link key={item.href} href={item.href} className="px-2 py-2 text-sm" onClick={() => setMobileOpen(false)}>
                  {item.label}
                </Link>
              ))}
            </nav>
          </div>
        ) : null}

        <main className="flex-1 px-4 py-6 md:px-8">{children}</main>
      </div>
    </div>
  );
}
