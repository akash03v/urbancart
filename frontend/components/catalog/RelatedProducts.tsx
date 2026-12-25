import { ProductGrid } from "@/components/catalog/ProductGrid";
import type { ProductListItem } from "@/lib/types";

export function RelatedProducts({ products }: { products: ProductListItem[] }) {
  if (products.length === 0) {
    return null;
  }

  return (
    <section className="mt-20 border-t border-line pt-12">
      <p className="eyebrow">From the catalogue</p>
      <h2 className="mt-2 font-serif text-3xl md:text-4xl">You may also like</h2>
      <div className="mt-8">
        <ProductGrid products={products} />
      </div>
    </section>
  );
}
