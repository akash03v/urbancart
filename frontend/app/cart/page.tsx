"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { ProductImage } from "@/components/catalog/ProductImage";
import { QuantitySelector } from "@/components/catalog/QuantitySelector";
import { useAuth } from "@/features/auth/AuthProvider";
import { useShop } from "@/features/shop/ShopProvider";
import { ApiError } from "@/lib/api";
import { formatPaise } from "@/lib/money";
import { loginHref } from "@/lib/safeRedirect";
import { applyCartCoupon, removeCartCoupon, removeCartItem, updateCartItem } from "@/lib/shop";

export default function CartPage() {
  const { cart, loading, setCart } = useShop();
  const { user } = useAuth();
  const router = useRouter();
  const [code, setCode] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [couponBusy, setCouponBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  async function changeQuantity(itemId: string, quantity: number) {
    setBusyId(itemId);
    setError(null);
    try {
      setCart(await updateCartItem(itemId, quantity));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Quantity could not be updated.");
    } finally {
      setBusyId(null);
    }
  }

  async function removeItem(itemId: string) {
    setBusyId(itemId);
    setError(null);
    try {
      setCart(await removeCartItem(itemId));
      setMessage("Item removed from your bag.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The item could not be removed.");
    } finally {
      setBusyId(null);
    }
  }

  async function handleCoupon(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setCouponBusy(true);
    setError(null);
    setMessage(null);
    try {
      const next = await applyCartCoupon(code);
      setCart(next);
      setMessage(`Coupon ${next.coupon?.code ?? code.toUpperCase()} applied.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "This coupon cannot be applied.");
    } finally {
      setCouponBusy(false);
    }
  }

  async function handleRemoveCoupon() {
    setCouponBusy(true);
    setError(null);
    try {
      setCart(await removeCartCoupon());
      setMessage("Coupon removed.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The coupon could not be removed.");
    } finally {
      setCouponBusy(false);
    }
  }

  if (loading || !cart) {
    return (
      <main className="mx-auto w-full max-w-7xl px-4 py-16 md:px-8">
        <p className="text-sm text-stone">Loading your bag…</p>
      </main>
    );
  }

  return (
    <main className="mx-auto w-full max-w-7xl px-4 py-12 md:px-8">
      <p className="text-xs tracking-[0.2em] text-stone uppercase">Shopping bag</p>
      <h1 className="mt-3 font-serif text-5xl">Your bag</h1>
      {error ? <p className="mt-4 text-sm text-red-800">{error}</p> : null}
      {message ? <p className="mt-4 text-sm text-charcoal">{message}</p> : null}

      {cart.items.length === 0 ? (
        <div className="mt-10 border border-line bg-white/70 p-8">
          <p className="font-serif text-3xl">Your bag is empty</p>
          <p className="mt-3 text-sm text-charcoal-soft">Browse the collection and add a size when you find a piece you like.</p>
          <Link href="/shop" className="mt-6 inline-block border border-charcoal px-4 py-2 text-sm tracking-[0.14em] uppercase">
            Continue shopping
          </Link>
        </div>
      ) : (
        <div className="mt-10 grid gap-10 lg:grid-cols-[minmax(0,1fr)_320px]">
          <ul className="space-y-6">
            {cart.items.map((item) => (
              <li key={item.id} className="grid gap-4 border-b border-line pb-6 sm:grid-cols-[120px_minmax(0,1fr)]">
                <Link href={`/shop/${item.product_slug}`} className="relative block aspect-[4/5] overflow-hidden bg-ivory-deep">
                  <ProductImage src={item.image_url} alt={item.product_name} fit="contain" sizes="120px" />
                </Link>
                <div className="flex flex-col gap-3">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <Link href={`/shop/${item.product_slug}`} className="font-serif text-2xl">
                        {item.product_name}
                      </Link>
                      <p className="mt-1 text-sm text-charcoal-soft">{item.variant_label}</p>
                      <p className="text-xs tracking-[0.14em] text-stone uppercase">SKU {item.sku}</p>
                    </div>
                    <p className="text-sm">{formatPaise(item.line_total_paise)}</p>
                  </div>
                  <p className="text-sm text-charcoal-soft">{formatPaise(item.unit_price_paise)} each</p>
                  {item.available ? (
                    <p className="text-sm text-charcoal-soft">{item.stock_quantity} available</p>
                  ) : (
                    <p className="text-sm text-red-800">This size is no longer available in the requested quantity. Remove it or choose another size.</p>
                  )}
                  <div className="flex flex-wrap items-center gap-4">
                    <QuantitySelector
                      value={item.quantity}
                      max={Math.max(item.stock_quantity, 1)}
                      disabled={!item.available || busyId === item.id}
                      onChange={(quantity) => void changeQuantity(item.id, quantity)}
                    />
                    <button
                      type="button"
                      className="text-sm underline"
                      disabled={busyId === item.id}
                      onClick={() => void removeItem(item.id)}
                    >
                      Remove
                    </button>
                  </div>
                </div>
              </li>
            ))}
          </ul>

          <aside className="h-fit border border-line bg-white/80 p-6">
            <h2 className="font-serif text-3xl">Order summary</h2>
            <dl className="mt-6 space-y-3 text-sm">
              <div className="flex justify-between">
                <dt>Subtotal</dt>
                <dd>{formatPaise(cart.subtotal_paise)}</dd>
              </div>
              <div className="flex justify-between">
                <dt>Discount</dt>
                <dd>{cart.discount_paise ? `−${formatPaise(cart.discount_paise)}` : formatPaise(0)}</dd>
              </div>
              <div className="flex justify-between border-t border-line pt-3 font-medium">
                <dt>Total</dt>
                <dd>{formatPaise(cart.total_paise)}</dd>
              </div>
            </dl>
            <p className="mt-3 text-xs leading-5 text-stone">Shipping, coupons and totals are confirmed again at checkout.</p>

            {cart.coupon ? (
              <div className="mt-6 border border-line p-3 text-sm">
                <p>
                  Coupon <span className="font-medium">{cart.coupon.code}</span>
                </p>
                {cart.coupon_error ? <p className="mt-2 text-red-800">{cart.coupon_error}</p> : null}
                <button type="button" className="mt-2 underline" disabled={couponBusy} onClick={() => void handleRemoveCoupon()}>
                  Remove coupon
                </button>
              </div>
            ) : (
              <form className="mt-6 space-y-3" onSubmit={(event) => void handleCoupon(event)}>
                <label className="block text-xs tracking-[0.16em] uppercase" htmlFor="coupon-code">
                  Coupon code
                </label>
                <input
                  id="coupon-code"
                  value={code}
                  onChange={(event) => setCode(event.target.value)}
                  className="w-full border border-line bg-white px-3 py-2 text-sm"
                  placeholder="WELCOME10"
                />
                <button
                  type="submit"
                  disabled={couponBusy || !code.trim()}
                  className="w-full border border-charcoal px-4 py-2 text-sm tracking-[0.14em] uppercase disabled:opacity-50"
                >
                  {couponBusy ? "Applying…" : "Apply coupon"}
                </button>
              </form>
            )}

            <button
              type="button"
              disabled={!cart.checkout_available}
              className="mt-6 w-full bg-charcoal px-4 py-3 text-sm tracking-[0.16em] text-ivory uppercase disabled:opacity-50"
              onClick={() => {
                if (!user) {
                  router.push(loginHref("/checkout"));
                  return;
                }
                if (!user.email_verified) {
                  router.push("/verify-email?next=/checkout");
                  return;
                }
                router.push("/checkout");
              }}
            >
              Checkout
            </button>
          </aside>
        </div>
      )}
    </main>
  );
}
