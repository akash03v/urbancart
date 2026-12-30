# UrbanCart — Architecture

This document explains how the pieces of UrbanCart work together. Read [PROJECT_PLAN.md](./PROJECT_PLAN.md) first if you have not already.

---

## 1. Big picture

```text
┌─────────────────────┐         HTTPS / local HTTP          ┌──────────────────────────┐
│  Browser            │ ─────────────────────────────────► │  Next.js frontend        │
│  Customer or Admin  │ ◄───────────────────────────────── │  App Router :3000        │
└─────────────────────┘         HTML pages                 └────────────┬─────────────┘
                                                                        │ REST + JWT
                                                                        ▼
                                                            ┌──────────────────────────┐
                                                            │  FastAPI backend         │
                                                            │  :8000                   │
                                                            │  modular monolith        │
                                                            └────────────┬─────────────┘
                                                                         │ SQLAlchemy
                                                                         ▼
                                                            ┌──────────────────────────┐
                                                            │  PostgreSQL 17           │
                                                            └──────────────────────────┘

                                                            ┌──────────────────────────┐
                                                            │  Razorpay Test API       │
                                                            │  FastAPI holds secrets.  │
                                                            │  Browser loads checkout  │
                                                            │  widget with public key. │
                                                            └──────────────────────────┘
```

Rules that follow from this picture:

1. The browser talks to **Next.js** for pages.
2. Next.js and the browser talk to **FastAPI** for data. Next.js consumes FastAPI REST APIs.
3. FastAPI talks to **PostgreSQL** and to **Razorpay’s server API**.
4. Secrets stay on the FastAPI backend. The frontend receives only public values, such as the Razorpay test key id.
5. All business logic, authentication, payments, and database operations remain in FastAPI.

Simple explanation:

- **Next.js** is the shop window. It draws pages and sends HTTP requests.
- **FastAPI** is the shop office. It decides prices, stock, login, and payment success.
- **PostgreSQL** is the filing cabinet. Only FastAPI opens it.

---

## 2. Repository layout

One Git repository. Two applications. Shared documentation.

```text
urbancart/
  .gitignore
  README.md
  docs/
    PROJECT_PLAN.md
    ARCHITECTURE.md
    DATABASE_DESIGN.md
    API_SPECIFICATION.md
    ROADMAP.md
  backend/
    .env.example
    alembic.ini
    alembic/
    pyproject.toml          (or requirements.txt)
    app/
      main.py
      core/                 config, database session, security helpers
      api/                  versioned routers, mounted in main.py
      modules/
        auth/
        users/
        catalog/
        cart/
        wishlist/
        coupons/
        addresses/
        inventory/
        orders/
        payments/
        reviews/
        returns/
        notifications/
        media/
        analytics/
        admin/
      common/               errors, pagination, money helpers
    tests/
  frontend/
    .env.example
    package.json
    next.config.ts
    tsconfig.json
    app/
      layout.tsx
      page.tsx              home
      shop/
      login/
      register/
      cart/
      wishlist/
      checkout/
      orders/
      account/
      admin/
    components/             shared UI
    features/               auth, catalog, cart, checkout, orders, admin
    lib/
      api.ts                fetch helpers for FastAPI
      money.ts              paise display helper
      types.ts              TypeScript types matching API JSON
    tests/
```

Why this layout:

- A new feature has one backend folder and one frontend folder with the same name.
- `core/` holds things every backend module needs: settings, database, hashing, JWT.
- `common/` holds shared backend rules: error format, page size limits, paise helpers.
- Next.js `app/` folders become URLs. `app/shop/[slug]/page.tsx` is the product detail page. The public listing is `/shop`.
- Tests sit next to each app so we can run `pytest` or `npm test` without hunting files.

---

## 3. Backend: modular monolith

FastAPI is the dedicated backend. Next.js never replaces these modules.

### 3.1 What “module” means

Each module owns one business area. A module typically contains:

| File | Responsibility |
|---|---|
| `models.py` | SQLAlchemy tables for this area |
| `schemas.py` | Pydantic request and response shapes |
| `service.py` | Business rules and database work |
| `router.py` | FastAPI endpoints that call the service |
| `dependencies.py` | Optional helpers, such as “current user must be admin” |

