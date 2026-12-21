"use client";

import Link from "next/link";
import { FormEvent, Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Alert, Button, Card, Field, PageShell } from "@/components/ui";
import { ApiError, resetPassword } from "@/lib/api";

function ResetPasswordForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(token ? null : "This password reset link is missing a token.");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    setLoading(true);
    try {
      await resetPassword({ token, new_password: password });
      router.push("/login");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to reset the password.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card>
      <h1 className="text-2xl font-semibold">Reset password</h1>
      <p className="mt-2 text-sm text-charcoal-soft">Choose a new password for your UrbanCart account.</p>
      <form className="mt-6 flex flex-col gap-4" onSubmit={(event) => void handleSubmit(event)}>
        <Field
          label="New password"
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          required
          minLength={8}
        />
        {error ? <Alert>{error}</Alert> : null}
        <Button type="submit" disabled={loading || !token}>
          {loading ? "Saving…" : "Reset password"}
        </Button>
      </form>
      <p className="mt-4 text-sm text-charcoal-soft">
        <Link href="/login" className="font-medium text-charcoal underline">
          Back to log in
        </Link>
      </p>
    </Card>
  );
}

export default function ResetPasswordPage() {
  return (
    <PageShell>
      <Suspense fallback={<p className="text-sm text-charcoal-soft">Loading reset form…</p>}>
        <ResetPasswordForm />
      </Suspense>
    </PageShell>
  );
}
