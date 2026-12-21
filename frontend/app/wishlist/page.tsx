"use client";

import Link from "next/link";
import { useState } from "react";
import { ProductImage } from "@/components/catalog/ProductImage";
import { PriceDisplay } from "@/components/catalog/PriceDisplay";
import { useShop } from "@/features/shop/ShopProvider";
import { ApiError } from "@/lib/api";
import { moveWishlistItemToCart, removeWishlistItem } from "@/lib/shop";
import { sortSizes } from "@/lib/sizes";
import type { WishlistProduct } from "@/lib/types";

function firstAvailableSize(product: WishlistProduct): string {
  const sizes = sortSizes(product.variants.map((variant) => variant.size).filter((size): size is string => Boolean(size)));
  return sizes.find((size) => product.variants.some((variant) => variant.size === size && variant.in_stock)) ?? sizes[0] ?? "";
}

export default function WishlistPage() {
  const { wishlist, loading, setWishlist, setCart, refreshShop } = useShop();
  const [selected, setSelected] = useState<Record<string, string>>({});
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  async function remove(productId: string) {
    setBusyId(productId);
    setError(null);
    try {
      setWishlist(await removeWishlistItem(productId));
      setMessage("Removed from your wishlist.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The product could not be removed.");
    } finally {
      setBusyId(null);
    }
  }

  async function move(product: WishlistProduct) {
    const size = selected[product.product_id] || firstAvailableSize(product);
    const variant = product.variants.find((item) => item.size === size);
    if (!variant) {
      setError("Choose an available size before moving this piece to your bag.");
      return;
    }
    setBusyId(product.product_id);
    setError(null);
    try {
      setCart(await moveWishlistItemToCart(product.product_id, variant.id, 1));
      await refreshShop();
      setMessage("Moved to your bag.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "This piece could not be moved to your bag.");
    } finally {
      setBusyId(null);
    }
  }

  if (loading || !wishlist) {
    return (
      <main className="mx-auto w-full max-w-7xl px-4 py-16 md:px-8">
        <p className="text-sm text-stone">Loading your wishlist…</p>
      </main>
    );
  }

  return (
    <main className="mx-auto w-full max-w-7xl px-4 py-12 md:px-8">
      <p className="text-xs tracking-[0.2em] text-stone uppercase">Saved pieces</p>
      <h1 className="mt-3 font-serif text-5xl">Wishlist</h1>
      {error ? <p className="mt-4 text-sm text-red-800">{error}</p> : null}
      {message ? <p className="mt-4 text-sm text-charcoal">{message}</p> : null}

      {wishlist.items.length === 0 ? (
        <div className="mt-10 border border-line bg-white/70 p-8">
          <p className="font-serif text-3xl">No saved pieces yet</p>
          <p className="mt-3 text-sm text-charcoal-soft">Tap the heart on a product to keep it here.</p>
          <Link href="/shop" className="mt-6 inline-block border border-charcoal px-4 py-2 text-sm tracking-[0.14em] uppercase">
            Browse the shop
          </Link>
        </div>
      ) : (
        <ul className="mt-10 grid gap-8 md:grid-cols-2">
          {wishlist.items.map((product) => {
            const size = selected[product.product_id] || firstAvailableSize(product);
            return (
              <li key={product.product_id} className="grid gap-4 border border-line bg-white/70 p-4 sm:grid-cols-[140px_minmax(0,1fr)]">
                <Link href={`/shop/${product.slug}`} className="relative block aspect-[4/5] overflow-hidden bg-ivory-deep">
                  <ProductImage src={product.image_url} alt={product.name} fit="contain" sizes="140px" />
                </Link>
                <div className="flex flex-col gap-3">
                  <p className="text-[11px] tracking-[0.18em] text-stone uppercase">{product.brand}</p>
                  <Link href={`/shop/${product.slug}`} className="font-serif text-2xl">
                    {product.name}
                  </Link>
                  <PriceDisplay
                    regularPaise={product.regular_price_paise}
                    discountedPaise={product.discounted_price_paise}
                    size="sm"
                  />
                  <label className="text-xs tracking-[0.16em] uppercase" htmlFor={`size-${product.product_id}`}>
                    Size
                  </label>
                  <select
                    id={`size-${product.product_id}`}
                    value={size}
                    onChange={(event) =>
                      setSelected((current) => ({ ...current, [product.product_id]: event.target.value }))
                    }
                    className="border border-line bg-white px-3 py-2 text-sm"
                  >
                    {sortSizes(product.variants.map((variant) => variant.size).filter((value): value is string => Boolean(value))).map(
                      (option) => {
                        const variant = product.variants.find((item) => item.size === option);
                        return (
                          <option key={option} value={option} disabled={!variant?.in_stock}>
                            {option}
                            {variant?.in_stock ? "" : " — out of stock"}
                          </option>
                        );
                      },
                    )}
                  </select>
                  <div className="flex flex-wrap gap-3">
                    <button
                      type="button"
                      disabled={busyId === product.product_id || !product.in_stock}
                      onClick={() => void move(product)}
                      className="bg-charcoal px-4 py-2 text-sm tracking-[0.14em] text-ivory uppercase disabled:opacity-50"
                    >
                      Move to bag
                    </button>
                    <button
                      type="button"
                      className="text-sm underline"
                      disabled={busyId === product.product_id}
                      onClick={() => void remove(product.product_id)}
                    >
                      Remove
                    </button>
                  </div>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </main>
  );
}
