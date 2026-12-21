# UrbanCart

UrbanCart is a premium fashion and lifestyle e-commerce platform with a Next.js frontend and a FastAPI backend. The catalogue covers men's fashion, women's fashion, footwear, bags and accessories.

Day 2 authentication is complete. Day 3 public catalogue APIs are complete. Day 4 / Phase 4 storefront browsing is implemented. Day 5 admin catalogue management is implemented and verified. Day 6 advanced inventory and customer management is implemented and verified. Day 7 shopping bag, wishlist and coupons is implemented and verified. The admin dashboard can manage products, categories, inventory, product photographs, customer records and coupons. Each public product currently has one fixed colour. Products without suitable photography stay unpublished until an administrator adds photographs and publishes them. Checkout and payments are not started.

Day 7 verification: 70 backend tests passed on isolated data; frontend lint, typecheck, 3 money tests and production build passed. Alembic is at `f6a7b8c9d0e1`. Live catalogue data was preserved. Browser and API checks covered guest bags, login merge, cart persistence, wishlist move-to-bag, coupon apply/remove, expired and usage-limit errors, and admin coupon create, edit and deactivate. Per-customer coupon redemption and `times_used` increment wait until paid checkout. Google login merge and register merge were not exercised in the live browser.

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
cp .env.example .env   # then edit DATABASE_URL, JWT_SECRET_KEY, Google and Resend values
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

## Resend email credentials

Registration OTPs and password-reset emails stay disabled until these values are set:

```bash
RESEND_API_KEY=
RESEND_FROM_EMAIL=
```

How to obtain them:

1. Create an account at [https://resend.com](https://resend.com).
2. Open [API Keys](https://resend.com/api-keys) and create a key with sending access.
3. Add and verify a domain you own at [https://resend.com/domains](https://resend.com/domains).
4. Set `RESEND_FROM_EMAIL` to an address on that verified domain, for example `UrbanCart <noreply@your-domain.com>`.
5. Put the API key in `RESEND_API_KEY` in `backend/.env`.
6. Restart FastAPI.

If these values are missing, registration and password recovery return a configuration error. UrbanCart does not pretend that an email was sent.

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
- http://localhost:3000/admin
- http://localhost:3000/admin/products
- http://localhost:3000/admin/categories
- http://localhost:3000/admin/inventory
- http://localhost:3000/admin/customers
- http://localhost:3000/admin/coupons

Admin pages require an administrator session. Uploaded product photographs are stored by FastAPI under `MEDIA_ROOT` (default `backend/var/media`) and served from `/media/...`. Next.js rewrites `/media` to FastAPI. Existing catalogue photographs under `/catalog` are unchanged.

Frontend checks:

```bash
cd frontend
npm run lint
npm run typecheck
npm test
npm run build
```

## Repository layout

```text
urbancart/
  backend/     FastAPI modular monolith
  frontend/    Next.js App Router app
  docs/        Planning documents
```

Next.js calls FastAPI REST APIs. FastAPI is the only application that connects to PostgreSQL.
