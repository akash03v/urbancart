# UrbanCart — API Specification

This document lists the REST API that the Next.js frontend calls. FastAPI is the only API server. Next.js consumes these endpoints and does not reimplement them. FastAPI publishes the implemented routes at `http://localhost:8000/docs`. Public catalogue routes, cart, wishlist, coupon validation, addresses, checkout, customer orders, admin orders, Razorpay pay/verify/webhook/refund routes, reviews, returns, demo receipts, admin catalogue, inventory, customer, coupon, review moderation, return workflow and analytics routes are implemented.

Day 12 local QA did not add routes or roles. Unsigned local webhook calls currently return `503 WEBHOOK_NOT_CONFIGURED` because `RAZORPAY_WEBHOOK_SECRET` is unset.

Base URL (local):

```text
http://localhost:8000/api/v1
```

Callers:

| Caller | How it uses this API |
|---|---|
| Next.js Server Components | `GET` public catalogue and health endpoints from the Next.js server |
| Next.js Client Components | Login, cart, checkout, account, and admin calls from the browser |
| Razorpay | `POST /payments/webhook/razorpay` directly to FastAPI |

CORS on FastAPI allows the Next.js origin `http://localhost:3000` during local development.

The JSON contract below stays the same if we later add a Next.js rewrite that proxies `/api/v1` to FastAPI. The rewrite would only forward requests. FastAPI would still authenticate, validate, and persist.

---

## 1. Conventions

### 1.1 Format

- Requests and responses are JSON, except product image uploads, which use `multipart/form-data`, and the Razorpay webhook, which is JSON from Razorpay.
- Field names use `snake_case`.
- Times are ISO 8601 UTC strings, for example `2026-12-18T16:30:00Z`.
- IDs are UUID strings.
- Money fields are integers in paise: `price_paise`, `total_paise`.

### 1.2 Authentication header

Browser clients authenticate with HttpOnly cookies and `credentials: "include"`. API clients may also send:

```http
Authorization: Bearer <access_token>
```

Mutating requests must include:

```http
X-CSRF-Token: <csrf_token>
```

Public routes: health, register, login, refresh, CSRF, auth providers, Google start/callback, forgot/reset password, catalogue reads, product reviews reads, and the Razorpay webhook.

### 1.3 Pagination

List endpoints accept:

| Query | Default | Max |
|---|---|---|
| `page` | 1 | — |
| `page_size` | 20 | 100 |

List response shape:

```json
{
  "items": [],
  "page": 1,
  "page_size": 20,
  "total": 0
}
```

### 1.4 Errors

See [ARCHITECTURE.md](./ARCHITECTURE.md) section 10. Clients should read `error.code` and `error.message`.

### 1.5 Idempotency

- Payment verification may be called twice with the same Razorpay ids. The second call returns the already-paid order.
- The Razorpay webhook is safe to receive twice.

---

## 2. Health

### `GET /health`

Public. Returns `{ "status": "ok" }`.

### `GET /health/ready`

Public. Returns `200` if PostgreSQL is reachable, otherwise `503`.

---

## 3. Auth

### `POST /auth/register`

Public.

Request:

```json
{
  "email": "asha@example.com",
  "password": "correct horse battery",
  "full_name": "Asha Mehta"
}
```

Validation:

- email format, unique
- password length 8–72
- full_name length 2–120

Response `201`:

```json
{
  "user": {
    "id": "…",
    "email": "asha@example.com",
    "full_name": "Asha Mehta",
    "role": "customer",
    "email_verified": false,
    "has_password": true,
    "google_connected": false
  },
  "expires_in": 900
}
```

FastAPI sets HttpOnly cookies for the access and refresh tokens, plus a readable CSRF cookie. Tokens are not returned in the JSON body and must not be stored in `localStorage` or `sessionStorage`.

Public registration always creates a `customer`. The request cannot set `role` to `admin`. New password accounts start unverified. FastAPI emails a six-digit OTP through Brevo. If Brevo is not configured, registration returns `503 EMAIL_DELIVERY_NOT_CONFIGURED` and does not pretend the email was sent.

Cart and wishlist creation will be added with those modules.

Errors: `409 EMAIL_ALREADY_REGISTERED`, `422` validation, `403 CSRF_FAILED`, `429 RATE_LIMITED`, `503 EMAIL_DELIVERY_NOT_CONFIGURED`.

