"use client";

import { useState } from "react";
import { ProductGallery } from "@/components/catalog/ProductGallery";
import { ProductPurchasePanel } from "@/components/catalog/ProductPurchasePanel";
import { ProductReviews } from "@/components/catalog/ProductReviews";
import { formatPaise } from "@/lib/money";
import { sortSizes } from "@/lib/sizes";
import type { ProductDetail, StorefrontSettings } from "@/lib/types";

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

export function ProductDetailClient({
  product,
  settings,
}: {
  product: ProductDetail;
  settings: StorefrontSettings | null;
}) {
  const [size, setSize] = useState<string | null>(initialSize(product));
  const [quantity, setQuantity] = useState(1);
  const colour = product.variants.find((variant) => variant.color)?.color ?? null;

  return (
    <>
      <div className="mt-8 grid gap-10 pb-24 lg:grid-cols-[minmax(0,1.05fr)_minmax(0,0.95fr)] lg:gap-14 lg:pb-0">
        <ProductGallery images={product.images} productName={product.name} />
        <div>
          <p className="text-[11px] tracking-[0.18em] text-stone uppercase">{product.brand}</p>
          <h1 className="mt-3 font-serif text-4xl md:text-5xl">{product.name}</h1>
          {product.rating_count ? (
            <p className="mt-3 text-sm text-charcoal-soft">
              {product.average_rating?.toFixed(2)} · {product.rating_count} verified review{product.rating_count === 1 ? "" : "s"}
            </p>
          ) : (
            <p className="mt-3 text-sm text-stone">No verified reviews yet.</p>
          )}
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
          <section className="mt-10 space-y-5 border-t border-line pt-8">
            <div>
              <h2 className="text-[11px] tracking-[0.16em] uppercase">Details</h2>
              <p className="mt-3 max-w-xl text-sm leading-7 text-charcoal-soft">{product.description}</p>
              <dl className="mt-4 space-y-2 text-sm text-charcoal-soft">
                <div className="flex justify-between gap-4">
                  <dt>Category</dt>
                  <dd className="text-charcoal">{product.category.name}</dd>
                </div>
                {colour ? (
                  <div className="flex justify-between gap-4">
                    <dt>Colour</dt>
                    <dd className="text-charcoal">{colour}</dd>
                  </div>
                ) : null}
                {product.style ? (
                  <div className="flex justify-between gap-4">
                    <dt>Style</dt>
                    <dd className="capitalize text-charcoal">{product.style}</dd>
                  </div>
                ) : null}
              </dl>
              <p className="mt-4 text-xs leading-6 text-stone">
                Garment details on this page come from the UrbanCart catalogue record for this piece.
              </p>
            </div>
            <div>
              <h2 className="text-[11px] tracking-[0.16em] uppercase">Delivery and returns</h2>
              {settings ? (
                <ul className="mt-3 space-y-2 text-sm leading-7 text-charcoal-soft">
                  <li>
                    Shipping is {formatPaise(settings.shipping_fee_paise)} unless the merchandise total is at least{" "}
                    {formatPaise(settings.free_shipping_threshold_paise)}, in which case shipping is complimentary. The final charge is confirmed at checkout.
                  </li>
                  <li>
                    {settings.returns_enabled
                      ? `Eligible delivered orders can be returned from your account within ${settings.return_window_days} day${settings.return_window_days === 1 ? "" : "s"} of delivery.`
                      : "Returns are currently unavailable for this store."}
                  </li>
                </ul>
              ) : (
                <p className="mt-3 text-sm leading-7 text-charcoal-soft">
                  Shipping is calculated at checkout. Eligible delivered orders can be managed from your account.
                </p>
              )}
            </div>
          </section>
        </div>
      </div>
      <ProductReviews product={product} />
    </>
  );
}
