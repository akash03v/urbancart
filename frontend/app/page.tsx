import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { Suspense } from "react";
import { EmptyState } from "@/components/catalog/EmptyState";
import { ErrorState } from "@/components/catalog/ErrorState";
import { ProductGrid } from "@/components/catalog/ProductGrid";
import { ProductGridSkeleton } from "@/components/catalog/ProductGridSkeleton";
import { getCategories, getProducts } from "@/lib/catalog";
import type { CategoryListResponse, ProductListItem } from "@/lib/types";

export const metadata: Metadata = {
  title: "UrbanCart — Fashion and lifestyle",
  description: "Shop UrbanCart clothing, footwear, bags and accessories from the live catalogue.",
};

const CATEGORY_TILES = [
  { slug: "mens-fashion", label: "Men", image: "/editorial/mens.jpg", alt: "Menswear on rails in a clothing studio" },
  { slug: "womens-fashion", label: "Women", image: "/editorial/womens.jpg", alt: "Women's garments hanging on a rail" },
  { slug: "footwear", label: "Footwear", image: "/editorial/footwear.jpg", alt: "Brown leather derby shoes" },
  { slug: "accessories", label: "Accessories", image: "/editorial/accessories.jpg", alt: "Round sunglasses on a white surface" },
];

async function ProductRail({
  title,
  href,
  query,
}: {
  title: string;
  href: string;
  query: Parameters<typeof getProducts>[0];
}) {
  let items: ProductListItem[] = [];
  let loadError: string | null = null;
  try {
    items = (await getProducts({ ...query, page_size: 8 })).items;
  } catch (error) {
    loadError = error instanceof Error ? error.message : "Unable to load products.";
  }

  if (loadError) {
    return (
      <section className="page-shell py-12">
        <ErrorState message={loadError} />
      </section>
    );
  }

  if (items.length === 0) {
    return (
      <section className="page-shell py-12">
        <EmptyState title={title} message="No products are available in this collection yet." href="/shop" />
      </section>
    );
  }

  return (
    <section className="page-shell py-12 md:py-16">
      <div className="mb-7 flex items-end justify-between gap-4">
        <h2 className="font-serif text-3xl md:text-4xl">{title}</h2>
        <Link href={href} className="text-[11px] tracking-[0.16em] uppercase underline underline-offset-4">
          View all
        </Link>
      </div>
      <ProductGrid products={items} />
    </section>
  );
}

async function CategoryStrip() {
  let categories: CategoryListResponse | undefined;
  let loadError: string | null = null;
  try {
    categories = await getCategories();
  } catch (error) {
    loadError = error instanceof Error ? error.message : "Unable to load categories.";
  }

  if (loadError || !categories) {
    return (
      <section className="page-shell py-12">
        <ErrorState message={loadError ?? "Unable to load categories."} />
      </section>
    );
  }

  return (
    <section className="page-shell py-12 md:py-16">
      <p className="eyebrow">Browse</p>
      <h2 className="mt-2 font-serif text-3xl md:text-4xl">Shop by category</h2>
      <div className="mt-8 grid grid-cols-2 gap-3 md:grid-cols-4 md:gap-4">
        {CATEGORY_TILES.map((tile) => {
          const match = categories.items.find((category) => category.slug === tile.slug);
          return (
            <Link key={tile.slug} href={`/shop?category=${tile.slug}`} className="group relative block aspect-[3/4] overflow-hidden bg-ivory-deep">
              <Image src={tile.image} alt={tile.alt} fill sizes="(min-width: 768px) 25vw, 50vw" className="object-cover transition duration-500 group-hover:scale-[1.03]" />
              <span className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-charcoal/75 to-transparent p-4 font-serif text-2xl text-ivory md:text-3xl">
                {match?.name ?? tile.label}
              </span>
            </Link>
          );
        })}
      </div>
    </section>
  );
}

function CollectionBanner({
  href,
  image,
  alt,
  eyebrow,
  title,
  copy,
}: {
  href: string;
  image: string;
  alt: string;
  eyebrow: string;
  title: string;
  copy: string;
}) {
  return (
    <Link href={href} className="group relative block min-h-[380px] overflow-hidden md:min-h-[460px]">
      <Image src={image} alt={alt} fill sizes="(min-width: 768px) 50vw, 100vw" className="object-cover transition duration-500 group-hover:scale-[1.02]" />
      <div className="absolute inset-0 bg-charcoal/30" />
      <div className="absolute inset-x-0 bottom-0 p-6 text-ivory md:p-8">
        <p className="text-[11px] tracking-[0.18em] uppercase">{eyebrow}</p>
        <h2 className="mt-2 font-serif text-3xl md:text-4xl">{title}</h2>
        <p className="mt-3 max-w-md text-sm leading-6 text-ivory/90">{copy}</p>
      </div>
    </Link>
  );
}

