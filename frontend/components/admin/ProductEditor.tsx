"use client";

import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { ConfirmDialog } from "@/components/admin/ConfirmDialog";
import { ApiError } from "@/lib/api";
import {
  archiveAdminProduct,
  createAdminProduct,
  deleteAdminProductImage,
  getAdminCategories,
  getAdminProduct,
  mediaSrc,
  reorderAdminProductImages,
  replaceAdminProductImage,
  restoreAdminProduct,
  updateAdminProduct,
  updateAdminProductImage,
  uploadAdminProductImage,
} from "@/lib/admin";
import { paiseToRupees, rupeesToPaise } from "@/lib/money";
import type { AdminCategory, AdminProductDetail, AdminProductWrite } from "@/lib/types";

const SIZE_SUGGESTIONS: Record<string, string[]> = {
  clothing: ["S", "M", "L", "XL"],
  waist: ["28", "30", "32", "34", "36"],
  footwear: ["6", "7", "8", "9", "10"],
  belt: ["32", "34", "36", "38"],
  one_size: ["One Size"],
};

type VariantDraft = { size: string; sku: string; stock_quantity: string };

function slugify(value: string): string {
  return value
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

function skuPrefix(slug: string, color: string): string {
  const base = slug.replace(/-/g, "").slice(0, 10).toUpperCase() || "ITEM";
  const colour = color.replace(/[^a-zA-Z]/g, "").slice(0, 3).toUpperCase() || "COL";
  return `${base}-${colour}`;
}

export function ProductEditor({ productId }: { productId?: string }) {
  const router = useRouter();
  const [categories, setCategories] = useState<AdminCategory[]>([]);
  const [product, setProduct] = useState<AdminProductDetail | null>(null);
  const [name, setName] = useState("");
  const [slug, setSlug] = useState("");
  const [description, setDescription] = useState("");
  const [brand, setBrand] = useState("UrbanCart");
  const [categoryId, setCategoryId] = useState("");
  const [status, setStatus] = useState<"draft" | "active">("draft");
  const [featured, setFeatured] = useState(false);
  const [newArrival, setNewArrival] = useState(false);
  const [style, setStyle] = useState("");
  const [color, setColor] = useState("");
  const [colorHex, setColorHex] = useState("#1C1917");
  const [regularPrice, setRegularPrice] = useState("");
  const [salePrice, setSalePrice] = useState("");
  const [variants, setVariants] = useState<VariantDraft[]>([{ size: "M", sku: "", stock_quantity: "0" }]);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [confirm, setConfirm] = useState<"archive" | "restore" | null>(null);
  const [altText, setAltText] = useState("");
  const [viewKind, setViewKind] = useState("front");

  const selectedCategory = categories.find((category) => category.id === categoryId);

  useEffect(() => {
    void getAdminCategories()
      .then((response) => {
        setCategories(response.items);
        if (!productId && response.items[0]) {
          setCategoryId(response.items[0].id);
        }
      })
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Categories could not be loaded."));
  }, [productId]);

  useEffect(() => {
    if (!productId) return;
    void getAdminProduct(productId)
      .then((detail) => {
        setProduct(detail);
        setName(detail.name);
        setSlug(detail.slug);
        setDescription(detail.description);
        setBrand(detail.brand);
        setCategoryId(detail.category_id);
        setStatus(detail.status === "active" ? "active" : "draft");
        setFeatured(detail.is_featured);
        setNewArrival(detail.is_new_arrival);
        setStyle(detail.style ?? "");
        setColor(detail.color ?? "");
        setColorHex(detail.color_hex ?? "#1C1917");
        setRegularPrice(String(paiseToRupees(detail.regular_price_paise)));
        setSalePrice(detail.sale_price_paise ? String(paiseToRupees(detail.sale_price_paise)) : "");
        setVariants(
          detail.variants
            .filter((variant) => variant.is_active)
            .map((variant) => ({
              size: variant.size ?? "",
              sku: variant.sku,
              stock_quantity: String(variant.stock_quantity),
            })),
        );
      })
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Product could not be loaded."));
  }, [productId]);

  const payload = useMemo<AdminProductWrite | null>(() => {
    const regular = Number(regularPrice);
    const sale = salePrice.trim() ? Number(salePrice) : null;
    if (!name.trim() || !slug.trim() || !description.trim() || !brand.trim() || !categoryId || !color.trim()) {
      return null;
    }
    if (!Number.isFinite(regular) || regular <= 0) return null;
    if (sale !== null && (!Number.isFinite(sale) || sale <= 0 || sale >= regular)) return null;
    const cleaned = variants
      .map((variant) => ({
        size: variant.size.trim(),
        sku: variant.sku.trim().toUpperCase(),
        stock_quantity: Number(variant.stock_quantity),
      }))
      .filter((variant) => variant.size && variant.sku);
    if (cleaned.length === 0 || cleaned.some((variant) => !Number.isInteger(variant.stock_quantity) || variant.stock_quantity < 0)) {
      return null;
    }
    return {
      name: name.trim(),
      slug: slug.trim(),
      description: description.trim(),
      brand: brand.trim(),
      category_id: categoryId,
      status,
      is_featured: featured,
      is_new_arrival: newArrival,
      style: style.trim() || null,
      color: color.trim(),
      color_hex: colorHex || null,
      regular_price_paise: rupeesToPaise(regular),
      sale_price_paise: sale === null ? null : rupeesToPaise(sale),
      variants: cleaned,
    };
  }, [name, slug, description, brand, categoryId, status, featured, newArrival, style, color, colorHex, regularPrice, salePrice, variants]);

  async function save() {
    if (!payload) {
      setError("Fill in the product details, a valid INR price, and at least one size with a SKU and stock quantity.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      if (productId) {
        const updated = await updateAdminProduct(productId, payload);
        setProduct(updated);
      } else {
        const created = await createAdminProduct(payload);
        router.replace(`/admin/products/${created.id}`);
      }
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "The product could not be saved.");
    } finally {
      setSaving(false);
    }
  }

  async function runArchiveAction() {
    if (!productId || !confirm) return;
    try {
      const updated = confirm === "archive" ? await archiveAdminProduct(productId) : await restoreAdminProduct(productId);
      setProduct(updated);
      setStatus(updated.status === "active" ? "active" : "draft");
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "The product status could not be changed.");
    } finally {
      setConfirm(null);
    }
  }

  async function handleUpload(file: File | undefined) {
    if (!productId || !file) return;
    try {
      const updated = await uploadAdminProductImage(productId, file, altText || `${name} photograph`, viewKind);
      setProduct(updated);
      setAltText("");
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "The image could not be uploaded.");
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <h1 className="font-serif text-4xl">{productId ? "Edit product" : "Add product"}</h1>
          <p className="mt-2 text-sm text-charcoal-soft">Prices are entered in rupees and stored by the store API.</p>
        </div>
        {product?.status === "archived" ? (
          <button type="button" className="border border-charcoal px-4 py-2 text-sm" onClick={() => setConfirm("restore")}>
            Restore product
          </button>
        ) : productId ? (
          <button type="button" className="border border-charcoal px-4 py-2 text-sm" onClick={() => setConfirm("archive")}>
            Archive product
          </button>
        ) : null}
      </div>

      {error ? <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}
      {product?.status === "archived" ? (
        <p className="border border-line bg-white/80 px-3 py-2 text-sm">This product is archived and hidden from the storefront. Restore it to edit publishing status.</p>
      ) : null}

      <section className="grid gap-4 border border-line bg-white/80 p-5 md:grid-cols-2">
        <label className="flex flex-col gap-2 text-sm">
          Name
          <input
            value={name}
            onChange={(event) => {
              setName(event.target.value);
              if (!productId) setSlug(slugify(event.target.value));
            }}
            className="border border-line bg-ivory px-3 py-2"
          />
        </label>
        <label className="flex flex-col gap-2 text-sm">
          Slug
          <input value={slug} onChange={(event) => setSlug(event.target.value)} className="border border-line bg-ivory px-3 py-2" />
        </label>
        <label className="flex flex-col gap-2 text-sm md:col-span-2">
          Description
          <textarea value={description} onChange={(event) => setDescription(event.target.value)} rows={4} className="border border-line bg-ivory px-3 py-2" />
        </label>
        <label className="flex flex-col gap-2 text-sm">
          Brand
          <input value={brand} onChange={(event) => setBrand(event.target.value)} className="border border-line bg-ivory px-3 py-2" />
        </label>
        <label className="flex flex-col gap-2 text-sm">
          Category
          <select value={categoryId} onChange={(event) => setCategoryId(event.target.value)} className="border border-line bg-ivory px-3 py-2">
            {categories.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-2 text-sm">
          Status
          <select
            value={status}
            disabled={product?.status === "archived"}
            onChange={(event) => setStatus(event.target.value as "draft" | "active")}
            className="border border-line bg-ivory px-3 py-2"
          >
            <option value="draft">Draft</option>
            <option value="active">Published</option>
          </select>
        </label>
        <label className="flex flex-col gap-2 text-sm">
          Style
          <input value={style} onChange={(event) => setStyle(event.target.value)} className="border border-line bg-ivory px-3 py-2" />
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={featured} onChange={(event) => setFeatured(event.target.checked)} />
          Featured product
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={newArrival} onChange={(event) => setNewArrival(event.target.checked)} />
          New arrival
        </label>
      </section>

      <section className="grid gap-4 border border-line bg-white/80 p-5 md:grid-cols-2">
        <label className="flex flex-col gap-2 text-sm">
          Colour
          <input value={color} onChange={(event) => setColor(event.target.value)} className="border border-line bg-ivory px-3 py-2" />
        </label>
        <label className="flex flex-col gap-2 text-sm">
          Colour hex
          <input value={colorHex} onChange={(event) => setColorHex(event.target.value)} className="border border-line bg-ivory px-3 py-2" />
        </label>
        <label className="flex flex-col gap-2 text-sm">
          Regular price (INR)
          <input value={regularPrice} onChange={(event) => setRegularPrice(event.target.value)} className="border border-line bg-ivory px-3 py-2" />
        </label>
        <label className="flex flex-col gap-2 text-sm">
          Sale price (INR, optional)
          <input value={salePrice} onChange={(event) => setSalePrice(event.target.value)} className="border border-line bg-ivory px-3 py-2" />
        </label>
      </section>

      <section className="space-y-3 border border-line bg-white/80 p-5">
        <div className="flex items-center justify-between">
          <h2 className="font-serif text-2xl">Sizes and stock</h2>
          <button
            type="button"
            className="border border-line px-3 py-1 text-sm"
            onClick={() => {
              const suggestion = SIZE_SUGGESTIONS[selectedCategory?.size_system ?? "clothing"]?.[variants.length] ?? "";
              setVariants((current) => [...current, { size: suggestion, sku: "", stock_quantity: "0" }]);
            }}
          >
            Add size
          </button>
        </div>
        {variants.map((variant, index) => (
          <div key={`${variant.sku}-${index}`} className="grid gap-3 md:grid-cols-4">
            <input
              value={variant.size}
              placeholder="Size"
              onChange={(event) =>
                setVariants((current) => current.map((item, itemIndex) => (itemIndex === index ? { ...item, size: event.target.value } : item)))
              }
              className="border border-line bg-ivory px-3 py-2 text-sm"
            />
            <input
              value={variant.sku}
              placeholder="SKU"
              onChange={(event) =>
                setVariants((current) => current.map((item, itemIndex) => (itemIndex === index ? { ...item, sku: event.target.value } : item)))
              }
              className="border border-line bg-ivory px-3 py-2 text-sm"
            />
            <input
              value={variant.stock_quantity}
              placeholder="Stock"
              onChange={(event) =>
                setVariants((current) =>
                  current.map((item, itemIndex) => (itemIndex === index ? { ...item, stock_quantity: event.target.value } : item)),
                )
              }
              className="border border-line bg-ivory px-3 py-2 text-sm"
            />
            <button
              type="button"
              className="border border-line px-3 py-2 text-sm"
              onClick={() => {
                const prefix = skuPrefix(slug, color);
                const sizeToken = variant.size.replace(/\s+/g, "").toUpperCase() || "SIZE";
                setVariants((current) =>
                  current.map((item, itemIndex) => (itemIndex === index ? { ...item, sku: `${prefix}-${sizeToken}` } : item)),
                );
              }}
            >
              Suggest SKU
            </button>
          </div>
        ))}
      </section>

      {productId && product ? (
        <section className="space-y-4 border border-line bg-white/80 p-5">
          <h2 className="font-serif text-2xl">Photographs</h2>
          <div className="grid gap-3 md:grid-cols-3">
            <input
              value={altText}
              onChange={(event) => setAltText(event.target.value)}
              placeholder="Alternative text"
              className="border border-line bg-ivory px-3 py-2 text-sm"
            />
            <select value={viewKind} onChange={(event) => setViewKind(event.target.value)} className="border border-line bg-ivory px-3 py-2 text-sm">
              <option value="front">Front</option>
              <option value="detail">Detail</option>
              <option value="angle">Angle</option>
              <option value="worn">Worn</option>
            </select>
            <input type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => void handleUpload(event.target.files?.[0])} />
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            {product.images.map((image, index) => (
              <article key={image.id} className="border border-line p-3">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={mediaSrc(image.url) ?? ""} alt={image.alt_text} className="h-48 w-full object-cover" />
                <p className="mt-2 text-xs text-stone">{image.is_primary ? "Primary image" : `Gallery image ${index + 1}`}</p>
                <input
                  defaultValue={image.alt_text}
                  className="mt-2 w-full border border-line bg-ivory px-3 py-2 text-sm"
                  onBlur={(event) => {
                    if (event.target.value.trim() !== image.alt_text) {
                      void updateAdminProductImage(product.id, image.id, { alt_text: event.target.value }).then(setProduct);
                    }
                  }}
                />
                <div className="mt-3 flex flex-wrap gap-2 text-sm">
                  <button type="button" className="border border-line px-2 py-1" onClick={() => void updateAdminProductImage(product.id, image.id, { is_primary: true }).then(setProduct)}>
                    Make primary
                  </button>
                  <button
                    type="button"
                    className="border border-line px-2 py-1"
                    disabled={index === 0}
                    onClick={() => {
                      const ids = product.images.map((item) => item.id);
                      [ids[index - 1], ids[index]] = [ids[index], ids[index - 1]];
                      void reorderAdminProductImages(product.id, ids).then(setProduct);
                    }}
                  >
                    Move up
                  </button>
                  <label className="border border-line px-2 py-1">
                    Replace
                    <input
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      className="hidden"
                      onChange={(event) => {
                        const file = event.target.files?.[0];
                        if (file) void replaceAdminProductImage(product.id, image.id, file).then(setProduct);
                      }}
                    />
                  </label>
                  <button type="button" className="border border-line px-2 py-1" onClick={() => void deleteAdminProductImage(product.id, image.id).then(setProduct)}>
                    Remove
                  </button>
                </div>
              </article>
            ))}
          </div>
        </section>
      ) : (
        <p className="text-sm text-stone">Save the product first, then upload photographs.</p>
      )}

      <button type="button" disabled={saving} className="bg-charcoal px-5 py-2.5 text-sm text-ivory disabled:opacity-60" onClick={() => void save()}>
        {saving ? "Saving…" : "Save product"}
      </button>

      {confirm ? (
        <ConfirmDialog
          title={confirm === "archive" ? "Archive this product?" : "Restore this product?"}
          message={
            confirm === "archive"
              ? "The product will disappear from the storefront. It stays in the catalogue so you can restore it later."
              : "The product will return as a draft. Publish it again when it is ready for customers."
          }
          confirmLabel={confirm === "archive" ? "Archive" : "Restore"}
          onCancel={() => setConfirm(null)}
          onConfirm={() => void runArchiveAction()}
        />
      ) : null}
    </div>
  );
}
