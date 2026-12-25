import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { ProductDetailClient } from "@/components/catalog/ProductDetailClient";
import { RelatedProducts } from "@/components/catalog/RelatedProducts";
import { ApiError } from "@/lib/api";
import { getProduct, getRelatedProducts } from "@/lib/catalog";
import { getStorefrontSettings } from "@/lib/storefront";
import type { ProductDetail, ProductListItem, StorefrontSettings } from "@/lib/types";

type Params = Promise<{ slug: string }>;

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  const { slug } = await params;
  try {
    const product = await getProduct(slug);
    return {
      title: product.name,
      description: product.description,
    };
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      notFound();
    }
    return { title: "Product" };
  }
}

async function ProductDetailView({ slug }: { slug: string }) {
  let product: ProductDetail | undefined;
  let related: ProductListItem[] | undefined;
  let settings: StorefrontSettings | null = null;
  try {
    product = await getProduct(slug);
    related = await getRelatedProducts(product.slug);
    try {
      settings = await getStorefrontSettings();
    } catch {
      settings = null;
    }
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      notFound();
    }
    throw error;
  }

  if (!product || !related) {
    notFound();
  }

  return (
    <>
      <nav className="text-[11px] tracking-[0.16em] text-stone uppercase" aria-label="Breadcrumb">
        <Link href="/">Home</Link>
        <span className="mx-2">/</span>
        <Link href="/shop">Shop</Link>
        <span className="mx-2">/</span>
        <Link href={`/shop?category=${product.category.slug}`}>{product.category.name}</Link>
        <span className="mx-2">/</span>
        <span className="text-charcoal">{product.name}</span>
      </nav>
      <ProductDetailClient product={product} settings={settings} />
      <RelatedProducts products={related} />
    </>
  );
}

export default async function ProductPage({ params }: { params: Params }) {
  const { slug } = await params;

  return (
    <main className="page-shell py-10 md:py-14">
      <Suspense fallback={<div className="grid gap-12 lg:grid-cols-2"><div className="aspect-[3/4] animate-pulse bg-ivory-deep" /><div className="h-64 animate-pulse bg-ivory-deep" /></div>}>
        <ProductDetailView slug={slug} />
      </Suspense>
    </main>
  );
}