### `GET /auth/csrf`

Public. Returns `{ "csrf_token": "…" }` and sets the `urbancart_csrf` cookie. The frontend sends this value in the `X-CSRF-Token` header on mutating requests.

### `POST /auth/login`

Public. Requires a valid CSRF header.

Request: `{ "email", "password" }`

Response `200`: same shape as register. Sets auth cookies.

Errors: `401 INVALID_CREDENTIALS` (same message whether the email is unknown or the password is wrong). `403 ACCOUNT_DISABLED` if `is_active` is false. `403 CSRF_FAILED`. `429 RATE_LIMITED`.

### `POST /auth/refresh`

Requires the HttpOnly refresh cookie and a valid CSRF header.

Response `200`: same shape as register. Rotates the refresh token and issues a new access cookie.

Errors: `401 INVALID_REFRESH_TOKEN`. `403 CSRF_FAILED`.

### `POST /auth/logout`

Requires a valid CSRF header. Revokes the current refresh token and clears auth cookies. Response `204`.

### `GET /auth/me`

Authenticated by the HttpOnly access cookie, or by `Authorization: Bearer` for API clients.

Returns the current user profile summary. Never returns `password_hash`. Includes `email_verified` and `has_password`.

### `GET /auth/providers`

Public. Returns `{ "google": true|false, "email_delivery": true|false }` so the UI can show whether Google sign-in and email delivery are configured.

### `POST /auth/email/verify`

Authenticated. Body: `{ "code": "123456" }`. The OTP is single-use, expires after five minutes, and is stored as a keyed hash. Response `200` with the updated user.

Errors: `400 OTP_INVALID`, `400 OTP_EXPIRED`, `429 OTP_ATTEMPTS_EXCEEDED`.

### `POST /auth/email/resend`

Authenticated. Sends a new OTP if the email is still unverified. Response `200`.

Errors: `429 OTP_RESEND_COOLDOWN`, `503 EMAIL_DELIVERY_NOT_CONFIGURED`.

### `POST /auth/password/forgot`

Public. Body: `{ "email" }`. Always returns the same `200` message when email delivery is configured, whether or not the account exists.

Errors: `503 EMAIL_DELIVERY_NOT_CONFIGURED`, `429 RATE_LIMITED`.

### `POST /auth/password/reset`

Public. Body: `{ "token", "new_password" }`. The token is hashed, expiring and single-use. Success revokes all refresh tokens and clears auth cookies. Response `204`.

Errors: `400 INVALID_RESET_TOKEN`, `429 RATE_LIMITED`.

### `GET /auth/google/start`

Public browser redirect. Creates `state`, `nonce` and PKCE values, then redirects to Google. Query `intent=link` requires a logged-in user. An optional `next` query may carry a safe internal return path; open redirects are rejected.

If Google credentials are missing, redirects to `/login?error=google_not_configured`.

### `GET /auth/google/callback`

Public. Validates `state`, exchanges the code, and validates the Google ID token signature, issuer, audience and nonce. Users are identified by the Google subject ID.

If the Google email already belongs to an UrbanCart account that is not linked, FastAPI does **not** sign the user in. It redirects to `/link-account` and requires an explicit password login plus confirmation.

Successful customer Google sign-in redirects to the homepage unless a safe `next` path was stored. Administrators still redirect to `/admin`. Unverified emails still go to `/verify-email`.

### `POST /auth/google/link`

Authenticated. Completes linking after the user confirms. The signed-in account email must match the pending Google email.

---

## 4. Profile and addresses

### `GET /users/me`

Authenticated. Full profile: email, name, phone, role, `email_verified`, `has_password`, `google_connected`.

### `PATCH /users/me`

Authenticated.

Allowed fields: `full_name`, `phone`. Email and role cannot be changed here. Requires a verified email.

### `POST /users/me/password`

Authenticated.

Request: `{ "current_password", "new_password" }`

On success, revoke all refresh tokens. Response `204`. Requires a verified email. Google-only accounts without a password receive `400 PASSWORD_NOT_SET`.

### `GET /users/me/addresses`

Authenticated. Returns the current user’s addresses.

### `POST /users/me/addresses`

