# UrbanCart handoff

This note records the current implementation state. It does not contain credential values.

## Current status

- Day 9 is committed and pushed: `b973c7b` — `Implement Razorpay payments, COD and refund management`.
- Day 10 is committed: `6bd77b0` — `Implement reviews, returns, receipts and admin analytics`.
- Day 11A, Day 11B and Day 11C are complete. Day 11A and Day 11B were committed locally as `df868da` and `73e90ed`. Day 11C is the final Day 11 commit.
- Day 10.5 migrated transactional email from Resend to Brevo.
- Day 12 development and automated QA are complete. Manual live verification is deferred to Day 14 after public deployment.
- Unverified OTP, Razorpay capture, refund, return and webhook checks are not marked as passed.
- Live catalogue: 57 active, 97 draft, 1 archived. Live records after Day 12 QA: 15 users, 18 orders, 1 review, 1 return.
- Roles remain `customer` and `admin` only.
- Day 13A prepares Docker, GitHub CI and production configuration. Public deployment has not started.
- Next milestone: Day 13B, after approval to create Railway and Neon resources.
- Review the storefront at `http://localhost:3000`. The API CORS origin is `http://localhost:3000`.

## Day 9 close

Verified Razorpay Test Mode configuration, Cash on Delivery, cancellation, refunds and payment retry in the previous milestone. Payment-related tests and the full backend suite passed before the Day 9 commit.

External Razorpay webhook verification remains pending until UrbanCart is deployed on a public HTTPS host. Razorpay cannot deliver webhooks to localhost. The local webhook secret is unset. Automated tests mock Razorpay signatures and do not prove a live webhook delivery.

Tracked files and Git changes were audited for exposed secrets. `.env` files are gitignored. Example env files contain placeholders only.

## Day 10 implementation

### Reviews and ratings

- 1–5 star ratings and written reviews.
- Reviews require a verified customer, a delivered order, and the purchased product.
- One review per customer and product.
- Customers can edit and delete their own reviews.
- Product pages show average rating, distribution and count, with sorting and pagination.
- Administrators can hide or restore reviews.
- No sample or fabricated reviews were inserted.

### Order tracking

The customer and admin timelines use stored `order_status_events`. They show placed, confirmed, processing, shipped, delivered, cancelled and refund events where those records exist. Courier and tracking values appear only when an administrator recorded them.

### Returns

- Administrators can enable returns and set a window of 1–90 days.
- Customers can request returns for remaining delivered quantities, with a required reason and optional comments.
- Customers can see return history and status.
- Administrators can approve, reject, inspect and complete returns.
- Completing a collected Cash on Delivery return records a local processed refund and never calls Razorpay. A later return on the same collected COD order can refund the remaining merchandise after the first partial refund.
- Completing an online return uses the existing Razorpay refund verification path.
- Inventory is restored once. Duplicate returns and repeated complete calls are blocked or idempotent.
- Every customer and admin return action writes a `return_audit_events` row.

### Email notifications

Brevo is used for registration OTP, password recovery, order confirmation, successful online payment, shipment, delivery, cancellation, refund and return updates. Sends are deduplicated by `notification_events.event_key`. Email failure does not roll back checkout, payment, fulfilment or returns. `accepted_by_provider` is not treated as inbox delivery.

### PDF receipts

Owners can download a demo PDF receipt. Receipts include order number, date, items, quantities, discount, shipping, total and payment method. They are labelled `DEMO / TEST RECEIPT` and state that GST registration and merchant tax details are not provided.

### Admin analytics

The admin overview reads PostgreSQL for orders, paid revenue, cancelled orders, refunds, customers and low-stock products. Date filters and daily, weekly and monthly series are available, along with bestsellers and category sales. Test revenue, refunded amounts and uncollected Cash on Delivery are separate from paid revenue. Values are not hardcoded.

## Schema

Live Alembic head: `e2f3a4b5c6d7`. The Day 10 migration adds return settings, review/return/notification tables and the inventory `return` reason. Existing data was preserved. The live store still has 15 orders.

## Final Day 10 review

The final review re-read the uncommitted Day 10 code, recomputed live PostgreSQL totals, rechecked authorization, and re-ran regression.

Live order `UC-2026-000015`:

- Delivered Cash on Delivery, collected, then returned.
- Merchandise refund `89900` paise matched the item line. Shipping `9900` paise was not refunded.
- Payment `amount_refunded_paise` is `89900` of `99800`. No Razorpay refund id was stored.
- Inventory restored once: `HARBOURCOT-WHI-M` `5 → 6`.
- Return audit: requested, approved, inspecting, completed.

