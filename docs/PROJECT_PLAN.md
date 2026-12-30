# UrbanCart — Project Plan

This document is the starting point for UrbanCart. Read it first. It describes *what* we are building, *who* it is for, and *which rules* the rest of the design follows.

You do not need to remember every detail. The other documents go deeper:

| Document | What it answers |
|---|---|
| [ARCHITECTURE.md](./ARCHITECTURE.md) | How the frontend, backend, and security pieces fit together |
| [DATABASE_DESIGN.md](./DATABASE_DESIGN.md) | Which tables exist and how they relate |
| [API_SPECIFICATION.md](./API_SPECIFICATION.md) | Which HTTP endpoints the frontend will call |
| [ROADMAP.md](./ROADMAP.md) | The order of work and how we know a phase is finished |

---

## 1. Purpose

UrbanCart is a professional e-commerce web application. It is meant to look and behave like a real shop, so it can be shown in a portfolio and discussed with freelancing clients.

Two kinds of people use it:

- **Customers** browse products, keep a cart and wishlist, pay with Razorpay (test mode), and track orders.
- **Admins** manage the catalogue, stock, orders, customers, coupons, and sales numbers.

You (the developer) will implement this with Cursor Agent. The design therefore stays **simple, explicit, and phase-based**. We will add a tool only when a phase needs it.

---

## 2. Learning goal

This project is also a teaching path. After it is complete you should be able to explain:

- How a Next.js App Router app talks to a FastAPI REST API
- How FastAPI validates requests and talks to PostgreSQL
- How login tokens work, and why refresh tokens are stored carefully
- Why money is stored as whole paise, never as floating-point numbers
- How a checkout and payment must happen inside a safe database transaction
- How to split work into small phases with a clear “done” definition

Important ideas will be explained in plain language in these documents and again when we implement each phase.

---

## 3. Scope

### 3.1 In scope (version 1)

**Customer**

- Register, log in, log out, refresh a session
- Browse the catalogue, search, filter, and open a product page
- Choose product variants (for example size and colour)
- Add items to a cart and change quantities
- Save products to a wishlist
- Apply a coupon at checkout
- Save delivery addresses and place an order
- Pay with Razorpay in **test mode**
- See order history and current order status
- Write a review after a delivered order
- Edit profile details and addresses

**Admin**

- Create, edit, and hide products, variants, images, and categories
- Adjust inventory
- View and update order status
- View customers
- Create and disable coupons
- See simple sales analytics (orders, revenue, top products)

**Shared**

- Role-based access: a customer cannot open admin APIs
- Validation of every request
- Consistent error responses
- PostgreSQL as the source of truth
- Environment variables for secrets
- Git history that never includes `.env` files

### 3.2 Out of scope for version 1

These are useful later, but they would slow down a clean first version:

- Microservices, message queues, or Kubernetes
- Multiple currencies or multiple countries
- Guest checkout (the shopper logs in before paying)
- Social login (Google, Apple)
- Real-time chat or live order maps
- Email / SMS sending (we will log a stub instead, and note it as a later improvement)
- Refunds through Razorpay, including customer cancellation of paid eligible orders
- Docker deployment (planned, after the app works locally)
- Mobile apps
- Multi-vendor marketplace
- Putting business rules, authentication, payments, or database access inside Next.js

---

## 4. Tech stack and why each piece exists

### Frontend

| Tool | Job in UrbanCart |
|---|---|
| Next.js (App Router) | Pages, layouts, and routing. Also renders public catalogue pages on the server |
| React | Builds the user interface as components |
| TypeScript | Application language on the frontend, with types for API data |
| Tailwind CSS | Styling with utility classes |
| `fetch` | Built-in HTTP client that calls FastAPI REST APIs |

Next.js is the **presentation layer**. It shows pages and sends requests. FastAPI remains the only place that authenticates users, applies shop rules, talks to Razorpay secrets, and reads or writes PostgreSQL.

### Backend

| Tool | Job in UrbanCart |
|---|---|
| Python 3.13 | Application language on the backend |
| FastAPI | REST API, request validation, and OpenAPI docs at `/docs` |
| Pydantic | Checks that incoming JSON has the right fields and types |
| SQLAlchemy 2.0 | Maps Python classes to PostgreSQL tables |
| Alembic | Records schema changes as versioned migration files |
| PostgreSQL 17 | Stores users, products, orders, and payments |

### Auth and payments

| Tool | Job in UrbanCart |
|---|---|
| JWT | Short-lived proof that a request comes from a logged-in user |
| Role-based access | Customer routes vs admin routes |
| Razorpay test mode | Fake payments with test cards, so no real money moves |

### Later

