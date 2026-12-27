# XPay support payments (optional, access is free)

How it works
1. Membership page (`membership.html` + `membership-pay-<hash>.js`): a signed-in member picks EGP 250 or EGP 2,500 and presses Support with card. Hidden until `pay-config.json` has `"xpay": true`.
2. Supabase Edge Function `xpay` (`_dev/xpay/index.ts`, deployed as one line because the dashboard editor auto-closes brackets) checks the member's sign-in, records an order in `xpay_orders`, and creates an XPay Checkout Session (`POST https://api.xpay.app/checkout/sessions`, Bearer secret key). Prices are fixed in the function.
3. XPay sends the member back to `membership.html?paid=<order>`; the page asks the function, which reads the session from XPay (`GET /checkout/sessions/:id`) and only trusts `paymentStatus: paid`, EGP, amount and its own metadata. An optional XPay webhook to `.../functions/v1/xpay?action=callback` does the same lookup. Then `xpay_apply_grant` adds the days to `entitlements` (source `xpay`), like the Admin screen's `owner_grant`.

Supabase (done Dec 26-27): `schema.sql` run; function `xpay` deployed with Verify JWT off; secret `XPAY_BASE` must be `https://api.xpay.app` (or unset).
Still needed: secret `XPAY_API_KEY` = XPay dashboard > Developers > API keys secret key (`sk_test_` for test mode, `sk_live_` for real payments). Typed by the owner only.

Tests: `node _dev/xpay/test.mjs` (fake Supabase and fake XPay; no network, no keys).
