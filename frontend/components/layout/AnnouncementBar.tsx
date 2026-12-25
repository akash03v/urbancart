export function AnnouncementBar() {
  return (
    <div className="bg-charcoal px-4 py-2 text-center text-[10px] leading-4 tracking-[0.16em] text-ivory uppercase md:text-[11px]">
      UrbanCart
      <span className="mx-2 text-ivory/40">/</span>
      Clothing, footwear and accessories
      <span className="hidden sm:inline">
        <span className="mx-2 text-ivory/40">/</span>
        Prices in Indian rupees
      </span>
    </div>
  );
}
