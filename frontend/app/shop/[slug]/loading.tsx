export default function ProductLoading() {
  return (
    <main className="page-shell grid gap-12 py-10 md:py-14 lg:grid-cols-2">
      <div className="aspect-[3/4] animate-pulse bg-ivory-deep" />
      <div className="space-y-4">
        <div className="h-4 w-24 animate-pulse bg-ivory-deep" />
        <div className="h-12 w-3/4 animate-pulse bg-ivory-deep" />
        <div className="h-24 animate-pulse bg-ivory-deep" />
      </div>
    </main>
  );
}
