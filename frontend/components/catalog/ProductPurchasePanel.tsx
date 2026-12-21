"use client";

import { useMemo } from "react";
import { AvailabilityBadge } from "@/components/catalog/AvailabilityBadge";
import { PriceDisplay } from "@/components/catalog/PriceDisplay";
import { QuantitySelector } from "@/components/catalog/QuantitySelector";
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
  const sizes = sortSizes(unique(product.variants.map((variant) => variant.size)));
  const colour = product.variants.find((variant) => variant.color)?.color ?? null;
  const selected = useMemo(() => findVariant(product.variants, size), [product.variants, size]);
  const inStock = Boolean(selected?.in_stock);
  const maxQuantity = selected?.stock_quantity ?? 1;

  function sizeAvailable(option: string) {
    return product.variants.some((variant) => variant.size === option && variant.in_stock);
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
          <legend className="mb-3 text-xs tracking-[0.18em] uppercase">Size</legend>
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
        <p className="mb-3 text-xs tracking-[0.18em] uppercase">Quantity</p>
        <QuantitySelector value={quantity} max={maxQuantity} onChange={onQuantityChange} disabled={!inStock} />
      </div>
      <button
        type="button"
        disabled
        className="bg-charcoal px-5 py-3 text-sm tracking-[0.16em] text-ivory uppercase opacity-50"
      >
        {inStock ? "Add to bag — coming soon" : "Out of stock"}
      </button>
      <p className="text-sm leading-6 text-charcoal-soft">
        Bag and checkout are not available yet. Quantity and size stay ready for the next phase.
      </p>
      {selected ? <p className="text-xs tracking-[0.14em] text-stone uppercase">SKU {selected.sku}</p> : null}
    </div>
  );
}
