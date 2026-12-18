"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui";
import { useAuth } from "@/features/auth/AuthProvider";

export function SiteHeader() {
  const { user, loading, logout } = useAuth();
  const router = useRouter();

  async function handleLogout() {
    await logout();
    router.push("/login");
  }

  return (
    <header className="border-b border-zinc-200 bg-white">
      <div className="mx-auto flex w-full max-w-5xl items-center justify-between px-6 py-4">
        <Link href="/" className="text-lg font-semibold tracking-tight text-zinc-900">
          UrbanCart
        </Link>
        <nav className="flex min-h-10 items-center gap-3 text-sm" suppressHydrationWarning>
          {loading ? (
            <span className="text-zinc-500">Checking session…</span>
          ) : user ? (
            <>
              <Link href="/account" className="text-zinc-700 hover:text-zinc-950">
                {user.full_name}
              </Link>
              <Button variant="secondary" type="button" onClick={() => void handleLogout()}>
                Log out
              </Button>
            </>
          ) : (
            <>
              <Link href="/login" className="text-zinc-700 hover:text-zinc-950">
                Log in
              </Link>
              <Link href="/register">
                <Button type="button">Register</Button>
              </Link>
            </>
          )}
        </nav>
      </div>
    </header>
  );
}
