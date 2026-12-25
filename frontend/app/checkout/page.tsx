"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { Banknote, CreditCard } from "lucide-react";
import { AddressForm } from "@/components/account/AddressForm";
import { ProductImage } from "@/components/catalog/ProductImage";
import { Alert } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";
import { useShop } from "@/features/shop/ShopProvider";
import { ApiError, apiErrorMessage } from "@/lib/api";
import { formatPaise } from "@/lib/money";
import { createAddress, formatAddress, getCheckoutPreview, paymentMethodLabel, placeCheckout } from "@/lib/orders";
import { loginHref } from "@/lib/safeRedirect";
import type { AddressWrite, CheckoutPreview } from "@/lib/types";

const STEPS = ["Bag", "Address", "Payment"];

export default function CheckoutPage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const { refreshShop } = useShop();
  const [preview, setPreview] = useState<CheckoutPreview | null>(null);
  const [addressId, setAddressId] = useState<string>("");
  const [notes, setNotes] = useState("");
  const [paymentMethod, setPaymentMethod] = useState<"razorpay" | "cod">("razorpay");
  const [creating, setCreating] = useState(false);
  const [busy, setBusy] = useState(false);
  const [placing, setPlacing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!loading && !user) router.replace(loginHref("/checkout"));
    if (!loading && user && !user.email_verified) router.replace("/verify-email?next=/checkout");
  }, [loading, user, router]);

  useEffect(() => {
    if (!user?.email_verified) return;
    void getCheckoutPreview()
      .then((data) => {
        setPreview(data);
        const preferred = data.addresses.find((item) => item.is_default) ?? data.addresses[0];
        setAddressId(preferred?.id ?? "");
        setCreating(data.addresses.length === 0);
      })
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Checkout could not be loaded."))
      .finally(() => setReady(true));
  }, [user]);

  const blocked = useMemo(() => Boolean(preview?.issues.length) || !preview?.items.length, [preview]);
  const currentStep = !addressId || creating ? 1 : 2;

  async function reloadPreview() {
    const data = await getCheckoutPreview();
    setPreview(data);
    if (!addressId) {
      const preferred = data.addresses.find((item) => item.is_default) ?? data.addresses[0];
      setAddressId(preferred?.id ?? "");
    }
  }

  async function handleCreateAddress(payload: AddressWrite) {
    setBusy(true);
    setError(null);
    try {
      const created = await createAddress(payload);
      await reloadPreview();
      setAddressId(created.id);
      setCreating(false);
    } catch (err) {
      setError(apiErrorMessage(err, "The address could not be saved."));
    } finally {
      setBusy(false);
    }
  }

  async function handlePlaceOrder() {
    if (!preview || !addressId) {
      setError("Choose a delivery address before placing the order.");
      return;
    }
    setBusy(true);
    setPlacing(true);
    setError(null);
    const key = sessionStorage.getItem("urbancart_checkout_key") ?? crypto.randomUUID();
    sessionStorage.setItem("urbancart_checkout_key", key);
    try {
      const order = await placeCheckout(
        {
          address_id: addressId,
          notes: notes.trim() || undefined,
          expected_total_paise: preview.total_paise,
          payment_method: paymentMethod,
        },
        key,
      );
      sessionStorage.removeItem("urbancart_checkout_key");
      await refreshShop();
      router.push(`/orders/${order.order_number}`);
    } catch (err) {
      if (err instanceof ApiError && err.code === "PRICE_CHANGED") {
        await reloadPreview();
        setError(err.message);
      } else {
        setError(apiErrorMessage(err, "The order could not be placed."));
      }
    } finally {
      setBusy(false);
      setPlacing(false);
    }
  }

  if (loading || !user || !user.email_verified || !ready) {
    return (
      <main className="page-shell py-16">
        <p className="text-sm text-stone">Preparing checkout…</p>
      </main>
    );
  }

  if (!preview) {
    return (
      <main className="page-shell py-16">
        <Alert>{error ?? "Checkout could not be loaded."}</Alert>
      </main>
    );
  }

  if (preview.items.length === 0) {
    return (
      <main className="page-shell max-w-3xl py-16">
        <p className="eyebrow">Checkout</p>
        <h1 className="mt-2 font-serif text-4xl md:text-5xl">Your bag is empty</h1>
        <p className="mt-3 text-sm text-charcoal-soft">Add a piece before choosing a delivery address.</p>
        <Link href="/shop" className="btn-line mt-8">
          Continue shopping
        </Link>
      </main>
    );
  }

  return (
    <main className="page-shell py-10 pb-28 md:py-14 lg:pb-14">
      <p className="eyebrow">Checkout</p>
      <h1 className="mt-2 font-serif text-4xl md:text-5xl">Delivery and payment</h1>
      <ol className="mt-6 flex flex-wrap gap-4 text-[11px] tracking-[0.16em] uppercase" aria-label="Checkout progress">
        {STEPS.map((step, index) => (
          <li key={step} className={index <= currentStep ? "text-charcoal" : "text-stone"} aria-current={index === currentStep ? "step" : undefined}>
            {index + 1}. {step}
          </li>
        ))}
      </ol>
      <p className="mt-4 max-w-2xl text-sm leading-7 text-charcoal-soft">
        Totals, stock and coupons are confirmed by UrbanCart before the order is created. Choose Online Payment or Cash on Delivery. This demo store never sees card numbers or UPI PINs.
      </p>
      {error ? <div className="mt-4"><Alert>{error}</Alert></div> : null}
      {preview.issues.length ? (
        <div className="mt-4 border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-950">
          {preview.issues.map((issue) => (
            <p key={issue}>{issue}</p>
          ))}
          <Link href="/cart" className="mt-2 inline-block underline">
            Return to bag
          </Link>
        </div>
      ) : null}

      <div className="mt-10 grid gap-10 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="space-y-10">
          <section>
            <div className="flex items-center justify-between gap-3 border-b border-line pb-3">
              <h2 className="font-serif text-3xl">Delivery address</h2>
              <button type="button" className="text-sm underline underline-offset-4" onClick={() => setCreating((value) => !value)}>
                {creating ? "Use saved address" : "Add address"}
              </button>
            </div>
            {creating ? (
              <div className="mt-6">
                <AddressForm submitLabel="Save and use" busy={busy} onSubmit={handleCreateAddress} onCancel={() => setCreating(false)} />
              </div>
            ) : preview.addresses.length === 0 ? (
              <p className="mt-6 text-sm text-charcoal-soft">Add a delivery address to continue.</p>
            ) : (
              <ul className="mt-6 grid gap-3">
                {preview.addresses.map((address) => (
                  <li key={address.id}>
                    <label className={`block cursor-pointer border p-4 ${addressId === address.id ? "border-charcoal" : "border-line"}`}>
                      <input
                        type="radio"
                        className="mr-2"
                        name="address"
                        checked={addressId === address.id}
                        onChange={() => setAddressId(address.id)}
                      />
                      <span className="text-[11px] tracking-[0.14em] uppercase">{address.label}</span>
                      {address.is_default ? <span className="ml-2 text-xs text-charcoal-soft">Default</span> : null}
                      <span className="mt-2 block text-sm text-charcoal-soft">{formatAddress(address).join(" · ")}</span>
                    </label>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section>
            <h2 className="border-b border-line pb-3 font-serif text-3xl">Bag</h2>
            <ul className="mt-6 space-y-5">
              {preview.items.map((item) => (
                <li key={item.variant_id} className="grid gap-4 sm:grid-cols-[88px_minmax(0,1fr)]">
                  <Link href={`/shop/${item.product_slug}`} className="relative block aspect-[3/4] overflow-hidden bg-ivory-deep">
                    <ProductImage src={item.image_url} alt={item.product_name} fit="cover" sizes="88px" />
                  </Link>
                  <div>
                    <p className="font-serif text-2xl">{item.product_name}</p>
                    <p className="text-sm text-charcoal-soft">
                      {item.variant_label} · Qty {item.quantity}
                    </p>
                    <p className="mt-1 text-sm">{formatPaise(item.line_total_paise)}</p>
                    {!item.available ? <p className="mt-1 text-sm text-red-800">This size is no longer available in the requested quantity.</p> : null}
                  </div>
                </li>
              ))}
            </ul>
          </section>

          <section>
            <h2 className="border-b border-line pb-3 font-serif text-3xl">Payment</h2>
            <div className="mt-6 grid gap-3 md:grid-cols-2">
              <button
                type="button"
                onClick={() => setPaymentMethod("razorpay")}
                className={`border p-4 text-left ${paymentMethod === "razorpay" ? "border-charcoal bg-ivory" : "border-line bg-paper"}`}
              >
                <span className="flex items-center gap-3">
                  <CreditCard className="h-5 w-5" aria-hidden="true" />
                  <span className="font-medium">Online Payment</span>
                </span>
                <span className="mt-2 block text-sm text-charcoal-soft">Pay with UPI, card, net banking or wallet through Razorpay Test Mode after the order is placed.</span>
              </button>
              <button
                type="button"
                onClick={() => setPaymentMethod("cod")}
                className={`border p-4 text-left ${paymentMethod === "cod" ? "border-charcoal bg-ivory" : "border-line bg-paper"}`}
              >
                <span className="flex items-center gap-3">
                  <Banknote className="h-5 w-5" aria-hidden="true" />
                  <span className="font-medium">Cash on Delivery</span>
                </span>
                <span className="mt-2 block text-sm text-charcoal-soft">Confirm the order now and pay when it is delivered. Razorpay does not open for this option.</span>
              </button>
            </div>
            {paymentMethod === "razorpay" ? (
              <>
                <p className="mt-4 text-sm leading-7 text-charcoal-soft">
                  After the order is placed, Razorpay Standard Checkout opens for UPI, cards, net banking and wallets. The payable amount is calculated
                  only by UrbanCart. Stock stays reserved for {preview.reservation_minutes} minutes while payment is pending.
                </p>
                {preview.razorpay_ready ? (
                  <p className="mt-3 text-sm text-charcoal-soft">Razorpay {preview.dev_payment_available ? "Test Mode is ready" : "is ready"}.</p>
                ) : (
                  <p className="mt-3 border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-950">
                    Razorpay credentials are not configured yet. The order can still be placed, but Pay Now stays unavailable until Test Mode keys are added
                    on the server.
                  </p>
                )}
              </>
            ) : (
              <p className="mt-4 text-sm leading-7 text-charcoal-soft">
                Cash on Delivery confirms the order immediately, finalizes stock and coupon usage, and leaves payment due until delivery.
              </p>
            )}
            <label className="mt-4 block text-sm text-charcoal-soft">
              Order note (optional)
              <textarea
                value={notes}
                onChange={(event) => setNotes(event.target.value)}
                className="mt-2 w-full border border-line bg-paper px-3 py-2 text-sm text-charcoal"
                rows={3}
                maxLength={300}
              />
            </label>
          </section>
        </div>

        <aside className="hidden h-fit border border-line bg-paper p-6 lg:sticky lg:top-24 lg:block">
          <h2 className="font-serif text-3xl">Order summary</h2>
          <dl className="mt-6 space-y-3 text-sm">
            <div className="flex justify-between">
              <dt>Subtotal</dt>
              <dd>{formatPaise(preview.subtotal_paise)}</dd>
            </div>
            <div className="flex justify-between">
              <dt>Discount</dt>
              <dd>{preview.discount_paise ? `−${formatPaise(preview.discount_paise)}` : formatPaise(0)}</dd>
            </div>
            <div className="flex justify-between">
              <dt>Shipping</dt>
              <dd>{preview.shipping_paise ? formatPaise(preview.shipping_paise) : "Complimentary"}</dd>
            </div>
            <div className="flex justify-between border-t border-line pt-3 font-medium">
              <dt>Total</dt>
              <dd>{formatPaise(preview.total_paise)}</dd>
            </div>
          </dl>
          <p className="mt-3 text-xs leading-5 text-stone">
            Complimentary shipping over {formatPaise(preview.free_shipping_threshold_paise)}. Otherwise {formatPaise(preview.shipping_fee_paise)}.
          </p>
          {preview.coupon_code ? <p className="mt-3 text-sm">Coupon {preview.coupon_code}</p> : null}
          <p className="mt-3 text-sm">Payment method: {paymentMethodLabel(paymentMethod)}</p>
          <button type="button" className="btn-solid mt-6 w-full disabled:opacity-50" disabled={busy || blocked || !addressId} onClick={() => void handlePlaceOrder()}>
            {placing ? "Placing order…" : paymentMethod === "cod" ? "Place Cash on Delivery order" : "Place order and pay"}
          </button>
        </aside>
      </div>

      <div className="fixed inset-x-0 bottom-0 z-30 border-t border-line bg-paper/95 p-3 lg:hidden">
        <div className="mx-auto flex max-w-7xl items-center gap-3">
          <div className="min-w-0 flex-1">
            <p className="text-[11px] tracking-[0.14em] text-stone uppercase">Total</p>
            <p className="text-sm font-medium">{formatPaise(preview.total_paise)}</p>
          </div>
          <button type="button" className="btn-solid disabled:opacity-50" disabled={busy || blocked || !addressId} onClick={() => void handlePlaceOrder()}>
            {placing ? "Placing…" : "Place order"}
          </button>
        </div>
      </div>
    </main>
  );
}
