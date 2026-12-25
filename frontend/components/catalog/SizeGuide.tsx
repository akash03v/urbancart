"use client";

import { useEffect, useId, useState } from "react";
import { sortSizes } from "@/lib/sizes";

const SYSTEM_COPY: Record<string, string> = {
  clothing: "This product uses the clothing sizes listed in the UrbanCart catalogue. Choose from the sizes shown on this page.",
  waist: "This product uses the waist sizes listed in the UrbanCart catalogue. Choose from the sizes shown on this page.",
  footwear: "This product uses the footwear sizes listed in the UrbanCart catalogue. Choose from the sizes shown on this page.",
  belt: "This product uses the belt sizes listed in the UrbanCart catalogue. Choose from the sizes shown on this page.",
  one_size: "This product is listed as one size in the UrbanCart catalogue.",
};

export function SizeGuide({
  sizeSystem,
  sizes,
}: {
  sizeSystem?: string;
  sizes: string[];
}) {
  const [open, setOpen] = useState(false);
  const titleId = useId();
  const ordered = sortSizes(sizes);

  useEffect(() => {
    if (!open) return;
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  if (ordered.length === 0) return null;

  return (
    <>
      <button type="button" className="text-[11px] tracking-[0.16em] uppercase underline underline-offset-4" onClick={() => setOpen(true)}>
        Size guide
      </button>
      {open ? (
        <div className="fixed inset-0 z-50 flex items-end justify-center bg-charcoal/40 p-4 sm:items-center" role="dialog" aria-modal="true" aria-labelledby={titleId}>
          <div className="w-full max-w-md bg-paper p-6">
            <div className="flex items-start justify-between gap-4">
              <h2 id={titleId} className="font-serif text-3xl">
                Size guide
              </h2>
              <button type="button" className="text-[11px] tracking-[0.16em] uppercase" onClick={() => setOpen(false)}>
                Close
              </button>
            </div>
            <p className="mt-4 text-sm leading-7 text-charcoal-soft">
              {SYSTEM_COPY[sizeSystem ?? ""] ?? "Choose from the sizes listed for this product. Extra garment measurements appear only when they are recorded in the catalogue."}
            </p>
            <ul className="mt-5 flex flex-wrap gap-2">
              {ordered.map((size) => (
                <li key={size} className="border border-line px-3 py-1.5 text-sm">
                  {size}
                </li>
              ))}
            </ul>
            <p className="mt-5 text-xs leading-6 text-stone">
              These labels are the catalogue sizes available for this piece. They are not a conversion chart.
            </p>
          </div>
        </div>
      ) : null}
    </>
  );
}
