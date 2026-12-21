import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Verify email",
  description: "Verify your UrbanCart email address.",
};

export default function VerifyEmailLayout({ children }: { children: ReactNode }) {
  return children;
}
