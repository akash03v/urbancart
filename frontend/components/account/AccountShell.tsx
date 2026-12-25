"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { ReactNode } from "react";
import { useAuth } from "@/features/auth/AuthProvider";
import { useShop } from "@/features/shop/ShopProvider";

const NAV = [
  { href: "/account", label: "Overview" },
  { href: "/account/orders", label: "Orders" },
  { href: "/account/addresses", label: "Addresses" },
  { href: "/account/reviews", label: "Reviews" },
  { href: "/account/returns", label: "Returns" },
  { href: "/wishlist", label: "Wishlist" },
];

export function AccountShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { logout } = useAuth();
  const { refreshShop } = useShop();

  async function handleLogout() {
    await logout();
    await refreshShop();
    router.push("/");
  }

  return (
    <div className="page-shell overflow-x-hidden py-10 md:py-14">
      <div className="grid min-w-0 gap-10 lg:grid-cols-[200px_minmax(0,1fr)]">
        <nav aria-label="Account" className="min-w-0 lg:sticky lg:top-28 lg:self-start">
          <p className="eyebrow">Account</p>
          <ul className="mt-4 flex max-w-full gap-2 overflow-x-auto pb-1 lg:flex-col lg:gap-1 lg:overflow-visible">
            {NAV.map((item) => {
              const active = item.href === "/account" ? pathname === "/account" : pathname.startsWith(item.href);
              return (
                <li key={item.href} className="shrink-0">
                  <Link
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    className={`block border px-3 py-2 text-[11px] tracking-[0.14em] uppercase ${
                      active ? "border-charcoal bg-charcoal text-ivory" : "border-line text-charcoal-soft hover:border-charcoal hover:text-charcoal"
                    }`}
                  >
                    {item.label}
                  </Link>
                </li>
              );
            })}
            <li className="shrink-0">
              <button
                type="button"
                onClick={() => void handleLogout()}
                className="block w-full border border-line px-3 py-2 text-left text-[11px] tracking-[0.14em] text-charcoal-soft uppercase hover:border-charcoal hover:text-charcoal"
              >
                Log out
              </button>
            </li>
          </ul>
        </nav>
        <div className="min-w-0">{children}</div>
      </div>
    </div>
  );
}
