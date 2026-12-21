"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { CouponEditor } from "@/components/admin/CouponEditor";
import { ApiError } from "@/lib/api";
import { getAdminCoupon } from "@/lib/admin";
import type { AdminCoupon } from "@/lib/types";

export default function EditCouponPage() {
  const params = useParams<{ id: string }>();
  const [coupon, setCoupon] = useState<AdminCoupon | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void getAdminCoupon(params.id)
      .then(setCoupon)
      .catch((err: unknown) => {
        setError(err instanceof ApiError ? err.message : "Coupon could not be loaded.");
      });
  }, [params.id]);

  if (error) {
    return <p className="text-sm text-red-800">{error}</p>;
  }
  if (!coupon) {
    return <p className="text-sm text-stone">Loading coupon…</p>;
  }

  return (
    <div className="space-y-6">
      <h1 className="font-serif text-4xl">Edit {coupon.code}</h1>
      <CouponEditor coupon={coupon} />
    </div>
  );
}
