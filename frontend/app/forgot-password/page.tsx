"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { Alert, Button, Card, Field, PageShell } from "@/components/ui";
import { ApiError, forgotPassword } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    setLoading(true);
    try {
      const result = await forgotPassword(email.trim());
      setMessage(result.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to start password recovery.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <PageShell>
      <Card>
        <h1 className="text-2xl font-semibold">Forgot password</h1>
        <p className="mt-2 text-sm text-charcoal-soft">
          Enter your email. If an account exists, we will send a reset link.
        </p>
        <form className="mt-6 flex flex-col gap-4" onSubmit={(event) => void handleSubmit(event)}>
          <Field label="Email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
          {error ? <Alert>{error}</Alert> : null}
          {message ? <p className="rounded-xl bg-emerald-50 px-3 py-2 text-sm text-emerald-800">{message}</p> : null}
          <Button type="submit" disabled={loading}>
            {loading ? "Sending…" : "Send reset link"}
          </Button>
        </form>
        <p className="mt-4 text-sm text-charcoal-soft">
          <Link href="/login" className="font-medium text-charcoal underline">
            Back to log in
          </Link>
        </p>
      </Card>
    </PageShell>
  );
}
