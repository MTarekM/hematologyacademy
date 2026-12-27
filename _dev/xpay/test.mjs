// node _dev/xpay/test.mjs  — fake Supabase + fake XPay (api.xpay.app checkout sessions), no network, no keys.
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url));
const src = process.argv[2] || join(here, 'index.ts');
const dir = mkdtempSync(join(tmpdir(), 'xpay-'));
writeFileSync(join(dir, 'fn.mjs'), readFileSync(src, 'utf8'));
const { handle } = await import(join(dir, 'fn.mjs'));

const SB = 'https://proj.supabase.co', X = 'https://api.xpay.app';
const env = { SUPABASE_URL: SB, SUPABASE_SECRET_KEYS: JSON.stringify({ default: 'sb_secret_x' }), XPAY_API_KEY: 'sk_test_1' };
let orders = [], sessions = {}, grants = [], seq = 0, grantFails = false;
const users = { 'tok-a': { id: 'u-a', email: 'A@ex.com', user_metadata: { full_name: 'Amal Hassan' } }, 'tok-b': { id: 'u-b', email: 'b@ex.com', user_metadata: {} } };
const J = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { 'content-type': 'application/json' } });
async function fake(url, init = {}) {
  const u = new URL(url), h = init.headers || {}, m = init.method || 'GET';
  if (url.startsWith(SB + '/auth/v1/user')) { const t = (h.authorization || '').replace('Bearer ', ''); return users[t] ? J(users[t]) : J({ msg: 'bad' }, 401); }
  if (url.startsWith(SB + '/rest/v1/')) {
    if (h.apikey !== 'sb_secret_x' || h.authorization) return J({ message: 'no key' }, 401);
    const p = u.pathname.replace('/rest/v1/', '');
    if (p === 'xpay_orders' && m === 'POST') { const o = { id: 'o' + (++seq), status: 'pending', created_at: new Date().toISOString(), ...JSON.parse(init.body) }; orders.push(o); return J([o], 201); }
    if (p === 'xpay_orders' && m === 'GET') { const t = u.searchParams.get('token').slice(3); return J(orders.filter((o) => o.token === t)); }
    if (p === 'xpay_orders' && m === 'PATCH') {
      const id = u.searchParams.get('id').slice(3), f = JSON.parse(init.body);
      if (f.transaction_uuid && orders.some((o) => o.transaction_uuid === f.transaction_uuid && o.id !== id)) return J({ message: 'duplicate key' }, 409);
      Object.assign(orders.find((o) => o.id === id), f); return new Response(null, { status: 204 });
    }
    if (p === 'rpc/xpay_apply_grant') { const b = JSON.parse(init.body); if (grantFails) return J({ message: 'grant failed' }, 400); const o = orders.find((x) => x.id === b.p_order); if (o.status !== 'paid') return J({ message: 'order is not paid' }, 400); o.status = 'granted'; grants.push([o.email, o.days]); return J('ok'); }
  }
  if (url.startsWith(X + '/checkout/sessions')) {
    if (h.authorization !== 'Bearer sk_test_1') return J({ error: 'auth' }, 401);
    if (m === 'POST') { const b = JSON.parse(init.body); const id = 'cs_test_' + (Object.keys(sessions).length + 1); sessions[id] = { id, url: 'https://checkout.xpay.app/' + id, paymentStatus: 'unpaid', currency: b.currency, amountTotal: b.lineItems[0].priceData.unitAmount, metadata: b.metadata, req: b }; return J(sessions[id], 201); }
    const id = decodeURIComponent(u.pathname.split('/').pop()); return sessions[id] ? J(sessions[id]) : J({ error: 'nf' }, 404);
  }
  throw new Error('unexpected fetch ' + m + ' ' + url);
}
const call = async (path, { method = 'GET', token, body } = {}) => {
  const r = await handle(new Request(SB + '/functions/v1/xpay' + path, { method, headers: { origin: 'https://mtarekm.github.io', ...(token ? { authorization: 'Bearer ' + token } : {}), 'content-type': 'application/json' }, body: body ? JSON.stringify(body) : undefined }), env, fake);
  return { s: r.status, b: await r.json().catch(() => null), h: r.headers };
};
let pass = 0, fail = 0;
const ok = (c, n) => { if (c) pass++; else { fail++; console.log('FAIL', n); } };

