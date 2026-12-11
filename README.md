# Shopify Native Store Credit Kit

Open-source developer & Shopify agency reference kit for building retention, cashback, and refund-safe loyalty programs directly on **Shopify's native Store Credit Admin GraphQL API** under **New Customer Accounts**.

No points ledgers. No single-use coupon code conflicts. Zero third-party storefront cookies.

---

## Why Native Store Credit?

Legacy Shopify loyalty apps convert artificial "points" into single-use discount codes. That creates three recurring merchant headaches:
1. **Checkout friction & stacking conflicts:** Customers forget codes or hit Shopify's discount combination limits during sales/BFCM.
2. **Theme bloat & cookies:** Heavy third-party launcher scripts drop tracking cookies and degrade Online Store 2.0 Core Web Vitals (LCP / INP).
3. **Partial refund leakage:** When shoppers return part of an order, coupon/points ledgers often fail to reverse unearned rewards cleanly.

Shopify's **native Store Credit** solves all three: balances live directly inside Shopify Admin per currency, display natively in **New Customer Accounts**, and apply in one click at Shopify Checkout / Shop Pay — stacking cleanly with promotional discount codes.

---

## What's Inside

### 1. Verified Shopify Admin GraphQL Operations (`graphql/`)
Ready-to-use `.graphql` documents with required access scopes, estimated GraphQL query costs, and error-handling guidance:

| File | Operation | Required Scopes | Approx. Cost |
|---|---|---|---:|
| [`graphql/credit-customer.graphql`](graphql/credit-customer.graphql) | `storeCreditAccountCredit` | `write_store_credit_account_transactions` | ~14 |
| [`graphql/debit-customer.graphql`](graphql/debit-customer.graphql) | `storeCreditAccountDebit` | `write_store_credit_account_transactions` | ~14 |
| [`graphql/customer-balances.graphql`](graphql/customer-balances.graphql) | `customer.storeCreditAccounts` | `read_customers`, `read_store_credit_accounts` | ~24 |
| [`graphql/credit-transactions.graphql`](graphql/credit-transactions.graphql) | `storeCreditAccounts.transactions` | `read_customers`, `read_store_credit_accounts`, `read_store_credit_account_transactions` | ~544 |

### 2. Zero-Dependency Margin & Refund Calculators (`calculators/`)
Tested Python 3 and Node.js (ESM) libraries + CLIs for modeling real merchant economics before launching a program:
- **Cashback vs. Upfront Discount Code:** Computes true blended effective discount rate accounting for repeat purchase rate, credit redemption rate, and repeat-order AOV.
- **Partial Refund Clawback Math:** Calculates exact proportional cashback reversal on partial item returns (excluding tax, shipping, and already-returned line items, floored cleanly at available balance).
- **Paid VIP Pass Break-Even:** Shows how many orders per period make a sellable Paid VIP Pass self-funding for both shopper and store.

#### Quick CLI Examples

```bash
# Python 3 (stdlib only)
python3 calculators/cashback_margin.py compare --aov 85 --cashback-pct 10 --repeat-rate 0.35 --redemption-rate 0.70 --gross-margin-pct 60

# Node.js 20+ (stdlib only)
node calculators/cashback-margin.mjs compare --aov 85 --cashback-pct 10 --repeat-rate 0.35 --redemption-rate 0.70 --gross-margin-pct 60
```

```bash
# Partial refund clawback example ($200 order -> $120 returned, 5% cashback)
python3 calculators/cashback_margin.py refund --eligible-subtotal 200 --returned-subtotal 120 --cashback-pct 5 --current-balance 10
```

### 3. Agency & Merchant Operational Checklists (`checklists/`)
- [`checklists/new-customer-accounts-migration.md`](checklists/new-customer-accounts-migration.md) — Step-by-step Shopify Admin checklist for enabling New Customer Accounts and native Store Credit visibility.
- [`checklists/points-to-store-credit-migration.md`](checklists/points-to-store-credit-migration.md) — Clean playbook for migrating brands off legacy points/coupon apps (Smile.io, Yotpo, LoyaltyLion, etc.) without liability shocks.
- [`checklists/refund-clawback-edge-cases.md`](checklists/refund-clawback-edge-cases.md) — The 7 production webhook & ledger edge cases every store-credit engineer must handle.
- [`checklists/os2-theme-performance-audit.md`](checklists/os2-theme-performance-audit.md) — Auditing loyalty & retention widgets for Online Store 2.0 performance, zero theme edits, and zero cookies.

---

## Running Tests

```bash
python3 -m unittest discover -s calculators -p "test_*.py" -v
node --test calculators/cashback-margin.test.mjs
```

---

## Companion Guides & Turnkey Shopify App

Maintained by **Cambridge TCG Limited** (London), the team behind **[RewardsPro](https://rewardspro.io/)** — a commercial Shopify app that automates native Store Credit cashback, spend-based VIP tiers, Paid VIP Passes, and item-level refund reversal with a zero-cookie OS 2.0 storefront embed and zero stored customer PII.

- **Interactive Storefront Widget Preview & Cashback Margin Calculator:** https://rewardspro.io/
- **Shopify Admin Store Credit & Retention Guides:** https://rewardspro.io/guides/
- **Shopify App Store Listing (36 languages + password-free Live Demo Store via "View demo store"):** https://apps.shopify.com/rewards-pro
- **60s Overview Video (YouTube):** https://youtu.be/1d9BK8TOvoU
- **90s Setup, Paid Orders & Refund Clawback Tutorial (YouTube):** https://youtu.be/MocDDi7RYE8
- **Pricing Transparency:** Core cashback, no order caps, and spend-based VIP tiers start on the Free plan ($0/mo; stores fund the cashback they give), alongside Growth ($29/mo) and Pro ($79/mo) plans for scaling brands adding Paid VIP Passes. Full terms: https://rewardspro.io/help/#cost

---

## License

[MIT](LICENSE) © 2026 Cambridge TCG Limited. Contributions and agency field notes are welcome via pull requests and issues.
