"use client";

import { useState } from "react";
import { ProductGallery } from "@/components/catalog/ProductGallery";
import { ProductPurchasePanel } from "@/components/catalog/ProductPurchasePanel";
import { ProductReviews } from "@/components/catalog/ProductReviews";
import { sortSizes } from "@/lib/sizes";
import type { ProductDetail } from "@/lib/types";

function initialSize(product: ProductDetail): string | null {
  const sizes = sortSizes([
    ...new Set(product.variants.map((variant) => variant.size).filter((size): size is string => Boolean(size))),
  ]);
  return (
    sizes.find((size) => product.variants.some((variant) => variant.size === size && variant.in_stock)) ??
    sizes[0] ??
    null
  );
}

export function ProductDetailClient({ product }: { product: ProductDetail }) {
  const [size, setSize] = useState<string | null>(initialSize(product));
  const [quantity, setQuantity] = useState(1);

  return (
    <>
    <div className="mt-8 grid gap-12 lg:grid-cols-2">
      <ProductGallery images={product.images} productName={product.name} />
      <div>
        <p className="text-xs tracking-[0.2em] text-stone uppercase">{product.brand}</p>
        <h1 className="mt-3 font-serif text-5xl">{product.name}</h1>
        {product.rating_count ? (
          <p className="mt-3 text-sm text-charcoal-soft">
            {product.average_rating?.toFixed(2)} · {product.rating_count} review{product.rating_count === 1 ? "" : "s"}
          </p>
        ) : null}
        <p className="mt-5 max-w-xl text-sm leading-7 text-charcoal-soft">{product.description}</p>
        <div className="mt-8">
          <ProductPurchasePanel
            product={product}
            size={size}
            quantity={quantity}
            onSizeChange={(next) => {
              setSize(next);
              setQuantity(1);
            }}
            onQuantityChange={setQuantity}
          />
        </div>
      </div>
    </div>
    <ProductReviews product={product} />
    </>
  );
}
