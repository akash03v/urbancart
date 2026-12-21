"use client";

import Link from "next/link";
import { FormEvent, Suspense, useEffect, useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import {
  Heart,
  LogOut,
  MapPin,
  Package,
  Shield,
  UserRound,
} from "lucide-react";
import { GoogleSignInButton } from "@/components/GoogleSignInButton";
import { Alert, Button, Field } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";
import { useShop } from "@/features/shop/ShopProvider";
import { ApiError, changePassword, updateProfile } from "@/lib/api";
import { loginHref } from "@/lib/safeRedirect";
import type { User } from "@/lib/types";

const GOOGLE_MESSAGES: Record<string, string> = {
  google_email_mismatch: "Google linking requires the same email as your UrbanCart account.",
  google_link_failed: "Google could not be linked to this account.",
};

function firstName(fullName: string): string {
  return fullName.trim().split(/\s+/)[0] || "there";
}

function initials(fullName: string): string {
  const parts = fullName.trim().split(/\s+/).filter(Boolean);
  return parts
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("") || "U";
}

function StatusPill({ label, tone }: { label: string; tone: "ok" | "warn" | "muted" }) {
  const styles =
    tone === "ok"
      ? "border-emerald-200 bg-emerald-50 text-emerald-800"
      : tone === "warn"
        ? "border-amber-200 bg-amber-50 text-amber-900"
        : "border-line bg-ivory text-charcoal-soft";
  return <span className={`inline-flex border px-2.5 py-1 text-[11px] tracking-[0.12em] uppercase ${styles}`}>{label}</span>;
}

function AccountDashboard({ user, onUserChange }: { user: User; onUserChange: (user: User | null) => void }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { logout } = useAuth();
  const { wishlist, refreshShop } = useShop();
  const [fullName, setFullName] = useState(user.full_name);
  const [phone, setPhone] = useState(user.phone ?? "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState<string | null>(
    searchParams.get("linked") === "google" ? "Google is now connected to this account." : null,
  );
  const [error, setError] = useState<string | null>(GOOGLE_MESSAGES[searchParams.get("error") ?? ""] ?? null);
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);
  const wishlistCount = wishlist?.item_count ?? 0;

  async function handleProfileSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    setSavingProfile(true);
    try {
      const updated = await updateProfile({ full_name: fullName.trim(), phone: phone.trim() || null });
      onUserChange(updated);
      setMessage("Personal information updated.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to update profile.");
    } finally {
      setSavingProfile(false);
    }
  }

  async function handlePasswordSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    setSavingPassword(true);
    try {
      await changePassword({ current_password: currentPassword, new_password: newPassword });
      await logout();
      router.push("/login");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to change password.");
    } finally {
      setSavingPassword(false);
    }
  }

  async function handleLogout() {
    await logout();
    await refreshShop();
    router.push("/");
  }

  const cards = useMemo(
    () => [
      {
        title: "My Orders",
        description: "Order history will appear here after checkout launches.",
        icon: Package,
        comingSoon: true,
      },
      {
        title: "Personal Information",
        description: "Manage profile details",
        icon: UserRound,
        href: "#personal",
      },
      {
        title: "Saved Addresses",
        description: "Address book arrives with checkout.",
        icon: MapPin,
        comingSoon: true,
      },
      {
        title: "Wishlist",
        description: wishlistCount ? `${wishlistCount} saved piece${wishlistCount === 1 ? "" : "s"}` : "View your saved products",
        icon: Heart,
        href: "/wishlist",
      },
      {
        title: "Login & Security",
        description: "Password, email and Google",
        icon: Shield,
        href: "#security",
      },
    ],
    [wishlistCount],
  );

  return (
    <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-8 px-4 py-12 md:px-8 md:py-16">
      <section className="scroll-mt-28 border border-line bg-white/75 p-6 md:p-8">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-4">
            <div className="flex h-14 w-14 items-center justify-center border border-charcoal font-serif text-xl">
              {initials(user.full_name)}
            </div>
            <div>
              <p className="text-xs tracking-[0.2em] text-stone uppercase">My Account</p>
              <h1 className="mt-1 font-serif text-4xl">Welcome back, {firstName(user.full_name)}</h1>
              <p className="mt-2 text-sm text-charcoal-soft">{user.email}</p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <StatusPill label={user.email_verified ? "Email verified" : "Email unverified"} tone={user.email_verified ? "ok" : "warn"} />
            <StatusPill
              label={user.google_connected ? "Google connected" : "Google not connected"}
              tone={user.google_connected ? "ok" : "muted"}
            />
          </div>
        </div>
      </section>

      <section className="grid gap-4 sm:grid-cols-2">
        {cards.map((card) => {
          const Icon = card.icon;
          const content = (
            <>
              <Icon className="h-5 w-5 text-charcoal" strokeWidth={1.5} />
              <div>
                <h2 className="font-serif text-2xl">{card.title}</h2>
                <p className="mt-1 text-sm text-charcoal-soft">{card.description}</p>
                {card.comingSoon ? <p className="mt-3 text-[11px] tracking-[0.16em] text-stone uppercase">Coming soon</p> : null}
              </div>
            </>
          );
          const className =
            "flex min-h-32 items-start gap-4 border border-line bg-white/70 p-5 text-left transition-colors duration-200";
          if (card.href) {
            return (
              <Link key={card.title} href={card.href} className={`${className} hover:border-charcoal`}>
                {content}
              </Link>
            );
          }
          return (
            <div key={card.title} className={`${className} opacity-80`} aria-disabled="true">
              {content}
            </div>
          );
        })}
        <button
          type="button"
          onClick={() => void handleLogout()}
          className="flex min-h-32 items-start gap-4 border border-line bg-white/70 p-5 text-left transition-colors duration-200 hover:border-charcoal"
        >
          <LogOut className="h-5 w-5 text-charcoal" strokeWidth={1.5} />
          <div>
            <h2 className="font-serif text-2xl">Sign Out</h2>
            <p className="mt-1 text-sm text-charcoal-soft">End this session on this device</p>
          </div>
        </button>
      </section>

      {error ? <Alert>{error}</Alert> : null}
      {message ? <p className="border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">{message}</p> : null}

      <section id="personal" className="scroll-mt-28 border border-line bg-white/75 p-6 md:p-8">
        <h2 className="font-serif text-3xl">Personal Information</h2>
        <p className="mt-2 text-sm text-charcoal-soft">Update the name and phone number used on your UrbanCart account.</p>
        <form className="mt-6 grid gap-4 md:grid-cols-2" onSubmit={(event) => void handleProfileSubmit(event)}>
          <Field label="Full name" value={fullName} onChange={(event) => setFullName(event.target.value)} required />
          <Field label="Phone" value={phone} onChange={(event) => setPhone(event.target.value)} />
          <div className="md:col-span-2">
            <Button type="submit" disabled={savingProfile}>
              {savingProfile ? "Saving…" : "Save changes"}
            </Button>
          </div>
        </form>
      </section>

      <section id="wishlist" className="scroll-mt-28 border border-line bg-white/75 p-6 md:p-8">
        <h2 className="font-serif text-3xl">Wishlist</h2>
        <p className="mt-2 text-sm text-charcoal-soft">
          {wishlistCount
            ? `You have ${wishlistCount} saved piece${wishlistCount === 1 ? "" : "s"}.`
            : "Save pieces with the heart icon, then return here to review them."}
        </p>
        <Link href="/wishlist" className="mt-5 inline-flex border border-charcoal px-4 py-2 text-sm tracking-[0.14em] uppercase transition-colors duration-200 hover:bg-ivory-deep">
          View wishlist
        </Link>
      </section>

      <section id="security" className="grid scroll-mt-28 gap-6 lg:grid-cols-2">
        <div className="border border-line bg-white/75 p-6 md:p-8">
          <h2 className="font-serif text-3xl">Login & Security</h2>
          <dl className="mt-5 space-y-3 text-sm">
            <div className="flex justify-between gap-4 border-b border-line pb-3">
              <dt className="text-charcoal-soft">Email</dt>
              <dd>{user.email}</dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-line pb-3">
              <dt className="text-charcoal-soft">Verification</dt>
              <dd>{user.email_verified ? "Verified" : "Pending"}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-charcoal-soft">Google</dt>
              <dd>{user.google_connected ? "Connected" : "Not connected"}</dd>
            </div>
          </dl>
          <p className="mt-5 text-sm text-charcoal-soft">
            Link Google only after you are signed in. UrbanCart never merges accounts from email alone.
          </p>
          <div className="mt-4">
            {user.google_connected ? (
              <p className="text-sm text-charcoal">This account can sign in with Google.</p>
            ) : (
              <GoogleSignInButton intent="link" />
            )}
          </div>
        </div>

        <div className="border border-line bg-white/75 p-6 md:p-8">
          {user.has_password ? (
            <>
              <h2 className="font-serif text-3xl">Change password</h2>
              <form className="mt-6 flex flex-col gap-4" onSubmit={(event) => void handlePasswordSubmit(event)}>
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
                <Button type="submit" disabled={savingPassword}>
                  {savingPassword ? "Updating…" : "Update password"}
                </Button>
              </form>
            </>
          ) : (
            <>
              <h2 className="font-serif text-3xl">Password</h2>
              <p className="mt-4 text-sm text-charcoal-soft">
                This account uses Google sign-in. Use password recovery if you want to add a password.
              </p>
            </>
          )}
        </div>
      </section>
    </main>
  );
}

function AccountPageInner() {
  const router = useRouter();
  const { user, loading, setUser } = useAuth();

  useEffect(() => {
    if (!loading && !user) {
      router.replace(loginHref("/account"));
    }
    if (!loading && user && !user.email_verified) {
      router.replace("/verify-email?next=/account");
    }
  }, [loading, user, router]);

  if (loading || !user || !user.email_verified) {
    return (
      <main className="mx-auto w-full max-w-5xl px-4 py-16 md:px-8">
        <p className="text-sm text-charcoal-soft">Loading your account…</p>
      </main>
    );
  }

  return <AccountDashboard key={user.id} user={user} onUserChange={setUser} />;
}

export default function AccountPage() {
  return (
    <Suspense
      fallback={
        <main className="mx-auto w-full max-w-5xl px-4 py-16 md:px-8">
          <p className="text-sm text-charcoal-soft">Loading your account…</p>
        </main>
      }
    >
      <AccountPageInner />
    </Suspense>
  );
}
