"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Alert } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";
import { ApiError } from "@/lib/api";
import { deleteReview, getMyReviews, updateReview } from "@/lib/reviews";
import { loginHref } from "@/lib/safeRedirect";
import type { Review } from "@/lib/types";

export default function AccountReviewsPage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [items, setItems] = useState<Review[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!loading && !user) router.replace(loginHref("/account/reviews"));
    if (!loading && user && !user.email_verified) router.replace("/verify-email?next=/account/reviews");
  }, [loading, user, router]);

  useEffect(() => {
    if (!user?.email_verified) return;
    void getMyReviews()
      .then(setItems)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Reviews could not be loaded."));
  }, [user]);

  if (loading || !user?.email_verified) {
    return <main className="mx-auto w-full max-w-5xl px-4 py-16 md:px-8"><p className="text-sm text-charcoal-soft">Loading reviews…</p></main>;
  }

  return (
    <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-6 px-4 py-12 md:px-8">
      <div>
        <Link href="/account" className="text-sm underline">Back to account</Link>
        <h1 className="mt-4 font-serif text-4xl">My reviews</h1>
        <p className="mt-2 text-sm text-charcoal-soft">Only verified purchases after delivery appear here. UrbanCart does not invent reviews.</p>
      </div>
      {error ? <Alert>{error}</Alert> : null}
      {items.length === 0 ? <p className="text-sm text-stone">You have not written any reviews yet.</p> : null}
      {items.map((review) => (
        <article key={review.id} className="border border-line bg-white/75 p-5">
          <p className="text-sm">{review.product_name} · {review.rating} / 5</p>
          <p className="mt-2 text-sm text-charcoal-soft">{review.body}</p>
          <div className="mt-3 flex gap-3 text-sm">
            <button
              type="button"
              className="underline"
              onClick={() => {
                const body = window.prompt("Update your review", review.body);
                if (!body) return;
                void updateReview(review.id, { body }).then((updated) => setItems((current) => current.map((item) => item.id === updated.id ? updated : item)));
              }}
            >
              Edit
            </button>
            <button
              type="button"
              className="underline"
              onClick={() => {
                void deleteReview(review.id).then(() => setItems((current) => current.filter((item) => item.id !== review.id)));
              }}
            >
              Delete
            </button>
          </div>
        </article>
      ))}
    </main>
  );
}
