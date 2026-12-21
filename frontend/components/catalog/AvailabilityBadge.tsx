export function AvailabilityBadge({ inStock, stockQuantity }: { inStock: boolean; stockQuantity?: number }) {
  if (!inStock) {
    return <p className="text-xs tracking-[0.16em] text-red-800 uppercase">Out of stock</p>;
  }
  if (stockQuantity !== undefined && stockQuantity <= 3) {
    return <p className="text-xs tracking-[0.16em] text-gold uppercase">Only {stockQuantity} left</p>;
  }
  return <p className="text-xs tracking-[0.16em] text-charcoal-soft uppercase">In stock</p>;
}
