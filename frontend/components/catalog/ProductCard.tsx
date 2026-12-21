import Link from "next/link";
import { AvailabilityBadge } from "@/components/catalog/AvailabilityBadge";
import { PriceDisplay } from "@/components/catalog/PriceDisplay";
import { ProductImage } from "@/components/catalog/ProductImage";
import { WishlistButton } from "@/components/catalog/WishlistButton";
import type { ProductListItem } from "@/lib/types";

export function ProductCard({ product }: { product: ProductListItem }) {
  return (
    <article className="group flex flex-col">
      <div className="relative">
        <Link href={`/shop/${product.slug}`} className="relative block aspect-[4/5] overflow-hidden bg-ivory-deep">
          <ProductImage src={product.primary_image_url} alt={product.name} fit="contain" />
          {product.is_new_arrival ? (
            <span className="absolute top-3 left-3 bg-ivory px-2 py-1 text-[10px] tracking-[0.18em] uppercase">New</span>
          ) : null}
        </Link>
        <WishlistButton productId={product.id} productName={product.name} className="absolute top-3 right-3" />
      </div>
      <div className="flex flex-1 flex-col gap-2 pt-4">
        <p className="text-[11px] tracking-[0.18em] text-stone uppercase">{product.brand}</p>
        <h3 className="font-serif text-xl leading-tight">
          <Link href={`/shop/${product.slug}`}>{product.name}</Link>
        </h3>
        <PriceDisplay
          regularPaise={product.regular_price_paise}
          discountedPaise={product.discounted_price_paise}
          size="sm"
        />
        <AvailabilityBadge inStock={product.in_stock} />
      </div>
    </article>
  );
}
