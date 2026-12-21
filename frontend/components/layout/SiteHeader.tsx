"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { Logo } from "@/components/layout/Logo";
import { useAuth } from "@/features/auth/AuthProvider";
import { useShop } from "@/features/shop/ShopProvider";

const NAV = [
  { href: "/shop", label: "Shop" },
  { href: "/shop?category=mens-fashion", label: "Men" },
  { href: "/shop?category=womens-fashion", label: "Women" },
  { href: "/shop?category=footwear", label: "Footwear" },
  { href: "/shop?category=bags", label: "Bags" },
  { href: "/shop?category=accessories", label: "Accessories" },
];

export function SiteHeader() {
  const { user, loading, logout } = useAuth();
  const { cart, wishlist, refreshShop } = useShop();
  const router = useRouter();
  const bagCount = cart?.item_count ?? 0;
  const wishlistCount = wishlist?.item_count ?? 0;
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const next = query.trim();
    router.push(next ? `/shop?q=${encodeURIComponent(next)}` : "/shop");
    setOpen(false);
  }

  async function handleLogout() {
    await logout();
    await refreshShop();
    router.push("/login");
  }

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-ivory/95 backdrop-blur">
      <div className="mx-auto flex w-full max-w-7xl items-center justify-between gap-4 px-4 py-4 md:px-8">
        <Logo />
        <nav className="hidden items-center gap-6 text-[12px] tracking-[0.18em] uppercase lg:flex" aria-label="Primary">
          {NAV.map((item) => (
            <Link key={item.href} href={item.href} className="text-charcoal-soft hover:text-charcoal">
              {item.label}
            </Link>
          ))}
        </nav>
        <div className="flex items-center gap-3">
          <form onSubmit={handleSearch} className="hidden md:block" role="search">
            <label className="sr-only" htmlFor="header-search">
              Search products
            </label>
            <input
              id="header-search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search"
              className="w-36 border-b border-line bg-transparent px-1 py-1 text-sm outline-none placeholder:text-stone lg:w-44"
            />
          </form>
          <Link href="/wishlist" className="relative text-sm text-charcoal-soft hover:text-charcoal" aria-label="Wishlist">
            Saved
            {wishlistCount > 0 ? (
              <span className="ml-1 inline-flex min-w-5 items-center justify-center bg-charcoal px-1 text-[10px] text-ivory">
                {wishlistCount}
              </span>
            ) : null}
          </Link>
          <Link href="/cart" className="relative text-sm text-charcoal-soft hover:text-charcoal" aria-label="Shopping bag">
            Bag
            {bagCount > 0 ? (
              <span className="ml-1 inline-flex min-w-5 items-center justify-center bg-charcoal px-1 text-[10px] text-ivory">
                {bagCount}
              </span>
            ) : null}
          </Link>
          <div className="hidden items-center gap-3 text-sm md:flex" suppressHydrationWarning>
            {loading ? (
              <span className="text-stone">…</span>
            ) : user ? (
              <>
                <Link href="/account" className="text-charcoal-soft hover:text-charcoal">
                  {user.full_name}
                </Link>
                <button type="button" onClick={() => void handleLogout()} className="text-charcoal-soft hover:text-charcoal">
                  Log out
                </button>
              </>
            ) : (
              <>
                <Link href="/login" className="text-charcoal-soft hover:text-charcoal">
                  Log in
                </Link>
                <Link href="/register" className="border border-charcoal px-3 py-1.5 text-xs tracking-[0.16em] uppercase">
                  Register
                </Link>
              </>
            )}
          </div>
          <button
            type="button"
            className="border border-line px-3 py-1.5 text-xs tracking-[0.16em] uppercase lg:hidden"
            aria-expanded={open}
            onClick={() => setOpen((value) => !value)}
          >
            Menu
          </button>
        </div>
      </div>
      {open ? (
        <div className="border-t border-line px-4 py-4 lg:hidden">
          <form onSubmit={handleSearch} className="mb-4 md:hidden" role="search">
            <label className="sr-only" htmlFor="mobile-search">
              Search products
            </label>
            <input
              id="mobile-search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search the catalogue"
              className="w-full border border-line bg-white px-3 py-2 text-sm outline-none"
            />
          </form>
          <nav className="flex flex-col gap-3 text-sm tracking-[0.14em] uppercase" aria-label="Mobile">
            {NAV.map((item) => (
              <Link key={item.href} href={item.href} onClick={() => setOpen(false)}>
                {item.label}
              </Link>
            ))}
            <Link href="/wishlist" onClick={() => setOpen(false)}>
              Wishlist{wishlistCount > 0 ? ` (${wishlistCount})` : ""}
            </Link>
            <Link href="/cart" onClick={() => setOpen(false)}>
              Bag{bagCount > 0 ? ` (${bagCount})` : ""}
            </Link>
            {user ? (
              <>
                <Link href="/account" onClick={() => setOpen(false)}>
                  Account
                </Link>
                <button type="button" className="text-left" onClick={() => void handleLogout()}>
                  Log out
                </button>
              </>
            ) : (
              <>
                <Link href="/login" onClick={() => setOpen(false)}>
                  Log in
                </Link>
                <Link href="/register" onClick={() => setOpen(false)}>
                  Register
                </Link>
              </>
            )}
          </nav>
        </div>
      ) : null}
    </header>
  );
}
