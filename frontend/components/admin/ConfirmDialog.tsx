"use client";

import { useEffect, useId } from "react";

export function ConfirmDialog({
  title,
  message,
  confirmLabel,
  onConfirm,
  onCancel,
}: {
  title: string;
  message: string;
  confirmLabel: string;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  const titleId = useId();

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") onCancel();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onCancel]);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-charcoal/40 px-4" role="presentation">
      <div className="w-full max-w-md border border-line bg-paper p-6" role="dialog" aria-modal="true" aria-labelledby={titleId}>
        <h2 id={titleId} className="font-serif text-2xl text-charcoal">
          {title}
        </h2>
        <p className="mt-3 text-sm leading-6 text-charcoal-soft">{message}</p>
        <div className="mt-6 flex justify-end gap-3">
          <button type="button" className="btn-line min-h-10" onClick={onCancel}>
            Cancel
          </button>
          <button type="button" className="btn-solid min-h-10" onClick={onConfirm}>
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
