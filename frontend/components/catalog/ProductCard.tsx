import Link from "next/link";
import { PriceDisplay } from "@/components/catalog/PriceDisplay";
import { ProductImage } from "@/components/catalog/ProductImage";
import { WishlistButton } from "@/components/catalog/WishlistButton";
import type { ProductListItem } from "@/lib/types";

export function ProductCard({ product }: { product: ProductListItem }) {
  return (
    <article className="group flex flex-col">
      <div className="relative">
        <Link href={`/shop/${product.slug}`} className="relative block aspect-[3/4] overflow-hidden bg-ivory-deep">
          <ProductImage src={product.primary_image_url} alt={product.name} fit="cover" />
          <span className="pointer-events-none absolute inset-0 bg-charcoal/0 transition-colors duration-300 group-hover:bg-charcoal/5" />
          {product.is_new_arrival ? (
            <span className="absolute top-3 left-3 bg-paper/95 px-2 py-1 text-[10px] tracking-[0.16em] text-charcoal uppercase">
              New
            </span>
          ) : null}
          {!product.in_stock ? (
            <span className="absolute bottom-3 left-3 bg-charcoal px-2 py-1 text-[10px] tracking-[0.16em] text-ivory uppercase">
              Sold out
            </span>
          ) : null}
        </Link>
        <WishlistButton productId={product.id} productName={product.name} className="absolute top-2 right-2" />
      </div>
      <div className="flex flex-1 flex-col gap-1.5 pt-3">
        <p className="text-[10px] tracking-[0.16em] text-stone uppercase">{product.brand}</p>
        <h3 className="text-[0.95rem] leading-snug text-charcoal">
          <Link href={`/shop/${product.slug}`} className="transition-colors duration-200 hover:text-charcoal-soft">
            {product.name}
          </Link>
        </h3>
        <PriceDisplay
          regularPaise={product.regular_price_paise}
          discountedPaise={product.discounted_price_paise}
          size="sm"
        />
      </div>
    </article>
  );
}
