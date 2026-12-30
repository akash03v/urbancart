# UrbanCart deployment guide

This guide prepares Railway, Neon, GitHub, Brevo, Google OAuth and Razorpay Test Mode. It does not create cloud resources. Use generated public HTTPS URLs. Do not add a custom domain, Render or paid services without approval.

Day 14 still owns live OTP, Razorpay capture, refund, return, `UC-2026-000013` investigation and public webhook verification. Those checks are not marked as passed.

## Architecture

- GitHub holds the source and runs CI.
- Railway runs two services from this repository: the Next.js frontend and the FastAPI backend.
- Neon provides PostgreSQL with TLS.
- Catalogue photographs ship inside the frontend image under `frontend/public/catalog/` and `frontend/public/editorial/`.
- Admin uploads currently write to local disk under `MEDIA_ROOT`. Railway's default filesystem is ephemeral, so uploads need a persistent volume.
- Brevo sends transactional email. FastAPI keeps Google, Razorpay and Brevo secrets. The frontend receives only public URLs.

Railway GitHub integration can deploy after CI. Do not add a second automatic deployment pipeline unless that integration is unavailable.

## Estimated resources

Hobby or trial capacity is enough for a demo if it remains free or already approved:

- Frontend: 512 MB RAM, 0.5 vCPU
- Backend: 512 MB RAM, 0.5 vCPU
- Neon: the free PostgreSQL plan
- Media volume: 1 GB is enough until uploaded photographs grow

Do not upgrade to a paid plan without approval.

## Neon database

1. Create a Neon project only when Day 13B starts.
2. Copy the pooled or direct connection string.
3. Convert it to SQLAlchemy form:

```text
postgresql+psycopg://USER:PASSWORD@HOST/DB?sslmode=require
```

4. Store it only as the backend `DATABASE_URL`. Never put it in frontend variables.
5. Do not copy the local development database wholesale. It contains customer emails, order history and password hashes.

Safe initialization:

1. Run `alembic upgrade head` against Neon.
2. Run `python -m app.cli.seed_catalog` to load the catalogue.
3. Run `python -m app.cli.create_admin` with one-time `ADMIN_*` values, then remove those variables.
4. Do not import local users, orders, OTPs, refresh tokens or notification events.

The seed command is idempotent. It preserves catalogue rows and does not create sample customers.

## Railway services

Create two services from the GitHub repository after Day 13B approval.

### Backend

- Root directory: `backend`
- Builder: Dockerfile
- Health check path: `/api/v1/health`
- Readiness path: `/api/v1/health/ready`
- Public HTTPS URL: `https://<backend-host>`
- Start command: default image command, which binds `0.0.0.0:$PORT`
- Release command: `alembic upgrade head`
- Volume: mount a persistent volume at `/app/var/media`
- Set `MEDIA_ROOT=/app/var/media`

### Frontend

- Root directory: `frontend`
- Builder: Dockerfile
- Public HTTPS URL: `https://<frontend-host>`
- Build arguments and runtime variables:
  - `NEXT_PUBLIC_API_BASE_URL=https://<backend-host>/api/v1`
  - `API_BASE_URL=https://<backend-host>/api/v1`
- `NEXT_PUBLIC_API_BASE_URL` is visible in the browser. It must never contain secrets.

## Backend environment variables

```text
APP_ENV=production
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DB?sslmode=require
CORS_ORIGINS=https://<frontend-host>
JWT_SECRET_KEY=<long-random-secret>
JWT_ACCESS_TOKEN_MINUTES=15
JWT_REFRESH_TOKEN_DAYS=7
COOKIE_SECURE=true
COOKIE_SAMESITE=none
FRONTEND_URL=https://<frontend-host>
PUBLIC_API_BASE_URL=https://<backend-host>/api/v1
GOOGLE_CLIENT_ID=<google-client-id>
GOOGLE_CLIENT_SECRET=<google-client-secret>
GOOGLE_REDIRECT_URI=https://<backend-host>/api/v1/auth/google/callback
BREVO_API_KEY=<brevo-api-key>
BREVO_SENDER_EMAIL=<verified-sender>
BREVO_SENDER_NAME=UrbanCart
RAZORPAY_KEY_ID=<rzp_test_key_id>
RAZORPAY_KEY_SECRET=<razorpay-test-secret>
RAZORPAY_WEBHOOK_SECRET=<razorpay-webhook-secret>
RAZORPAY_MODE=test
MEDIA_BACKEND=local
MEDIA_ROOT=/app/var/media
```

Production refuses placeholder JWT secrets, localhost CORS, live Razorpay keys, missing webhook/Google/Brevo values, and `COOKIE_SAMESITE` other than `none`. Separate Railway hosts are cross-site, so auth cookies need `SameSite=None` and `Secure`.

`APP_ENV=production` also:

- Sets cookies to `Secure`
- Disables `/docs`, `/redoc` and `/openapi.json`
- Returns `404` for the development payment route

## Frontend environment variables

```text
NEXT_PUBLIC_API_BASE_URL=https://<backend-host>/api/v1
API_BASE_URL=https://<backend-host>/api/v1
```

## Google OAuth

1. Add the Railway backend callback: `https://<backend-host>/api/v1/auth/google/callback`
2. Keep the local callback for development.
3. Set `FRONTEND_URL` to the Railway frontend URL so Google returns to the public UI.

## Razorpay Test Mode

1. Keep the Dashboard in Test Mode.
2. Use `rzp_test_` keys only.
3. Set the webhook URL to `https://<backend-host>/api/v1/payments/webhook/razorpay`
4. Subscribe to `payment.authorized`, `payment.captured`, `payment.failed`, `order.paid`, `refund.created`, `refund.processed` and `refund.failed`.
5. Store the webhook secret only on the backend.

Live webhook delivery remains a Day 14 check.

## Brevo

Set `BREVO_API_KEY`, `BREVO_SENDER_EMAIL` and `BREVO_SENDER_NAME` on the backend only. A successful API response is provider acceptance, not inbox delivery.

## Health checks and rollback

- Liveness: `GET /api/v1/health`
- Readiness: `GET /api/v1/health/ready`
- Frontend: `GET /`

Rollback:

1. Redeploy the previous successful Railway deployment for the affected service.
2. Do not downgrade the Neon schema unless a migration is confirmed reversible and a backup exists.
3. Keep the previous frontend and backend versions compatible with the current Alembic head `e2f3a4b5c6d7`.

## Credential rotation before public deployment

Rotate these before Day 13B if they have been used on a shared machine or appeared in local tooling output:

- `JWT_SECRET_KEY`
- `GOOGLE_CLIENT_SECRET`
- `BREVO_API_KEY`
- `RAZORPAY_KEY_SECRET`
- `RAZORPAY_WEBHOOK_SECRET` after it is created
- Local database password if it will not be reused on Neon

Create fresh production values. Do not reuse local `.env` secrets on Railway.

## Local Docker

Docker Compose is for local verification only. It uses ports `13000`, `18000` and `5433` so it does not collide with the existing local apps or PostgreSQL.

```bash
docker compose up --build
```

Compose starts an isolated PostgreSQL volume. It does not migrate or modify the existing local `urbancart` database.
