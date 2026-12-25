"use client";

import { useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { getAdminReviews, moderateAdminReview } from "@/lib/admin";
import type { Review } from "@/lib/types";

export default function AdminReviewsPage() {
  const [items, setItems] = useState<Review[]>([]);
  const [error, setError] = useState<string | null>(null);

  function reload() {
    void getAdminReviews()
      .then((response) => setItems(response.items))
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Reviews could not be loaded."));
  }

  useEffect(() => {
    reload();
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-4xl">Reviews</h1>
        <p className="mt-2 text-sm text-charcoal-soft">Hide abusive reviews. Hidden reviews leave the public product page. UrbanCart does not create reviews.</p>
      </div>
      {error ? <p className="border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</p> : null}
      {items.length === 0 ? <p className="border border-line bg-paper px-4 py-8 text-sm text-stone">No customer reviews have been submitted.</p> : null}
      {items.map((review) => (
        <article key={review.id} className="border border-line bg-paper p-5">
          <p className="text-sm">{review.product_name} · {review.author_name} · {review.rating} / 5</p>
          <p className="mt-2 text-sm text-charcoal-soft">{review.body}</p>
          <p className="mt-2 text-[11px] tracking-[0.12em] uppercase">{review.is_visible ? "Visible" : "Hidden"}</p>
          <button
            type="button"
            className="mt-3 border border-charcoal px-3 py-1.5 text-sm"
            onClick={() => {
              void moderateAdminReview(review.id, !review.is_visible).then(reload);
            }}
          >
            {review.is_visible ? "Hide review" : "Restore review"}
          </button>
        </article>
      ))}
    </div>
  );
}
