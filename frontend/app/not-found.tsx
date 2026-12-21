import { EmptyState } from "@/components/catalog/EmptyState";

export default function NotFound() {
  return (
    <main className="mx-auto w-full max-w-3xl px-4 py-20">
      <EmptyState title="Page not found" message="The page you requested is not part of the UrbanCart storefront." />
    </main>
  );
}
