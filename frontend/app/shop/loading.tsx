import { ProductGridSkeleton } from "@/components/catalog/ProductGridSkeleton";

export default function ShopLoading() {
  return (
    <main className="page-shell py-10 md:py-14">
      <div className="h-3 w-24 animate-pulse bg-ivory-deep" />
      <div className="mt-6 h-12 w-48 animate-pulse bg-ivory-deep" />
      <div className="mt-10">
        <ProductGridSkeleton count={12} />
      </div>
    </main>
  );
}