Independent SQL matched admin analytics:

- paid revenue `99800` paise
- test revenue `550510` paise
- refunded `89900` paise
- uncollected COD `0`
- cancelled orders `11`
- customers `9`

Unauthenticated requests to analytics, admin returns, admin reviews, customer returns, receipts and own reviews returned `401`.

During this review a collected COD order could skip a second merchandise refund after the first partial refund, because payment status was no longer `paid`. That path now accepts `paid` and `partially_refunded`, caps the refund at the remaining collected amount, and is covered by an automated test.

## Test results actually run

- Backend: `113 passed`
- Frontend lint: passed
- Frontend TypeScript: passed
- Frontend unit tests: `11` passed
- Production `next build`: passed
- Health: API `ok`, database connected

Day 10 automated tests cover review eligibility and duplicates, review ownership, admin hide, COD return refund and single stock restore, a second COD refund after a partial refund, return ownership, receipt ownership and demo labelling, analytics authorization and uncollected COD, and notification failure without blocking checkout.

## Browser review actually performed

Desktop and mobile viewports on `http://localhost:3000`:

- Harbour Cotton Crew Tee showed `5.00` from 1 verified purchase after the delivered COD review.
- Admin hide removed that review from the public page; restore returned it.
- Order `UC-2026-000015` timeline showed placed, confirmed, processing, shipped with `Delhivery · COD015`, delivered, and the local COD return refund.
- Owner receipt download returned HTTP 200 and a PDF containing `DEMO / TEST RECEIPT`.
- The return moved through requested, approved, inspecting and completed.
- Customer `/account/returns` showed the completed request and audit trail.
- Admin analytics showed 15 orders, paid revenue `₹998.00`, cancelled 11, refunded `₹899.00`, customers 9, low-stock products 4, test revenue `₹5,505.10`, uncollected COD `₹0.00`.
- Monthly granularity grouped the same live totals under `2026-12-01`.
- Unauthenticated analytics and receipt requests returned `401`.

Stock for `HARBOURCOT-WHI-M` moved from 5 to 6 once after the return completed. The COD payment is `partially_refunded` because the `₹99.00` shipping charge was not included in the merchandise refund.

## Email result

Day 10 live Resend attempts were rejected by the provider. Day 10.5 replaced that sender with Brevo. See the Day 10.5 section for current delivery results.

## Pending external verification

- **External Razorpay webhook testing is pending.** Razorpay cannot deliver webhooks to localhost. Live webhook verification requires a public HTTPS API host and a configured webhook secret. Automated tests mock signatures and do not prove a live Razorpay delivery.

## Known limitations

- External Razorpay webhook delivery is pending public HTTPS deployment.
- Return refunds exclude shipping.
- Analytics customer and low-stock counts are current totals, not filtered by the selected date range.
- Best-seller and category quantities include non-cancelled orders, including test orders.
- Orders created before Day 10 were not backfilled with notification events.
- Product review lists load on the client, so a short empty state can appear before the first fetch completes.
- Live Razorpay Test Mode capture and refund against Razorpay's servers were not re-run during this Day 10 review. COD return refunds were verified locally.

## Day 11A implementation

- Shared fashion design tokens, header, announcement bar, footer and product cards.
- Homepage uses live catalogue rails and working category, search, account, wishlist and bag links.
- Catalogue seed remains idempotent and publishes a product only when `PHOTOGRAPHY` contains an inspected local image.
- Live catalogue after Day 11A: 54 active, 97 draft, 1 archived. Before this phase: 19 active, 102 draft, 1 archived.
- Existing orders, users, reviews, returns and `HARBOURCOT-WHI-M` stock `6` were preserved.
- No Alembic migration was required.
- Image sources and licences are recorded in `docs/IMAGE_SOURCES.md` and `docs/catalog_image_manifest.json`.

## Day 11A verification actually run

- Backend: `113 passed`
- Frontend lint: passed
- Frontend TypeScript: passed
- Frontend unit tests: `11` passed
- Production `next build`: passed
- Browser: desktop header and new-arrivals cards, mobile homepage and category menu, search to Vera Paperbag Jeans, matching PDP photograph, add to bag and remove from bag
- Unpublished North Studio Black Hoodie returns API `404` and the existing storefront unavailable message

## Day 11A remaining limitations

- The 100–150 product target was not reached. Accuracy was kept ahead of count.
- Several published photographs are cropped or styled with extra garments. See `docs/IMAGE_SOURCES.md`.

## Day 11B implementation

