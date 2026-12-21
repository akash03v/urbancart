import assert from "node:assert/strict";
import test from "node:test";
import { loginHref, postLoginPath, safeInternalPath } from "./safeRedirect.ts";

test("accepts internal return paths", () => {
  assert.equal(safeInternalPath("/account"), "/account");
  assert.equal(safeInternalPath("/cart?coupon=WELCOME10"), "/cart?coupon=WELCOME10");
});

test("rejects open redirects and auth loops", () => {
  assert.equal(safeInternalPath("https://evil.example"), "/");
  assert.equal(safeInternalPath("//evil.example"), "/");
  assert.equal(safeInternalPath("/\\evil.example"), "/");
  assert.equal(safeInternalPath("/login"), "/");
});

test("sends customers home by default and preserves a safe return URL", () => {
  const customer = { role: "customer" as const, email_verified: true };
  assert.equal(postLoginPath(customer), "/");
  assert.equal(postLoginPath(customer, "/account"), "/account");
  assert.equal(postLoginPath(customer, "https://evil.example"), "/");
  assert.equal(postLoginPath(customer, "/admin"), "/");
});

test("sends administrators to admin and unverified users to verification", () => {
  assert.equal(postLoginPath({ role: "admin", email_verified: true }, "/account"), "/admin");
  assert.equal(postLoginPath({ role: "admin", email_verified: true }, "/admin/products"), "/admin/products");
  assert.equal(postLoginPath({ role: "customer", email_verified: false }, "/account"), "/verify-email?next=%2Faccount");
  assert.equal(loginHref("/account"), "/login?next=%2Faccount");
});
