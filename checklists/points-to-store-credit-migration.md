# Playbook: Migrating from Legacy Points Apps to Native Shopify Store Credit

Moving off a points-and-coupon loyalty app (Smile.io, Yotpo Loyalty, LoyaltyLion, Rivo, etc.) onto Shopify's native Store Credit removes coupon-stacking conflicts, cuts storefront JavaScript bloat, and gives customers real balances inside Shopify Admin.

---

## Phase 1 — Export & Liability Audit (Days 1–2)

- [ ] **Export customer point balances** (CSV: `email`, `shopify_customer_id`, `points_balance`, `vip_tier`, `last_order_date`).
- [ ] **Export recently redeemed legacy coupon codes** (CSV: `order_id`, `customer_email`, `discount_code`, `redeemed_value`, `order_date` covering at least one full return window, e.g. 30–60 days) so support can resolve pre-cutover returns after the legacy app is uninstalled.
- [ ] **Calculate true cash liability:** Convert points to store-credit currency value using your existing redemption rate (e.g., `100 pts = $1.00`).
- [ ] **Apply a clean activity cut-off (optional & legal-checked):** Decide whether dormant balances (e.g., `< $1.00` or inactive `> 24 months` where permitted by local consumer law) are rounded up to a courtesy threshold or expired cleanly with advance notice.
- [ ] **Confirm currency alignment:** Shopify Store Credit accounts are strictly **per currency**. Group international customers by their primary shopping currency before batch-crediting.

---

## Phase 2 — Cutover Preparation (Days 3–5)

- [ ] **Enable New Customer Accounts & Store Credit visibility** (see [`new-customer-accounts-migration.md`](new-customer-accounts-migration.md)).
- [ ] **Configure ongoing cashback & spend-based VIP tiers** (e.g., `3%` Base, `5%` Silver, `8%` Gold) so new orders start earning native Store Credit automatically on cutover day.
- [ ] **Set up item-refund reversal** so partial and full refunds automatically debit unearned credit.
- [ ] **Prepare customer announcement email (2 touches):**
  - *T-7 days:* "We're upgrading your points into real Store Credit — no more coupon codes at checkout."
  - *Cutover day:* "Your `$XX.XX` Store Credit is live — log in with your email and apply it in 1 click at checkout (even during sales)."

---

## Phase 3 — Cutover Execution (Day 6)

- [ ] **Pause earning rules** in the legacy points app so customers don't double-earn during import.
- [ ] **Batch-credit migrated balances** via `storeCreditAccountCredit` (always keyed by deterministic migration idempotency keys per customer!).
- [ ] **Remove legacy app embed & leftover Liquid snippets** (`snippets/smile-*`, `snippets/yotpo-*`, etc.) and verify PageSpeed / Lighthouse improvement.
- [ ] **Uninstall legacy app** after verifying migrated totals match Shopify Admin customer balances.

---

## Phase 4 — Post-Cutover Straddling Returns (First Return Window)

- [ ] **Handle returns on pre-cutover coupon-redeemed orders without keeping the legacy app alive:** When a shopper returns an order placed just before cutover that redeemed a legacy points coupon code, refund the card tender normally in Shopify Admin, look up the redeemed coupon value in the exported CSV from Phase 1, and re-issue that value directly as native Shopify Store Credit via `storeCreditAccountCredit` (or in 1 click from the customer profile in Shopify Admin).
- [ ] **Record the store credit transaction ID, returned line item, and amount against the original order:** Immediately log the resulting Store Credit transaction ID (or Admin credit timestamp/reference) alongside the specific returned item/SKU and credited amount on the original pre-cutover order (e.g., in an order note, metafield, or the retained export CSV). Logging the item and amount next to each credit ID lets support distinguish a legitimate second partial return (e.g., jeans returned Monday, shirt returned Friday) from a duplicate ticket arriving across email and live chat — preventing both accidental double-crediting and false rejections.
- [ ] **Retire the legacy export cleanly:** Once one full return window (e.g., 30–60 days) has elapsed post-cutover, delete the temporary redeemed-coupon CSV so no unnecessary customer export lingers outside Shopify.

*(Straddling-return & duplicate-ticket safeguard contributed by [Ivan Lapsa](https://www.linkedin.com/in/ivanlapsa/).)*

---

*Companion comparison & calculator: [Shopify Store Credit vs. Points & Discount Codes](https://rewardspro.io/guides/store-credit-vs-points-shopify/)*
