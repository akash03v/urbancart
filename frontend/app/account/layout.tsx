import type { Metadata } from "next";
import { Suspense, type ReactNode } from "react";
import { AccountShell } from "@/components/account/AccountShell";

export const metadata: Metadata = {
  title: "My Account",
  description: "Manage your UrbanCart account, orders, addresses and security settings.",
};

export default function AccountLayout({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={<div className="page-shell py-12 text-sm text-charcoal-soft">Loading account…</div>}>
      <AccountShell>{children}</AccountShell>
    </Suspense>
  );
}
