// Supabase Edge Function "xpay": membership checkout through XPay. Plain JavaScript syntax so it
// also runs in the Node test harness. Deploy with "Verify JWT" OFF: XPay's callback carries no
// Supabase token; checkout and status check the member's token themselves.
//
// XPay (app.xpay.app, API https://api.xpay.app): hosted Checkout Sessions. The secret key decides
// test (sk_test_) or live (sk_live_). Secrets (Edge Functions > Secrets): XPAY_API_KEY,
// optional XPAY_BASE (default https://api.xpay.app), optional XPAY_METHODS (e.g. card,valu; default: account's),
// optional SITE_URL (default https://mtarekm.github.io/hematologyacademy).
// SUPABASE_URL and the service key are provided by Supabase itself.

export const PLANS = {
  monthly: { amount: 250, days: 30, name: 'Hematology Academy support (one month)' },
  yearly: { amount: 2500, days: 365, name: 'Hematology Academy support (one year)' },
};
const PUBLISHABLE = 'sb_publishable_LtU3Jn7QIOQDd-Xf1kqrMQ_mEl7B8wa'; // public by design

function cfg(env) {
  let secret = env.SUPABASE_SERVICE_ROLE_KEY || '';
  if (!secret && env.SUPABASE_SECRET_KEYS) { try { const o = JSON.parse(env.SUPABASE_SECRET_KEYS); secret = o.default || Object.values(o)[0] || ''; } catch (_) {} }
  let anon = env.SUPABASE_ANON_KEY || '';
  if (!anon && env.SUPABASE_PUBLISHABLE_KEYS) { try { const o = JSON.parse(env.SUPABASE_PUBLISHABLE_KEYS); anon = o.default || Object.values(o)[0] || ''; } catch (_) {} }
  return {
    sb: (env.SUPABASE_URL || '').replace(/\/$/, ''), secret, anon: anon || PUBLISHABLE,
    xbase: (env.XPAY_BASE || 'https://api.xpay.app').replace(/\/$/, ''),
    xkey: env.XPAY_API_KEY || '',
    methods: String(env.XPAY_METHODS || '').split(',').map((m) => m.trim()).filter(Boolean),
    site: (env.SITE_URL || 'https://mtarekm.github.io/hematologyacademy').replace(/\/$/, ''),
  };
}

function cors(c, req) {
  const origin = req.headers.get('origin') || '';
  const allowed = new URL(c.site).origin;
  return {
    'access-control-allow-origin': origin === allowed ? origin : allowed,
    'access-control-allow-headers': 'authorization, content-type, apikey, x-client-info',
    'access-control-allow-methods': 'GET, POST, OPTIONS',
    'vary': 'origin',
  };
}
function json(obj, status, h) { return new Response(JSON.stringify(obj), { status: status || 200, headers: { 'content-type': 'application/json', ...(h || {}) } }); }

function dbHeaders(c, extra) {
  const h = { apikey: c.secret, 'content-type': 'application/json', ...(extra || {}) };
  if (c.secret.startsWith('eyJ')) h.authorization = 'Bearer ' + c.secret;
  return h;
}
async function db(c, f, path, init) {
  const r = await f(c.sb + '/rest/v1/' + path, { ...init, headers: dbHeaders(c, init && init.headers) });
  const t = await r.text();
  let d = null; try { d = t ? JSON.parse(t) : null; } catch (_) { d = t; }
  if (!r.ok) throw new Error('db ' + r.status + ': ' + (d && d.message ? d.message : String(t).slice(0, 200)));
  return d;
}
async function getOrder(c, f, token) {
  const rows = await db(c, f, 'xpay_orders?token=eq.' + encodeURIComponent(token) + '&select=*', { method: 'GET' });
  return rows && rows[0] ? rows[0] : null;
}
async function patchOrder(c, f, id, fields) {
  return db(c, f, 'xpay_orders?id=eq.' + id, { method: 'PATCH', body: JSON.stringify(fields), headers: { prefer: 'return=minimal' } });
}

async function member(c, f, req) {
  const a = req.headers.get('authorization') || '';
  if (!/^Bearer\s+\S+/.test(a)) return null;
  const r = await f(c.sb + '/auth/v1/user', { headers: { apikey: c.anon, authorization: a } });
  if (!r.ok) return null;
  const u = await r.json();
  return u && u.id && u.email ? u : null;
}

function randomToken() {
  const b = new Uint8Array(24); crypto.getRandomValues(b);
  return Array.from(b, (x) => x.toString(16).padStart(2, '0')).join('');
}
async function xpay(c, f, path, init) {
  const r = await f(c.xbase + path, { ...init, headers: { authorization: 'Bearer ' + c.xkey, 'content-type': 'application/json', ...((init && init.headers) || {}) } });
  let x = null; try { x = await r.json(); } catch (_) {}
  return { ok: r.ok, status: r.status, body: x };
}

