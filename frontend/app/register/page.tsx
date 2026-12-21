"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { GoogleSignInButton } from "@/components/GoogleSignInButton";
import { Alert, Button, Card, Field, PageShell } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";
import { useShop } from "@/features/shop/ShopProvider";
import { ApiError, registerUser } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const { setUser } = useAuth();
  const { refreshShop } = useShop();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    if (fullName.trim().length < 2 || !email.trim() || password.length < 8) {
      setError("Enter your name, a valid email, and a password of at least 8 characters.");
      return;
    }

    setLoading(true);
    try {
      const result = await registerUser({
        email: email.trim(),
        password,
        full_name: fullName.trim(),
      });
      setUser(result.user);
      await refreshShop();
      router.push("/verify-email");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to create your account.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <PageShell>
      <Card>
        <h1 className="text-2xl font-semibold">Create an account</h1>
        <p className="mt-2 text-sm text-charcoal-soft">Registration always creates a customer account.</p>
        <div className="mt-6">
          <GoogleSignInButton />
        </div>
        <form className="mt-6 flex flex-col gap-4" onSubmit={(event) => void handleSubmit(event)}>
          <Field label="Full name" value={fullName} onChange={(event) => setFullName(event.target.value)} required />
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
            {loading ? "Creating account…" : "Register"}
          </Button>
        </form>
        <p className="mt-4 text-sm text-charcoal-soft">
          Already have an account?{" "}
          <Link href="/login" className="font-medium text-charcoal underline">
            Log in
          </Link>
        </p>
      </Card>
    </PageShell>
  );
}
