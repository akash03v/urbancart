# UrbanCart handoff

This note records the current implementation state. It does not contain credential values.

## Current status

- Day 9 is committed and pushed: `b973c7b` — `Implement Razorpay payments, COD and refund management`.
- Day 10 is committed: `6bd77b0` — `Implement reviews, returns, receipts and admin analytics`.
- Day 11A storefront and catalogue work is implemented locally and is not pushed.
- Day 11B shopping pages and catalogue corrections are implemented locally and are not pushed.
- Day 10.5 email-provider migration remains postponed. Resend is unchanged.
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

Resend is used for order confirmation, successful online payment, shipment, delivery, cancellation, refund and return updates. Sends are deduplicated by `notification_events.event_key`. Email failure does not roll back checkout, payment, fulfilment or returns. `accepted_by_provider` is not treated as inbox delivery.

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

Resend credentials are configured. Return, refund and return-completion emails for the live QA order were attempted and recorded as `failed` with `provider_accepted = false`. The provider rejected the messages. Order and return processing still completed. Inbox delivery is not claimed.

## Pending external verification

- **Resend domain verification is pending.** The configured sender currently uses the Resend onboarding domain `resend.dev`. That domain can send only to addresses allowed by the provider. Customer inbox delivery is not verified. Configure a verified sender domain before expecting production email delivery.
- **External Razorpay webhook testing is pending.** Razorpay cannot deliver webhooks to localhost. Live webhook verification requires a public HTTPS API host and a configured webhook secret. Automated tests mock signatures and do not prove a live Razorpay delivery.

## Known limitations

- External Razorpay webhook delivery is pending public HTTPS deployment.
- Resend domain verification is pending; live notification attempts were rejected by the provider.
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
- Account and admin visual redesign remains Day 11C work.

## Next steps

1. Continue Day 11C with customer account and admin visual work when asked.
2. Configure a verified Resend sender domain before expecting customer inbox delivery.
3. Deploy a public HTTPS API before verifying live Razorpay webhooks.
4. Do not push Day 11 until the final Day 11 phase is complete.