Authenticated. Creates an address. If it is the first address, it becomes default.

### `PATCH /users/me/addresses/{address_id}`

Authenticated. Owner only. Missing or foreign id → `404`.

### `DELETE /users/me/addresses/{address_id}`

Authenticated. Owner only. Response `204`.

### `POST /users/me/addresses/{address_id}/default`

Authenticated. Marks this address as default and clears the previous default.

PIN code validation: 6 digits for `country = IN`.

---

## 5. Catalogue (public)

### `GET /categories`

Public. Returns active categories as a tree (parents with children).

### `GET /catalog/filters`

Public. Returns distinct active variant sizes and colours, plus the lowest and highest active variant prices in paise. Optional `category` limits the vocabulary to that category tree. Sizes are also grouped by sizing system: `clothing`, `waist`, `footwear`, `belt` and `one_size`. The storefront uses the size vocabulary for listing filters. Colour values remain in the API for a later expansion; the current storefront does not show colour filters.

### `GET /products`

Public. Query parameters:

| Query | Meaning |
|---|---|
| `q` | Search name, brand or description |
| `category` | Category slug. A parent slug includes its subcategories |
| `size` | Variant size |
| `size_system` | Sizing system for the selected size: `clothing`, `waist`, `footwear`, `belt` or `one_size` |
| `color` / `colour` | Variant colour. Supported by the API; unused by the current storefront. |
| `min_price_paise` | Lowest variant price ≥ this |
| `max_price_paise` | Lowest variant price ≤ this |
| `in_stock` | `true` to hide products whose active variants all have stock 0 |
| `featured` | `true` for featured products |
| `new_arrival` | `true` for new arrivals |
| `sort` | `newest`, `price_asc`, `price_desc`, `name_asc` |
| `page`, `page_size` | Pagination |

Response item (list card):

```json
{
  "id": "…",
  "name": "Urban Cotton T-Shirt",
  "slug": "urban-cotton-t-shirt",
  "brand": "UrbanCart",
  "primary_image_url": "https://…",
  "min_price_paise": 49900,
  "compare_at_price_paise": 69900,
  "regular_price_paise": 69900,
  "discounted_price_paise": 49900,
  "in_stock": true,
  "is_featured": true,
  "is_new_arrival": false
}
```

Only `status = active` products with at least one active variant appear.

### `GET /products/{slug}`

Public. Full product:

- description, category, style, images
- images include optional `color` and `view_kind` (`front`, `detail`, `angle`, `worn`)
- active variants with `sku`, `color`, `color_hex`, `size`, `price_paise`, `compare_at_price_paise`, `regular_price_paise`, `discounted_price_paise`, `stock_quantity`
- featured and new-arrival flags
- `average_rating`, `rating_count` and `rating_distribution` from visible reviews only

Draft, archived or missing slug → `404`.

### `GET /products/{slug}/related`

Public. Returns 4–8 related active products. Ranking prefers the same category, then the same parent category, brand, style and nearby price. The current product is excluded. If the category is small, the API fills the list from the wider catalogue.

### `GET /products/{slug}/reviews`

Public. Paginated visible reviews. Query: `sort` = `newest`, `oldest`, `highest` or `lowest`. Response includes `average_rating`, `rating_count` and `distribution`.

---

## 6. Cart

Cart routes work for guests and signed-in shoppers. Guests are identified by the HttpOnly `urbancart_guest` cookie. After login, FastAPI merges the guest bag into the account bag and clears the guest cookie. Prices, stock and discounts are always recalculated by FastAPI. Adding an item does not reduce stock.

### `GET /cart`

Returns lines with current price, stock, and computed totals.

```json
{
  "items": [
    {
      "id": "…",
      "variant_id": "…",
      "product_name": "Urban Cotton T-Shirt",
      "product_slug": "urban-cotton-t-shirt",
      "variant_label": "Black / M",
      "sku": "UC-TS-BLK-M",
      "unit_price_paise": 49900,
      "quantity": 2,
      "line_total_paise": 99800,
      "stock_quantity": 5,
      "image_url": "https://…"
    }
  ],
  "subtotal_paise": 99800,
  "item_count": 2,
  "discount_paise": 0,
  "total_paise": 99800,
  "coupon": null,
  "coupon_error": null,
  "checkout_available": true
}
```

