import Link from "next/link";

export function Logo({ compact = false, inverted = false }: { compact?: boolean; inverted?: boolean }) {
  const tone = inverted ? "text-ivory" : "text-charcoal";
  const mark = inverted ? "border-ivory" : "border-charcoal";

  return (
    <Link href="/" className={`flex items-center gap-3 ${tone}`} aria-label="UrbanCart home">
      <span className={`flex h-9 w-9 items-center justify-center border font-serif text-lg leading-none ${mark}`}>
        U
      </span>
      <span className={`font-serif tracking-[0.18em] uppercase ${compact ? "text-lg" : "text-xl"}`}>UrbanCart</span>
    </Link>
  );
}
