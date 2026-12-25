"use client";

export function VariantPicker({
  label,
  options,
  value,
  onChange,
}: {
  label: string;
  options: string[];
  value: string | null;
  onChange: (value: string) => void;
}) {
  if (options.length === 0) {
    return null;
  }

  return (
    <fieldset>
      <legend className="mb-3 text-xs tracking-[0.18em] uppercase">{label}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map((option) => {
          const selected = option === value;
          return (
            <button
              key={option}
              type="button"
              onClick={() => onChange(option)}
              className={`min-w-12 border px-3 py-2 text-sm ${
                selected ? "border-charcoal bg-charcoal text-ivory" : "border-line bg-paper text-charcoal"
              }`}
              aria-pressed={selected}
            >
              {option}
            </button>
          );
        })}
      </div>
    </fieldset>
  );
}
