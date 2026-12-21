import type { Metadata } from "next";
import { Suspense, type ReactNode } from "react";
import { AdminShell } from "@/components/admin/AdminShell";

export const metadata: Metadata = {
  title: "Admin",
  description: "UrbanCart administration.",
};

export default function AdminLayout({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={<main className="flex min-h-screen items-center justify-center bg-ivory text-sm text-stone">Loading admin…</main>}>
      <AdminShell>{children}</AdminShell>
    </Suspense>
  );
}
