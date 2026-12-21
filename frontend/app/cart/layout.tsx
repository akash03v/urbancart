import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Shopping bag",
};

export default function CartLayout({ children }: { children: ReactNode }) {
  return children;
}
