import { apiRequest } from "@/lib/api";
import type { CartResponse, CouponPreview, WishlistResponse } from "@/lib/types";

export function getCart() {
  return apiRequest<CartResponse>("/cart");
}

export function addCartItem(variantId: string, quantity: number) {
  return apiRequest<CartResponse>("/cart/items", {
    method: "POST",
    body: { variant_id: variantId, quantity },
  });
}

export function updateCartItem(itemId: string, quantity: number) {
  return apiRequest<CartResponse>(`/cart/items/${itemId}`, {
    method: "PATCH",
    body: { quantity },
  });
}

export function removeCartItem(itemId: string) {
  return apiRequest<CartResponse>(`/cart/items/${itemId}`, { method: "DELETE" });
}

export function applyCartCoupon(code: string) {
  return apiRequest<CartResponse>("/cart/coupon", { method: "POST", body: { code } });
}

export function removeCartCoupon() {
  return apiRequest<CartResponse>("/cart/coupon", { method: "DELETE" });
}

export function validateCoupon(code: string) {
  return apiRequest<CouponPreview>("/coupons/validate", { method: "POST", body: { code } });
}

export function getWishlist() {
  return apiRequest<WishlistResponse>("/wishlist");
}

export function addWishlistItem(productId: string) {
  return apiRequest<WishlistResponse>("/wishlist/items", {
    method: "POST",
    body: { product_id: productId },
  });
}

export function removeWishlistItem(productId: string) {
  return apiRequest<WishlistResponse>(`/wishlist/items/${productId}`, { method: "DELETE" });
}

export function moveWishlistItemToCart(productId: string, variantId: string, quantity = 1) {
  return apiRequest<CartResponse>(`/wishlist/items/${productId}/move-to-cart`, {
    method: "POST",
    body: { variant_id: variantId, quantity },
  });
}