The **router** stays thin. It reads the HTTP request, calls the **service**, and returns the result. Business rules such as “coupon expired” or “not enough stock” live in the service. That way we can test rules without pretending to be a browser.

### 3.2 Modules and their jobs

| Module | Job |
|---|---|
| `auth` | Register, login, refresh, logout, Google OAuth, OTP, password recovery, JWT |
| `users` | Profile |
| `addresses` | Customer delivery addresses |
| `catalog` | Public categories, products, variants, search, filters |
| `inventory` | Stock, reservations, store settings |
| `cart` | Current user’s cart |
| `wishlist` | Current user’s saved products |
| `coupons` | Validate a coupon; admin coupon CRUD lives under `admin` or this module |
| `orders` | Checkout, customer order history, cancellation, status |
| `payments` | Create Razorpay order, verify signature, webhook, refunds, COD collection |
| `reviews` | Create and list product reviews |
| `returns` | Customer return requests and admin inspection |
| `notifications` | Deduplicated Brevo email events |
| `media` | Uploaded product photographs |
| `analytics` | Admin sales, refunds and catalogue totals |
| `admin` | Admin-only catalogue, inventory, orders, customers, analytics |

Modules may call each other through **service functions**, not by reaching into another module’s tables from a router. Example: checkout in `orders` asks `cart` for items, `coupons` for a discount, and `catalog` for current prices.

### 3.3 Layers of one request

```text
HTTP request (from Next.js or the browser)
    → CORS middleware
    → Router (path, method, auth dependency)
    → Pydantic schema (reject bad input)
    → Service (business rules, transaction)
    → SQLAlchemy session
    → PostgreSQL
    → Pydantic response
HTTP JSON response
```

If anything fails, a shared error handler turns the failure into the standard JSON error described in section 10.

### 3.4 Configuration

`app/core/config.py` reads environment variables through Pydantic Settings. The app refuses to start if a required secret is missing. That is safer than running with an empty JWT key.

Local defaults are allowed only for non-secrets, such as `APP_ENV=development` and `CORS_ORIGINS=http://localhost:3000`.

---

## 4. Frontend architecture

The frontend is a **Next.js App Router** application written in TypeScript and styled with Tailwind CSS.

### 4.1 What Next.js is allowed to do

Next.js may:

- Render pages and layouts
- Read public catalogue data from FastAPI on the server (Server Components)
- Run interactive UI in the browser (Client Components)
- Call FastAPI REST endpoints with `fetch`
- Redirect logged-out users away from account pages as a convenience

Next.js must leave these jobs to FastAPI:

- Password checks, JWT issuing, and role checks
- Cart, coupon, checkout, stock, and order rules
- Razorpay order creation, signature verification, and webhooks
- Any PostgreSQL read or write

Version 1 also keeps Next.js Route Handlers and Server Actions out of the shop write path. Writes go from the UI to FastAPI. That gives us one API contract to learn and test.

### 4.2 Server Components and Client Components

Next.js App Router has two kinds of components. This is the main new idea compared with a browser-only React app.

| Kind | Runs on | Use in UrbanCart |
|---|---|---|
| Server Component | Next.js server | Public pages that mainly display data: home, product list, product detail, category browsing |
| Client Component | Browser | Anything interactive: login form, variant picker, cart buttons, checkout, Razorpay widget, admin forms |

Public catalogue pages fetch FastAPI on the server, then send HTML to the browser. That is good for first load and for a portfolio demo. Interactive pages use Client Components because they need clicks, forms, and the in-memory access token.

A product detail page can be a Server Component that loads the product, plus a small Client Component for “choose size” and “add to cart”.

### 4.3 Main folders

| Folder | Job |
|---|---|
| `app/` | Routes, layouts, loading and error UI |
| `lib/api.ts` | `fetch` helpers, token attachment, error parsing |
| `lib/types.ts` | TypeScript types for FastAPI JSON |
| `lib/money.ts` | Convert `price_paise` to a rupee display string |
| `features/auth` | Login form, auth context |
| `features/catalog` | Product list, filters, product detail UI |
| `features/cart` | Cart page and cart badge |
| `features/checkout` | Address, coupon, Razorpay pay button |
| `features/orders` | Order list and order detail |
| `features/admin` | Admin tables and forms |
| `components/` | Buttons, inputs, header, footer, empty states |

### 4.4 Server state vs UI state

