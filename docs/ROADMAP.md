# UrbanCart — Development Roadmap

This roadmap breaks UrbanCart into small phases. Each phase should be demoable. We implement **one phase at a time**, after you approve the planning documents.

Phase 1, Day 2 / Phase 2 and Day 3 / Phase 3 are complete. Day 4 / Phase 4 storefront browsing is implemented. Day 5 admin catalogue management is implemented and verified. Day 6 advanced inventory and customer listing is implemented and verified. Day 7 shopping bag, wishlist and coupons is implemented and verified. Day 8 addresses, checkout, pending orders, customer tracking and admin order management is implemented and verified. Day 9 Razorpay Test Mode payments are implemented. Checkout also supports Cash on Delivery. Day 10 reviews, returns, email notifications, demo receipts and admin analytics passed final local review. Day 11 is complete: fashion storefront, photographed catalogue, listing, product, bag, wishlist, checkout, customer account and admin dashboard. The live catalogue has 57 active products. Public products currently use one fixed colour. Day 10.5 migrated transactional email from Resend to Brevo. Day 12 development and automated QA are complete. Remaining live verification is deferred to Day 14 and is not marked as passed. Day 13A prepares Docker, CI and production configuration. The next milestone is Day 13B public deployment, after approval.

The frontend is a Next.js App Router project. There is no earlier React/Vite app to migrate.

---

## How to use this roadmap

For every phase:

1. Build only the listed scope.
2. Meet every acceptance criterion.
3. You click through the demo checklist.
4. You decide whether to commit.
5. Then we start the next phase.

If a phase is too large in practice, we split it. We keep acceptance criteria even when we want to move faster.

**Legend**

- **Backend** = FastAPI, database, tests. All business logic stays here.
- **Frontend** = Next.js App Router screens that call FastAPI REST APIs
- **Done** means the acceptance criteria pass locally on your Mac

---

## Phase 0 — Planning

**Status:** this document set, updated for Next.js.

**Deliverables**

- `docs/PROJECT_PLAN.md`
- `docs/ARCHITECTURE.md`
- `docs/DATABASE_DESIGN.md`
- `docs/API_SPECIFICATION.md`
- `docs/ROADMAP.md`

**Acceptance criteria**

- You have read the plan and confirmed or changed the open items in the project plan.
- The documents describe Next.js as the frontend and FastAPI as the only backend.
- No application code or dependency installs have started.

---

## Phase 1 — Project skeleton and health check

**Status:** implemented.

**Goal:** both apps start, talk to each other, and the backend can reach PostgreSQL.

**Scope**

- Create `backend/` and `frontend/` folders
- `.gitignore` covering `.env`, `.env.local`, Python caches, `node_modules`, `.next`, and build output
- Backend `.env.example` and frontend `.env.example` with **placeholders only**
- FastAPI app with `/api/v1/health` and `/api/v1/health/ready`
- PostgreSQL connection via SQLAlchemy
- Alembic initialised
- Next.js App Router + TypeScript + Tailwind shell with a simple home page
- Home page `fetch` to FastAPI `/health`
- CORS on FastAPI allowing `http://localhost:3000`
- README with local run steps (no secrets)

**Out of scope:** auth, products, Docker

**Acceptance criteria**

- `GET /api/v1/health` returns `ok`
- `GET /api/v1/health/ready` returns `200` when PostgreSQL is up
- Next.js home page shows that the API is reachable
- `.env` and `.env.local` are gitignored; example files contain no real passwords or keys
- Backend and frontend start with the commands written in the README
- Next.js has no database URL and no Razorpay secret

**Demo checklist**

- [ ] Start PostgreSQL, FastAPI, and Next.js
- [ ] Open the Next.js home page and see a healthy API status
- [ ] Stop PostgreSQL and confirm `/health/ready` fails clearly

---

## Phase 2 — Authentication and roles

**Status:** Day 2 complete. Authentication, Google sign-in, email verification and password recovery are implemented and manually tested.

**Goal:** a user can register, log in, stay logged in, and log out. Admin routes can be protected.

**Scope**

