"use client";

import { useState } from "react";
import { Heart } from "lucide-react";
import { useShop } from "@/features/shop/ShopProvider";
import { ApiError } from "@/lib/api";
import { addWishlistItem, removeWishlistItem } from "@/lib/shop";

export function WishlistButton({
  productId,
  productName,
  className = "",
}: {
  productId: string;
  productName: string;
  className?: string;
}) {
  const { wishlist, setWishlist } = useShop();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const saved = Boolean(wishlist?.product_ids.includes(productId));

  async function toggle() {
    setBusy(true);
    setError(null);
    try {
      const next = saved ? await removeWishlistItem(productId) : await addWishlistItem(productId);
      setWishlist(next);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Wishlist could not be updated.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className={className}>
      <button
        type="button"
        onClick={(event) => {
          event.preventDefault();
          event.stopPropagation();
          void toggle();
        }}
        disabled={busy}
        aria-pressed={saved}
        aria-label={saved ? `Remove ${productName} from wishlist` : `Save ${productName} to wishlist`}
        className={`flex h-9 w-9 items-center justify-center bg-paper/90 text-charcoal transition-colors duration-200 hover:bg-paper ${
          saved ? "text-charcoal" : "text-charcoal-soft"
        }`}
      >
        <Heart className="h-4 w-4" strokeWidth={1.5} fill={saved ? "currentColor" : "none"} />
      </button>
      {error ? <p className="mt-1 max-w-40 text-xs text-red-800">{error}</p> : null}
    </div>
  );
}