- Harbour Crew Sweatshirt is recategorised to Men's Sweatshirts.
- Women's Trousers now has three published products with inspected local photographs: Meadow Wide-Leg Trousers, Sand Wide-Leg Trousers and Lumen Rose Tapered Trousers.
- Empty customer-facing categories, including Men's Hoodies and Men's Jeans, are hidden from navigation and listing filters.
- Shop, category, search, product detail, bag, wishlist and checkout pages use the Day 11A storefront identity.
- Product pages show catalogue sizes, stock, shipping and return settings, verified reviews and related catalogue products. Size guides list catalogue sizes only and do not invent measurements.
- Checkout still uses the existing preview, place-order, Razorpay Test Mode and Cash on Delivery architecture. Order confirmation stays on `/orders/{orderNumber}`.
- Public `GET /api/v1/storefront/settings` supplies shipping and return copy. No Alembic migration was required.
- Live catalogue after Day 11B: 57 active, 97 draft, 1 archived. Existing orders, users, reviews and `HARBOURCOT-WHI-M` stock `6` were preserved.

## Day 11B verification actually run

- Backend: `114 passed`
- Frontend lint: passed
- Frontend TypeScript: passed
- Frontend unit tests: `11` passed
- Production `next build`: passed
- Browser on `http://localhost:3000`: Women's Trousers listing, search plus colour filter, sweatshirt category, mobile filter and sort drawers, product size selection, image zoom, size guide, add to bag, wishlist save and move-to-bag, quantity decrease, remove, coupon error feedback, checkout address selection, Razorpay Test Mode and Cash on Delivery selection
- Full payment capture, refund and return flows were not re-run in this phase

## Day 11B remaining limitations

- The 100–150 product target was not reached. Accuracy was kept ahead of count.
- Several published photographs remain cropped or styled with extra garments. See `docs/IMAGE_SOURCES.md`.
- Successful coupon application was not browser-verified because the live store currently has no active coupon.

## Day 11C implementation

- Customer account pages use a shared account navigation for overview, orders, addresses, reviews, returns, wishlist and logout.
- Account overview, profile, addresses, order history, order details, tracking, payment and refund information, demo receipts, cancellation, returns and reviews keep the existing APIs and add consistent panels, status chips and empty states.
- Account review editing uses an inline form instead of `window.prompt`.
- Admin navigation, tables, forms, status indicators and confirmation dialogs were restyled for denser management use. Analytics still come from PostgreSQL.
- Storefront header, footer, empty states, product purchase controls and cancel dialogs were aligned with the same tokens. Buttons sit in a CSS layer so responsive `hidden` utilities can override them.
- Footer account links wait for client hydration so signed-in and signed-out markup stay consistent.
- Oversized catalogue and editorial JPEGs were recompressed. No additional draft products were published.
- Live catalogue after Day 11C: 57 active, 97 draft, 1 archived. Existing users (`12`), orders (`15`), reviews (`1`), returns (`1`) and `HARBOURCOT-WHI-M` stock `6` were preserved.
- No Alembic migration was required.

## Day 11C verification actually run

- Backend: `114 passed`
- Frontend lint: passed
- Frontend TypeScript: passed
- Frontend unit tests: `11` passed
- Production `next build`: passed
- Browser on `http://localhost:3000`, signed in as the existing Day 8 QA administrator: account overview, orders, addresses, reviews and returns; order `UC-2026-000015` timeline, refund information and demo receipt PDF (`application/pdf`, HTTP 200); admin overview live totals of 15 orders, ₹998 paid revenue, 57 published products, 97 draft products, 9 customers and 4 low-stock products; admin products, inventory, orders, customers, coupons, reviews, returns, categories and the new-product form; shop listing with 57 pieces; search for jeans; Harbour tee product page, add to bag and remove; checkout with an item showing address selection, Razorpay Test Mode and Cash on Delivery; login redirect for the signed-in administrator.
- Responsive checks: desktop 1280, tablet 768 and mobile 390. Homepage, shop, account and admin had no page-level horizontal overflow after the header tooltip and account navigation fixes. Mobile shop filter drawer and admin menu opened. Admin product tables scrolled inside the table wrapper.
- Full payment capture, refund, return creation and inbox email delivery were not re-run in this phase.

## Day 11C remaining limitations

- The 100–150 product target was not reached. Accuracy was kept ahead of count.
- Several published photographs remain cropped or styled with extra garments. See `docs/IMAGE_SOURCES.md`.
- Successful coupon application was not browser-verified because the live store currently has no active coupon.
- Cancellation was not exercised in Day 11C because the signed-in QA orders were already delivered or cancelled.
- Browser review used an administrator session, not a separate customer-only account.
- Full end-to-end QA remains scheduled for Day 12.

