"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useAuth } from "@/features/auth/AuthProvider";
import { getCart, getWishlist } from "@/lib/shop";
import type { CartResponse, WishlistResponse } from "@/lib/types";

type ShopContextValue = {
  cart: CartResponse | null;
  wishlist: WishlistResponse | null;
  loading: boolean;
  refreshShop: () => Promise<void>;
  setCart: (cart: CartResponse) => void;
  setWishlist: (wishlist: WishlistResponse) => void;
};

const emptyCart: CartResponse = {
  items: [],
  item_count: 0,
  subtotal_paise: 0,
  discount_paise: 0,
  total_paise: 0,
  coupon: null,
  coupon_error: null,
  checkout_available: false,
};

const emptyWishlist: WishlistResponse = {
  items: [],
  item_count: 0,
  product_ids: [],
};

const ShopContext = createContext<ShopContextValue | undefined>(undefined);

export function ShopProvider({ children }: { children: React.ReactNode }) {
  const { user, loading: authLoading } = useAuth();
  const [cart, setCart] = useState<CartResponse | null>(null);
  const [wishlist, setWishlist] = useState<WishlistResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshShop = useCallback(async () => {
    try {
      const [nextCart, nextWishlist] = await Promise.all([getCart(), getWishlist()]);
      setCart(nextCart);
      setWishlist(nextWishlist);
    } catch {
      setCart(emptyCart);
      setWishlist(emptyWishlist);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (authLoading) return;
    let active = true;

    void Promise.all([getCart(), getWishlist()])
      .then(([nextCart, nextWishlist]) => {
        if (!active) return;
        setCart(nextCart);
        setWishlist(nextWishlist);
      })
      .catch(() => {
        if (!active) return;
        setCart(emptyCart);
        setWishlist(emptyWishlist);
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [authLoading, user]);

  const value = useMemo(
    () => ({ cart, wishlist, loading, refreshShop, setCart, setWishlist }),
    [cart, wishlist, loading, refreshShop],
  );

  return <ShopContext.Provider value={value}>{children}</ShopContext.Provider>;
}

export function useShop() {
  const context = useContext(ShopContext);
  if (!context) {
    throw new Error("useShop must be used within ShopProvider");
  }
  return context;
}
