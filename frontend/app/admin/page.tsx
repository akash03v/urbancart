"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Card, PageShell } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";
import { apiRequest } from "@/lib/api";
import type { User } from "@/lib/types";

export default function AdminHomePage() {
  const router = useRouter();
  const { user, loading } = useAuth();
  const [admin, setAdmin] = useState<User | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (loading) {
      return;
    }
    if (!user) {
      router.replace("/login");
      return;
    }

    void apiRequest<User>("/admin/session")
      .then(setAdmin)
      .catch(() => {
        setError("Admin access required.");
      });
  }, [loading, user, router]);

  return (
    <PageShell>
      <Card>
        <h1 className="text-2xl font-semibold">Admin</h1>
        {admin ? (
          <p className="mt-3 text-sm text-charcoal-soft">Signed in as admin {admin.email}.</p>
        ) : (
          <p className="mt-3 text-sm text-charcoal-soft">{error ?? "Checking admin access…"}</p>
        )}
      </Card>
    </PageShell>
  );
}
