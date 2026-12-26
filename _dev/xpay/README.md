# XPay membership payments (z1083)

How it works
1. Membership page (`membership.html` + `membership-pay-<hash>.js`): a signed-in member picks Monthly or Yearly, types a mobile number and presses Pay with card. Hidden until `pay-config.json` has `"xpay": true`.
2. Supabase Edge Function `xpay` (`_dev/xpay/index.ts`) checks the member's sign-in, records an order in `xpay_orders`, and asks XPay for a payment link (Direct Order API). Price and days are fixed in the function (EGP 250 = 30 days, EGP 2,500 = 365 days); the page cannot change them.
3. After payment XPay calls the function back and sends the member to `membership.html?paid=…`. Neither is trusted: the function asks XPay's Transaction endpoint whether that transaction is SUCCESSFUL, in EGP, for at least the price, made after the order, and not already used. Then it runs `xpay_apply_grant`, which approves the email and gives the days through the app's own `owner_approve_member` and `owner_grant` (the Admin screen's steps).

Setup (owner, once)
1. Supabase > SQL Editor > New query: paste `_dev/xpay/schema.sql`, Run.
2. Supabase > Edge Functions > Deploy a new function > Via Editor: name it `xpay`, paste `_dev/xpay/index.ts`, Deploy. In the function's Details, turn "Verify JWT" (Enforce JWT verification) OFF.
3. Edge Functions > Secrets, add:
   - `XPAY_API_KEY`: from the XPay dashboard, API keys > add API key (shown once).
   - `XPAY_COMMUNITY_ID`: your XPay community (merchant) id.
   - `OWNER_EMAIL`: the Google email you use as the app's owner.
   - `XPAY_BASE`: `https://staging.xpay.app` for test mode (the default), `https://community.xpay.app` for real payments.
   - optional `XPAY_METHODS`: default `card`; e.g. `card,fawry,kiosk` if your account has them.
4. Test: set `pay-config.json` `xpay` to true, pay once in test mode, check the member's access in Admin and the row in `xpay_orders` (`status` granted, `error` empty).
5. Live: change `XPAY_BASE` and the key to the live ones.

Tests: `node _dev/xpay/test.mjs` (fake Supabase and fake XPay; no network, no keys).
