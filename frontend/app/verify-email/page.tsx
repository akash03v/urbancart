"use client";

import { FormEvent, Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Alert, Button, Card, Field, PageShell } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";
import { ApiError, resendVerification, verifyEmail } from "@/lib/api";
import { loginHref, postLoginPath, safeInternalPath } from "@/lib/safeRedirect";

function VerifyEmailForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { user, loading, setUser } = useAuth();
  const nextPath = safeInternalPath(searchParams.get("next"), "/");
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!loading && !user) {
      router.replace(loginHref(nextPath === "/" ? null : nextPath));
    }
    if (!loading && user?.email_verified) {
      router.replace(postLoginPath(user, nextPath));
    }
  }, [loading, user, router, nextPath]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    setSubmitting(true);
    try {
      const updated = await verifyEmail(code.trim());
      setUser(updated);
      router.push(postLoginPath(updated, nextPath));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to verify this code.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResend() {
    setError(null);
    setMessage(null);
    try {
      const result = await resendVerification();
      setMessage(result.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to resend the code.");
    }
  }

  if (loading || !user) {
    return (
      <PageShell>
        <p className="text-sm text-charcoal-soft">Loading verification…</p>
      </PageShell>
    );
  }

  return (
    <PageShell>
      <Card>
        <h1 className="text-2xl font-semibold">Verify your email</h1>
        <p className="mt-2 text-sm text-charcoal-soft">
          Enter the six-digit code sent to {user.email}. The code expires in five minutes.
        </p>
        <form className="mt-6 flex flex-col gap-4" onSubmit={(event) => void handleSubmit(event)}>
          <Field
            label="Verification code"
            inputMode="numeric"
            autoComplete="one-time-code"
            value={code}
            onChange={(event) => setCode(event.target.value)}
            required
            minLength={6}
            maxLength={6}
          />
          {error ? <Alert>{error}</Alert> : null}
          {message ? <p className="rounded-xl bg-emerald-50 px-3 py-2 text-sm text-emerald-800">{message}</p> : null}
          <Button type="submit" disabled={submitting}>
            {submitting ? "Verifying…" : "Verify email"}
          </Button>
        </form>
        <div className="mt-4">
          <Button type="button" variant="secondary" onClick={() => void handleResend()}>
            Resend code
          </Button>
        </div>
      </Card>
    </PageShell>
  );
}

export default function VerifyEmailPage() {
  return (
    <Suspense
      fallback={
        <PageShell>
          <p className="text-sm text-charcoal-soft">Loading verification…</p>
        </PageShell>
      }
    >
      <VerifyEmailForm />
    </Suspense>
  );
}