- `users` and `refresh_tokens` tables and migration
- FastAPI register, login, refresh, logout, `/auth/me`
- Password hashing with Argon2id
- JWT access tokens issued by FastAPI
- Refresh token rotation and hashed storage
- Admin creation CLI. Credentials come from prompts or optional `ADMIN_*` environment variables. They are never hardcoded.
- Google OAuth 2.0 / OpenID Connect authorization-code flow with state, nonce and PKCE
- Email verification with a six-digit OTP delivered through Brevo
- Password recovery with a hashed, single-use reset token
- Next.js register, login, logout, verify-email, forgot/reset password, Google linking, account and admin pages
- Logged-out users cannot open `/account`
- Backend tests for register, login, bad password, Google callback, OTP, password reset, and “customer cannot access a sample admin ping route”

Session tokens live in HttpOnly cookies. The frontend does not store them in `localStorage` or `sessionStorage`. Refreshing the page keeps the user signed in while the access or refresh cookie is still valid.

**Acceptance criteria**

- New customer can register and land logged in
- Wrong password shows a generic error
- Refresh issues a new access token
- Logout prevents further refresh
- Admin seed user can log in with role `admin`
- Access token is not stored in `localStorage`
- Next.js does not verify passwords or issue JWTs
- Google sign-in identifies users by Google subject and never silently merges by email
- New password accounts must verify email before sensitive actions
- Password reset revokes existing refresh tokens
- Tests listed above pass

**Demo checklist**

- [x] Register a customer
- [x] Refresh the page and remain able to load `/auth/me` (or log in again if refresh is memory-only; document which behaviour we shipped)
- [x] Log out
- [x] Log in as admin
- [x] Continue with Google
- [x] Verify email with the OTP
- [x] Reset a forgotten password

---

## Phase 3 — Catalogue data model and public product APIs

**Status:** Day 3 complete. Storefront UI is deferred.

**Goal:** the database can store categories, products, images, and variants, and the public API can list them.

**Scope**

- Migrations for categories, products, images, variants
- Public `GET /categories`, `GET /products`, `GET /products/{slug}`
- Search by name, brand and description
- Filter by category, size, colour, price and availability
- Sort by price and newest arrivals
- Pagination
- Featured products and new arrivals
- Idempotent seed command with 40+ fashion products
- Backend tests for list, filter, and 404 on unknown slug

**Frontend in this phase:** none. The storefront stays in Phase 4.

**Acceptance criteria**

- Seeded products appear in `GET /products`
- Draft and archived products do not appear
- Search and category filter change the result set
- Product detail includes variants and prices in paise
- Tests pass

**Demo checklist**

- [x] Open FastAPI `/docs` and list products
- [x] Filter by category
- [x] Open one product slug and see variants

---

## Phase 4 — Storefront UI

**Status:** implemented, awaiting approval. Colour switching and colour filters are hidden for now. The colour variant tables remain in PostgreSQL.

**Goal:** a visitor can browse UrbanCart like a shop.

**Scope**

- Next.js layout: header, footer, navigation
- Home page with featured products, loaded as a Server Component from FastAPI
- Product listing with search and filters in the URL
- Product detail page with a Client Component variant picker, price display in rupees, stock state
- Empty and error states
- Loading UI for catalogue pages
- Paise-to-rupee display helper with a unit test

**Acceptance criteria**

- Visitor can browse without logging in
- Choosing a variant updates the shown price and stock
- Out-of-stock variant cannot be added (button disabled; cart comes in Phase 5)
- Prices display with two decimal rupees
- Pages work at desktop width; layout remains usable on a narrow phone-width window
- Catalogue data comes from FastAPI, not from a Next.js database

**Demo checklist**

- [x] Browse home → listing → product detail
- [x] Search for a seeded product
- [x] Switch variant and confirm stock and SKU update. Seeded variants currently share one price per product, so the displayed rupee amount stays the same.

---

## Phase 5 — Cart and wishlist

**Status:** Day 7 guest and authenticated carts, wishlist pages, header counters, stock checks and guest-cart merge after login are implemented and verified. Checkout remains later.

