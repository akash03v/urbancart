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
  description: "Shop UrbanCart clothing, footwear, bags and accessories. New arrivals and featured pieces from the live catalogue.",
};

const CATEGORY_TILES = [
  { slug: "mens-fashion", label: "Men", image: "/editorial/mens.jpg", alt: "Menswear hanging in a boutique" },
  { slug: "womens-fashion", label: "Women", image: "/editorial/womens.jpg", alt: "Neutral garments on a clothing rail" },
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
    items = (await getProducts({ ...query, page_size: 4 })).items;
  } catch (error) {
    loadError = error instanceof Error ? error.message : "Unable to load products.";
  }

  if (loadError) {
    return <ErrorState message={loadError} />;
  }

  if (items.length === 0) {
    return <EmptyState title={title} message="No products are available in this edit yet." href="/shop" />;
  }

  return (
    <section className="mx-auto w-full max-w-7xl px-4 py-16 md:px-8">
      <div className="mb-8 flex items-end justify-between gap-4">
        <h2 className="font-serif text-4xl">{title}</h2>
        <Link href={href} className="text-xs tracking-[0.18em] uppercase underline">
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
      <section className="mx-auto w-full max-w-7xl px-4 py-16 md:px-8">
        <ErrorState message={loadError ?? "Unable to load categories."} />
      </section>
    );
  }

  return (
    <section className="mx-auto w-full max-w-7xl px-4 py-16 md:px-8">
      <h2 className="font-serif text-4xl">Shop by category</h2>
      <div className="mt-8 grid gap-4 md:grid-cols-4">
        {CATEGORY_TILES.map((tile) => {
          const match = categories.items.find((category) => category.slug === tile.slug);
          return (
            <Link key={tile.slug} href={`/shop?category=${tile.slug}`} className="group relative block aspect-[3/4] overflow-hidden">
              <Image src={tile.image} alt={tile.alt} fill sizes="(min-width: 768px) 25vw, 100vw" className="object-cover transition duration-500 group-hover:scale-105" />
              <span className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-charcoal/80 to-transparent p-5 font-serif text-3xl text-ivory">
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
    <Link href={href} className="relative block min-h-[420px] overflow-hidden">
      <Image src={image} alt={alt} fill sizes="(min-width: 768px) 50vw, 100vw" className="object-cover" />
      <div className="absolute inset-0 bg-charcoal/35" />
      <div className="absolute inset-x-0 bottom-0 p-8 text-ivory">
        <p className="text-xs tracking-[0.2em] uppercase">{eyebrow}</p>
        <h2 className="mt-2 font-serif text-4xl">{title}</h2>
        <p className="mt-3 max-w-md text-sm leading-6 text-ivory/85">{copy}</p>
      </div>
    </Link>
  );
}

export default function HomePage() {
  return (
    <main>
      <section className="relative min-h-[78vh] overflow-hidden">
        <Image
          src="/editorial/hero.jpg"
          alt="Neutral knitwear hanging on a rail in a bright studio"
          fill
          priority
          sizes="100vw"
          className="object-cover"
        />
        <div className="absolute inset-0 bg-charcoal/30" />
        <div className="relative mx-auto flex min-h-[78vh] w-full max-w-7xl flex-col justify-end px-4 py-16 text-ivory md:px-8">
          <p className="text-xs tracking-[0.24em] uppercase">Autumn edit</p>
          <h1 className="mt-4 max-w-3xl font-serif text-5xl leading-tight md:text-7xl">Clothes with a quieter kind of presence.</h1>
          <p className="mt-5 max-w-xl text-base leading-7 text-ivory/90">
            UrbanCart brings together everyday tailoring, denim, footwear and finishing pieces. Browse the live
            catalogue and choose a variant before the bag arrives.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/shop?new_arrival=true" className="bg-ivory px-5 py-3 text-xs tracking-[0.18em] text-charcoal uppercase">
              Shop new arrivals
            </Link>
            <Link href="/shop" className="border border-ivory px-5 py-3 text-xs tracking-[0.18em] uppercase">
              View the catalogue
            </Link>
          </div>
        </div>
      </section>

      <Suspense fallback={<div className="px-4 py-16"><ProductGridSkeleton count={4} /></div>}>
        <CategoryStrip />
      </Suspense>

      <Suspense fallback={<div className="px-4 py-16"><ProductGridSkeleton count={4} /></div>}>
        <ProductRail title="New arrivals" href="/shop?new_arrival=true" query={{ new_arrival: true, sort: "newest" }} />
      </Suspense>

      <Suspense fallback={<div className="px-4 py-16"><ProductGridSkeleton count={4} /></div>}>
        <ProductRail title="Featured" href="/shop?featured=true" query={{ featured: true, sort: "newest" }} />
      </Suspense>

      <section className="mx-auto grid w-full max-w-7xl gap-4 px-4 md:grid-cols-2 md:px-8">
        <CollectionBanner
          href="/shop?category=mens-fashion"
          image="/editorial/mens.jpg"
          alt="Menswear boutique interior"
          eyebrow="Menswear"
          title="The men's collection"
          copy="Tees, shirts, denim and outer layers cut for daily wear."
        />
        <CollectionBanner
          href="/shop?category=womens-fashion"
          image="/editorial/womens.jpg"
          alt="Women's garments on a rail"
          eyebrow="Womenswear"
          title="The women's collection"
          copy="Dresses, knits, denim and tailoring with an easy drape."
        />
      </section>

      <Suspense fallback={<div className="px-4 py-16"><ProductGridSkeleton count={4} /></div>}>
        <ProductRail title="Footwear" href="/shop?category=footwear" query={{ category: "footwear", sort: "newest" }} />
      </Suspense>

      <section className="mx-auto grid w-full max-w-7xl gap-4 px-4 pb-8 md:grid-cols-2 md:px-8">
        <CollectionBanner
          href="/shop?category=bags"
          image="/editorial/bags.jpg"
          alt="Clothing rail with a canvas tote"
          eyebrow="Carry"
          title="Bags"
          copy="Backpacks, totes and weekend pieces for the city."
        />
        <CollectionBanner
          href="/shop?category=accessories"
          image="/editorial/accessories.jpg"
          alt="Round sunglasses"
          eyebrow="Finish"
          title="Accessories"
          copy="Belts, wallets, sunglasses, watches and small jewellery."
        />
      </section>

      <Suspense fallback={<div className="px-4 py-16"><ProductGridSkeleton count={4} /></div>}>
        <ProductRail title="Accessories" href="/shop?category=accessories" query={{ category: "accessories", sort: "newest" }} />
      </Suspense>
    </main>
  );
}
