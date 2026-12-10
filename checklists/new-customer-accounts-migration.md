# Checklist: Enabling Shopify New Customer Accounts & Native Store Credit

Native Shopify Store Credit requires **Customer accounts** (formerly "New Customer Accounts" — passwordless one-time email code / Shop login) rather than Legacy password accounts.

---

## Pre-Switch Audit (Agency Safety Check)

- [ ] **Check subscription portals:** Confirm your subscription app (Skio, Appstle, Seal, Loop, Recharge) supports Shopify Customer Account UI Extensions rather than relying strictly on legacy `/account` Liquid templates.
- [ ] **Check B2B / wholesale apps:** Confirm any wholesale pricing or tag-gated apps are compatible with New Customer Accounts.
- [ ] **Audit hardcoded theme links:** Search theme Liquid files for hardcoded `/account/login` or `/account/register` URLs; update them to use Shopify's standard `routes.account_login_url` / `routes.account_url`.
- [ ] **Check custom account branding:** Open **Settings → Checkout → Customize** to match logo, accent colors, and typography on the hosted Customer Account pages.

---

## Step-by-Step Activation in Shopify Admin

1. [ ] Go to **Shopify Admin → Settings → Customer accounts**.
2. [ ] Under **Accounts in online store and checkout**, click **Edit** and select **Customer accounts** (the one-time code / Shop sign-in option).
3. [ ] Toggle **Show login link in the header of online store and at checkout** ON so returning shoppers see their account entry point.
4. [ ] Under **Store credit**, toggle **Show store credit balance** ON.
5. [ ] Click **Save**.

---

## Live End-to-End Verification (2 Minutes)

1. [ ] Open a test customer profile in **Shopify Admin → Customers** and issue a `$1.00` test store credit in the store's primary currency.
2. [ ] Open your storefront in an incognito window, sign in as that test customer using the one-time email code, and confirm the **Store credit** balance displays inside the customer account profile.
3. [ ] Add a product to cart, proceed to **Checkout**, and confirm the native **Store credit** payment option appears alongside standard discount-code input (verifying clean stacking).
4. [ ] Debit back the `$1.00` test credit from **Shopify Admin → Customers** once verified.

---

*Full illustrated walkthrough: [How to Enable Shopify New Customer Accounts & Store Credit](https://rewardspro.io/guides/shopify-new-customer-accounts/)*
