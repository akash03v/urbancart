"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { Alert, Button, Card, Field, PageShell } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";
import { useShop } from "@/features/shop/ShopProvider";
import { ApiError, confirmGoogleLink, loginUser } from "@/lib/api";
import { postLoginPath } from "@/lib/safeRedirect";

export default function LinkAccountPage() {
  const router = useRouter();
  const { user, setUser } = useAuth();
  const { refreshShop } = useShop();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const result = await loginUser({ email: email.trim(), password });
      setUser(result.user);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to log in.");
    } finally {
      setLoading(false);
    }
  }

  async function handleLink() {
    setError(null);
    setLoading(true);
    try {
      const linked = await confirmGoogleLink();
      setUser(linked);
      await refreshShop();
      router.push(postLoginPath(linked, "/"));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to link this Google account.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <PageShell>
      <Card>
        <h1 className="text-2xl font-semibold">Link your Google account</h1>
        <p className="mt-2 text-sm text-charcoal-soft">
          An UrbanCart account already uses this email. Sign in with that account, then confirm linking. Google
          accounts are never merged automatically.
        </p>
        {user ? (
          <div className="mt-6 flex flex-col gap-4">
            <p className="text-sm text-charcoal-soft">Signed in as {user.email}.</p>
            {error ? <Alert>{error}</Alert> : null}
            <Button type="button" disabled={loading} onClick={() => void handleLink()}>
              {loading ? "Linking…" : "Confirm Google link"}
            </Button>
          </div>
        ) : (
          <form className="mt-6 flex flex-col gap-4" onSubmit={(event) => void handleLogin(event)}>
            <Field label="Email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
            <Field
              label="Password"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
              minLength={8}
            />
            {error ? <Alert>{error}</Alert> : null}
            <Button type="submit" disabled={loading}>
              {loading ? "Logging in…" : "Log in to continue"}
            </Button>
          </form>
        )}
        <p className="mt-4 text-sm text-charcoal-soft">
          <Link href="/login" className="font-medium text-charcoal underline">
            Back to log in
          </Link>
        </p>
      </Card>
    </PageShell>
  );
}