| Tool | When |
|---|---|
| Docker | After local development is stable |
| Git | Already initialised; we will commit in small steps when you ask |

---

## 5. High-level shape

UrbanCart is **one Git repository** with **two applications**:

```text
urbancart/
  backend/     FastAPI modular monolith
  frontend/    Next.js App Router app
  docs/        This planning set
```

A **modular monolith** means:

- The backend is **one** running program.
- Inside that program, code is split by feature: auth, catalogue, cart, orders, payments, admin.
- All features share **one** PostgreSQL database.

This is the right size for a portfolio shop. It is easier to run, debug, and explain than many separate services, and it still shows clean module boundaries.

The Next.js app is a separate process. During development:

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`
- Database: local PostgreSQL 17

The browser never talks to PostgreSQL or Razorpay secrets. Only the FastAPI backend does that. Next.js consumes FastAPI REST APIs and displays the results.

---

## 6. Money rule

All money is stored and sent as **integer minor units**.

For Indian Rupees, the minor unit is the **paisa**:

- ₹199.50 is stored as `19950`
- ₹0.99 is stored as `99`

Why this matters: computers cannot store `0.1 + 0.2` exactly as a float. Shop totals must add up exactly. Integers do that.

Rules we will follow everywhere:

- Database columns for money are `BIGINT`
- API JSON uses integers named like `price_paise`, `total_paise`
- The Next.js UI divides by 100 only when **displaying** a price
- Discounts, tax, and shipping are also integers
- We use Python `Decimal` only inside calculation helpers if a percentage is needed, then round to the nearest paisa with a documented rule (`ROUND_HALF_UP`)

Currency in version 1 is **INR only**.

---

## 7. Security rules (summary)

Full detail lives in [ARCHITECTURE.md](./ARCHITECTURE.md). These rules are non-negotiable:

1. Passwords are hashed. The database never stores a plain password.
2. Access tokens are short-lived JWTs. Refresh tokens are stored hashed and can be revoked.
3. Session tokens live in HttpOnly cookies. The frontend never stores tokens in `localStorage` or `sessionStorage`. Mutating requests send a CSRF header.
4. Admin endpoints check the user’s role on the server. Hiding a button in Next.js is not security.
5. Secrets live in environment variables. `.env` is gitignored. Example files such as `.env.example` contain names only, never real values.
6. Razorpay payment success is confirmed by the **FastAPI backend** using the Razorpay signature. The browser and Next.js both treat payment as unconfirmed until FastAPI says it succeeded.
7. Every write endpoint validates input with Pydantic before touching the database.
8. Stock changes and order creation happen inside a database transaction.
9. Next.js never opens a database connection and never holds Razorpay secrets.

---

## 8. Roles

| Role | Who | Can do |
|---|---|---|
| `customer` | Shopper | Catalogue, cart, wishlist, checkout, own orders, own reviews, own profile |
| `admin` | Shop staff | Everything a customer can do, plus catalogue, inventory, orders, customers, coupons, analytics |

There is no self-service “become admin” button. The first admin is created by a local seed command during setup. Later, an existing admin can promote a user if we add that screen.

A logged-out visitor can browse products. Cart, wishlist, checkout, reviews, and profile require login.

---

## 9. Main customer journey

1. Visitor opens the shop and browses or searches.
2. Visitor registers or logs in.
3. Visitor picks a variant and adds it to the cart.
4. Visitor opens checkout, chooses an address, optionally applies a coupon.
5. Backend creates a **pending** online order, snapshots prices and reserves inventory.
6. Customer pays in the Razorpay test checkout, or chooses Cash on Delivery.
7. Backend verifies the payment, marks the online order **paid**, and consumes reserved stock. COD confirms immediately and leaves payment pending until collection.
8. Admin moves the order through processing → shipped → delivered.
9. Customer tracks the order, may request a return after delivery, and may leave a review after delivery.

If online payment fails or is abandoned, the pending order stays unpaid. Stock is reserved, not sold, until capture. Unpaid reservations expire after the configured window and the order is cancelled.

---

## 10. Environments and secrets

We will use three kinds of configuration files:

| File | Committed to Git? | Contents |
|---|---|---|
| `.env.example` | Yes | Variable **names** and dummy placeholders |
| `.env` | **No** | Real local secrets |
| `.gitignore` | Yes | Blocks `.env`, `__pycache__`, `node_modules`, `.next`, and similar |

Example backend names (placeholders only). The full list is in `backend/.env.example`:

- `APP_ENV`, `DATABASE_URL`, `TEST_DATABASE_URL`, `CORS_ORIGINS`
- `JWT_SECRET_KEY`, `JWT_ACCESS_TOKEN_MINUTES`, `JWT_REFRESH_TOKEN_DAYS`
- `COOKIE_SECURE`, `COOKIE_SAMESITE`
- `FRONTEND_URL`, `PUBLIC_API_BASE_URL`
- `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`
- `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, `BREVO_SENDER_NAME`
- `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `RAZORPAY_MODE`
- Media, shipping, reservation and OTP settings listed in `backend/.env.example`

Example frontend names (placeholders only):

- `NEXT_PUBLIC_API_BASE_URL` — public FastAPI base URL used by the browser, for example `http://localhost:8000/api/v1`
- `API_BASE_URL` — server-only FastAPI base URL used by Next.js Server Components