## Day 10.5 implementation

- FastAPI now sends transactional email through `POST https://api.brevo.com/v3/smtp/email` with the `api-key` header.
- Configuration uses `BREVO_API_KEY`, `BREVO_SENDER_EMAIL` and `BREVO_SENDER_NAME` in `backend/.env`. The sender display name is UrbanCart.
- Existing HTML templates, OTP rules, password-reset rules and notification deduplication are unchanged.
- Provider acceptance requires HTTP 201 and a `messageId`. Timeouts, invalid credentials, permission errors, rate limits and other provider failures raise a delivery error. Sends are not retried automatically.
- API keys, OTP values, reset tokens and email bodies are not logged.
- Resend-specific application configuration was removed. Unused local Resend keys were deleted from `backend/.env`. The external Resend credentials were not revoked.

## Day 10.5 verification actually run

- Backend: `125 passed`
- Live API reported `email_delivery: true` after restart
- The restricted Brevo key could send mail. Account and sender listing returned `403 permission_denied`, which matches a transactional-only key
- Registration OTP for a Gmail alias was accepted, confirmed in the Gmail inbox, and verified
- Password recovery emails were confirmed in the Gmail and `vit.edu` inboxes
- COD order `UC-2026-000016` confirmation and later cancellation were recorded as `accepted_by_provider`. Brevo recorded both messages as delivered to the Gmail test inbox
- Payment, refund and return emails remain covered by automated tests. Full Day 12 workflow QA was not re-run
- Catalogue remained 57 active, 97 draft, 1 archived. Reviews `1` and returns `1` were preserved. `HARBOURCOT-WHI-M` stock returned to `6` after the verification order was cancelled. Users are `14` and orders are `16` because Day 10.5 created verification accounts and one cancelled order

## Day 10.5 remaining limitations

- Brevo may rewrite a freemail sender such as Gmail
- Free-plan sending is published as 300 emails per day. Remaining credits were not readable with the restricted key
- Inbox placement is not guaranteed
- A stored Gmail customer address that is not a real mailbox hard-bounced with Gmail `550-5.1.1`
- Railway deployment will need `BREVO_API_KEY`, `BREVO_SENDER_EMAIL` and `BREVO_SENDER_NAME`

## Day 12 verification actually run

- Backend: `125 passed`
- Frontend lint, TypeScript, `11` unit tests and production `next build`: passed
- Live Alembic head: `e2f3a4b5c6d7`
- Announcement bar copy verified in the browser
- Header hydration fix keeps bag and wishlist counts at `0` until client auth state is ready
- Customer-only journey, admin screens, COD create/cancel, tampered checkout total, Razorpay start/failure/retry, CSRF, JWT, CORS, unsigned webhook `503`, customer admin denial and catalogue search binding were checked
- Google OAuth start redirected to Google. An already-linked Google customer signed in at 00:51 IST on 26 December 2026
- Tracked files contain no `.env`, passwords, OTPs or API keys. `backend/.env` and `frontend/.env.local` are gitignored

Day 12 is marked development and automated QA complete. Manual verification is deferred.

## Day 14 pending live checks

These checks are deferred and are not marked as passed:

1. Fresh registration OTP verification.
2. Razorpay Test Mode payment capture.
3. Online payment cancellation and refund.
4. Online order return and refund.
5. Historical unrefunded payment `UC-2026-000013` investigation.
6. Public Razorpay webhook verification.

## Day 12 remaining limitations

- Day 12 QA Customer `email_verified` is still false. The latest OTP expired unused
- Day 12 Razorpay Test Mode capture did not occur. `UC-2026-000018` failed or was abandoned, then expired
- Historical `UC-2026-000013` is a captured Razorpay Test Mode payment cancelled on 23 December 2026 before refunds were committed. It is still `paid` with no refund row
- Completed live return remains the Cash on Delivery order `UC-2026-000015`
- Delivered orders `UC-2026-000001` and `UC-2026-000005` used development payment, not Razorpay capture
- Catalogue photography limits from Day 11 remain
- Deployment has not started

## Next steps

1. Day 13B: create Railway and Neon resources only after approval. Follow `docs/DEPLOYMENT.md`.
2. Day 14: complete the deferred live verification listed above.
3. Rotate JWT, Google, Brevo and Razorpay secrets before public deployment if they were used locally.
4. Do not treat development payment as Razorpay capture.
