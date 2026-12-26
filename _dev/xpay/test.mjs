// node _dev/xpay/test.mjs  — fake Supabase + fake XPay, no network, no keys.
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url));
const dir = mkdtempSync(join(tmpdir(), 'xpay-'));
writeFileSync(join(dir, 'fn.mjs'), readFileSync(join(here, 'index.ts'), 'utf8'));
const { handle } = await import(join(dir, 'fn.mjs'));

const SB = 'https://proj.supabase.co', X = 'https://staging.xpay.app';
const env = { SUPABASE_URL: SB, SUPABASE_SERVICE_ROLE_KEY: 'eyJservice', XPAY_API_KEY: 'k1', XPAY_COMMUNITY_ID: 'C1', OWNER_EMAIL: 'owner@x.org' };
let orders = [], tx = {}, grants = [], created = [], seq = 0, grantFails = false;
const users = { 'tok-a': { id: 'u-a', email: 'A@ex.com', user_metadata: { full_name: 'Amal Hassan' } }, 'tok-b': { id: 'u-b', email: 'b@ex.com', user_metadata: {} } };
const J = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { 'content-type': 'application/json' } });
async function fake(url, init = {}) {
  const u = new URL(url), h = init.headers || {}, m = init.method || 'GET';
  if (url.startsWith(SB + '/auth/v1/user')) { const t = (h.authorization || '').replace('Bearer ', ''); return users[t] ? J(users[t]) : J({ msg: 'bad' }, 401); }
  if (url.startsWith(SB + '/rest/v1/')) {
    if (h.apikey !== 'eyJservice' || h.authorization !== 'Bearer eyJservice') return J({ message: 'no key' }, 401);
    const p = u.pathname.replace('/rest/v1/', '');
    if (p === 'xpay_orders' && m === 'POST') { const o = { id: 'o' + (++seq), status: 'pending', created_at: new Date().toISOString(), ...JSON.parse(init.body) }; orders.push(o); return J([o], 201); }
    if (p === 'xpay_orders' && m === 'GET') { const t = u.searchParams.get('token').slice(3); return J(orders.filter((o) => o.token === t)); }
    if (p === 'xpay_orders' && m === 'PATCH') {
      const id = u.searchParams.get('id').slice(3), f = JSON.parse(init.body);
      if (f.transaction_uuid && orders.some((o) => o.transaction_uuid === f.transaction_uuid && o.id !== id)) return J({ message: 'duplicate key' }, 409);
      Object.assign(orders.find((o) => o.id === id), f); return new Response(null, { status: 204 });
    }
    if (p === 'rpc/xpay_apply_grant') { const b = JSON.parse(init.body); if (grantFails) return J({ message: 'owner_grant failed' }, 400); const o = orders.find((x) => x.id === b.p_order); if (o.status !== 'paid' && o.status !== 'granted') return J({ message: 'order is not paid' }, 400); o.status = 'granted'; grants.push([o.email, o.days, b.p_owner_email]); return J('granted'); }
  }
  if (url === X + '/api/orders/create-direct-order/') {
    if (h['x-api-key'] !== 'k1') return J({ status: { code: 401 } }, 401);
    const b = JSON.parse(init.body); created.push(b); return J({ status: { code: 201, message: 'success' }, data: { success: true, payment_id: 'P' + created.length, payment_link: X + '/pay/P' + created.length } }, 201);
  }
  const mt = url.match(/\/api\/v1\/communities\/C1\/transactions\/([^/]+)\/$/);
  if (mt) { if (h['x-api-key'] !== 'k1') return J({}, 401); return tx[mt[1]] ? J({ status: { code: 200 }, data: tx[mt[1]] }) : J({ status: { code: 404 } }, 404); }
  throw new Error('unexpected fetch ' + m + ' ' + url);
}
const call = async (path, { method = 'GET', token, body } = {}) => {
  const r = await handle(new Request(SB + '/functions/v1/xpay' + path, { method, headers: { origin: 'https://mtarekm.github.io', ...(token ? { authorization: 'Bearer ' + token } : {}), 'content-type': 'application/json' }, body: body ? JSON.stringify(body) : undefined }), env, fake);
  return { s: r.status, b: await r.json().catch(() => null), h: r.headers };
};
let pass = 0, fail = 0;
const ok = (c, n) => { if (c) pass++; else { fail++; console.log('FAIL', n); } };