export default function HomePage() {
  return (
    <main>
      <section className="relative min-h-[72vh] overflow-hidden">
        <Image
          src="/editorial/hero.jpg"
          alt="Neutral knitwear hanging on a rail in a bright studio"
          fill
          priority
          sizes="100vw"
          className="object-cover"
        />
        <div className="absolute inset-0 bg-charcoal/35" />
        <div className="relative mx-auto flex min-h-[72vh] w-full max-w-7xl flex-col justify-end px-4 py-14 text-ivory md:px-8">
          <p className="text-[11px] tracking-[0.2em] uppercase">The catalogue</p>
          <h1 className="mt-3 max-w-2xl font-serif text-4xl leading-tight md:text-6xl">Everyday clothing, photographed as it is sold.</h1>
          <p className="mt-4 max-w-xl text-sm leading-7 text-ivory/90 md:text-base">
            Browse UrbanCart for tees, shirts, denim, footwear and finishing pieces. Each published product uses a locally stored photograph of that garment.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link href="/shop?new_arrival=true" className="bg-ivory px-5 py-3 text-[11px] tracking-[0.16em] text-charcoal uppercase">
              Shop new arrivals
            </Link>
            <Link href="/shop" className="border border-ivory px-5 py-3 text-[11px] tracking-[0.16em] uppercase">
              View all products
            </Link>
          </div>
        </div>
      </section>

      <Suspense fallback={<div className="page-shell py-12"><ProductGridSkeleton count={4} /></div>}>
        <CategoryStrip />
      </Suspense>

      <Suspense fallback={<div className="page-shell py-12"><ProductGridSkeleton count={8} /></div>}>
        <ProductRail title="New arrivals" href="/shop?new_arrival=true" query={{ new_arrival: true, sort: "newest" }} />
      </Suspense>

      <section className="page-shell grid gap-3 pb-4 md:grid-cols-2 md:gap-4">
        <CollectionBanner
          href="/shop?category=mens-fashion"
          image="/editorial/mens.jpg"
          alt="Menswear boutique interior"
          eyebrow="Menswear"
          title="The men's collection"
          copy="Tees, shirts, denim, jackets and the rest of the men's catalogue."
        />
        <CollectionBanner
          href="/shop?category=womens-fashion"
          image="/editorial/womens.jpg"
          alt="Women's garments on a rail"
          eyebrow="Womenswear"
          title="The women's collection"
          copy="Dresses, tops, denim, skirts and outer layers from the live catalogue."
        />
      </section>

      <Suspense fallback={<div className="page-shell py-12"><ProductGridSkeleton count={8} /></div>}>
        <ProductRail title="Men's fashion" href="/shop?category=mens-fashion" query={{ category: "mens-fashion", sort: "newest" }} />
      </Suspense>

      <Suspense fallback={<div className="page-shell py-12"><ProductGridSkeleton count={8} /></div>}>
        <ProductRail title="Women's fashion" href="/shop?category=womens-fashion" query={{ category: "womens-fashion", sort: "newest" }} />
      </Suspense>

      <Suspense fallback={<div className="page-shell py-12"><ProductGridSkeleton count={8} /></div>}>
        <ProductRail title="Featured pieces" href="/shop?featured=true" query={{ featured: true, sort: "newest" }} />
      </Suspense>

      <Suspense fallback={<div className="page-shell py-12"><ProductGridSkeleton count={8} /></div>}>
        <ProductRail title="Seasonal layers" href="/shop?category=mens-jackets" query={{ category: "mens-jackets", sort: "newest" }} />
      </Suspense>

      <section className="page-shell grid gap-3 py-4 md:grid-cols-2 md:gap-4">
        <CollectionBanner
          href="/shop?category=mens-jackets"
          image="/editorial/arrivals.jpg"
          alt="Green garments hanging on wooden hangers"
          eyebrow="Layers"
          title="Jackets and outerwear"
          copy="Shop jackets currently published in the catalogue."
        />
        <CollectionBanner
          href="/shop?category=womens-outerwear"
          image="/editorial/collection.jpg"
          alt="Clothing hanging in a shop window"
          eyebrow="Outerwear"
          title="Coats and tailored layers"
          copy="Browse women's outerwear that is available to shop now."
        />
      </section>

      <Suspense fallback={<div className="page-shell py-12"><ProductGridSkeleton count={8} /></div>}>
        <ProductRail title="Footwear" href="/shop?category=footwear" query={{ category: "footwear", sort: "newest" }} />
      </Suspense>

      <section className="page-shell grid gap-3 pb-4 md:grid-cols-2 md:gap-4">
        <CollectionBanner
          href="/shop?category=bags"
          image="/editorial/bags.jpg"
          alt="Clothing rail with a canvas tote"
          eyebrow="Carry"
          title="Bags"
          copy="Backpacks, totes and handbags from the live catalogue."
        />
        <CollectionBanner
          href="/shop?category=accessories"
          image="/editorial/accessories.jpg"
          alt="Round sunglasses"
          eyebrow="Finish"
          title="Accessories"
          copy="Belts, wallets, sunglasses, watches and jewellery currently in stock to browse."
        />
      </section>

      <Suspense fallback={<div className="page-shell py-12"><ProductGridSkeleton count={8} /></div>}>
        <ProductRail title="Accessories" href="/shop?category=accessories" query={{ category: "accessories", sort: "newest" }} />
      </Suspense>
    </main>
  );
}
