"use client";

import Link from "next/link";
import { FormEvent, useEffect, useId, useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { Heart, Menu, Search, ShoppingBag, UserRound, X } from "lucide-react";
import { Logo } from "@/components/layout/Logo";
import { useAuth } from "@/features/auth/AuthProvider";
import { useShop } from "@/features/shop/ShopProvider";
import { getCategories } from "@/lib/catalog";
import { publishedCategories } from "@/lib/listing";
import { loginHref } from "@/lib/safeRedirect";
import type { CategoryNode } from "@/lib/types";

type NavItem = { href: string; label: string; children?: Array<{ href: string; label: string }> };

const FALLBACK_NAV: NavItem[] = [
  { href: "/shop?category=mens-fashion", label: "Men" },
  { href: "/shop?category=womens-fashion", label: "Women" },
  { href: "/shop?category=footwear", label: "Footwear" },
  { href: "/shop?category=bags", label: "Bags" },
  { href: "/shop?category=accessories", label: "Accessories" },
  { href: "/shop?new_arrival=true", label: "New in" },
];

const ROOT_LABELS: Record<string, string> = {
  "mens-fashion": "Men",
  "womens-fashion": "Women",
  footwear: "Footwear",
  bags: "Bags",
  accessories: "Accessories",
};

function childLabel(name: string) {
  return name.replace(/^Men's\s+/i, "").replace(/^Women's\s+/i, "");
}

function navFromCategories(categories: CategoryNode[]): NavItem[] {
  const published = publishedCategories(categories);
  const items = published
    .filter((category) => ROOT_LABELS[category.slug])
    .map((category) => ({
      href: `/shop?category=${category.slug}`,
      label: ROOT_LABELS[category.slug],
      children: category.children.map((child) => ({
        href: `/shop?category=${child.slug}`,
        label: childLabel(child.name),
      })),
    }));
  return [...items, { href: "/shop?new_arrival=true", label: "New in" }];
}

function Tooltip({ label, children, align = "center" }: { label: string; children: ReactNode; align?: "center" | "end" }) {
  return (
    <span className="group relative inline-flex">
      {children}
      <span
        role="tooltip"
        aria-hidden="true"
        className={`pointer-events-none absolute top-full z-50 mt-2 whitespace-nowrap bg-charcoal px-2 py-1 text-[10px] tracking-[0.16em] text-ivory uppercase opacity-0 transition-opacity duration-200 group-hover:opacity-100 group-focus-within:opacity-100 ${
          align === "end" ? "right-0" : "left-1/2 -translate-x-1/2"
        }`}
      >
        {label}
      </span>
    </span>
  );
}

function CountBadge({ count }: { count: number }) {
  if (count <= 0) {
    return null;
  }
  return (
    <span className="absolute -top-1 -right-1 inline-flex min-w-4 items-center justify-center bg-charcoal px-1 text-[10px] leading-4 text-ivory">
      {count > 99 ? "99+" : count}
    </span>
  );
}

const iconButtonClass =
  "relative inline-flex h-10 w-10 items-center justify-center text-charcoal-soft transition-colors duration-200 hover:text-charcoal focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold/50";

function subscribeToHydration() {
  return () => {};
}

function useHydrated() {
  return useSyncExternalStore(subscribeToHydration, () => true, () => false);
}

export function SiteHeader() {
  const { user, loading, logout } = useAuth();
  const { cart, wishlist, refreshShop } = useShop();
  const router = useRouter();
  const authReady = useHydrated();
  const bagCount = authReady ? (cart?.item_count ?? 0) : 0;
  const wishlistCount = authReady ? (wishlist?.item_count ?? 0) : 0;
  const [menuOpen, setMenuOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [accountOpen, setAccountOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [nav, setNav] = useState<NavItem[]>(FALLBACK_NAV);
  const accountMenuId = useId();
  const accountRef = useRef<HTMLDivElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    function handlePointer(event: MouseEvent) {
      if (accountRef.current && !accountRef.current.contains(event.target as Node)) {
        setAccountOpen(false);
      }
    }
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setAccountOpen(false);
        setSearchOpen(false);
        setMenuOpen(false);
      }
    }
    document.addEventListener("mousedown", handlePointer);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handlePointer);
      document.removeEventListener("keydown", handleKey);
    };
  }, []);

  useEffect(() => {
    void getCategories()
      .then((response) => setNav(navFromCategories(response.items)))
      .catch(() => setNav(FALLBACK_NAV));
  }, []);

  useEffect(() => {
    if (searchOpen) {
      searchRef.current?.focus();
    }
  }, [searchOpen]);

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const next = query.trim();
    router.push(next ? `/shop?q=${encodeURIComponent(next)}` : "/shop");
    setSearchOpen(false);
    setMenuOpen(false);
  }

  async function handleLogout() {
    await logout();
    await refreshShop();
    setAccountOpen(false);
    setMenuOpen(false);
    router.push("/");
  }

  const accountHref = loginHref("/account");

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-paper/95 backdrop-blur" suppressHydrationWarning>
      <div className="mx-auto flex w-full max-w-7xl items-center gap-4 px-4 py-3 md:px-8">
        <div className="flex min-w-0 flex-1 items-center gap-8">
          <Logo />
          <nav className="hidden items-center gap-5 text-[11px] tracking-[0.16em] uppercase lg:flex" aria-label="Primary">
            {nav.map((item) => (
              <div key={item.href} className="group relative">
                <Link href={item.href} className="text-charcoal-soft transition-colors duration-200 hover:text-charcoal">
                  {item.label}
                </Link>
                {item.children ? (
                  <div className="invisible absolute top-full left-0 z-50 min-w-44 border border-line bg-paper py-3 opacity-0 shadow-sm transition group-hover:visible group-hover:opacity-100 group-focus-within:visible group-focus-within:opacity-100">
                    {item.children.map((child) => (
                      <Link
                        key={child.href}
                        href={child.href}
                        className="block px-4 py-1.5 text-[11px] tracking-[0.12em] text-charcoal-soft uppercase hover:bg-ivory hover:text-charcoal"
                      >
                        {child.label}
                      </Link>
                    ))}
                  </div>
                ) : null}
              </div>
            ))}
          </nav>
        </div>
        <div className="flex items-center">
          <Tooltip label="Search">
            <button
              type="button"
              className={iconButtonClass}
              aria-label="Search products"
              aria-expanded={searchOpen}
              onClick={() => {
                setSearchOpen((value) => !value);
                setAccountOpen(false);
              }}
            >
              <Search className="h-[18px] w-[18px]" strokeWidth={1.5} />
            </button>
          </Tooltip>

          <div className="relative" ref={accountRef}>
            <Tooltip label={!authReady || loading ? "Account" : user ? "Account" : "Log in"}>
              <button
                type="button"
                className={iconButtonClass}
                aria-label={!authReady || loading ? "Account" : user ? "Account menu" : "Log in"}
                aria-haspopup="menu"
                aria-expanded={accountOpen}
                aria-controls={accountMenuId}
                onClick={() => {
                  if (!user && !loading) {
                    router.push(loginHref("/account"));
                    return;
                  }
                  if (user) {
                    setAccountOpen((value) => !value);
                    setSearchOpen(false);
                  }
                }}
              >
                <UserRound className="h-[18px] w-[18px]" strokeWidth={1.5} />
              </button>
            </Tooltip>
            {accountOpen && user ? (
              <div id={accountMenuId} role="menu" className="absolute right-0 z-50 mt-2 w-48 border border-line bg-paper py-2">
                <Link role="menuitem" href="/account" className="block px-4 py-2 text-sm text-charcoal-soft hover:bg-ivory hover:text-charcoal" onClick={() => setAccountOpen(false)}>
                  My Account
                </Link>
                <Link role="menuitem" href="/wishlist" className="block px-4 py-2 text-sm text-charcoal-soft hover:bg-ivory hover:text-charcoal" onClick={() => setAccountOpen(false)}>
                  Wishlist
                </Link>
                {user.role === "admin" ? (
                  <Link role="menuitem" href="/admin" className="block px-4 py-2 text-sm text-charcoal-soft hover:bg-ivory hover:text-charcoal" onClick={() => setAccountOpen(false)}>
                    Admin
                  </Link>
                ) : null}
                <button type="button" role="menuitem" className="block w-full px-4 py-2 text-left text-sm text-charcoal-soft hover:bg-ivory hover:text-charcoal" onClick={() => void handleLogout()}>
                  Sign Out
                </button>
              </div>
            ) : null}
          </div>

          <Tooltip label="Wishlist">
            <Link href="/wishlist" className={iconButtonClass} aria-label={`Wishlist${wishlistCount ? `, ${wishlistCount} saved` : ""}`}>
              <Heart className="h-[18px] w-[18px]" strokeWidth={1.5} />
              <CountBadge count={wishlistCount} />
            </Link>
          </Tooltip>

          <Tooltip label="Shopping bag" align="end">
            <Link href="/cart" className={iconButtonClass} aria-label={`Shopping bag${bagCount ? `, ${bagCount} ${bagCount === 1 ? "item" : "items"}` : ""}`}>
              <ShoppingBag className="h-[18px] w-[18px]" strokeWidth={1.5} />
              <CountBadge count={bagCount} />
            </Link>
          </Tooltip>

          <Tooltip label={menuOpen ? "Close menu" : "Menu"} align="end">
            <button
              type="button"
              className={`${iconButtonClass} lg:hidden`}
              aria-label={menuOpen ? "Close menu" : "Open menu"}
              aria-expanded={menuOpen}
              onClick={() => {
                setMenuOpen((value) => !value);
                setAccountOpen(false);
                setSearchOpen(false);
              }}
            >
              {menuOpen ? <X className="h-[18px] w-[18px]" strokeWidth={1.5} /> : <Menu className="h-[18px] w-[18px]" strokeWidth={1.5} />}
            </button>
          </Tooltip>
        </div>
      </div>

      {searchOpen ? (
        <div className="border-t border-line px-4 py-3 md:px-8">
          <form onSubmit={handleSearch} className="mx-auto flex w-full max-w-7xl items-center gap-3" role="search">
            <label className="sr-only" htmlFor="header-search">
              Search products
            </label>
            <Search className="h-4 w-4 text-stone" strokeWidth={1.5} aria-hidden />
            <input
              ref={searchRef}
              id="header-search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search shirts, denim, footwear"
              className="w-full bg-transparent py-1 text-sm outline-none placeholder:text-stone"
            />
            <button type="submit" className="text-[11px] tracking-[0.16em] text-charcoal uppercase">
              Search
            </button>
          </form>
        </div>
      ) : null}

      {menuOpen ? (
        <div className="border-t border-line px-4 py-5 lg:hidden">
          <nav className="flex flex-col gap-4 text-sm tracking-[0.12em] uppercase" aria-label="Mobile">
            {nav.map((item) => (
              <div key={item.href} className="flex flex-col gap-2">
                <Link href={item.href} onClick={() => setMenuOpen(false)}>
                  {item.label}
                </Link>
                {item.children ? (
                  <div className="flex flex-col gap-2 pl-3 text-[12px] tracking-[0.1em] text-charcoal-soft">
                    {item.children.map((child) => (
                      <Link key={child.href} href={child.href} onClick={() => setMenuOpen(false)}>
                        {child.label}
                      </Link>
                    ))}
                  </div>
                ) : null}
              </div>
            ))}
            <Link href="/shop" onClick={() => setMenuOpen(false)}>
              All products
            </Link>
            <Link href="/wishlist" onClick={() => setMenuOpen(false)}>
              Wishlist{wishlistCount > 0 ? ` (${wishlistCount})` : ""}
            </Link>
            <Link href="/cart" onClick={() => setMenuOpen(false)}>
              Bag{bagCount > 0 ? ` (${bagCount})` : ""}
            </Link>
            {user ? (
              <>
                <Link href="/account" onClick={() => setMenuOpen(false)}>
                  My Account
                </Link>
                {user.role === "admin" ? (
                  <Link href="/admin" onClick={() => setMenuOpen(false)}>
                    Admin
                  </Link>
                ) : null}
                <button type="button" className="text-left" onClick={() => void handleLogout()}>
                  Sign Out
                </button>
              </>
            ) : (
              <>
                <Link href={accountHref} onClick={() => setMenuOpen(false)}>
                  Log in
                </Link>
                <Link href="/register" onClick={() => setMenuOpen(false)}>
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