If a variant became inactive, the line is returned with `available: false` so the UI can ask the customer to remove it.

### `POST /cart/items`

Request: `{ "variant_id", "quantity" }`

Rules:

- variant exists and is active
- product is active
- quantity ≥ 1
- resulting quantity ≤ current stock

If the variant is already in the cart, quantities are added.

Response `200`: full cart.

Errors: `404 VARIANT_NOT_FOUND`, `400 INSUFFICIENT_STOCK`, `400 VARIANT_UNAVAILABLE`.

### `PATCH /cart/items/{item_id}`

Request: `{ "quantity" }` with quantity ≥ 1.

### `DELETE /cart/items/{item_id}`

Removes one line. Response: full cart.

### `DELETE /cart`

Clears all lines. Response: empty cart.

### `POST /cart/coupon`

Request: `{ "code" }`

Applies a coupon to the current bag after FastAPI validates the code against the current subtotal. Response: full cart.

### `DELETE /cart/coupon`

Removes the applied coupon. Response: full cart.

---

## 7. Wishlist

Wishlist routes work for guests and signed-in shoppers, using the same guest cookie as the cart. Duplicate products are ignored and the existing list is returned.

### `GET /wishlist`

Returns saved products with current min price, image, and stock flag.

### `POST /wishlist/items`

Request: `{ "product_id" }`

Duplicate → `409 ALREADY_IN_WISHLIST` or a quiet `200` with the same list. Version 1 will return `200` and keep the list unchanged, which is kinder in a UI.

### `DELETE /wishlist/items/{product_id}`

Removes the product. Response `200` with the updated list.

### `POST /wishlist/items/{product_id}/move-to-cart`

Request: `{ "variant_id", "quantity" }`

Adds the chosen variant to the cart and removes the product from the wishlist, in one transaction.

---

## 8. Coupons (customer)

### `POST /coupons/validate`

Guests and signed-in shoppers. FastAPI reads the current bag.

Request:

```json
{
  "code": "WELCOME10"
}
```

The backend reads the current cart, checks coupon rules, and returns a preview. It does **not** increment `times_used`.

Response `200`:

```json
{
  "code": "WELCOME10",
  "discount_paise": 9980,
  "subtotal_paise": 99800,
  "total_paise": 89820,
  "description": "Welcome offer"
}
```

Errors: `400 COUPON_INVALID`, `400 COUPON_EXPIRED`, `400 COUPON_MIN_ORDER`, `400 COUPON_USAGE_LIMIT`, `400 CART_EMPTY`.

The message can stay generic (`COUPON_INVALID`) for unknown codes.

---

## 9. Checkout and orders (customer)

### `GET /checkout/preview`

Verified customer. Recalculates the current bag, coupon, shipping and saved addresses. FastAPI is the authority for every money field.

### `POST /checkout`

Verified customer. Send `Idempotency-Key` to prevent duplicate orders from repeated submissions.

Request:

```json
{
  "address_id": "…",
  "coupon_code": "WELCOME10",
  "notes": "Leave at the door",
  "expected_total_paise": 209800,
  "payment_method": "razorpay"
}
```

`coupon_code`, `notes` and `expected_total_paise` are optional. `payment_method` is `razorpay` or `cod` and defaults to `razorpay`. Client-sent prices and totals are ignored except as a stale-total check.

Backend behaviour:

1. Revalidates cart, prices, available stock, address and coupon
2. Reserves inventory and coupon usage
3. Creates the order with item and address snapshots and stores `payment_method`
4. Clears the cart
5. Online Payment returns a `pending_payment` order. Razorpay order creation happens later on Pay Now, using the stored backend total.
6. Cash on Delivery confirms the order immediately, consumes stock and redeems the coupon exactly once, and leaves `payment_status` as `pending` until an admin records collection after delivery. COD checkout does not create a Razorpay order.

If `expected_total_paise` does not match the backend total, the API returns `409 PRICE_CHANGED`.

### `POST /dev/orders/{order_number}/confirm-payment`

Development only. The order owner can complete a clearly marked test payment. Production returns `404`. Administrators cannot use this route to fake a customer payment, and admin fulfilment updates cannot change `payment_status`.

### `POST /orders/{order_number}/pay`

