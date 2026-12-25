"use client";

import { useMemo, useState } from "react";
import { AvailabilityBadge } from "@/components/catalog/AvailabilityBadge";
import { PriceDisplay } from "@/components/catalog/PriceDisplay";
import { QuantitySelector } from "@/components/catalog/QuantitySelector";
import { SizeGuide } from "@/components/catalog/SizeGuide";
import { WishlistButton } from "@/components/catalog/WishlistButton";
import { useShop } from "@/features/shop/ShopProvider";
import { ApiError } from "@/lib/api";
import { addCartItem } from "@/lib/shop";
import { sortSizes } from "@/lib/sizes";
import type { ProductDetail, ProductVariant } from "@/lib/types";

function unique(values: Array<string | null>): string[] {
  return [...new Set(values.filter((value): value is string => Boolean(value)))];
}

function findVariant(variants: ProductVariant[], size: string | null) {
  return variants.find((variant) => variant.size === size) ?? null;
}

export function ProductPurchasePanel({
  product,
  size,
  quantity,
  onSizeChange,
  onQuantityChange,
}: {
  product: ProductDetail;
  size: string | null;
  quantity: number;
  onSizeChange: (size: string) => void;
  onQuantityChange: (quantity: number) => void;
}) {
  const { setCart } = useShop();
  const sizes = sortSizes(unique(product.variants.map((variant) => variant.size)));
  const colour = product.variants.find((variant) => variant.color)?.color ?? null;
  const selected = useMemo(() => findVariant(product.variants, size), [product.variants, size]);
  const inStock = Boolean(selected?.in_stock);
  const maxQuantity = selected?.stock_quantity ?? 1;
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function sizeAvailable(option: string) {
    return product.variants.some((variant) => variant.size === option && variant.in_stock);
  }

  async function handleAdd() {
    if (!selected || !inStock) return;
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const cart = await addCartItem(selected.id, quantity);
      setCart(cart);
      setMessage("Added to your bag.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "This piece could not be added to your bag.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-6">
      {selected ? (
        <PriceDisplay
          regularPaise={selected.regular_price_paise}
          discountedPaise={selected.discounted_price_paise}
          size="lg"
        />
      ) : (
        <p className="text-sm text-stone">This size is not available.</p>
      )}
      <AvailabilityBadge inStock={inStock} stockQuantity={selected?.stock_quantity} />
      {colour ? (
        <p className="text-sm text-charcoal-soft">
          Colour <span className="text-charcoal">{colour}</span>
        </p>
      ) : null}
      {sizes.length > 0 ? (
        <fieldset>
          <div className="mb-3 flex items-center justify-between gap-3">
            <legend className="text-[11px] tracking-[0.16em] uppercase">Size</legend>
            <SizeGuide sizeSystem={product.category.size_system} sizes={sizes} />
          </div>
          <div className="flex flex-wrap gap-2">
            {sizes.map((option) => {
              const selectedSize = option === size;
              const available = sizeAvailable(option);
              return (
                <button
                  key={option}
                  type="button"
                  onClick={() => onSizeChange(option)}
                  disabled={!available}
                  className={`min-w-12 border px-3 py-2 text-sm ${
                    selectedSize ? "border-charcoal bg-charcoal text-ivory" : "border-line bg-white text-charcoal"
                  } ${!available ? "cursor-not-allowed opacity-40 line-through" : ""}`}
                  aria-pressed={selectedSize}
                  aria-label={`${option}${available ? "" : ", unavailable"}`}
                >
                  {option}
                </button>
              );
            })}
          </div>
        </fieldset>
      ) : null}
      <div>
        <p className="mb-3 text-[11px] tracking-[0.16em] uppercase">Quantity</p>
        <QuantitySelector value={quantity} max={maxQuantity} onChange={onQuantityChange} disabled={!inStock} />
      </div>
      <div className="flex items-start gap-3">
        <button
          type="button"
          disabled={!inStock || busy}
          onClick={() => void handleAdd()}
          className="btn-solid flex-1 disabled:opacity-50"
        >
          {busy ? "Adding…" : inStock ? "Add to bag" : "Out of stock"}
        </button>
        <WishlistButton productId={product.id} productName={product.name} />
      </div>
      <div className="fixed inset-x-0 bottom-0 z-30 border-t border-line bg-paper/95 p-3 lg:hidden">
        <div className="mx-auto flex max-w-7xl gap-3">
          <button
            type="button"
            disabled={!inStock || busy}
            onClick={() => void handleAdd()}
            className="btn-solid flex-1 disabled:opacity-50"
          >
            {busy ? "Adding…" : inStock ? "Add to bag" : "Out of stock"}
          </button>
          <WishlistButton productId={product.id} productName={product.name} />
        </div>
      </div>
      {message ? <p className="text-sm text-charcoal">{message}</p> : null}
      {error ? <p className="text-sm text-red-800">{error}</p> : null}
      {selected ? <p className="text-xs tracking-[0.14em] text-stone uppercase">SKU {selected.sku}</p> : null}
    </div>
  );
}