- **Public catalogue data** is fetched in Server Components from FastAPI.
- **Logged-in data** (cart, wishlist, orders, admin tables) is fetched in Client Components from FastAPI after login.
- **UI state** (open menu, selected variant before add-to-cart) stays in React `useState`.

Version 1 uses the built-in `fetch` API. We will not add Redux. After a mutation such as “add to cart”, the cart Client Component reloads `GET /cart` so the badge updates.

### 4.5 Routing

App Router maps folders to URLs:

| Path | Who | Page |
|---|---|---|
| `/` | Anyone | Home / featured products |
| `/products` | Anyone | Catalogue with search and filters |
| `/products/[slug]` | Anyone | Product detail |
| `/login`, `/register` | Logged out | Auth forms |
| `/verify-email` | Logged in, unverified | Email OTP verification |
| `/forgot-password`, `/reset-password` | Anyone | Password recovery |
| `/link-account` | After Google email collision | Explicit Google account linking |
| `/cart` | Guest or customer | Shopping bag |
| `/wishlist` | Guest or customer | Wishlist |
| `/checkout` | Customer | Checkout |
| `/account/orders`, `/account/orders/[orderNumber]` | Customer | Order history and tracking |
| `/orders`, `/orders/[orderNumber]` | Customer | Redirect to the account order pages |
| `/account` | Customer | Profile dashboard |
| `/account/addresses` | Customer | Saved addresses |
| `/admin` | Admin | Dashboard |
| `/admin/products` | Admin | Product management |
| `/admin/orders` | Admin | Order management |
| `/admin/customers` | Admin | Customer list |
| `/admin/coupons` | Admin | Coupon management |

Next.js layouts and redirects can hide admin pages from customers. FastAPI still enforces the same rule, because a person can call the API directly.

Search and filters use URL query strings, for example `/products?q=shirt&category=t-shirts`. That way a filtered page can be shared and reloaded.

### 4.6 Calling FastAPI

There are two callers:

| Caller | Base URL variable | Typical use |
|---|---|---|
| Next.js server | `API_BASE_URL` | Server Components loading public catalogue |
| Browser | `NEXT_PUBLIC_API_BASE_URL` | Login, cart, checkout, admin actions |

Both point at FastAPI, for example `http://localhost:8000/api/v1`.

The browser `fetch` helper:

- Uses `credentials: "include"` so HttpOnly cookies are sent to FastAPI
- Fetches a CSRF token and sends `X-CSRF-Token` on mutating requests
- On `401`, tries **one** refresh, then retries the original request
- If refresh fails, treats the user as logged out

Cookie architecture:

| Cookie | HttpOnly | Local | Production |
|---|---|---|---|
| `urbancart_access` | Yes | `SameSite=Lax`, `Secure=false` | `SameSite=Lax`, `Secure=true` |
| `urbancart_refresh` | Yes, path `/api/v1/auth` | `SameSite=Lax`, `Secure=false` | `SameSite=Lax`, `Secure=true` |
| `urbancart_csrf` | No, readable for the double-submit header | `SameSite=Lax`, `Secure=false` | `SameSite=Lax`, `Secure=true` |

Local development uses `http://localhost:3000` and `http://localhost:8000`. These are different origins and the same site, so `SameSite=Lax` cookies work with CORS credentials. Production must use HTTPS and `Secure` cookies. Tokens are never stored in `localStorage` or `sessionStorage`.

A Next.js rewrite that proxies `/api/v1` to FastAPI is allowed later if cookie setup on two ports is too awkward. Even then, FastAPI remains the API implementation. Version 1 starts with direct FastAPI calls so you can see the requests in the browser network panel.

### 4.7 TypeScript

TypeScript types in `lib/types.ts` describe FastAPI JSON, for example:

```ts
type ProductCard = {
  id: string;
  name: string;
  slug: string;
  min_price_paise: number;
  in_stock: boolean;
};
```

These types help the UI. FastAPI Pydantic schemas remain the real validation. A wrong type in the frontend never replaces a backend check.

---

## 5. Authentication and roles

Authentication is implemented only in FastAPI. Next.js keeps the current user profile in memory after calling `/auth/me`. Session tokens stay in HttpOnly cookies.

### 5.1 Password storage

- Hash with **Argon2id** (via `passlib` or `pwdlib`)
- Never log the password
- Login compares the submitted password with the stored hash

