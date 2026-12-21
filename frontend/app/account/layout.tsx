import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Your account",
  description: "Manage your UrbanCart account.",
};

export default function AccountLayout({ children }: { children: ReactNode }) {
  return children;
}
