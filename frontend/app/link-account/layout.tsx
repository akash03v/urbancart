import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Link account",
  description: "Link a Google account to UrbanCart.",
};

export default function LinkAccountLayout({ children }: { children: ReactNode }) {
  return children;
}