### 5.2 Token pair

| Token | Lifetime (planned) | Where it lives | Purpose |
|---|---|---|---|
| Access JWT | 15 minutes | HttpOnly cookie | Authorize API calls |
| Refresh token | 7 days | HttpOnly cookie + hashed row in database | Get a new access token |

The access JWT contains:

- `sub`: user id
- `role`: `customer` or `admin`
- `exp`: expiry time
- `type`: `access`

FastAPI verifies the signature and expiry on every protected request. It then loads the user from the database, so a disabled account cannot keep shopping with an old token for long. For version 1, a short access lifetime is the main protection.

### 5.3 Refresh and logout

- Refresh looks up the hashed token, checks expiry and revocation, issues a new access token, and **rotates** the refresh token (old one is revoked).
- Logout revokes the current refresh token and clears the cookie.
- Changing a password revokes all refresh tokens for that user.

### 5.4 Role checks

```text
get_current_user()        → any logged-in user
require_role("admin")     → admin only
require_role("customer")  → logged-in shopper (admin may also shop in v1)
```

Admin routes live under `/api/v1/admin/...` so they are easy to audit.

Next.js `/admin` pages also check the current user’s role for a clean UI. That check is a convenience. FastAPI is the authority.

### 5.5 Auth endpoints that need extra care

- Register and login are rate-limited. Version 1 still returns generic “invalid email or password” so attackers cannot easily tell which emails exist.
- Email is stored lowercase and unique.
- New password accounts must verify a six-digit OTP before profile or password changes.
- Google sign-in uses the authorization code flow. FastAPI validates `state`, `nonce`, PKCE and the ID token. Users are matched by Google subject ID. An existing email is never merged automatically.
- Password reset tokens are hashed, expire, and can be used once. Forgot-password responses do not reveal whether the email exists.

---

## 6. Catalogue, cart, and checkout flow

### 6.1 Product model (simple explanation)

A **product** is the thing a shopper sees, such as “Urban Cotton T-Shirt”.

A **variant** is a buyable version, such as “Black / M”. Each variant has:

- its own SKU
- its own price in paise
- its own stock quantity
- attributes such as colour and size

The cart stores **variant ids**, not only product ids. That way “Black / M” and “White / L” stay separate lines.

### 6.2 Price snapshot

Cart lines show the **current** variant price. When checkout succeeds, order lines store a **snapshot**:

- product name and slug
- size and variant label
- SKU
- product photograph URL
- unit price in paise
- quantity

If an admin later changes the price, old orders still show what the customer paid.

### 6.3 Checkout steps

```text
1. Customer opens checkout in Next.js
2. Next.js sends address_id and optional coupon_code to FastAPI
3. FastAPI, inside one database transaction:
     - load cart
     - reject empty cart
     - re-read variant prices and stock
     - reject inactive products or insufficient stock
     - apply coupon if valid
     - compute subtotal, discount, shipping, total (all in paise)
     - create order with status pending_payment
     - create order items (price snapshots)
     - create a local payment row with status created
4. FastAPI reserves inventory and coupon usage, then clears the cart
5. Pay Now asks FastAPI to create a Razorpay order for `total_paise`
6. Next.js opens Razorpay Standard Checkout with the public key id
7. FastAPI verifies the signature against the stored Razorpay order id and fetches the payment
8. Payment confirmation consumes the reservation, decreases physical stock, increments coupon `times_used`, and marks the order `confirmed`
```

Checkout and payment confirmation are database transactions. If anything fails, the database rolls back.

Available stock is `stock_quantity - reserved_quantity`. Checkout locks variant rows with `SELECT ... FOR UPDATE` so two customers cannot reserve the last unit. Unpaid reservations expire after the configured window and release stock.

### 6.4 Shipping in version 1

Keep shipping simple:

- Free shipping when merchandise after discount is at least `free_shipping_threshold_paise` (default ₹2,999 = `299900`)
- Otherwise a flat `shipping_fee_paise` (default ₹99 = `9900`)

Both numbers live in `store_settings` and can be updated by an administrator. Next.js displays the shipping amount returned by the API.

---

## 7. Payments (Razorpay test mode)

Payment logic lives in FastAPI. Next.js only opens the Razorpay checkout widget and forwards the callback fields.

### 7.1 Why FastAPI must verify

