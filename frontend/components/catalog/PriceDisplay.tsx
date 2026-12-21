import { discountPercent, formatPaise } from "@/lib/money";

export function PriceDisplay({
  regularPaise,
  discountedPaise,
  size = "md",
}: {
  regularPaise: number;
  discountedPaise: number | null;
  size?: "sm" | "md" | "lg";
}) {
  const selling = discountedPaise ?? regularPaise;
  const percent = discountedPaise ? discountPercent(regularPaise, discountedPaise) : null;
  const priceClass = size === "lg" ? "text-2xl" : size === "sm" ? "text-sm" : "text-base";

  return (
    <p className={`flex flex-wrap items-baseline gap-2 ${priceClass}`}>
      <span className="font-medium text-charcoal">{formatPaise(selling)}</span>
      {discountedPaise ? (
        <>
          <span className="text-sm text-stone line-through">{formatPaise(regularPaise)}</span>
          {percent ? <span className="text-xs tracking-[0.14em] text-gold uppercase">{percent}% off</span> : null}
        </>
      ) : null}
    </p>
  );
}
