"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError } from "@/lib/api";
import { createAdminCoupon, updateAdminCoupon } from "@/lib/admin";
import { rupeesToPaise } from "@/lib/money";
import type { AdminCoupon, AdminCouponWrite } from "@/lib/types";

function toLocalInput(value: string): string {
  const date = new Date(value);
  const pad = (part: number) => String(part).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function fromLocalInput(value: string): string {
  return new Date(value).toISOString();
}

export function CouponEditor({ coupon }: { coupon?: AdminCoupon }) {
  const router = useRouter();
  const [code, setCode] = useState(coupon?.code ?? "");
  const [description, setDescription] = useState(coupon?.description ?? "");
  const [discountType, setDiscountType] = useState<"percent" | "fixed_paise">(coupon?.discount_type ?? "percent");
  const [percentOff, setPercentOff] = useState(String(coupon?.percent_off ?? 10));
  const [amountRupees, setAmountRupees] = useState(coupon?.amount_off_paise ? String(coupon.amount_off_paise / 100) : "");
  const [maxRupees, setMaxRupees] = useState(coupon?.max_discount_paise ? String(coupon.max_discount_paise / 100) : "");
  const [minRupees, setMinRupees] = useState(String((coupon?.min_order_paise ?? 0) / 100));
  const [startsAt, setStartsAt] = useState(coupon ? toLocalInput(coupon.starts_at) : "");
  const [endsAt, setEndsAt] = useState(coupon ? toLocalInput(coupon.ends_at) : "");
  const [usageLimit, setUsageLimit] = useState(coupon?.usage_limit ? String(coupon.usage_limit) : "");
  const [perUserLimit, setPerUserLimit] = useState(String(coupon?.per_user_limit ?? 1));
  const [isActive, setIsActive] = useState(coupon?.is_active ?? true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    if (code.trim().length < 2) {
      setError("Enter a coupon code.");
      return;
    }
    if (!startsAt || !endsAt) {
      setError("Enter a start and end time.");
      return;
    }
    if (discountType === "percent" && (!percentOff || Number(percentOff) < 1 || Number(percentOff) > 100)) {
      setError("Percent off must be between 1 and 100.");
      return;
    }
    if (discountType === "fixed_paise" && (!amountRupees || Number(amountRupees) <= 0)) {
      setError("Enter a fixed discount amount in rupees.");
      return;
    }

    const payload: AdminCouponWrite = {
      code: code.trim().toUpperCase(),
      description: description.trim() || null,
      discount_type: discountType,
      percent_off: discountType === "percent" ? Number(percentOff) : null,
      amount_off_paise: discountType === "fixed_paise" ? rupeesToPaise(Number(amountRupees)) : null,
      max_discount_paise: discountType === "percent" && maxRupees ? rupeesToPaise(Number(maxRupees)) : null,
      min_order_paise: rupeesToPaise(Number(minRupees || 0)),
      starts_at: fromLocalInput(startsAt),
      ends_at: fromLocalInput(endsAt),
      usage_limit: usageLimit ? Number(usageLimit) : null,
      per_user_limit: Number(perUserLimit || 1),
      is_active: isActive,
    };

    setSaving(true);
    try {
      if (coupon) {
        await updateAdminCoupon(coupon.id, payload);
      } else {
        await createAdminCoupon(payload);
      }
      router.push("/admin/coupons");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The coupon could not be saved.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="max-w-2xl space-y-4" onSubmit={(event) => void handleSubmit(event)}>
      <label className="block text-sm">
        Code
        <input value={code} onChange={(event) => setCode(event.target.value)} className="mt-1 w-full border border-line bg-white px-3 py-2" required />
      </label>
      <label className="block text-sm">
        Description
        <input value={description} onChange={(event) => setDescription(event.target.value)} className="mt-1 w-full border border-line bg-white px-3 py-2" />
      </label>
      <label className="block text-sm">
        Discount type
        <select
          value={discountType}
          onChange={(event) => setDiscountType(event.target.value as "percent" | "fixed_paise")}
          className="mt-1 w-full border border-line bg-white px-3 py-2"
        >
          <option value="percent">Percentage</option>
          <option value="fixed_paise">Fixed amount</option>
        </select>
      </label>
      {discountType === "percent" ? (
        <>
          <label className="block text-sm">
            Percent off
            <input value={percentOff} onChange={(event) => setPercentOff(event.target.value)} className="mt-1 w-full border border-line bg-white px-3 py-2" />
          </label>
          <label className="block text-sm">
            Maximum discount (₹)
            <input value={maxRupees} onChange={(event) => setMaxRupees(event.target.value)} className="mt-1 w-full border border-line bg-white px-3 py-2" />
          </label>
        </>
      ) : (
        <label className="block text-sm">
          Amount off (₹)
          <input value={amountRupees} onChange={(event) => setAmountRupees(event.target.value)} className="mt-1 w-full border border-line bg-white px-3 py-2" />
        </label>
      )}
      <label className="block text-sm">
        Minimum purchase (₹)
        <input value={minRupees} onChange={(event) => setMinRupees(event.target.value)} className="mt-1 w-full border border-line bg-white px-3 py-2" />
      </label>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block text-sm">
          Starts
          <input type="datetime-local" value={startsAt} onChange={(event) => setStartsAt(event.target.value)} className="mt-1 w-full border border-line bg-white px-3 py-2" required />
        </label>
        <label className="block text-sm">
          Ends
          <input type="datetime-local" value={endsAt} onChange={(event) => setEndsAt(event.target.value)} className="mt-1 w-full border border-line bg-white px-3 py-2" required />
        </label>
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block text-sm">
          Total usage limit
          <input value={usageLimit} onChange={(event) => setUsageLimit(event.target.value)} className="mt-1 w-full border border-line bg-white px-3 py-2" placeholder="Unlimited" />
        </label>
        <label className="block text-sm">
          Per customer limit
          <input value={perUserLimit} onChange={(event) => setPerUserLimit(event.target.value)} className="mt-1 w-full border border-line bg-white px-3 py-2" />
        </label>
      </div>
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" checked={isActive} onChange={(event) => setIsActive(event.target.checked)} />
        Active
      </label>
      {error ? <p className="text-sm text-red-800">{error}</p> : null}
      <button type="submit" disabled={saving} className="bg-charcoal px-4 py-2 text-sm text-ivory disabled:opacity-50">
        {saving ? "Saving…" : coupon ? "Save coupon" : "Create coupon"}
      </button>
    </form>
  );
}
