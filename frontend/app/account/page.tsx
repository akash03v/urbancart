"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { GoogleSignInButton } from "@/components/GoogleSignInButton";
import { Alert, Button, Card, Field, PageShell } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";
import { ApiError, changePassword, updateProfile } from "@/lib/api";
import type { User } from "@/lib/types";

function AccountForms({ user, onUserChange }: { user: User; onUserChange: (user: User | null) => void }) {
  const router = useRouter();
  const { logout } = useAuth();
  const [fullName, setFullName] = useState(user.full_name);
  const [phone, setPhone] = useState(user.phone ?? "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function handleProfileSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    setSaving(true);
    try {
      const updated = await updateProfile({ full_name: fullName.trim(), phone: phone.trim() || null });
      onUserChange(updated);
      setMessage("Profile updated.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to update profile.");
    } finally {
      setSaving(false);
    }
  }

  async function handlePasswordSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    setSaving(true);
    try {
      await changePassword({ current_password: currentPassword, new_password: newPassword });
      await logout();
      router.push("/login");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to change password.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      {error ? <Alert>{error}</Alert> : null}
      {message ? <p className="rounded-xl bg-emerald-50 px-3 py-2 text-sm text-emerald-800">{message}</p> : null}

      <Card>
        <h2 className="text-lg font-medium">Profile</h2>
        <form className="mt-4 flex flex-col gap-4" onSubmit={(event) => void handleProfileSubmit(event)}>
          <Field label="Full name" value={fullName} onChange={(event) => setFullName(event.target.value)} required />
          <Field label="Phone" value={phone} onChange={(event) => setPhone(event.target.value)} />
          <Button type="submit" disabled={saving}>
            {saving ? "Saving…" : "Save profile"}
          </Button>
        </form>
      </Card>

      {user.has_password ? (
      <Card>
        <h2 className="text-lg font-medium">Change password</h2>
        <form className="mt-4 flex flex-col gap-4" onSubmit={(event) => void handlePasswordSubmit(event)}>
          <Field
            label="Current password"
            type="password"
            value={currentPassword}
            onChange={(event) => setCurrentPassword(event.target.value)}
            required
            minLength={8}
          />
          <Field
            label="New password"
            type="password"
            value={newPassword}
            onChange={(event) => setNewPassword(event.target.value)}
            required
            minLength={8}
          />
          <Button type="submit" disabled={saving}>
            {saving ? "Updating…" : "Update password"}
          </Button>
        </form>
      </Card>
      ) : (
        <Card>
          <h2 className="text-lg font-medium">Password</h2>
          <p className="mt-3 text-sm text-charcoal-soft">
            This account uses Google sign-in. Use password recovery if you want to add a password.
          </p>
        </Card>
      )}
    </>
  );
}

export default function AccountPage() {
  const router = useRouter();
  const { user, loading, setUser } = useAuth();

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
    if (!loading && user && !user.email_verified) {
      router.replace("/verify-email");
    }
  }, [loading, user, router]);

  if (loading || !user || !user.email_verified) {
    return (
      <PageShell>
        <p className="text-sm text-charcoal-soft">Loading your account…</p>
      </PageShell>
    );
  }

  return (
    <PageShell>
      <div>
        <h1 className="text-3xl font-semibold">Your account</h1>
        <p className="mt-2 text-sm text-charcoal-soft">
          Signed in as {user.email} · {user.role}
        </p>
      </div>
      <AccountForms key={user.id + user.full_name + (user.phone ?? "")} user={user} onUserChange={setUser} />
      <Card>
        <h2 className="text-lg font-medium">Google sign-in</h2>
        <p className="mt-3 text-sm text-charcoal-soft">
          Link Google only after you are signed in. UrbanCart never merges accounts from email alone.
        </p>
        <div className="mt-4">
          <GoogleSignInButton intent="link" />
        </div>
      </Card>
    </PageShell>
  );
}
