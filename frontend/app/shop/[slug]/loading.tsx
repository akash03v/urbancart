export default function ProductLoading() {
  return (
    <main className="mx-auto grid w-full max-w-7xl gap-12 px-4 py-12 md:px-8 lg:grid-cols-2">
      <div className="aspect-[4/5] animate-pulse bg-ivory-deep" />
      <div className="space-y-4">
        <div className="h-4 w-24 animate-pulse bg-ivory-deep" />
        <div className="h-12 w-3/4 animate-pulse bg-ivory-deep" />
        <div className="h-24 animate-pulse bg-ivory-deep" />
      </div>
    </main>
  );
}
