import Link from "next/link";
import { Logo } from "@/components/layout/Logo";

export function SiteFooter() {
  return (
    <footer className="mt-auto border-t border-line bg-charcoal text-ivory">
      <div className="mx-auto grid w-full max-w-7xl gap-10 px-4 py-16 md:grid-cols-4 md:px-8">
        <div className="md:col-span-2">
          <Logo compact inverted />
          <p className="mt-5 max-w-md text-sm leading-7 text-ivory/75">
            UrbanCart is a considered fashion and lifestyle catalogue. Browse clothing, footwear, bags and
            accessories sourced for everyday wear.
          </p>
        </div>
        <div>
          <h2 className="font-serif text-xl">Shop</h2>
          <ul className="mt-4 space-y-2 text-sm text-ivory/75">
            <li>
              <Link href="/shop?category=mens-fashion">Men</Link>
            </li>
            <li>
              <Link href="/shop?category=womens-fashion">Women</Link>
            </li>
            <li>
              <Link href="/shop?category=footwear">Footwear</Link>
            </li>
            <li>
              <Link href="/shop?category=accessories">Accessories</Link>
            </li>
          </ul>
        </div>
        <div>
          <h2 className="font-serif text-xl">Account</h2>
          <ul className="mt-4 space-y-2 text-sm text-ivory/75">
            <li>
              <Link href="/login">Log in</Link>
            </li>
            <li>
              <Link href="/register">Register</Link>
            </li>
            <li>
              <Link href="/account">Your account</Link>
            </li>
            <li>
              <Link href="/shop">Full catalogue</Link>
            </li>
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10 px-4 py-5 text-center text-xs tracking-[0.16em] text-ivory/60 uppercase">
        © UrbanCart. Catalogue prices shown in Indian rupees.
      </div>
    </footer>
  );
}
