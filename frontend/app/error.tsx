"use client";

import { ErrorState } from "@/components/catalog/ErrorState";

export default function ErrorPage({ error }: { error: Error }) {
  return (
    <main className="mx-auto w-full max-w-3xl px-4 py-20">
      <ErrorState message={error.message || "Something went wrong while loading this page."} />
    </main>
  );
}
