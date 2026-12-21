import { EmptyState } from "@/components/catalog/EmptyState";

export default function ProductNotFound() {
  return (
    <main className="mx-auto w-full max-w-3xl px-4 py-20">
      <EmptyState
        title="This piece is no longer in the catalogue"
        message="The product may have been archived, or the link may be incorrect."
      />
    </main>
  );
}
