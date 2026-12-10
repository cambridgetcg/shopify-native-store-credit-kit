# OS 2.0 Theme Performance & Privacy Audit for Shopify Loyalty Widgets

Shopify theme studios and Plus agencies spend weeks optimizing Online Store 2.0 themes for sub-second Largest Contentful Paint (LCP) and clean Interaction to Next Paint (INP) — only to lose 15–25 Lighthouse mobile points the day a heavy legacy loyalty launcher is installed.

Use this 5-minute checklist before approving any loyalty, cashback, or rewards widget on a client theme:

---

## 1. Zero Theme Code Injection
- [ ] Installs cleanly as a native **OS 2.0 App Embed / App Block** inside the Theme Editor (no manual edits to `theme.liquid`, no orphaned `snippets/*.liquid` left behind on uninstall).
- [ ] Disabling the toggle in **Theme Editor → App embeds** cleanly removes 100% of storefront markup and scripts.

## 2. Storefront JavaScript & Network Budget
- [ ] Open Chrome DevTools → **Network** (Fast 3G / Mobile throttle) on a product page and filter by the app domain.
- [ ] Total transferred JS + CSS payload is minimal (`< 30 KB` gzipped ideal) and loads deferred/async without blocking render or delaying LCP.
- [ ] Zero synchronous XHR or heavy third-party framework bundles (React/Vue runtimes shipped solely to render a corner launcher pill!).

## 3. Zero Storefront Cookies & Privacy Hygiene
- [ ] Open DevTools → **Application → Cookies** and verify the loyalty app sets **zero third-party tracking cookies** for anonymous browsers.
- [ ] Verify whether the vendor mirrors full customer PII (names, emails, home addresses) into an external database, or relies strictly on Shopify's native Customer / Store Credit IDs.

## 4. Visual Harmony & Accessibility
- [ ] Widget inherits or cleanly matches theme typography, contrast ratio (`>= 4.5:1`), and mobile safe areas (doesn't overlap sticky Add-to-Cart bars or chat bubbles).
- [ ] Keyboard accessible (`Tab` / `Escape`) with proper ARIA labels and zero layout shift (`CLS = 0`).

## 5. Native Checkout Cleanliness
- [ ] Uses **Shopify's native Store Credit** at checkout instead of injecting dynamic coupon-code popups that collide with automatic discounts or email promo codes.

---

*Compare with a zero-cookie interactive storefront widget preview at [rewardspro.io](https://rewardspro.io/).*
