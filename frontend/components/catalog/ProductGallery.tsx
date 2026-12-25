"use client";

import { useEffect, useState } from "react";
import { ProductImage } from "@/components/catalog/ProductImage";
import type { ProductImage as ProductImageType } from "@/lib/types";

export function ProductGallery({
  images,
  productName,
}: {
  images: ProductImageType[];
  productName: string;
}) {
  const ordered = [...images].sort((a, b) => a.sort_order - b.sort_order);
  const [active, setActive] = useState(0);
  const [zoomed, setZoomed] = useState(false);
  const current = ordered[Math.min(active, Math.max(ordered.length - 1, 0))] ?? ordered[0];

  useEffect(() => {
    if (!zoomed) return;
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") setZoomed(false);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [zoomed]);

  if (!current) {
    return <div className="aspect-[3/4] bg-ivory-deep" />;
  }

  return (
    <div className={`grid gap-4 ${ordered.length > 1 ? "md:grid-cols-[88px_1fr]" : ""}`}>
      {ordered.length > 1 ? (
        <div className="order-2 flex gap-3 overflow-x-auto md:order-1 md:flex-col">
          {ordered.map((image, index) => (
            <button
              key={image.id}
              type="button"
              onClick={() => setActive(index)}
              className={`relative h-20 w-16 shrink-0 overflow-hidden border ${
                index === active ? "border-charcoal" : "border-line"
              }`}
              aria-label={image.alt_text || `Show image ${index + 1} of ${productName}`}
            >
              <ProductImage src={image.url} alt={image.alt_text} sizes="80px" fit="contain" />
            </button>
          ))}
        </div>
      ) : null}
      <button
        type="button"
        className="relative order-1 aspect-[3/4] overflow-hidden bg-ivory-deep md:order-2"
        onClick={() => setZoomed(true)}
        aria-label={`Zoom ${current.alt_text}`}
      >
        <ProductImage src={current.url} alt={current.alt_text} priority sizes="(min-width: 768px) 50vw, 100vw" fit="contain" />
      </button>
      {zoomed ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-charcoal/80 p-4"
          role="dialog"
          aria-modal="true"
          aria-label={`${productName} image zoom`}
          onClick={() => setZoomed(false)}
        >
          <div className="relative h-[86vh] w-full max-w-4xl" onClick={(event) => event.stopPropagation()}>
            <ProductImage src={current.url} alt={current.alt_text} sizes="100vw" fit="contain" />
            <button
              type="button"
              className="absolute top-4 right-4 bg-ivory px-3 py-2 text-xs tracking-[0.16em] uppercase"
              onClick={() => setZoomed(false)}
            >
              Close
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
