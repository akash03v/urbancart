# UrbanCart

UrbanCart is a premium fashion and lifestyle e-commerce platform with a Next.js frontend and a FastAPI backend. The catalogue covers men's fashion, women's fashion, footwear, bags and accessories.

UrbanCart has two roles only: `customer` and `admin`. Customers browse the catalogue, keep a bag and wishlist, check out with Razorpay Test Mode or Cash on Delivery, track orders, request returns and write verified reviews. Administrators manage catalogue, inventory, customers, coupons, orders, reviews, returns and analytics.

Day 2 authentication is complete. Day 3 public catalogue APIs are complete. Day 4 / Phase 4 storefront browsing is implemented. Day 5 admin catalogue management is implemented and verified. Day 6 advanced inventory and customer management is implemented and verified. Day 7 shopping bag, wishlist and coupons is implemented and verified. Day 8 addresses, checkout, orders and admin order management is implemented and verified. Day 9 Razorpay Test Mode payments are implemented. Customer cancellation now uses a confirmation step, a required reason, and verified Razorpay refund status for paid eligible orders. Checkout supports Online Payment and Cash on Delivery. Day 10 adds verified product reviews, return requests, transactional email, demo PDF receipts and admin sales analytics. Day 11 adds the fashion storefront, photographed catalogue, listing, product, bag, wishlist, checkout, customer account and admin dashboard pages. Day 10.5 moved transactional email to Brevo. Day 12 development and automated QA are complete. Remaining live verification is deferred to Day 14. Day 13A prepares Docker, CI and production configuration. Public deployment has not started. UrbanCart is labelled as a demo store. Each public product currently has one fixed colour. Products without suitable photography stay unpublished until an administrator adds photographs and publishes them.

Payment-sensitive logic stays in FastAPI. Online checkout creates a `pending_payment` order, snapshots prices and the delivery address, and reserves inventory. Pay Now creates a Razorpay order for the backend total in INR paise. FastAPI verifies the checkout signature against the stored Razorpay order id, fetches the payment, and confirms the order only after capture. Webhooks and reconciliation cover missed browser callbacks. In development only, the order owner can still complete a clearly marked development payment when Razorpay is unavailable. Production refuses that path. Administrators cannot mark an online payment as paid.

Cash on Delivery confirms the order at checkout, consumes stock and coupon usage once, and leaves payment pending until an administrator records collection after delivery. COD checkout does not open Razorpay. Uncollected COD orders are excluded from paid revenue. Eligible COD cancellations restore stock and do not create a refund.

## Prerequisites

- macOS Apple Silicon
- Node.js and npm
- Python 3.13
- PostgreSQL 17 running locally

## Database

PostgreSQL should already be running. The local development database is `urbancart`, owned by the application role `urbancart_app`. Tests use the isolated database `urbancart_test`.

Credentials live only in `backend/.env`. Copy `backend/.env.example` to `backend/.env` and fill in the real values. Never commit `.env` files.

## Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then edit DATABASE_URL, JWT_SECRET_KEY, Google and Brevo values
alembic upgrade head
python -m app.cli.seed_catalog
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Useful URLs:

- API health: http://localhost:8000/api/v1/health
- Database readiness: http://localhost:8000/api/v1/health/ready
- OpenAPI docs: http://localhost:8000/docs
- Categories: http://localhost:8000/api/v1/categories
- Products: http://localhost:8000/api/v1/products

Create the first admin without hardcoding credentials:

```bash
cd backend
source .venv/bin/activate
python -m app.cli.create_admin
```

The command prompts for email, name and password, or reads `ADMIN_EMAIL`, `ADMIN_PASSWORD` and `ADMIN_FULL_NAME` from the environment. It creates an admin only when no admin account exists yet. It never promotes an existing customer account and never prints the password.

Run backend tests:

```bash
cd backend
source .venv/bin/activate
pytest
```

Tests use `TEST_DATABASE_URL` and do not delete development data.