// signed out / bad plan / bad phone
ok((await call('?action=checkout', { method: 'POST', body: { plan: 'monthly', mobile: '01012345678' } })).s === 401, 'signed out');
ok((await call('?action=checkout', { method: 'POST', token: 'tok-a', body: { plan: 'free', mobile: '01012345678' } })).b.error === 'bad_plan', 'bad plan');
ok((await call('?action=checkout', { method: 'POST', token: 'tok-a', body: { plan: 'monthly', mobile: '123' } })).b.error === 'bad_mobile', 'bad phone');
// price comes from the server, not the page
let r = await call('?action=checkout', { method: 'POST', token: 'tok-a', body: { plan: 'monthly', mobile: '010 1234 5678', amount: 1 } });
ok(r.s === 200 && r.b.url === X + '/pay/P1', 'checkout link');
ok(r.h.get('access-control-allow-origin') === 'https://mtarekm.github.io', 'cors');
const c1 = created[0], o1 = orders[0];
ok(c1.amount.amount === 250 && c1.amount.currency === 'EGP' && c1.community_id === 'C1', 'amount 250');
ok(c1.customer_mobile === '+201012345678' && c1.customer_name === 'Amal Hassan' && c1.customer_email === 'A@ex.com', 'customer');
ok(c1.callback_url === SB + '/functions/v1/xpay?action=callback&o=' + o1.token && c1.redirect_url.endsWith('/membership.html?paid=' + o1.token), 'urls');
ok(o1.days === 30 && o1.email === 'a@ex.com' && o1.xpay_payment_id === 'P1' && o1.token.length === 48, 'order row');
// forged callback (transaction unknown at XPay) grants nothing
r = await call('?action=callback&o=' + o1.token, { method: 'POST', body: { transaction_uuid: 'aaaaaaaa-0000-0000-0000-000000000001', transaction_status: 'SUCCESSFUL', total_amount_piasters: 25000 } });
ok(r.s === 200 && grants.length === 0 && o1.status === 'pending', 'forged callback');
// failed payment grants nothing
tx['bbbbbbbb-0000-0000-0000-000000000002'] = { uuid: 'bbbbbbbb-0000-0000-0000-000000000002', status: 'FAILED', total_amount_piasters: 25000, total_amount_currency: 'EGP', created: new Date().toISOString() };
await call('?action=callback&o=' + o1.token, { method: 'POST', body: { transaction_id: 'bbbbbbbb-0000-0000-0000-000000000002' } });
ok(grants.length === 0, 'failed payment');
// too little paid
tx['cccccccc-0000-0000-0000-000000000003'] = { uuid: 'cccccccc-0000-0000-0000-000000000003', status: 'SUCCESSFUL', total_amount_piasters: 100, total_amount_currency: 'EGP', created: new Date().toISOString() };
await call('?action=callback&o=' + o1.token, { method: 'POST', body: { transaction_uuid: 'cccccccc-0000-0000-0000-000000000003' } });
ok(grants.length === 0 && /mismatch/.test(o1.error), 'underpaid');
// old transaction (before the order) refused
tx['eeeeeeee-0000-0000-0000-000000000005'] = { uuid: 'eeeeeeee-0000-0000-0000-000000000005', status: 'SUCCESSFUL', total_amount_piasters: 25000, total_amount_currency: 'EGP', created: '2026-01-01T00:00:00Z' };
await call('?action=callback&o=' + o1.token, { method: 'POST', body: { transaction_uuid: 'eeeeeeee-0000-0000-0000-000000000005' } });
ok(grants.length === 0, 'old transaction');
// real payment via callback (field name transaction_id, as in XPay's example)
tx['dddddddd-0000-0000-0000-000000000004'] = { uuid: 'dddddddd-0000-0000-0000-000000000004', status: 'SUCCESSFUL', total_amount_piasters: 25000, total_amount_currency: 'EGP', created: new Date().toISOString() };
r = await call('?action=callback&o=' + o1.token, { method: 'POST', body: { transaction_id: 'dddddddd-0000-0000-0000-000000000004', transaction_status: 'SUCCESSFUL' } });
ok(r.b.status === 'granted' && grants.length === 1 && grants[0][0] === 'a@ex.com' && grants[0][1] === 30 && grants[0][2] === 'owner@x.org', 'granted once');
// repeat callback does not grant twice
await call('?action=callback&o=' + o1.token, { method: 'POST', body: { transaction_id: 'dddddddd-0000-0000-0000-000000000004' } });
ok(grants.length === 1, 'idempotent');
// status: own order only
ok((await call('?action=status&o=' + o1.token, { token: 'tok-b' })).s === 404, 'other member cannot see order');
ok((await call('?action=status&o=' + o1.token, { token: 'tok-a' })).b.status === 'granted', 'status granted');
// second member reuses the same paid transaction: refused
r = await call('?action=checkout', { method: 'POST', token: 'tok-b', body: { plan: 'yearly', mobile: '+201112223334' } });
const o2 = orders[1];
ok(created[1].amount.amount === 2500 && o2.days === 365 && created[1].customer_name === 'b Member', 'yearly order');
tx['dddddddd-0000-0000-0000-000000000004'].total_amount_piasters = 250000;
await call('?action=callback&o=' + o2.token, { method: 'POST', body: { transaction_id: 'dddddddd-0000-0000-0000-000000000004' } });
ok(grants.length === 1 && o2.status === 'pending', 'transaction reuse refused');
// redirect path: callback lost, grant step fails once, then status with tx finishes it
tx['ffffffff-0000-0000-0000-000000000006'] = { uuid: 'ffffffff-0000-0000-0000-000000000006', status: 'SUCCESSFUL', total_amount_piasters: 250000, total_amount_currency: 'EGP', created: new Date().toISOString() };
grantFails = true;
r = await call('?action=status&o=' + o2.token + '&tx=ffffffff-0000-0000-0000-000000000006', { token: 'tok-b' });
ok(r.b.status === 'paid' && o2.status === 'paid' && /grant/.test(o2.error), 'paid but grant failed is kept');
grantFails = false;
r = await call('?action=status&o=' + o2.token, { token: 'tok-b' });
ok(r.b.status === 'granted' && grants.length === 2 && grants[1][1] === 365, 'retry grants');
// not configured
const r2 = await handle(new Request(SB + '/functions/v1/xpay?action=status'), { SUPABASE_URL: SB }, fake);
ok(r2.status === 503, 'not configured');
console.log(pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