**Goal:** a shopper can keep a cart and a wishlist, including as a guest.

**Scope**

- Migrations for carts, cart items, wishlists, wishlist items
- Guest carts and wishlists stored in PostgreSQL behind an HttpOnly guest cookie
- Authenticated carts and wishlists persist per user
- Guest cart and wishlist merge into the account after login
- FastAPI cart APIs and wishlist APIs
- Header badges in Next.js
- Cart page: change quantity, remove, see subtotal
- Wishlist page: remove, move to cart with a chosen variant
- Tests for stock limits, guest merge and duplicate wishlist items

**Acceptance criteria**

- Guests can add items to the bag without logging in
- Adding the same variant twice increases quantity
- Quantity cannot exceed stock
- Cart subtotal equals the sum of current variant prices returned by FastAPI
- Adding an item to the bag does not reduce stock
- Wishlist cannot store the same product twice
- Customer A cannot change customer B’s cart item

**Demo checklist**

- [x] Add a variant to the bag
- [x] Change a quantity
- [x] Save a product to the wishlist and move it to the bag

---

## Phase 6 — Profile and addresses

**Status:** Day 8 saved addresses, Indian PIN and phone validation, default address selection, and ownership checks are implemented. Profile update and password change were already complete.

**Goal:** the customer can manage the details checkout will need.

**Scope**

- Addresses table and APIs
- Profile read/update and password change in FastAPI
- Next.js account page with profile form and address book
- Default address behaviour
- Tests for ownership (cannot edit another user’s address)

**Acceptance criteria**

- Customer can add, edit, delete, and default an address
- Indian PIN codes are validated
- Password change requires the current password
- After password change, old refresh tokens no longer work

**Demo checklist**

- [ ] Update name and phone
- [x] Add a home address and mark it default
- [ ] Change password and log in with the new password

---

## Phase 7 — Coupons

**Status:** Day 7 coupon create, edit, activate, deactivate, apply and remove are implemented and verified. Day 8 reserves coupon usage at checkout and increments `times_used` only after payment is confirmed. Cancellation or reservation expiry releases the reservation.

**Goal:** admin can create coupons; customer can preview a discount.

**Scope**

- Coupons table
- Admin coupon create/list/update in FastAPI
- `POST /coupons/validate`
- Discount helper with paise rounding tests
- Simple Next.js admin coupons screen
- Checkout is still later; this phase only validates

**Acceptance criteria**

- Percent and fixed coupons calculate correctly in paise
- Expired, inactive, and below-minimum coupons are rejected
- Unknown codes do not leak extra information
- Customer token cannot create coupons
- Next.js displays the preview returned by FastAPI and does not recompute the official discount

**Demo checklist**

- [x] Admin creates a coupon in the dashboard
- [x] Customer with items in cart validates the code and sees the discount preview
- [x] Invalid coupon codes show an error and do not change the bag total

---

## Phase 8 — Checkout and pending orders

**Status:** Day 8 checkout, address snapshots, integer-paise totals, inventory reservations, unique order numbers and customer order pages are implemented.

**Goal:** checkout creates a pending order with frozen prices and a shipping snapshot. Payment comes in the next phase.

**Scope**

- Orders, order items, order status events
- `POST /checkout` without Razorpay first, **or** with a stubbed payment provider if that keeps the code cleaner
- Recalculate totals on FastAPI
- Next.js customer order list and detail pages
- Tests for empty cart, price snapshot, and total formula

**Note:** If stubbing Razorpay would cause throwaway code, Phase 8 and Phase 9 may be implemented as one coding session, but they remain two checklists. Prefer finishing order creation first, then attaching Razorpay.

**Acceptance criteria**

- Checkout requires login, a non-empty cart, and a valid address
- Order stores item snapshots
- Changing a product price afterwards does not change the order
- Customer sees the order as `pending_payment`
- Client-sent totals are ignored

**Demo checklist**

- [x] Place a checkout from the cart
- [x] Open order history and see the new order number

---

## Phase 9 — Razorpay test payments

