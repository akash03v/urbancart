"use client";

import Link from "next/link";
import { Logo } from "@/components/layout/Logo";
import { useAuth } from "@/features/auth/AuthProvider";
import { loginHref } from "@/lib/safeRedirect";

export function SiteFooter() {
  const { user, loading } = useAuth();

  return (
    <footer className="mt-auto border-t border-line bg-charcoal text-ivory">
      <div className="mx-auto grid w-full max-w-7xl gap-10 px-4 py-16 md:grid-cols-4 md:px-8">
        <div className="md:col-span-2">
          <Logo compact inverted />
          <p className="mt-5 max-w-md text-sm leading-7 text-ivory/75">
            UrbanCart is a demo store and a considered fashion and lifestyle catalogue. Browse clothing, footwear,
            bags and accessories sourced for everyday wear.
          </p>
        </div>
        <div>
          <h2 className="font-serif text-xl">Shop</h2>
          <ul className="mt-4 space-y-2 text-sm text-ivory/75">
            <li>
              <Link href="/shop?category=mens-fashion" className="transition-colors duration-200 hover:text-ivory">
                Men
              </Link>
            </li>
            <li>
              <Link href="/shop?category=womens-fashion" className="transition-colors duration-200 hover:text-ivory">
                Women
              </Link>
            </li>
            <li>
              <Link href="/shop?category=footwear" className="transition-colors duration-200 hover:text-ivory">
                Footwear
              </Link>
            </li>
            <li>
              <Link href="/shop?category=accessories" className="transition-colors duration-200 hover:text-ivory">
                Accessories
              </Link>
            </li>
          </ul>
        </div>
        <div>
          <h2 className="font-serif text-xl">Account</h2>
          <ul className="mt-4 space-y-2 text-sm text-ivory/75">
            {!loading && user ? (
              <>
                <li>
                  <Link href="/account" className="transition-colors duration-200 hover:text-ivory">
                    My Account
                  </Link>
                </li>
                <li>
                  <Link href="/wishlist" className="transition-colors duration-200 hover:text-ivory">
                    Wishlist
                  </Link>
                </li>
                <li>
                  <Link href="/cart" className="transition-colors duration-200 hover:text-ivory">
                    Shopping bag
                  </Link>
                </li>
              </>
            ) : (
              <>
                <li>
                  <Link href={loginHref()} className="transition-colors duration-200 hover:text-ivory">
                    Log in
                  </Link>
                </li>
                <li>
                  <Link href="/register" className="transition-colors duration-200 hover:text-ivory">
                    Register
                  </Link>
                </li>
                <li>
                  <Link href="/account" className="transition-colors duration-200 hover:text-ivory">
                    Your account
                  </Link>
                </li>
              </>
            )}
            <li>
              <Link href="/shop" className="transition-colors duration-200 hover:text-ivory">
                Full catalogue
              </Link>
            </li>
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10 px-4 py-5 text-center text-xs tracking-[0.16em] text-ivory/60 uppercase">
        © UrbanCart demo store. Catalogue prices shown in Indian rupees.
      </div>
    </footer>
  );
}