Verified owner. Creates or reuses a Razorpay order for the backend `total_paise` in INR. Returns the public key id, Razorpay order id, amount, currency and customer prefill. Missing credentials → `503 PAYMENTS_NOT_CONFIGURED`. Live keys are refused while `RAZORPAY_MODE=test`.

### `POST /payments/verify`

Authenticated. Owner of the order only.

Request:

```json
{
  "order_number": "UC-2026-000123",
  "razorpay_order_id": "order_…",
  "razorpay_payment_id": "pay_…",
  "razorpay_signature": "…"
}
```

Backend verifies the signature with the Razorpay order id stored in PostgreSQL, fetches the payment from Razorpay, checks amount, currency and order id, captures if needed, then in one transaction:

- marks payment `captured`
- marks order `paid` / `confirmed` and sets `placed_at`
- writes a status event
- consumes the reservation and decreases variant stock
- records coupon redemption and increments `times_used`

Already captured returns `200` with the paid order (idempotent). Tampered signatures, amount mismatches and foreign Razorpay order ids are rejected. If a captured payment arrives after reservation expiry, FastAPI re-reserves stock when it is still available. If stock is gone, the payment is recorded and refunded instead of overselling.

### `POST /payments/failure`

Verified owner. Records a failed attempt and leaves the order payable while the reservation is valid.

### `POST /orders/{order_number}/retry-payment`

Verified owner. Same behaviour as `/pay`.

### `POST /orders/{order_number}/reconcile-payment`

Verified owner. Fetches Razorpay payments for the stored order id and confirms a missed capture.

### `POST /payments/webhook/razorpay`

Public, CSRF-exempt, but must pass Razorpay webhook signature verification against the raw request body and `RAZORPAY_WEBHOOK_SECRET`.

Handles `payment.authorized`, `payment.captured`, `payment.failed`, `order.paid` and refund events. Deduplicates `X-Razorpay-Event-Id`. Always returns `200` after a valid, already-processed event so Razorpay does not retry forever. Invalid signature → `400`.

### `GET /orders`

Authenticated. Current user’s orders, newest first. Paginated.

### `GET /orders/{order_number}`

Authenticated. Owner only. Includes items, totals, shipping snapshot, payment status, and status events.

### `POST /orders/{order_number}/cancel`

Verified owner only. Allowed while status is `pending_payment`, `confirmed` or `processing`.

Request:

```json
{
  "reason": "changed_mind",
  "comments": "Optional note"
}
```

`reason` is required and must be `changed_mind`, `ordered_by_mistake`, `found_better_price`, `delivery_too_slow` or `other`. Comments are required when the reason is `other`. Optional `Idempotency-Key` is accepted.

Unpaid online cancellation releases the reservation and does not create a refund. Eligible Cash on Delivery cancellation restores consumed stock and coupon usage and does not create a refund. Paid Razorpay cancellation requests the remaining refundable amount, fetches the refund from Razorpay, and stores `cancellation_reason`, `cancellation_comments` and `cancelled_at`. The order is not cancelled if Razorpay cannot create the refund. Refund labels are `Refund Initiated`, `Processing`, `Refunded` or `Failed` from verified provider status. A refund is never marked completed from an unverified create response. Already cancelled orders return the current order. Shipped or delivered orders return `400 ORDER_NOT_CANCELLABLE`. Another customer receives `404`.

### `POST /admin/orders/{order_number}/cod-collection`

Admin only. Records Cash on Delivery collection after the order is `delivered`. This is separate from Razorpay verification. Uncollected COD orders stay unpaid and are excluded from paid revenue. A repeated request on an already collected order returns the current order.

### `POST /admin/orders/{order_number}/refunds`

Admin only. Full or partial refund in paise. Validates the refundable remainder, supports `Idempotency-Key`, and records an audit event. Full refunds of unshipped orders cancel the order and restore stock.

### `POST /admin/payments/reconcile`

Admin only. Reconciles pending orders against Razorpay.

---

## 10. Reviews, returns and receipts (customer)

### `POST /products/{slug}/reviews`

Verified customer.

Request: `{ "order_id", "rating", "title", "body" }`

Rules: rating 1–5, delivered order owned by the customer, product was in that order, one review per customer and product. UrbanCart does not create reviews.

