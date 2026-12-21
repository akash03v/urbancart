import { ProductGridSkeleton } from "@/components/catalog/ProductGridSkeleton";

export default function ShopLoading() {
  return (
    <main className="mx-auto w-full max-w-7xl px-4 py-12 md:px-8">
      <div className="h-4 w-24 animate-pulse bg-ivory-deep" />
      <div className="mt-4 h-12 w-40 animate-pulse bg-ivory-deep" />
      <div className="mt-10">
        <ProductGridSkeleton count={12} />
      </div>
    </main>
  );
}
