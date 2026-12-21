"use client";

import { CouponEditor } from "@/components/admin/CouponEditor";

export default function NewCouponPage() {
  return (
    <div className="space-y-6">
      <h1 className="font-serif text-4xl">New coupon</h1>
      <CouponEditor />
    </div>
  );
}