Response `201`. Before delivery → `400 REVIEW_NOT_ELIGIBLE`. Duplicate → `409 REVIEW_EXISTS`.

### `GET /users/me/reviews`

Verified customer. Returns the signed-in customer's reviews.

### `PATCH /reviews/{review_id}`

Verified customer. Author only. Can edit rating, title, body. Another customer receives `404`.

### `DELETE /reviews/{review_id}`

Verified customer. Author only. Response `204`.

### `POST /returns`

Verified customer. Request a return for a delivered order inside the configured window.

Request: `{ "order_number", "reason", "comments", "items": [{ "order_item_id", "quantity" }] }`

`reason` is `changed_mind`, `wrong_size`, `damaged`, `not_as_described` or `other`. Comments are required when the reason is `other`. Remaining quantity excludes rejected returns. Duplicate quantities return `400`.

### `GET /returns`

Verified customer. Paginated return history for the signed-in customer.

### `GET /returns/{request_id}`

Verified customer. Owner only. Another customer receives `404`.

### `GET /orders/{order_number}/receipt`

Verified owner only. Returns a PDF labelled `DEMO / TEST RECEIPT`. The receipt includes order number, date, items, quantities, discount, shipping, total and payment method. It does not invent GST registration or merchant tax details. Another customer or an unauthenticated caller cannot download it.

---

## 11. Admin API

All routes below require a verified `admin` session. Prefix: `/admin`. Unauthenticated requests receive `401`. Customer accounts receive `403`.

### 11.1 Session and dashboard

#### `GET /admin/session`

Returns the signed-in administrator.

#### `GET /admin/dashboard`

Returns live catalogue, inventory and customer counts:

- `total_products`, `active_products`, `draft_products`, `archived_products`
- `total_categories`, `active_categories`
- `in_stock_products`, `out_of_stock_products`, `low_stock_products`
- `low_stock_threshold` from store settings (default `5`)
- `registered_customers`, `verified_customers`, `unverified_customers` — customer accounts only; administrators are excluded
- `published_stock_units`, `draft_stock_units`, `archived_stock_units`
- `low_stock_alerts` — published sizes at or below the threshold
- `recent_movements` — latest inventory adjustments

`low_stock_products` counts products with at least one active size whose stock is less than or equal to the threshold, including zero. Published stock can appear on the storefront. Draft stock cannot.

Dashboard also returns live order counts, pending payment totals, real paid-order counts and paid revenue excluding test orders and uncollected Cash on Delivery, and separate development test-order revenue.

#### `GET /admin/analytics`

Admin only. Query: `start`, `end`, `granularity` = `day`, `week` or `month`. Returns order counts, paid revenue, cancelled orders, processed refunds, customers, low-stock products, test revenue, uncollected Cash on Delivery, a time series, best-selling products and category sales from PostgreSQL. Unauthenticated → `401`. Customer → `403`.

### 11.2 Categories

| Method | Path | Action |
|---|---|---|
| `GET` | `/admin/categories` | List all, including inactive |
| `POST` | `/admin/categories` | Create a category or subcategory |
| `PATCH` | `/admin/categories/{id}` | Update name, slug, parent, status, and size system |
| `DELETE` | `/admin/categories/{id}` | Hard delete only if the category has no products and no children |

Circular parent references are rejected with `400 CIRCULAR_CATEGORY`. Deleting a category that still has products or subcategories returns `409 CATEGORY_IN_USE`. Hide the category with `is_active=false` instead.

### 11.3 Products and variants

| Method | Path | Action |
|---|---|---|
| `GET` | `/admin/products` | Paginated list. Query: `q`, `category_id`, `status`, `page`, `page_size` |
| `POST` | `/admin/products` | Create a product with colour, prices, and size variants |
| `GET` | `/admin/products/{id}` | Detail, including inactive variants and images |
| `PATCH` | `/admin/products/{id}` | Update product fields, prices, and size variants |
| `POST` | `/admin/products/{id}/archive` | Archive a product. It disappears from the public catalogue |
| `POST` | `/admin/products/{id}/restore` | Restore an archived product as a draft |
| `POST` | `/admin/products/{id}/images` | Multipart upload: `file`, `alt_text`, optional `view_kind` |
| `PATCH` | `/admin/products/{id}/images/{image_id}` | Update alt text, primary flag, or view |
| `POST` | `/admin/products/{id}/images/{image_id}/replace` | Multipart replacement upload |
| `PATCH` | `/admin/products/{id}/images/order` | Body: `{ "image_ids": ["..."] }` |
| `DELETE` | `/admin/products/{id}/images/{image_id}` | Remove an image |

