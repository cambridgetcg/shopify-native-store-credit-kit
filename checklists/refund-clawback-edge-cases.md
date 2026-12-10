# Engineering Checklist: 7 Production Edge Cases for Store Credit Refund Reversal

Issuing cashback on `orders/paid` is the easy 20%. Reversing cashback cleanly on `refunds/create` without double-debiting, leaking margin, or throwing `INSUFFICIENT_FUNDS` errors is the production 80%.

---

## 1. Partial Line-Item Refunds (Multi-Step)
Customers frequently return 1 item today and a 2nd item three days later.
- **Wrong:** Compute `refund_amount * cashback_pct` independently on each webhook without tracking cumulative returned subtotal. Rounding drift or shipping/tax refund amounts will over- or under-debit.
- **Right:** Recompute target total clawback from cumulative returned **eligible line-item subtotal** (excluding shipping & taxes unless your earn base included them), then subtract `already_clawed_back` using exact decimal math (see [`calculators/cashback_margin.py`](../calculators/cashback_margin.py)).

## 2. Already-Spent Credit (`INSUFFICIENT_FUNDS`)
A shopper earns `$10` credit on Order #1, spends `$6` on Order #2, and then returns Order #1.
- **Wrong:** Call `storeCreditAccountDebit` for `$10.00` blindly → Shopify rejects with `userErrors.code = INSUFFICIENT_FUNDS` and the entire debit fails, leaving `$4.00` unrecovered!
- **Right:** Query `customer.storeCreditAccounts` first, clamp the debit to `min(target_clawback, current_balance)` (`$4.00`), execute the debit cleanly, and record the `$6.00` shortfall in your audit ledger.

## 3. Credit-Funded Orders (Prevent Infinite Cashback Loops)
A customer places a `$100` order and pays `$40` with existing Store Credit + `$60` by card.
- **Rule:** Decide explicitly whether cashback earns on **cash-paid subtotal (`$60`)** or **full order subtotal (`$100`)**. Earning cashback on store-credit-funded spend compounds effective discount rates and enables circular self-funding loops if left unchecked.

## 4. Shipping-Only or Goodwill Partial Refunds
Support issues a `$15` shipping refund or `$10` delay adjustment without returning any line items.
- **Rule:** Check `refund_line_items` in the refund payload. If no eligible merchandise line items were refunded, do **not** claw back earned product cashback.

## 5. Multi-Currency Store Credit Accounts
Shopify maintains a separate `StoreCreditAccount` node per currency (`USD`, `GBP`, `EUR`, `CAD`, etc.).
- **Rule:** Always match `currencyCode` strictly to the currency of the original credit transaction. Debiting a `USD` amount against a `GBP` account returns `MISMATCHING_CURRENCY`.

## 6. Webhook Retries & Duplicate Deliveries
Shopify delivers webhooks with at-least-once semantics and retries on timeouts.
- **Rule:** Persist a unique idempotency constraint on `(shop_id, refund_id)` inside your database BEFORE executing `storeCreditAccountDebit`, and handle ambiguous HTTP timeouts by reconciling via [`graphql/credit-transactions.graphql`](../graphql/credit-transactions.graphql) rather than blindly retrying mutations.

## 7. Cancelled vs. Unfulfilled Orders
An order paid and cancelled before fulfillment triggers cancellation/refund events.
- **Rule:** Handle both `orders/cancelled` and `refunds/create` through the same idempotent ledger so an order cancelled 10 minutes after payment reverses 100% of issued credit cleanly without double-debiting.

---

*Further reading: [Handling Refunds & Store Credit Reversal on Shopify](https://rewardspro.io/guides/shopify-store-credit-refunds-and-fees/)*
