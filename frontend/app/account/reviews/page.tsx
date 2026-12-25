"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Alert, Button } from "@/components/ui";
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
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftBody, setDraftBody] = useState("");
  const [draftRating, setDraftRating] = useState(5);
  const [busyId, setBusyId] = useState<string | null>(null);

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

  async function saveEdit(review: Review) {
    if (draftBody.trim().length < 10) {
      setError("A review needs at least 10 characters.");
      return;
    }
    setBusyId(review.id);
    setError(null);
    try {
      const updated = await updateReview(review.id, { body: draftBody.trim(), rating: draftRating });
      setItems((current) => current.map((item) => (item.id === updated.id ? updated : item)));
      setEditingId(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The review could not be updated.");
    } finally {
      setBusyId(null);
    }
  }

  async function removeReview(reviewId: string) {
    setBusyId(reviewId);
    setError(null);
    try {
      await deleteReview(reviewId);
      setItems((current) => current.filter((item) => item.id !== reviewId));
      if (editingId === reviewId) setEditingId(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The review could not be deleted.");
    } finally {
      setBusyId(null);
    }
  }

  if (loading || !user?.email_verified) {
    return (
      <main>
        <p className="text-sm text-charcoal-soft">Loading reviews…</p>
      </main>
    );
  }

  return (
    <main className="flex flex-col gap-6">
      <div>
        <p className="eyebrow">Reviews</p>
        <h1 className="mt-2 font-serif text-4xl md:text-5xl">My reviews</h1>
        <p className="mt-3 text-sm text-charcoal-soft">Only verified purchases after delivery appear here. UrbanCart does not invent reviews.</p>
      </div>
      {error ? <Alert>{error}</Alert> : null}
      {items.length === 0 ? (
        <div className="panel py-12 text-center">
          <p className="font-serif text-3xl">No reviews yet</p>
          <p className="mt-3 text-sm text-charcoal-soft">After a delivered order, you can review the pieces you purchased.</p>
        </div>
      ) : null}
      {items.map((review) => (
        <article key={review.id} className="panel">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="font-serif text-2xl">{review.product_name}</p>
              <p className="mt-1 text-sm text-charcoal-soft">{review.rating} / 5</p>
            </div>
            <span className="border border-line px-2.5 py-1 text-[11px] tracking-[0.12em] uppercase">Verified purchase</span>
          </div>
          {editingId === review.id ? (
            <form
              className="mt-4 space-y-3"
              onSubmit={(event) => {
                event.preventDefault();
                void saveEdit(review);
              }}
            >
              <label className="block text-sm">
                Rating
                <select
                  className="mt-1 w-full border border-line bg-paper px-3 py-2"
                  value={draftRating}
                  onChange={(event) => setDraftRating(Number(event.target.value))}
                >
                  {[5, 4, 3, 2, 1].map((value) => (
                    <option key={value} value={value}>
                      {value}
                    </option>
                  ))}
                </select>
              </label>
              <label className="block text-sm">
                Review
                <textarea
                  className="mt-1 min-h-28 w-full border border-line bg-paper px-3 py-2"
                  value={draftBody}
                  minLength={10}
                  required
                  onChange={(event) => setDraftBody(event.target.value)}
                />
              </label>
              <div className="flex flex-wrap gap-3">
                <Button type="submit" disabled={busyId === review.id}>
                  {busyId === review.id ? "Saving…" : "Save review"}
                </Button>
                <Button type="button" variant="secondary" disabled={busyId === review.id} onClick={() => setEditingId(null)}>
                  Cancel
                </Button>
              </div>
            </form>
          ) : (
            <>
              <p className="mt-3 text-sm leading-6 text-charcoal-soft">{review.body}</p>
              <div className="mt-4 flex flex-wrap gap-3 text-sm">
                <button
                  type="button"
                  className="underline underline-offset-4"
                  onClick={() => {
                    setEditingId(review.id);
                    setDraftBody(review.body);
                    setDraftRating(review.rating);
                    setError(null);
                  }}
                >
                  Edit
                </button>
                <button type="button" className="underline underline-offset-4" disabled={busyId === review.id} onClick={() => void removeReview(review.id)}>
                  {busyId === review.id ? "Deleting…" : "Delete"}
                </button>
              </div>
            </>
          )}
        </article>
      ))}
    </main>
  );
}
