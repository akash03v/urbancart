import Link from "next/link";

export function Logo({ compact = false, inverted = false }: { compact?: boolean; inverted?: boolean }) {
  const tone = inverted ? "text-ivory" : "text-charcoal";

  return (
    <Link href="/" className={`inline-flex items-baseline gap-2 ${tone}`} aria-label="UrbanCart home">
      <span className={`font-serif tracking-[0.22em] uppercase ${compact ? "text-lg" : "text-[1.35rem] md:text-[1.5rem]"}`}>
        UrbanCart
      </span>
    </Link>
  );
}