The Razorpay **key id** may be sent to the frontend because it is a public test key. The **key secret** and **webhook secret** stay on the FastAPI backend only. Next.js environment variables must never contain those secrets.

Production also needs HTTPS, `APP_ENV=production`, a public webhook URL, persistent media storage and the production Google redirect URI. Deployment has not started.

---

## 11. Quality bar

UrbanCart version 1 is “done” when:

- A customer can complete the journey in section 9 on a local machine
- An admin can manage catalogue, stock, orders, coupons, and see basic sales numbers
- Invalid input returns a clear 4xx error, not a crash
- A customer token cannot call admin APIs
- Money totals match between cart, order, and payment
- Automated tests cover auth, catalogue reads, cart rules, checkout totals, and payment verification
- README explains how to run backend, frontend, and database locally
- No secrets are in Git
- Next.js contains UI and API calls only; shop rules still live in FastAPI

---

## 12. How we will work with Cursor Agent

1. Finish planning (this step). You review and approve.
2. Implement **one roadmap phase at a time**.
3. At the end of a phase, check the acceptance criteria in [ROADMAP.md](./ROADMAP.md).
4. You decide when to commit. Commits stay small and do not include secrets.
5. Docker and deployment wait until the local app works.

If a phase uncovers a design mistake, we update these documents first, then change the code.

---

## 13. Decisions already made

| Decision | Choice | Simple reason |
|---|---|---|
| Repo layout | Monorepo with `frontend/` and `backend/` | One project, two apps, easy to demo |
| Backend style | Modular monolith | One server, clear feature folders |
| Frontend framework | Next.js App Router | File-based routes, layouts, and server rendering for catalogue pages |
| Frontend language | TypeScript | Catches API-shape mistakes early |
| Frontend data access | REST calls to FastAPI | One source of business rules |
| Next.js server features | UI, routing, and public catalogue reads | FastAPI stays the system of record |
| IDs | UUID primary keys | Safe to expose in URLs; no guessable order numbers as the only id |
| Public order number | Separate human-readable `order_number` | Customers can say “UC-2026-000123” |
| Money | Integer paise | Exact totals |
| Auth | JWT access token + hashed refresh token, issued by FastAPI | Standard and revocable |
| Guest checkout | Version 1 requires login | Fewer edge cases |
| Product model | Product + variants | Size/colour with their own SKU, price, and stock |
| Category model | One parent category per product, optional parent for subcategories | Enough for a shop, simple to query |
| Images | Stored as URLs in v1 (placeholder or hosted links) | Avoids building a file server first |
| Search | PostgreSQL `ILIKE` plus indexes in early phases | Good enough to start; full-text search can be added later |
| Payments | Razorpay Orders API + signature check in FastAPI | Correct server-side confirmation |
| Stock timing | Decrease stock when payment is confirmed | Avoids locking stock for abandoned checkouts |
| Testing | pytest on the backend; Vitest + Testing Library on the frontend | Fast feedback without a heavy QA setup |

---

## 14. Open items for your approval

Please confirm or change these before implementation:

1. Currency is **INR** and Razorpay **test mode**.
2. Shoppers must **log in** before cart checkout.
3. Product images are **URLs** in version 1, not uploaded files.
4. Guest browsing and guest bags are allowed. Checkout still requires an account.
5. The first admin account is created by a **local seed script**, using values from `.env`.
6. Version 1 UI is in **English**.
7. We implement **backend and frontend together, phase by phase**, so each phase is demoable.
8. Frontend is **Next.js App Router + TypeScript + Tailwind CSS**. FastAPI remains the only backend.
9. Next.js calls FastAPI REST APIs. It does not own authentication, payments, or the database.

See [ROADMAP.md](./ROADMAP.md) for the current checkpoint. Day 9 Razorpay Test Mode payments are implemented. Live Mode stays off until it is configured explicitly. Day 12 development and automated QA are complete. Remaining live verification is deferred to Day 14 and is not marked as passed. The next milestone is Day 13.