**Status:** implemented. Mocked automated tests cover signature checks, capture, retries, webhooks, refunds and late payments. Test Mode keys are configured locally. External Razorpay webhook verification remains pending until public HTTPS deployment.

**Goal:** the customer can pay with a Razorpay test card, and the order becomes paid.

**Scope**

- Payments table
- Razorpay order creation on FastAPI
- Next.js Razorpay checkout widget
- `POST /payments/verify` with signature check in FastAPI
- FastAPI webhook endpoint with signature check and idempotency
- Stock decrease and cart clear only after successful payment
- Coupon `times_used` increment on paid orders
- Retry payment for pending orders
- Tests for bad signature, successful verify, and double verify

**Acceptance criteria**

- Test payment marks the order `paid`
- Invalid signature leaves the order unpaid and stock unchanged
- Calling verify twice does not reduce stock twice
- Razorpay key secret is absent from Next.js code, `NEXT_PUBLIC_` variables, and Git
- Paid order appears in customer history with status `paid`

**Demo checklist**

- [ ] Complete a Razorpay test payment
- [ ] Confirm stock dropped by the purchased quantity
- [ ] Confirm the cart is empty
- [ ] Confirm a tampered signature is rejected (can be shown via API test)

---

## Phase 10 — Order tracking and admin order management

**Status:** Day 8 customer order history, tracking timeline, eligible cancellation, admin order list/detail, fulfilment transitions, courier tracking and dashboard order statistics are implemented. Customer cancellation now requires a confirmation reason, stores that reason for administrators, and starts a verified Razorpay refund for paid eligible orders. Day 10 expands the timeline with stored timestamps, courier details and refund events.

**Goal:** customers can follow an order; admin can move it through fulfilment.

**Scope**

- FastAPI admin order list, detail, and status update
- Next.js customer order detail shows status timeline from `order_status_events`
- Legal status transitions only
- Next.js admin orders UI and customer tracking UI
- Tests for illegal transitions and customer access to another user’s order (`404`)

**Acceptance criteria**

- Admin can move `paid → processing → shipped → delivered`
- Customer sees each new status
- Customer cannot change status
- Admin cannot jump from `paid` to `delivered`

**Demo checklist**

- [x] As admin, mark an order shipped
- [x] As the customer, open the order and see shipped on the timeline

---

## Phase 11 — Reviews

**Status:** Day 10 verified-purchase reviews, rating summary, sorting, pagination and admin hide/restore passed final local review.

**Goal:** after delivery, the customer can review a product.

**Scope**

- Reviews table and APIs
- Product page shows average rating and review list
- Review form on delivered orders
- Admin can hide a review
- Tests: review blocked before delivery; second review blocked

**Acceptance criteria**

- Review form appears only for eligible delivered purchases
- Rating is 1–5
- Hidden reviews disappear from the public product page
- Average rating updates after a new visible review

**Demo checklist**

- [x] Deliver an order, submit a review, see it on the product page

---

## Phase 12 — Admin catalogue and inventory

**Status:** Day 5 complete. Day 6 inventory adjustments, movement history and the configurable low-stock threshold are implemented and verified.

**Goal:** admin can run the shop catalogue without touching the database by hand.

**Scope**

- FastAPI admin category, product, image, variant, and stock APIs (if not already built)
- Next.js admin UI: product table, product editor, stock editor, low-stock list
- Deactivate a product and confirm it vanishes from the public shop
- Tests for admin-only access and stock cannot go negative

**Acceptance criteria**

- Admin can create a product with at least one variant and upload photographs from the dashboard
- New product appears on the storefront when active
- Stock update is reflected on the product page
- Customer token receives `403` on admin catalogue APIs
- Unauthenticated requests receive `401`

**Demo checklist**

- [x] Create a product in admin
- [x] Find it on the public listing
- [x] Set stock to 0 and see out of stock on the product page

---

## Phase 13 — Admin customers and sales analytics

**Status:** Day 6 customer listing and profile views are implemented and verified. Day 10 admin analytics from PostgreSQL passed final local review, including date range, daily/weekly/monthly charts, bestsellers and category sales. Account disable remains later work.

