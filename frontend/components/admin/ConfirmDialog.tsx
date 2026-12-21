"use client";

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
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-charcoal/40 px-4">
      <div className="w-full max-w-md border border-line bg-ivory p-6 shadow-lg">
        <h2 className="font-serif text-2xl text-charcoal">{title}</h2>
        <p className="mt-3 text-sm leading-6 text-charcoal-soft">{message}</p>
        <div className="mt-6 flex justify-end gap-3">
          <button type="button" className="border border-charcoal px-4 py-2 text-sm" onClick={onCancel}>
            Cancel
          </button>
          <button type="button" className="bg-charcoal px-4 py-2 text-sm text-ivory" onClick={onConfirm}>
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
