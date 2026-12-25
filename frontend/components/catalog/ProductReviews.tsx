"use client";

import { FormEvent, useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { createProductReview, deleteReview, getProductReviews, updateReview } from "@/lib/reviews";
import type { ProductDetail, Review, ReviewListResponse } from "@/lib/types";
import { useAuth } from "@/features/auth/AuthProvider";

function Stars({ value }: { value: number }) {
  return (
    <span aria-label={`${value} out of 5 stars`} className="tracking-[0.2em] text-charcoal">
      {"★".repeat(value)}
      {"☆".repeat(5 - value)}
    </span>
  );
}

export function ProductReviews({ product }: { product: ProductDetail }) {
  const { user } = useAuth();
  const [data, setData] = useState<ReviewListResponse | null>(null);
  const [sort, setSort] = useState("newest");
  const [page, setPage] = useState(1);
  const [error, setError] = useState<string | null>(null);
  const [rating, setRating] = useState(5);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [orderId, setOrderId] = useState("");
  const [eligibleOrders, setEligibleOrders] = useState<Array<{ order_id: string; product_slug: string }>>([]);
  const [editing, setEditing] = useState<Review | null>(null);

  useEffect(() => {
    void getProductReviews(product.slug, page, sort)
      .then(setData)
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "Reviews could not be loaded."));
  }, [product.slug, page, sort]);

  useEffect(() => {
    if (!user?.email_verified) return;
    void import("@/lib/orders").then(({ getOrders, getOrder }) =>
      getOrders(1).then(async (list) => {
        const matches: Array<{ order_id: string; product_slug: string }> = [];
        for (const item of list.items.filter((order) => order.status === "delivered").slice(0, 8)) {
          const detail = await getOrder(item.order_number);
          const eligible = detail.review_eligibility?.find((row) => row.product_slug === product.slug && row.can_review);
          if (eligible) matches.push({ order_id: eligible.order_id, product_slug: eligible.product_slug });
        }
        setEligibleOrders(matches);
        if (matches[0]) setOrderId(matches[0].order_id);
      }),
    );
  }, [user, product.slug]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    try {
      if (editing) {
        await updateReview(editing.id, { rating, title: title || undefined, body });
        setEditing(null);
      } else {
        await createProductReview(product.slug, { order_id: orderId, rating, title: title || undefined, body });
      }
      setBody("");
      setTitle("");
      setData(await getProductReviews(product.slug, page, sort));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The review could not be saved.");
    }
  }

  const average = data?.average_rating ?? product.average_rating ?? 0;
  const count = data?.rating_count ?? product.rating_count ?? 0;
  const distribution = data?.distribution ?? product.rating_distribution ?? {};

  return (
    <section className="mt-16 border-t border-line pt-12">
      <div className="flex flex-col gap-6 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="eyebrow">Verified purchases</p>
          <h2 className="mt-2 font-serif text-4xl">Reviews</h2>
          <p className="mt-2 text-sm text-charcoal-soft">
            {count ? `${average.toFixed(2)} average from ${count} verified purchase${count === 1 ? "" : "s"}` : "No verified reviews yet."}
          </p>
        </div>
        <label className="text-sm">
          Sort
          <select className="ml-2 border border-line bg-white px-3 py-2" value={sort} onChange={(event) => { setPage(1); setSort(event.target.value); }}>
            <option value="newest">Newest</option>
            <option value="oldest">Oldest</option>
            <option value="highest">Highest rating</option>
            <option value="lowest">Lowest rating</option>
          </select>
        </label>
      </div>
      <ul className="mt-6 grid gap-2 sm:grid-cols-5">
        {[5, 4, 3, 2, 1].map((star) => (
          <li key={star} className="border border-line bg-white/70 px-3 py-2 text-sm">
            {star} star · {distribution[String(star)] ?? 0}
          </li>
        ))}
      </ul>
      {error ? <p className="mt-4 text-sm text-red-800">{error}</p> : null}
      <div className="mt-8 space-y-4">
        {data?.items.length ? (
          data.items.map((review) => (
            <article key={review.id} className="border border-line bg-white/75 p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="text-sm">{review.author_name}</p>
                <Stars value={review.rating} />
              </div>
              {review.title ? <p className="mt-2 font-serif text-2xl">{review.title}</p> : null}
              <p className="mt-2 text-sm leading-7 text-charcoal-soft">{review.body}</p>
              <p className="mt-2 text-xs text-stone">
                Verified purchase · {new Date(review.created_at).toLocaleDateString()}
              </p>
              {review.mine ? (
                <div className="mt-3 flex gap-3 text-sm">
                  <button type="button" className="underline" onClick={() => { setEditing(review); setRating(review.rating); setTitle(review.title ?? ""); setBody(review.body); }}>
                    Edit
                  </button>
                  <button
                    type="button"
                    className="underline"
                    onClick={() => {
                      void deleteReview(review.id).then(async () => setData(await getProductReviews(product.slug, page, sort)));
                    }}
                  >
                    Delete
                  </button>
                </div>
              ) : null}
            </article>
          ))
        ) : (
          <p className="text-sm text-stone">Verified customers can review this product after delivery.</p>
        )}
      </div>
      {data && data.total > data.page_size ? (
        <div className="mt-4 flex gap-3 text-sm">
          <button type="button" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>Previous</button>
          <span>Page {page}</span>
          <button type="button" disabled={page * data.page_size >= data.total} onClick={() => setPage((value) => value + 1)}>Next</button>
        </div>
      ) : null}
      {user?.email_verified && (eligibleOrders.length || editing) ? (
        <form className="mt-8 space-y-3 border border-line bg-white/75 p-5" onSubmit={(event) => void submit(event)}>
          <h3 className="font-serif text-2xl">{editing ? "Edit your review" : "Write a review"}</h3>
          <label className="block text-sm">
            Rating
            <select className="mt-1 w-full border border-line px-3 py-2" value={rating} onChange={(event) => setRating(Number(event.target.value))}>
              {[5, 4, 3, 2, 1].map((value) => (
                <option key={value} value={value}>{value}</option>
              ))}
            </select>
          </label>
          <label className="block text-sm">
            Title
            <input className="mt-1 w-full border border-line px-3 py-2" value={title} onChange={(event) => setTitle(event.target.value)} maxLength={120} />
          </label>
          <label className="block text-sm">
            Review
            <textarea className="mt-1 w-full border border-line px-3 py-2" value={body} onChange={(event) => setBody(event.target.value)} minLength={10} required />
          </label>
          <button type="submit" className="border border-charcoal px-4 py-2 text-sm">{editing ? "Save review" : "Submit review"}</button>
        </form>
      ) : null}
    </section>
  );
}