ok((await call('?action=checkout', { method: 'POST', body: { plan: 'monthly' } })).s === 401, 'signed out');
ok((await call('?action=checkout', { method: 'POST', token: 'tok-a', body: { plan: 'free' } })).b.error === 'bad_plan', 'bad plan');
let r = await call('?action=checkout', { method: 'POST', token: 'tok-a', body: { plan: 'monthly', amount: 1 } });
ok(r.s === 200 && r.b.url === 'https://checkout.xpay.app/cs_test_1', 'checkout link');
ok(r.h.get('access-control-allow-origin') === 'https://mtarekm.github.io', 'cors');
const o1 = orders[0], s1 = sessions.cs_test_1, q = s1.req;
ok(q.lineItems[0].priceData.unitAmount === 25000 && q.currency === 'EGP' && q.mode === 'payment' && q.submitType === 'donate', 'amount 250 EGP');
ok(q.customerDetails.email === 'A@ex.com' && q.customerDetails.name === 'Amal Hassan' && q.metadata.order === o1.token, 'customer + metadata');
ok(q.afterCompletion.redirect.url.endsWith('/membership.html?paid=' + o1.token) && !q.paymentMethodTypes, 'redirect');
ok(o1.days === 30 && o1.xpay_payment_id === 'cs_test_1', 'order row');
// unpaid: nothing
ok((await call('?action=status&o=' + o1.token, { token: 'tok-a' })).b.status === 'pending' && grants.length === 0, 'unpaid');
// forged webhook naming another session id: ignored
await call('?action=callback', { method: 'POST', body: { type: 'checkout.session.completed', data: { object: { id: 'cs_fake', paymentStatus: 'paid', metadata: { order: o1.token } } } } });
ok(grants.length === 0, 'forged webhook');
// webhook claiming paid while XPay says unpaid: nothing
await call('?action=callback', { method: 'POST', body: { type: 'checkout.session.completed', data: { object: { id: 'cs_test_1', paymentStatus: 'paid', metadata: { order: o1.token } } } } });
ok(grants.length === 0, 'webhook lies');
// underpaid
s1.paymentStatus = 'paid'; s1.amountTotal = 100;
await call('?action=status&o=' + o1.token, { token: 'tok-a' });
ok(grants.length === 0 && /mismatch/.test(o1.error), 'underpaid');
s1.amountTotal = 25000; s1.paymentIntentId = 'pi_1';
// other member cannot see
ok((await call('?action=status&o=' + o1.token, { token: 'tok-b' })).s === 404, 'other member');
r = await call('?action=status&o=' + o1.token, { token: 'tok-a' });
ok(r.b.status === 'granted' && grants.length === 1 && grants[0][0] === 'a@ex.com' && grants[0][1] === 30, 'granted');
await call('?action=callback', { method: 'POST', body: { type: 'checkout.session.completed', data: { object: { id: 'cs_test_1', metadata: { order: o1.token } } } } });
ok(grants.length === 1, 'idempotent');
// yearly via webhook, grant fails once then retried by status
r = await call('?action=checkout', { method: 'POST', token: 'tok-b', body: { plan: 'yearly' } });
const o2 = orders[1], s2 = sessions.cs_test_2;
ok(s2.req.lineItems[0].priceData.unitAmount === 250000 && o2.days === 365 && !s2.req.customerDetails.name, 'yearly');
s2.paymentStatus = 'paid'; s2.paymentIntentId = 'pi_2'; grantFails = true;
r = await call('?action=callback', { method: 'POST', body: { type: 'checkout.session.completed', data: { object: { id: 'cs_test_2', metadata: { order: o2.token } } } } });
ok(r.b.status === 'paid' && o2.status === 'paid' && /grant/.test(o2.error), 'paid kept when grant fails');
grantFails = false;
ok((await call('?action=status&o=' + o2.token, { token: 'tok-b' })).b.status === 'granted' && grants.length === 2, 'retry grants');
// XPay down
const r3 = await handle(new Request(SB + '/functions/v1/xpay?action=status'), { SUPABASE_URL: SB }, fake);
ok(r3.status === 503, 'not configured');
console.log(pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