Products are archived rather than permanently deleted.

Create and update bodies use paise:

- `regular_price_paise` required, greater than 0
- `sale_price_paise` optional and must be lower than the regular price
- one fixed `color` and optional `color_hex`
- `variants`: `{ size, sku, stock_quantity }`
- `status`: `draft` or `active`

SKUs are unique. Duplicate SKUs return `409 SKU_TAKEN`. Invalid sale prices return `400 INVALID_PRICE`.

Uploaded images are stored outside application code and served from `/media/{filename}`. Allowed types are JPEG, PNG, and WebP. The API checks the declared type, magic bytes, and decoded image content. The default size limit is 5 MB.

### 11.4 Inventory

| Method | Path | Action |
|---|---|---|
| `GET` | `/admin/inventory` | Paginated SKU rows. Query: `q`, `status`, `stock_status`, `low_stock`, `page`, `page_size` |
| `GET` | `/admin/inventory/summary` | Variant counts and published vs draft stock units |
| `GET` | `/admin/inventory/movements` | Paginated movement history. Optional `variant_id` |
| `POST` | `/admin/inventory/variants/{id}/adjust` | Body: `{ "stock_quantity", "reason", "note" }` |
| `PATCH` | `/admin/inventory/settings` | Body: `{ "low_stock_threshold" }` |

Each inventory row includes product name, thumbnail, SKU, size, stock, product status, and `stock_status` of `in_stock`, `low_stock` or `out_of_stock`.

- `in_stock`: quantity greater than 0
- `low_stock`: quantity greater than 0 and less than or equal to the threshold
- `out_of_stock`: quantity 0

Adjustment reasons are `restock`, `damaged` and `correction`. Restock must increase quantity. Damaged stock must decrease quantity. Negative stock returns `400` or `422`. Unchanged quantity returns `400 STOCK_UNCHANGED`.

Stock changes lock the variant row with `SELECT FOR UPDATE`, write an `inventory_movements` record, and update the same SKU quantity used by the storefront. Product-editor stock changes are recorded as `correction`.

The inventory service can later deduct stock inside an order transaction. This milestone does not create orders or deduct stock for orders that do not exist.

### 11.5 Orders

| Method | Path | Action |
|---|---|---|
| `GET` | `/admin/orders` | Search, filter by status/payment/fulfilment/test flag, sort and paginate |
| `GET` | `/admin/orders/{order_number}` | Full detail |
| `PATCH` | `/admin/orders/{order_number}/fulfillment` | Body: `{ "fulfillment_status", "courier_name", "tracking_number", "note" }` |
| `GET` | `/admin/store/settings` | Shipping fee, free-shipping threshold, reservation window, returns enabled and return window days |
| `PATCH` | `/admin/store/settings` | Update shipping, reservation, returns enabled and return window days |

Illegal transition → `400 INVALID_STATUS_TRANSITION`.

### 11.6 Customers

| Method | Path | Action |
|---|---|---|
| `GET` | `/admin/customers` | Paginated customer list. Query: `q`, `email_verified`, `is_active`, `sort`, `page`, `page_size` |
| `GET` | `/admin/customers/{id}` | Customer profile for store management |

List and detail responses include name, email, registration date, email verification, account status, and authentication providers (`password` and/or `google`). Detail also includes phone when present.

Administrator accounts are excluded. Password hashes, OAuth subjects, OTP codes, reset tokens and session credentials are never returned. Order counts and spending totals are omitted until the order module exists.

`PATCH /admin/customers/{id}` to disable an account is planned for a later milestone and is not implemented. Password changes, role promotion and permanent deletion are not available.

### 11.7 Coupons

| Method | Path | Action |
|---|---|---|
| `GET` | `/admin/coupons` | Paginated list. Query: `q`, `is_active`, `page`, `page_size` |
| `POST` | `/admin/coupons` | Create |
| `GET` | `/admin/coupons/{id}` | Detail |
| `PATCH` | `/admin/coupons/{id}` | Update or set `is_active` |

