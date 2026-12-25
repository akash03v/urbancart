"use client";

import Link from "next/link";
import { useSyncExternalStore } from "react";
import { Logo } from "@/components/layout/Logo";
import { useAuth } from "@/features/auth/AuthProvider";
import { loginHref } from "@/lib/safeRedirect";

function useHydrated() {
  return useSyncExternalStore(
    () => () => undefined,
    () => true,
    () => false,
  );
}

export function SiteFooter() {
  const { user, loading } = useAuth();
  const hydrated = useHydrated();
  const signedIn = hydrated && !loading && Boolean(user);

  return (
    <footer className="mt-auto border-t border-line bg-charcoal text-ivory">
      <div className="mx-auto grid w-full max-w-7xl gap-10 px-4 py-14 md:grid-cols-4 md:px-8">
        <div>
          <Logo inverted />
          <p className="mt-4 max-w-xs text-sm leading-6 text-ivory/70">
            UrbanCart is a fashion store for clothing, footwear, bags and accessories. Catalogue prices are shown in Indian rupees.
          </p>
        </div>
        <div>
          <h2 className="text-[11px] tracking-[0.16em] uppercase">Shop</h2>
          <ul className="mt-4 space-y-2 text-sm text-ivory/75">
            <li><Link href="/shop?category=mens-fashion" className="hover:text-ivory">Men</Link></li>
            <li><Link href="/shop?category=womens-fashion" className="hover:text-ivory">Women</Link></li>
            <li><Link href="/shop?new_arrival=true" className="hover:text-ivory">New arrivals</Link></li>
            <li><Link href="/shop?featured=true" className="hover:text-ivory">Featured</Link></li>
            <li><Link href="/shop" className="hover:text-ivory">All products</Link></li>
          </ul>
        </div>
        <div>
          <h2 className="text-[11px] tracking-[0.16em] uppercase">Categories</h2>
          <ul className="mt-4 space-y-2 text-sm text-ivory/75">
            <li><Link href="/shop?category=mens-shirts" className="hover:text-ivory">Men&apos;s shirts</Link></li>
            <li><Link href="/shop?category=womens-dresses" className="hover:text-ivory">Dresses</Link></li>
            <li><Link href="/shop?category=footwear" className="hover:text-ivory">Footwear</Link></li>
            <li><Link href="/shop?category=bags" className="hover:text-ivory">Bags</Link></li>
            <li><Link href="/shop?category=accessories" className="hover:text-ivory">Accessories</Link></li>
          </ul>
        </div>
        <div>
          <h2 className="text-[11px] tracking-[0.16em] uppercase">Account</h2>
          <ul className="mt-4 space-y-2 text-sm text-ivory/75">
            {signedIn ? (
              <>
                <li><Link href="/account" className="hover:text-ivory">My Account</Link></li>
                <li><Link href="/wishlist" className="hover:text-ivory">Wishlist</Link></li>
                <li><Link href="/cart" className="hover:text-ivory">Shopping bag</Link></li>
                <li><Link href="/orders" className="hover:text-ivory">Orders</Link></li>
              </>
            ) : (
              <>
                <li><Link href={loginHref()} className="hover:text-ivory">Log in</Link></li>
                <li><Link href="/register" className="hover:text-ivory">Register</Link></li>
                <li><Link href="/wishlist" className="hover:text-ivory">Wishlist</Link></li>
                <li><Link href="/cart" className="hover:text-ivory">Shopping bag</Link></li>
              </>
            )}
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10 px-4 py-5 text-center text-[11px] tracking-[0.14em] text-ivory/55 uppercase">
        © UrbanCart. Catalogue photography is stored locally. Prices in INR.
      </div>
    </footer>
  );
}