The Razorpay widget runs in the browser. A person can fake a “success” message in the browser. Only a signature check with the **key secret** proves Razorpay actually accepted the payment.

Verification uses Razorpay’s documented HMAC SHA256 of:

```text
stored_razorpay_order_id + "|" + razorpay_payment_id
```

signed with the key secret. FastAPI uses the Razorpay order id saved in PostgreSQL, not a value trusted from the browser.

### 7.2 Webhook

Razorpay calls FastAPI directly when a payment is captured. The webhook URL is a FastAPI URL, not a Next.js page.

The webhook:

- Checks `X-Razorpay-Signature` with the webhook secret against the raw body
- Is **idempotent**: processing the same `X-Razorpay-Event-Id` twice does not create two paid orders or subtract stock twice
- Handles success, failure and refund events, including out-of-order delivery
- Is the safety net if the customer closes the browser before Next.js can call the verify endpoint

Version 1 implements the verify endpoint, the webhook, pending-order reconciliation, admin refunds and customer cancellation refunds. Paid cancellation asks Razorpay for the remaining refund, then fetches the refund before any `Refunded` label is shown. Inventory is restored once when the order is cancelled.

### 7.3 What we store

We store Razorpay ids and our own payment status. We do **not** store card numbers, CVV, or UPI PINs. Razorpay handles card data.

---

## 8. Validation

Validation happens in two backend places, for two reasons:

| Layer | Catches | Example |
|---|---|---|
| Pydantic schemas | Shape and type | `quantity` must be an integer ≥ 1 |
| Service layer | Business rules | quantity cannot exceed stock |

Examples of schema rules:

- Email must look like an email
- Password minimum length 8
- Slugs are lowercase URL-safe strings
- `price_paise` is an integer ≥ 0
- Page size is between 1 and 100
- Coupon codes are uppercase trimmed strings

Next.js can show friendly messages and TypeScript types. FastAPI still checks every request again. The API never trusts the frontend.

---

## 9. Transaction handling

A **transaction** means: all database changes in a group succeed, or none of them are saved.

We use SQLAlchemy sessions with explicit commit / rollback. Transactions run only in FastAPI.

Must run in a transaction:

- Register (user row)
- Checkout (order + items + reservations + payment row + cart clear)
- Payment success (payment + order status + reservation consume + stock decrease + coupon redemption)
- Admin stock adjustment
- Coupon increment of `times_used` when an order is paid

Use `SELECT ... FOR UPDATE` on variant rows during payment confirmation so two checkouts cannot decrement the same stock at the same moment.

Read-only catalogue requests do not need a write transaction.

---

## 10. Error handling

Every FastAPI error response uses one JSON shape:

```json
{
  "error": {
    "code": "INSUFFICIENT_STOCK",
    "message": "Not enough stock for SKU UC-TS-BLK-M.",
    "details": [
      { "field": "quantity", "issue": "Only 2 left" }
    ]
  }
}
```

| HTTP status | When |
|---|---|
| 400 | Business rule failed (empty cart, expired coupon) |
| 401 | Missing or invalid access token |
| 403 | Logged in, but wrong role, or not the owner of the resource |
| 404 | Resource does not exist, or is hidden from this user |
| 409 | Conflict (email already registered, duplicate review) |
| 422 | Pydantic validation failed (we map FastAPI’s default into our shape) |
| 429 | Too many requests (if rate limiting is added) |
| 500 | Unexpected server error |

For 500 errors:

- Log the real exception on the server
- Return a generic message to the client
- Never include stack traces, SQL, or secrets in the JSON

Customers only see their own orders and addresses. Requesting someone else’s order id returns **404**, not 403, so we keep the existence of that id private.

Next.js maps `error.message` onto form and page error UI. Next.js `error.tsx` files handle unexpected render failures. They never invent a successful order or payment.

---

## 11. Security requirements

### 11.1 Application

- HTTPS in production
- CORS allows only the frontend origin(s) from settings (`http://localhost:3000` in local development)
- Password hashes, never plaintext
- JWT secret is long and random
- Refresh tokens stored as hashes (SHA-256 of a random value is enough)
- Admin routes protected on FastAPI
- Ownership checks on orders, addresses, cart, wishlist, reviews
- Razorpay signature verification in FastAPI
- Webhook signature verification in FastAPI
- SQL only through SQLAlchemy (no string-built SQL)
- File uploads are out of scope in v1; image fields accept `https` URLs only
- Next.js has no database URL and no Razorpay secret

