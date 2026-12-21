"use client";

import Link from "next/link";
import { FormEvent, Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { GoogleSignInButton } from "@/components/GoogleSignInButton";
import { Alert, Button, Card, Field, PageShell } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";
import { useShop } from "@/features/shop/ShopProvider";
import { ApiError, loginUser } from "@/lib/api";
import { postLoginPath, safeInternalPath } from "@/lib/safeRedirect";

const GOOGLE_ERRORS: Record<string, string> = {
  google_not_configured: "Google sign-in is not configured yet.",
  google_denied: "Google sign-in was cancelled.",
  google_invalid: "Google sign-in could not be verified.",
  login_required: "Log in before linking a Google account.",
};

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { user, loading: authLoading, setUser } = useAuth();
  const { refreshShop } = useShop();
  const nextPath = safeInternalPath(searchParams.get("next"), "/");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(GOOGLE_ERRORS[searchParams.get("error") ?? ""] ?? null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!authLoading && user) {
      router.replace(postLoginPath(user, nextPath));
    }
  }, [authLoading, user, nextPath, router]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    if (!email.trim() || password.length < 8) {
      setError("Enter a valid email and a password of at least 8 characters.");
      return;
    }

    setLoading(true);
    try {
      const result = await loginUser({ email: email.trim(), password });
      setUser(result.user);
      await refreshShop();
      router.push(postLoginPath(result.user, nextPath));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to log in.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card>
      <h1 className="font-serif text-4xl">Log in</h1>
      <p className="mt-2 text-sm text-charcoal-soft">Use your UrbanCart account to continue.</p>
      <div className="mt-6">
        <GoogleSignInButton nextPath={nextPath === "/" ? null : nextPath} />
      </div>
      <form className="mt-6 flex flex-col gap-4" onSubmit={(event) => void handleSubmit(event)}>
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
          {loading ? "Logging in…" : "Log in"}
        </Button>
      </form>
      <p className="mt-4 text-sm text-charcoal-soft">
        <Link href="/forgot-password" className="font-medium text-charcoal underline">
          Forgot password?
        </Link>
      </p>
      <p className="mt-2 text-sm text-charcoal-soft">
        New here?{" "}
        <Link href="/register" className="font-medium text-charcoal underline">
          Create an account
        </Link>
      </p>
    </Card>
  );
}

export default function LoginPage() {
  return (
    <PageShell>
      <Suspense fallback={<p className="text-sm text-charcoal-soft">Loading login…</p>}>
        <LoginForm />
      </Suspense>
    </PageShell>
  );
}