Coupon create validation follows the table rules in [DATABASE_DESIGN.md](./DATABASE_DESIGN.md).

### 11.8 Reviews moderation

#### `GET /admin/reviews`

Admin only. Paginated reviews, including hidden ones.

#### `PATCH /admin/reviews/{id}`

Body: `{ "is_visible": false }` to hide, or `{ "is_visible": true }` to restore. Customers receive `403`.

### 11.9 Returns

| Method | Path | Action |
|---|---|---|
| `GET` | `/admin/returns` | Paginated return requests |
| `GET` | `/admin/returns/{id}` | Return detail with audit events |
| `POST` | `/admin/returns/{id}` | Body: `{ "action", "note" }` where action is `approve`, `reject`, `inspect` or `complete` |

Complete restores inventory once. Collected Cash on Delivery refunds stay local and never call Razorpay. Online returns create a Razorpay refund and wait for verified processed status. A repeated complete on an already completed return returns the current record.

---

## 12. Status code cheat sheet

| Code | Typical use |
|---|---|
| 200 | Successful read or update |
| 201 | Created |
| 204 | Successful delete / logout with no body |
| 400 | Business rule |
| 401 | Not logged in / bad credentials |
| 403 | Wrong role |
| 404 | Not found or not owned |
| 409 | Duplicate |
| 422 | Invalid JSON fields |
| 502 | Razorpay unreachable |
| 503 | Database not ready |

---

## 13. Example error codes

| Code | Meaning |
|---|---|
| `INVALID_CREDENTIALS` | Login failed |
| `EMAIL_ALREADY_REGISTERED` | Register conflict |
| `EMAIL_NOT_VERIFIED` | Sensitive action before email verification |
| `EMAIL_DELIVERY_NOT_CONFIGURED` | Brevo credentials missing |
| `GOOGLE_OAUTH_NOT_CONFIGURED` | Google OAuth credentials missing |
| `OTP_INVALID` | Wrong or reused verification code |
| `INVALID_RESET_TOKEN` | Password reset token invalid or expired |
| `VARIANT_NOT_FOUND` | Unknown variant |
| `INSUFFICIENT_STOCK` | Quantity too high |
| `CART_EMPTY` | Checkout with no items |
| `COUPON_INVALID` | Unknown or inactive coupon |
| `COUPON_EXPIRED` | Outside date window |
| `COUPON_MIN_ORDER` | Subtotal too low |
| `PAYMENT_SIGNATURE_INVALID` | Razorpay signature mismatch |
| `INVALID_STATUS_TRANSITION` | Admin jumped to an illegal order status |
| `FORBIDDEN` | Authenticated but not allowed |
| `NOT_FOUND` | Generic missing resource |
| `INVALID_PRICE` | Sale price is not lower than the regular price |
| `SKU_TAKEN` | SKU already used by another variant |
| `SLUG_TAKEN` | Category or product slug already used |
| `CIRCULAR_CATEGORY` | Category parent would create a loop |
| `CATEGORY_IN_USE` | Category still has products or subcategories |
| `INVALID_IMAGE` | Upload failed type, content, or size checks |
| `REVIEW_NOT_ELIGIBLE` | Review attempted before delivery or for a product not in the order |
| `REVIEW_EXISTS` | Customer already reviewed that product |
| `RETURN_NOT_ELIGIBLE` | Return attempted before delivery |
| `RETURN_WINDOW_CLOSED` | Return window expired |
| `RETURNS_DISABLED` | Store returns are turned off |
| `RETURN_REFUND_PENDING` | Return cannot complete until the refund is verified |

---

## 14. What the frontend must never send as trusted data

FastAPI **recalculates** these values. Next.js may display them, but checkout ignores client-sent totals:

- unit prices
- discounts
- shipping
- order total
- payment amount

Next.js **does** send: address id, coupon code, variant ids, quantities, and Razorpay callback ids plus signature.

Next.js TypeScript types describe this JSON. FastAPI Pydantic schemas remain the validation authority.

---

## 15. OpenAPI

When the backend exists, FastAPI will generate OpenAPI 3 from the Pydantic schemas. This markdown file is the human contract. If code and this document disagree, we update both in the same phase so they stay aligned.

Next.js does not publish a second shop API in version 1.