**Goal:** admin can see who is buying and how the shop is doing.

**Scope**

- FastAPI admin customer list and detail
- Disable customer account
- Analytics summary endpoint
- Next.js admin dashboard cards: revenue, orders, customers, low stock, top products
- Tests for revenue counting only paid/fulfilled orders, not pending ones

**Acceptance criteria**

- Dashboard numbers match seeded or demo orders
- Disabled customer cannot log in
- Pending unpaid orders do not add to revenue
- Customer cannot open `/admin`

**Demo checklist**

- [ ] Open the customer list and a customer profile
- [ ] Open admin dashboard and explain each number
- [ ] Disable a test customer and confirm login fails

---

## Phase 14 — Hardening, tests, and portfolio polish

**Goal:** UrbanCart is stable enough to show to a client.

**Scope**

- Consistent error format on all endpoints
- README screenshots or demo script
- Fill gaps in backend tests
- Frontend tests for price formatting and auth protection
- Basic accessibility: labels on forms, alt text on images, keyboard-usable buttons
- Empty states and Next.js `not-found` page
- Manual pass of the full customer journey and admin journey
- Confirm Git history contains no `.env` files
- Confirm Next.js still has no database or payment-secret access

**Acceptance criteria**

- A new developer can follow the README and run the app
- Full journey works: register → browse → cart → coupon → pay → track → review
- Admin journey works: product → stock → order status → coupon → dashboard
- No known crash on invalid form input
- OpenAPI `/docs` matches the implemented routes

**Demo checklist**

- [ ] Run the full customer journey on a clean browser profile
- [ ] Run the admin journey
- [ ] Search the repo for accidental secrets

---

## Phase 15 — Docker (later)

**Goal:** one command starts database, backend, and frontend for demos.

**Scope**

- Dockerfiles for FastAPI and Next.js
- `docker-compose.yml` for local demo
- Document environment variables for Compose
- Keep real secrets out of Git; Compose reads from a local `.env`

**Acceptance criteria**

- `docker compose up` brings up a working shop
- Data persists in a named volume
- README explains start and stop

This phase starts only after Phase 14 and only when you ask for it.

---

## Suggested implementation order (summary)

```text
0  Plan          ← you are here
1  Skeleton (FastAPI + Next.js)
2  Auth
3  Catalogue API
4  Storefront UI
5  Cart + wishlist
6  Profile + addresses
7  Coupons
8  Checkout / pending orders
9  Razorpay
10 Tracking + admin orders
11 Reviews
12 Admin catalogue
13 Analytics + customers
14 Polish
15 Docker (later)
```

Frontend and backend move together so each phase can be shown in the browser.

---

## Migration note

The frontend was created as Next.js from the start. There was no earlier React/Vite app to migrate.

---

## Definition of done (every phase)

A phase is done only when all of the following are true:

1. Scope items are implemented.
2. Acceptance criteria pass.
3. New backend rules have at least one automated test where the phase lists tests.
4. No secrets were added to Git.
5. Shop rules remain in FastAPI.
6. You have seen the demo checklist, or you have told me to proceed anyway.

---

## Current approval checkpoint

Day 9 Razorpay Test Mode payments, cancellation refunds and Cash on Delivery are committed. Day 10 final review passed. Day 11 is complete: premium storefront chrome, listing, product detail, bag, wishlist, checkout, customer account and admin dashboard, with 57 active products and inspected local photographs. The 100–150 catalogue target was not reached. Day 10.5 migrated transactional email to Brevo. Day 12 development and automated QA are complete: announcement bar copy, header hydration, automated tests, customer and admin journeys, security checks and documentation. Manual live verification is deferred to Day 14 after public deployment. The deferred checks are fresh registration OTP verification, Razorpay Test Mode payment capture, online payment cancellation and refund, online order return and refund, historical unrefunded payment `UC-2026-000013` investigation, and public Razorpay webhook verification. Those workflows are not marked as passed. Day 13A prepares Dockerfiles, Compose, GitHub Actions and `docs/DEPLOYMENT.md`. The next milestone is Day 13B. Deployment has not started.
