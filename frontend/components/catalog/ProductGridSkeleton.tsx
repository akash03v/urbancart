export function ProductGridSkeleton({ count = 8 }: { count?: number }) {
  return (
    <div className="grid grid-cols-2 gap-x-4 gap-y-10 md:grid-cols-3 lg:grid-cols-4 lg:gap-x-6" aria-hidden="true">
      {Array.from({ length: count }).map((_, index) => (
        <div key={index} className="animate-pulse">
          <div className="aspect-[3/4] bg-ivory-deep" />
          <div className="mt-4 h-3 w-16 bg-ivory-deep" />
          <div className="mt-3 h-5 w-3/4 bg-ivory-deep" />
          <div className="mt-3 h-4 w-20 bg-ivory-deep" />
        </div>
      ))}
    </div>
  );
}