### 11.2 Data

- `.env` is gitignored
- `.env.example` has placeholders
- Logs may include user id and order number, never tokens, passwords, or Razorpay secrets
- Database dumps used for demos must not be committed if they contain real emails
- `NEXT_PUBLIC_` variables are visible in the browser, so they may contain only public values

### 11.3 Browser

- Access and refresh tokens in HttpOnly cookies
- CSRF double-submit cookie plus `X-CSRF-Token` header
- No tokens in `localStorage` or `sessionStorage`
- React escapes text by default; we keep `dangerouslySetInnerHTML` unused for product descriptions. Version 1 stores descriptions as plain text.

---

## 12. Testing strategy

### 12.1 Backend (pytest)

| Kind | What it proves | Example |
|---|---|---|
| Unit | A helper is correct | `apply_percent_discount(19950, 10)` rounds to paise |
| Service | A business rule holds | expired coupon is rejected |
| API | An endpoint returns the right status and body | `GET /products` is public; `GET /admin/orders` is 401 without a token |

Tests use a **separate test database**, not the development database. Each test starts from a known empty or seeded state.

Priority coverage for version 1:

- Register, login, refresh, logout
- Customer cannot call admin routes
- Product list, search, and detail
- Cart add / update / remove
- Checkout totals with and without coupon
- Payment signature success and failure
- Stock decreases only after successful payment
- Review allowed only after delivered order

Shop rules are tested against FastAPI. That is the source of truth.

### 12.2 Frontend

- Node test runner for money formatting, address normalisation and safe redirects
- ESLint and TypeScript `tsc --noEmit`
- Production `next build`

Full browser end-to-end tests (Playwright) are optional after version 1 works.

### 12.3 Manual demo script

Each roadmap phase ends with a short manual checklist. That checklist is the acceptance test you can click through.

---

## 13. Observability (kept small)

Version 1:

- Structured request logging on FastAPI: method, path, status, duration
- Health endpoint: `GET /api/v1/health` checks that the app is up
- Ready endpoint: `GET /api/v1/health/ready` checks the database connection
- FastAPI’s built-in `/docs` for exploring the API during development
- Next.js home page can call `/health` so we can see that the two apps are connected

We will not add Prometheus or Sentry in version 1 unless you ask later.

---

## 14. Local development workflow (planned)

After implementation starts:

1. Start PostgreSQL 17 (already available through Homebrew on this Mac).
2. Create a database such as `urbancart`.
3. Copy backend `.env.example` to `.env` and fill local values.
4. Run Alembic migrations.
5. Seed an admin user and sample catalogue.
6. Start FastAPI with Uvicorn on port 8000.
7. Copy frontend `.env.example` to `.env.local` and start Next.js on port 3000.

Docker Compose will later start PostgreSQL, backend, and frontend together. That work is a late roadmap phase.

Production configuration, when deployment is requested:

- `APP_ENV=production`
- HTTPS for the storefront and API
- Production database, CORS origin, frontend URL and public API URL
- Google authorized redirect URI for the public API host
- Brevo transactional credentials
- Razorpay keys for the intended mode, plus `RAZORPAY_WEBHOOK_SECRET` and a public webhook URL
- Persistent media storage
- Secrets only in the host environment, never in Git

Day 12 development and automated QA are complete. Deployment has not started. Remaining live payment and webhook verification is deferred to Day 14.

---

## 15. Design choices we are deliberately skipping

| Idea | Why we skip it in v1 |
|---|---|
| Microservices | Too many moving parts for one shop |
| GraphQL | REST is enough and easier to explain |
| Redis cache | Catalogue size will be small |
| Elasticsearch | PostgreSQL search is enough to start |
| Celery workers | No emails or long jobs yet |
| Next.js database access | FastAPI already owns PostgreSQL |
| Next.js auth provider as the source of truth | FastAPI already issues and verifies JWTs |
| Next.js Route Handlers as a second shop API | One REST contract is easier to learn and test |

This keeps the architecture professional and finishable.

Next.js still earns its place: App Router pages, layouts, TypeScript, and server-rendered catalogue pages. FastAPI still earns its place: validation, auth, payments, transactions, and PostgreSQL.
