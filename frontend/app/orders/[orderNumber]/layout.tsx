import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Order confirmation",
};

export default function OrderConfirmationLayout({ children }: { children: ReactNode }) {
  return children;
}
