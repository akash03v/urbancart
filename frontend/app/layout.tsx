import type { Metadata } from "next";
import { Suspense } from "react";
import { Cormorant_Garamond, Outfit } from "next/font/google";
import { AppChrome } from "@/components/layout/AppChrome";
import { AuthProvider } from "@/features/auth/AuthProvider";
import { ShopProvider } from "@/features/shop/ShopProvider";
import "./globals.css";

const outfit = Outfit({
  variable: "--font-outfit",
  subsets: ["latin"],
});

const cormorant = Cormorant_Garamond({
  variable: "--font-cormorant",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
});

export const metadata: Metadata = {
  title: {
    default: "UrbanCart — Fashion and lifestyle",
    template: "%s · UrbanCart",
  },
  description:
    "UrbanCart is a fashion and lifestyle store for clothing, footwear, bags and accessories. Browse the catalogue, compare variants and shop considered everyday pieces.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" data-scroll-behavior="smooth" className={`${outfit.variable} ${cormorant.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col bg-ivory text-charcoal">
        <AuthProvider>
          <ShopProvider>
            <Suspense fallback={<div className="flex flex-1 flex-col">{children}</div>}>
              <AppChrome>{children}</AppChrome>
            </Suspense>
          </ShopProvider>
        </AuthProvider>
      </body>
    </html>
  );
}
