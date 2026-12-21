"use client";

export function QuantitySelector({
  value,
  max,
  onChange,
  disabled = false,
}: {
  value: number;
  max: number;
  onChange: (value: number) => void;
  disabled?: boolean;
}) {
  const ceiling = Math.max(max, 1);

  return (
    <div className="inline-flex items-center border border-line">
      <button
        type="button"
        className="px-3 py-2 text-lg disabled:opacity-40"
        disabled={disabled || value <= 1}
        onClick={() => onChange(Math.max(1, value - 1))}
        aria-label="Decrease quantity"
      >
        −
      </button>
      <span className="min-w-10 text-center text-sm" aria-live="polite">
        {value}
      </span>
      <button
        type="button"
        className="px-3 py-2 text-lg disabled:opacity-40"
        disabled={disabled || value >= ceiling}
        onClick={() => onChange(Math.min(ceiling, value + 1))}
        aria-label="Increase quantity"
      >
        +
      </button>
    </div>
  );
}
