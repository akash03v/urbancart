import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "My Account",
  description: "Manage your UrbanCart account, wishlist and security settings.",
};

export default function AccountLayout({ children }: { children: ReactNode }) {
  return children;
}
