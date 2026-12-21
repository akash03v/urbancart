import { ProductGrid } from "@/components/catalog/ProductGrid";
import type { ProductListItem } from "@/lib/types";

export function RelatedProducts({ products }: { products: ProductListItem[] }) {
  if (products.length === 0) {
    return null;
  }

  return (
    <section className="mt-20">
      <h2 className="font-serif text-3xl">You may also like</h2>
      <div className="mt-8">
        <ProductGrid products={products} />
      </div>
    </section>
  );
}