The catalogue seed command is idempotent. It upserts categories, products, images and variants, and it can be run more than once. Public products keep one customer-facing colour. Colour columns and the colour query parameters remain in the API for a later expansion. Sample product images are local files under `frontend/public/catalog/`. Sources are listed in `docs/IMAGE_SOURCES.md`. Refresh those files with `python -m app.cli.fetch_catalog_images` before seeding if the local catalogue directory is empty.

## Authentication

FastAPI owns registration, login, logout, refresh, Google sign-in, email verification, password recovery and profile updates.

- Passwords are hashed with Argon2id
- Access tokens are short-lived JWTs in the HttpOnly `urbancart_access` cookie
- Refresh tokens are rotated, hashed in PostgreSQL, and stored in the HttpOnly `urbancart_refresh` cookie
- Mutating requests require the `X-CSRF-Token` header
- Public registration always creates a `customer`
- New password accounts must verify a six-digit email OTP
- Google users are identified by the validated Google subject ID
- Existing accounts are never merged from email alone
- Local cookies use `SameSite=Lax` and `Secure=false`
- Production must set `APP_ENV=production` so cookies are `Secure`

The frontend never stores tokens in `localStorage` or `sessionStorage`.

Day 2 pages: register, login, email verification, forgot/reset password, Google account linking, customer account and admin.

For a future custom domain, update `FRONTEND_URL`, `PUBLIC_API_BASE_URL`, `GOOGLE_REDIRECT_URI`, `CORS_ORIGINS`, and the Google authorized redirect URI together.

## Google OAuth credentials

Google sign-in stays disabled until these values are set in `backend/.env`:

```bash
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/auth/google/callback
```

How to obtain them:

1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Create or select a project.
3. Configure the OAuth consent screen.
4. Go to **APIs & Services → Credentials → Create credentials → OAuth client ID**.
5. Choose **Web application**.
6. Add this authorized redirect URI: `http://localhost:8000/api/v1/auth/google/callback`
7. Copy the client ID and client secret into `backend/.env`.
8. Restart FastAPI.

UrbanCart does not fake a successful Google login when these values are missing.

## Brevo email credentials

Registration OTPs, password-reset emails and order notifications stay disabled until these values are set in `backend/.env`:

```bash
BREVO_API_KEY=
BREVO_SENDER_EMAIL=
BREVO_SENDER_NAME=UrbanCart
```

How to obtain them:

1. Create a free account at [https://www.brevo.com](https://www.brevo.com).
2. Verify a sender address. A Gmail sender is sufficient for local testing. A custom domain is not required.
3. Open SMTP & API and create a restricted API key with Transactional email permission.
4. Put the API key in `BREVO_API_KEY`, the verified sender in `BREVO_SENDER_EMAIL`, and `UrbanCart` in `BREVO_SENDER_NAME`.
5. Restart FastAPI.

UrbanCart sends through `POST https://api.brevo.com/v3/smtp/email` with the `api-key` header. A successful API response is HTTP 201 with a `messageId`. That acceptance is not inbox delivery.

If these values are missing, registration and password recovery return a configuration error. UrbanCart does not pretend that an email was sent.

Brevo may rewrite a freemail sender such as Gmail. Free-plan sending is published as 300 emails per day. Inbox placement is not guaranteed. Delivery to every recipient domain is not guaranteed.

## Razorpay Test Mode credentials

Online payments stay disabled until these values are set in `backend/.env`:

```bash
RAZORPAY_KEY_ID=
RAZORPAY_KEY_SECRET=
RAZORPAY_WEBHOOK_SECRET=
RAZORPAY_MODE=test
```

How to obtain them:

1. Create a Razorpay account at [https://dashboard.razorpay.com](https://dashboard.razorpay.com).
2. Switch the Dashboard to **Test Mode**.
3. Open **Account & Settings → API Keys** and generate a Test key. The key id starts with `rzp_test_`.
4. Copy the key id into `RAZORPAY_KEY_ID` and the key secret into `RAZORPAY_KEY_SECRET`.
5. Open **Account & Settings → Webhooks** and add `https://<your-public-api-host>/api/v1/payments/webhook/razorpay`.
6. Subscribe to `payment.authorized`, `payment.captured`, `payment.failed`, `order.paid`, `refund.created`, `refund.processed` and `refund.failed`.
7. Copy the webhook secret into `RAZORPAY_WEBHOOK_SECRET`. This secret is different from the API key secret.
8. Restart FastAPI.

The frontend receives only the public key id from FastAPI. The key secret and webhook secret never go into Next.js, `NEXT_PUBLIC_` variables, or Git.

Local webhook testing: Razorpay cannot deliver to `localhost`. External webhook verification remains pending until UrbanCart is deployed on a public HTTPS host. `RAZORPAY_WEBHOOK_SECRET` is not configured in the local environment. Automated tests mock the Razorpay SDK and webhook signatures; they do not prove a live Razorpay webhook delivery.

Live Mode is never enabled automatically. To accept real payments later, generate live keys, set `RAZORPAY_MODE=live`, replace the three secrets, point the live webhook at the production HTTPS URL, and restart FastAPI. Test keys are rejected while `RAZORPAY_MODE=test` if a live key id is supplied.

If credentials are missing, Pay Now returns `503 PAYMENTS_NOT_CONFIGURED`. UrbanCart does not fake a successful Razorpay payment.

## Frontend

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Pages:

- http://localhost:3000
- http://localhost:3000/shop
- http://localhost:3000/shop/harbour-cotton-crew-tee
- http://localhost:3000/register
- http://localhost:3000/login
- http://localhost:3000/verify-email
- http://localhost:3000/forgot-password
- http://localhost:3000/reset-password
- http://localhost:3000/link-account
- http://localhost:3000/account
- http://localhost:3000/cart
- http://localhost:3000/wishlist
- http://localhost:3000/checkout
- http://localhost:3000/account/addresses
- http://localhost:3000/account/orders
- http://localhost:3000/account/reviews
- http://localhost:3000/account/returns
- http://localhost:3000/admin
- http://localhost:3000/admin/products
- http://localhost:3000/admin/categories
- http://localhost:3000/admin/inventory
- http://localhost:3000/admin/customers
- http://localhost:3000/admin/orders
- http://localhost:3000/admin/coupons
- http://localhost:3000/admin/reviews
- http://localhost:3000/admin/returns

Admin pages require an administrator session. Uploaded product photographs are stored by FastAPI under `MEDIA_ROOT` (default `backend/var/media`) and served from `/media/...`. Next.js rewrites `/media` to FastAPI. Existing catalogue photographs under `/catalog` are unchanged.

Frontend checks:

```bash
cd frontend
npm run lint
npm run typecheck
npm test
npm run build
```

## Architecture

UrbanCart is a monorepo with two applications.

- Next.js App Router serves the storefront, customer account and admin dashboard on port 3000.
- FastAPI is the only application that talks to PostgreSQL, issues JWTs, verifies Razorpay signatures and sends Brevo email.
- PostgreSQL stores catalogue, inventory, carts, orders, payments, refunds, returns, reviews and notification events.
- The browser may load the Razorpay checkout widget with the public key id. The Razorpay key secret and webhook secret stay on FastAPI.
- Google OAuth uses the authorization-code flow with state, nonce and PKCE. Existing password accounts are never merged from email alone.

Planning documents:

- `docs/PROJECT_PLAN.md`
- `docs/ARCHITECTURE.md`
- `docs/DATABASE_DESIGN.md`
- `docs/API_SPECIFICATION.md`
- `docs/ROADMAP.md`
- `docs/HANDOFF.md`
- `docs/IMAGE_SOURCES.md`

## Repository layout

```text
urbancart/
  backend/     FastAPI modular monolith
  frontend/    Next.js App Router app
  docs/        Planning documents
```

Next.js calls FastAPI REST APIs. FastAPI is the only application that connects to PostgreSQL.

## Environment variables

Copy the example files and fill in local values. Never commit `.env` or `.env.local`.

Backend (`backend/.env`):

- `APP_ENV`, `DATABASE_URL`, `TEST_DATABASE_URL`, `CORS_ORIGINS`
- `JWT_SECRET_KEY`, `JWT_ACCESS_TOKEN_MINUTES`, `JWT_REFRESH_TOKEN_DAYS`
- `COOKIE_SECURE`, `COOKIE_SAMESITE`, `AUTH_RATE_LIMIT_ATTEMPTS`, `AUTH_RATE_LIMIT_WINDOW_SECONDS`
- `FRONTEND_URL`, `PUBLIC_API_BASE_URL`
- `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`
- `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, `BREVO_SENDER_NAME`
- `EMAIL_OTP_MINUTES`, `EMAIL_OTP_MAX_ATTEMPTS`, `EMAIL_OTP_RESEND_COOLDOWN_SECONDS`, `PASSWORD_RESET_MINUTES`
- `MEDIA_BACKEND`, `MEDIA_ROOT`, `MEDIA_MAX_BYTES`
- `LOW_STOCK_THRESHOLD`, `SHIPPING_FEE_PAISE`, `FREE_SHIPPING_THRESHOLD_PAISE`, `RESERVATION_MINUTES`
- `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `RAZORPAY_MODE`
- Optional admin CLI values: `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_FULL_NAME`

Frontend (`frontend/.env.local`):

- `NEXT_PUBLIC_API_BASE_URL`
- `API_BASE_URL`

The frontend must never receive `DATABASE_URL`, `JWT_SECRET_KEY`, Google client secret, Brevo API key, Razorpay key secret or webhook secret.

## Cancellation and refunds

Customers cancel from My Orders through a confirmation modal. A reason is required, comments are optional unless the reason is Other, and refund information is shown before confirmation. Unpaid online cancellation releases the reservation. Eligible Cash on Delivery cancellation restores consumed stock and coupon usage and does not create a refund. Paid Razorpay cancellation requests the remaining refund and shows Refund Initiated, Processing, Refunded or Failed only from verified provider status. Administrators can see the stored reason, comments and cancellation time.

## Cash on Delivery

Checkout offers Online Payment and Cash on Delivery. COD confirms the order immediately, keeps `payment_status` pending, and shows Payment due on delivery. Razorpay does not open. After delivery, an administrator can record COD collection. That action writes a `cod_collected` audit event and is separate from Razorpay verification. Uncollected COD orders are excluded from paid revenue.

## Day 9 verification

Day 8 was verified before this milestone: addresses, checkout, reservations, customer orders and admin fulfilment were present, and the backend suite passed (`82 passed`).

Day 9 and cancellation checks actually run:

- Backend: `102 passed` (existing Day 9 suite plus cancellation/refund tests)
- Frontend lint, TypeScript and unit tests: passed (`11` unit tests)
- Production `next build`: passed
- Live Alembic head: `c9d0e1f2a3b4`
- Browser review on http://localhost:3000: unpaid order `UC-2026-000014` opened the confirmation modal, Keep order left it pending, confirmed cancellation stored the reason, and admin order detail showed the reason and comments. No Razorpay payment was captured during this review.

Known limits: Razorpay cannot deliver webhooks to localhost, so refund status is also refreshed by fetching the refund from Razorpay when the order is loaded. Automated tests mock Razorpay and do not prove an external Test Mode capture or refund. Unpaid orders stay `pending_payment` until Razorpay capture, a development payment, cancellation, or reservation expiry. Production returns `404` for the development payment route.

## COD verification

COD checks actually run:

- Backend: `106 passed` (existing suite plus COD checkout, coupon, cancellation, collection, duplicate and authorization tests)
- Frontend lint, TypeScript and unit tests: passed (`11` unit tests)
- Production `next build`: passed
- Live Alembic head: `d0e1f2a3b4c5`. Existing records were preserved (`14` orders before migration, `15` after the browser COD order).
- Browser review on http://localhost:3000: checkout showed Online Payment and Cash on Delivery cards, the summary updated to Cash on Delivery, `UC-2026-000015` was confirmed unpaid with Payment due on delivery and did not open Razorpay, admin collection after delivery wrote `cod_collected`, and paid revenue moved from ₹0.00 to ₹998.00 only after collection. COD cancellation without a refund was covered by the automated tests.
- External Razorpay webhook delivery is pending until public HTTPS deployment. Local `RAZORPAY_WEBHOOK_SECRET` is unset.

## Reviews, returns, email, receipts and analytics

Verified customers can review a product only after a delivered order that contained that product. One review is allowed per customer and product. Customers can edit or delete their own reviews. Hidden reviews leave the public product page. UrbanCart does not create sample reviews.

Delivered orders can be returned inside the configured return window. Customers must choose a reason. Administrators approve, reject, inspect and complete returns. Completing a return restores inventory once. Collected Cash on Delivery returns create a local refund and never call Razorpay. Online returns use the existing Razorpay refund verification path.

Order confirmation, payment, fulfilment, cancellation, refund and return emails use Brevo. Duplicate sends are blocked by `notification_events.event_key`. A failed email is recorded and does not roll back the order or payment. UrbanCart records provider acceptance only. Inbox delivery is not claimed from the API response alone.

Customers can download a demo PDF receipt for their own orders. Receipts are labelled as demo/test documents and do not invent GST registration or merchant tax details.

Admin analytics read PostgreSQL. Paid revenue, test revenue, refunds and uncollected Cash on Delivery are shown separately.

## Day 10 verification

Day 9 was already committed and pushed as `b973c7b` (`Implement Razorpay payments, COD and refund management`). Day 10 final review passed locally.

Day 10 checks actually run:

- Backend: `113 passed`
- Frontend lint, TypeScript and unit tests: passed (`11` unit tests)
- Production `next build`: passed
- Live Alembic head: `e2f3a4b5c6d7`. Existing orders were preserved (`15` orders).
- Browser review on http://localhost:3000: Harbour Cotton Crew Tee showed the verified review from delivered COD order `UC-2026-000015`; admin hide removed it from the public page and restore returned it; the order timeline showed placed, confirmed, processing, shipped with `Delhivery · COD015`, delivered and the local COD return refund; the owner receipt download returned a PDF labelled `DEMO / TEST RECEIPT`; the return moved through requested, approved, inspecting and completed; stock for `HARBOURCOT-WHI-M` moved from `5` to `6` once; analytics showed paid revenue `₹998.00`, refunded `₹899.00`, test revenue `₹5,505.10` and uncollected COD `₹0.00`.
- Independent SQL matched those analytics totals. The COD refund of `₹899.00` matched the returned merchandise and did not call Razorpay. Stock restoration happened once.
- Return emails were attempted and recorded as `failed` because the email provider rejected the messages. Order and return processing still completed. Inbox delivery is not claimed.
- Unauthenticated analytics, returns, reviews and receipt requests returned `401`.

Known limits: Razorpay cannot deliver webhooks to localhost, so external webhook testing remains pending public HTTPS deployment. Return refunds currently exclude shipping. Customer and low-stock analytics counts are current totals, not date-filtered. Historical orders created before Day 10 were not backfilled with notification events.

## Day 11 storefront, catalogue, account and admin

Day 11A added the fashion identity, homepage, header, footer and photographed catalogue. Day 11B polished listing, product detail, bag, wishlist and checkout. Day 11C redesigned the customer account and admin dashboard, then reviewed storefront spacing, overflow and image weight.

The live catalogue after Day 11 is 57 active, 97 draft and 1 archived product. The 100–150 target was not reached because unmatched photographs were rejected rather than assigned. Image sources and remaining crop limitations are recorded in `docs/IMAGE_SOURCES.md`. Oversized local JPEGs were recompressed without changing the photographs.

Customer account pages cover overview, profile, addresses, orders, tracking, payment and refund information, demo receipts, cancellation, returns, reviews and logout. Admin analytics continue to read PostgreSQL. Paid revenue, test revenue, refunds, uncollected Cash on Delivery, catalogue counts, customers and low-stock products are not hardcoded.

Day 11C checks actually run:

- Backend: `114 passed`
- Frontend lint, TypeScript and unit tests: passed (`11` unit tests)
- Production `next build`: passed
- Live catalogue remained 57 active, 97 draft and 1 archived. Existing users (`12`), orders (`15`), reviews (`1`), returns (`1`) and `HARBOURCOT-WHI-M` stock `6` were preserved.
- Browser review on http://localhost:3000: signed-in account overview, orders, addresses, reviews and returns; order `UC-2026-000015` tracking, refund display and demo receipt PDF; admin overview with live totals (15 orders, ₹998 paid, 57 published, 97 draft, 9 customers, 4 low-stock); admin products, inventory, orders, customers, coupons, reviews, returns, categories and the new-product form; shop listing with 57 pieces; search for jeans; Harbour tee product page and bag; checkout address, Razorpay Test Mode and Cash on Delivery; desktop, tablet and mobile overflow, navigation, filter drawer and admin menu.

Known Day 11 limits: several published photographs remain cropped or styled with extra garments. Successful coupon application was not browser-verified because the live store currently has no active coupon. Cancellation was not re-run in Day 11C because the signed-in QA orders were already delivered or cancelled. Full live payment capture, refund and return workflow checks are deferred to Day 14.

## Day 10.5 Brevo email migration

Transactional email now uses Brevo instead of Resend. Registration OTP, password recovery, order confirmation, fulfilment, cancellation, refund and return notifications share the same sender. OTP expiry, attempt limits and resend cooldown are unchanged. Google OAuth, JWT authentication and Razorpay Test Mode are unchanged.

Day 10.5 checks actually run:

- Backend: `125 passed`
- Live registration OTP was accepted, verified, and confirmed in the Gmail inbox
- Live password recovery emails were confirmed in Gmail and `vit.edu` inboxes
- Representative COD order `UC-2026-000016` wrote `accepted_by_provider` for confirmation and cancellation. Brevo recorded both messages as delivered to the Gmail test inbox
- Existing catalogue, reviews and returns were preserved. The verification order remains cancelled. `HARBOURCOT-WHI-M` stock returned to `6`

Known Day 10.5 limits: Brevo may rewrite a Gmail sender. Free-plan allowance is published as 300 emails per day; remaining credits were not readable with the restricted key. Inbox placement is not guaranteed. Railway must receive `BREVO_API_KEY`, `BREVO_SENDER_EMAIL` and `BREVO_SENDER_NAME` as environment variables.

## Day 12 local QA

Day 12 development and automated QA are complete. Manual live verification is deferred to Day 14, after public deployment, to avoid duplicate testing. Unverified workflows are not marked as passed.

Day 12 checks actually run:

- Backend: `125 passed`
- Frontend lint, TypeScript and unit tests: passed (`11` unit tests)
- Production `next build`: passed
- Live Alembic head: `e2f3a4b5c6d7`
- Catalogue remained 57 active, 97 draft and 1 archived. Live database after Day 12 QA: 15 users, 18 orders, 1 review, 1 return
- Announcement bar copy is `TIMELESS STYLE / EVERYDAY ESSENTIALS / DISCOVER THE COLLECTION`
- Header bag and wishlist counts wait for hydration before rendering stored quantities
- Customer journey as the verified Day 10.5 Gmail account: login, search, product detail, bag, invalid coupon rejection, Day 12 coupon application, checkout totals, addresses, wishlist and order history
- Customer `/admin` access was blocked. Admin dashboard, coupons, orders, returns, reviews, customers, inventory and products loaded
- COD order `UC-2026-000017` was created and cancelled. Stock was restored
- Checkout rejected a tampered total with `PRICE_CHANGED`
- Razorpay start, invalid signature, amount mismatch, failure and retry were exercised on `UC-2026-000018`. That order was never captured. The reservation expired and the order was cancelled
- Security checks: missing CSRF returned `403`, invalid JWT returned `401`, CORS allowed the storefront origin and rejected others, unsigned webhook returned `503 WEBHOOK_NOT_CONFIGURED`, customer admin APIs returned `403`, another customer's order returned `404`, catalogue search used bound parameters
- Google OAuth start returned `302` to Google. An already-linked Google customer signed in at 00:51 IST on 26 December 2026
- Day 10.5 OTP verification remains valid for the earlier Gmail account
- Responsive checks at desktop, tablet and mobile widths. Browser timings were collected in development mode and are not Lighthouse scores

Day 12 live checks deferred to Day 14. These are not marked as passed:

- Fresh registration OTP verification. The Day 12 QA Customer remains `email_verified=false` because the latest code expired unused
- Razorpay Test Mode payment capture. `UC-2026-000018` recorded an abandoned or failed payment and later reservation expiry. Development payment is not treated as Razorpay capture
- Online payment cancellation and refund
- Online order return and refund
- Historical unrefunded payment `UC-2026-000013` investigation. That order captured a Razorpay Test Mode card payment on 23 December 2026 and was cancelled three seconds later, before cancellation refunds were committed. The payment is still `paid` with `amount_refunded_paise=0` and no refund row
- Public Razorpay webhook verification, which requires a public HTTPS API

Historical records that remain relevant:

- `UC-2026-000015` is the completed Cash on Delivery return. The local refund of ₹899.00 did not call Razorpay
- Delivered Razorpay-labelled orders `UC-2026-000001` and `UC-2026-000005` were paid through the development payment path, not a live Razorpay capture

## Production configuration

Public deployment has not started. Day 13B creates the Railway and Neon resources after approval. The full procedure is in `docs/DEPLOYMENT.md`. When deployment is requested, the hosted environment needs:

- `APP_ENV=production` so cookies are `Secure`
- A long random `JWT_SECRET_KEY`
- Production `DATABASE_URL`, `CORS_ORIGINS`, `FRONTEND_URL` and `PUBLIC_API_BASE_URL`
- Google OAuth credentials and the production authorized redirect URI
- Brevo API key and verified sender
- Razorpay Test Mode keys until live payments are intentional. Live Mode is never enabled automatically
- `RAZORPAY_WEBHOOK_SECRET` and a public HTTPS webhook URL
- Persistent media storage for uploaded photographs
- FastAPI `/docs` and `/redoc` disabled automatically when `APP_ENV=production`
- `COOKIE_SAMESITE=none` because the Railway frontend and API hosts are cross-site
- No `.env` files, passwords, OTPs or API keys in Git

Razorpay cannot deliver webhooks to localhost. Local `RAZORPAY_WEBHOOK_SECRET` is unset, so unsigned webhook requests return `503 WEBHOOK_NOT_CONFIGURED`.

## Known limitations and remaining work

- Day 14 still needs the deferred live checks listed above. Those workflows are not marked as passed
- Historical order `UC-2026-000013` still needs investigation. Current cancellation code requests a verified refund for captured Razorpay payments
- External Razorpay webhook testing remains pending public HTTPS deployment
- Catalogue size is 57 active products. The earlier 100–150 photograph target was not reached
- Several published photographs remain cropped or styled with extra garments. See `docs/IMAGE_SOURCES.md`
- Each public product currently has one fixed colour
- Return refunds currently exclude shipping
- Receipts are demo/test PDFs and do not invent GST registration
- `accepted_by_provider` is not inbox delivery
- Brevo free-plan sending is published as 300 emails per day
- Development payment confirmation exists only when `APP_ENV` is not production
- Day 13A adds Docker, Compose, GitHub CI and the deployment guide. Railway, Neon and public deployment have not started
- Customer and Admin remain the only roles