async function checkout(c, f, req) {
  const u = await member(c, f, req);
  if (!u) return { status: 401, body: { error: 'signed_out' } };
  let body = {}; try { body = await req.json(); } catch (_) {}
  const plan = PLANS[body.plan];
  if (!plan) return { status: 400, body: { error: 'bad_plan' } };
  const meta = u.user_metadata || {};
  const name = String(meta.full_name || meta.name || '').trim().replace(/\s+/g, ' ').slice(0, 80);
  const token = randomToken();
  const rows = await db(c, f, 'xpay_orders', { method: 'POST', headers: { prefer: 'return=representation' }, body: JSON.stringify({
    token, user_id: u.id, email: u.email.toLowerCase(), plan: body.plan, amount_egp: plan.amount, days: plan.days }) });
  const order = rows[0];
  const session = {
    mode: 'payment', submitType: 'donate', currency: 'EGP',
    lineItems: [{ priceData: { currency: 'EGP', unitAmount: Math.round(plan.amount * 100), productData: { name: plan.name } }, quantity: 1 }],
    afterCompletion: { type: 'redirect', redirect: { url: c.site + '/membership.html?paid=' + token } },
    cancelUrl: c.site + '/membership.html',
    customerDetails: name ? { email: u.email, name } : { email: u.email },
    metadata: { order: token, plan: body.plan },
  };
  if (c.methods.length) session.paymentMethodTypes = c.methods;
  const r = await xpay(c, f, '/checkout/sessions', { method: 'POST', body: JSON.stringify(session) });
  const d = r.body;
  if (!r.ok || !d || !d.url || !d.id) {
    await patchOrder(c, f, order.id, { status: 'failed', error: 'create: ' + r.status + ' ' + JSON.stringify(d).slice(0, 300) });
    return { status: 502, body: { error: 'xpay_unavailable' } };
  }
  await patchOrder(c, f, order.id, { xpay_payment_id: String(d.id) });
  return { status: 200, body: { url: d.url, order: token } };
}

// Never trust what arrives in a callback or a redirect: ask XPay for the session itself.
async function verifyAndGrant(c, f, order) {
  if (order.status === 'granted') return 'granted';
  if (order.status === 'pending' || order.status === 'failed') {
    if (!order.xpay_payment_id) return order.status;
    const r = await xpay(c, f, '/checkout/sessions/' + encodeURIComponent(order.xpay_payment_id), { method: 'GET' });
    const t = r.body;
    if (!r.ok || !t) return order.status;
    const paidOk = String(t.paymentStatus || '').toLowerCase() === 'paid';
    const amountOk = Number(t.amountTotal) >= Math.round(Number(order.amount_egp) * 100);
    const cur = String(t.currency || '').toUpperCase() === 'EGP';
    const mine = String(t.id) === order.xpay_payment_id && (!t.metadata || !t.metadata.order || t.metadata.order === order.token);
    if (!(paidOk && amountOk && cur && mine)) {
      if (paidOk) await patchOrder(c, f, order.id, { error: 'mismatch: ' + t.amountTotal + ' ' + t.currency });
      return order.status;
    }
    try { await patchOrder(c, f, order.id, { status: 'paid', paid_at: new Date().toISOString(), transaction_uuid: String(t.paymentIntentId || t.id) }); }
    catch (e) { await patchOrder(c, f, order.id, { error: 'tx reuse? ' + String(e.message).slice(0, 200) }).catch(() => {}); return order.status; }
  }
  try {
    await db(c, f, 'rpc/xpay_apply_grant', { method: 'POST', body: JSON.stringify({ p_order: order.id }) });
    return 'granted';
  } catch (e) {
    await patchOrder(c, f, order.id, { error: 'grant: ' + String(e.message).slice(0, 300) }).catch(() => {});
    return 'paid';
  }
}

// XPay webhook (checkout.session.completed / async_payment_succeeded), optional: the session is
// looked up again at XPay, so an unsigned or forged event changes nothing.
async function callback(c, f, req) {
  let ev = {}; try { ev = await req.json(); } catch (_) {}
  const obj = (ev && ev.data && ev.data.object) || {};
  const token = obj.metadata && obj.metadata.order;
  if (!token) return { status: 200, body: { ok: true, ignored: true } };
  const order = await getOrder(c, f, String(token));
  if (!order || order.xpay_payment_id !== String(obj.id || '')) return { status: 200, body: { ok: true, ignored: true } };
  const s = await verifyAndGrant(c, f, order);
  return { status: 200, body: { ok: true, status: s } };
}

async function status(c, f, req, url) {
  const u = await member(c, f, req);
  if (!u) return { status: 401, body: { error: 'signed_out' } };
  const order = await getOrder(c, f, url.searchParams.get('o') || '');
  if (!order || order.user_id !== u.id) return { status: 404, body: { error: 'not_found' } };
  const s = await verifyAndGrant(c, f, order);
  return { status: 200, body: { status: s, plan: order.plan, days: order.days } };
}

export async function handle(req, env, f) {
  const c = cfg(env); f = f || fetch;
  const h = cors(c, req);
  if (req.method === 'OPTIONS') return new Response('ok', { headers: h });
  if (!c.sb || !c.secret || !c.xkey) return json({ error: 'not_configured' }, 503, h);
  const url = new URL(req.url);
  const action = url.searchParams.get('action') || '';
  try {
    let out;
    if (action === 'checkout' && req.method === 'POST') out = await checkout(c, f, req);
    else if (action === 'callback' && req.method === 'POST') out = await callback(c, f, req);
    else if (action === 'status' && req.method === 'GET') out = await status(c, f, req, url);
    else out = { status: 404, body: { error: 'unknown' } };
    return json(out.body, out.status, h);
  } catch (e) {
    console.error('xpay', e && e.message);
    return json({ error: 'server' }, 500, h);
  }
}

if (typeof Deno !== 'undefined' && Deno.serve) Deno.serve((req) => handle(req, Deno.env.toObject()));
