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
      <main className="page-shell py-16">
        <p className="text-sm text-stone">Loading your wishlist…</p>
      </main>
    );
  }

  return (
    <main className="page-shell py-10 md:py-14">
      <p className="eyebrow">Saved pieces</p>
      <h1 className="mt-2 font-serif text-4xl md:text-5xl">Wishlist</h1>
      {error ? <p className="mt-4 text-sm text-red-800">{error}</p> : null}
      {message ? <p className="mt-4 text-sm text-charcoal">{message}</p> : null}

      {wishlist.items.length === 0 ? (
        <div className="mt-10 border border-line px-6 py-16 text-center">
          <h2 className="font-serif text-3xl">No saved pieces yet</h2>
          <p className="mx-auto mt-3 max-w-lg text-sm leading-7 text-charcoal-soft">Save a piece with the heart icon to keep it here.</p>
          <Link href="/shop" className="btn-line mt-8">
            Browse the shop
          </Link>
        </div>
      ) : (
        <ul className="mt-10 grid gap-8 md:grid-cols-2">
          {wishlist.items.map((product) => {
            const size = selected[product.product_id] || firstAvailableSize(product);
            return (
              <li key={product.product_id} className="grid gap-4 border-b border-line pb-6 sm:grid-cols-[140px_minmax(0,1fr)]">
                <Link href={`/shop/${product.slug}`} className="relative block aspect-[3/4] overflow-hidden bg-ivory-deep">
                  <ProductImage src={product.image_url} alt={product.name} fit="cover" sizes="140px" />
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
                  <label className="text-[11px] tracking-[0.16em] uppercase" htmlFor={`size-${product.product_id}`}>
                    Size
                  </label>
                  <select
                    id={`size-${product.product_id}`}
                    value={size}
                    onChange={(event) =>
                      setSelected((current) => ({ ...current, [product.product_id]: event.target.value }))
                    }
                    className="border border-line bg-paper px-3 py-2 text-sm"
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
                      className="btn-solid disabled:opacity-50"
                    >
                      Move to bag
                    </button>
                    <button
                      type="button"
                      className="text-sm underline underline-offset-4"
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
