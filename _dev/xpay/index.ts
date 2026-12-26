// Supabase Edge Function "xpay": membership checkout through XPay. Plain JavaScript syntax so it
// also runs in the Node test harness. Deploy with "Verify JWT" OFF: XPay's callback carries no
// Supabase token; checkout and status check the member's token themselves.
//
// Secrets (Edge Functions > Secrets): XPAY_API_KEY, XPAY_COMMUNITY_ID, OWNER_EMAIL,
// optional XPAY_BASE (default https://staging.xpay.app = test mode; live is https://community.xpay.app),
// optional XPAY_METHODS (default card; e.g. card,fawry,kiosk), optional SITE_URL (default https://mtarekm.github.io/hematologyacademy).
// SUPABASE_URL and the service key are provided by Supabase itself.

export const PLANS = {
  monthly: { amount: 250, days: 30, name: 'Hematology Academy monthly membership' },
  yearly: { amount: 2500, days: 365, name: 'Hematology Academy yearly membership' },
};
const PUBLISHABLE = 'sb_publishable_LtU3Jn7QIOQDd-Xf1kqrMQ_mEl7B8wa'; // public by design

function cfg(env) {
  let secret = env.SUPABASE_SERVICE_ROLE_KEY || '';
  if (!secret && env.SUPABASE_SECRET_KEYS) { try { const o = JSON.parse(env.SUPABASE_SECRET_KEYS); secret = o.default || Object.values(o)[0] || ''; } catch (_) {} }
  let anon = env.SUPABASE_ANON_KEY || '';
  if (!anon && env.SUPABASE_PUBLISHABLE_KEYS) { try { const o = JSON.parse(env.SUPABASE_PUBLISHABLE_KEYS); anon = o.default || Object.values(o)[0] || ''; } catch (_) {} }
  return {
    sb: (env.SUPABASE_URL || '').replace(/\/$/, ''), secret, anon: anon || PUBLISHABLE,
    xbase: (env.XPAY_BASE || 'https://staging.xpay.app').replace(/\/$/, ''),
    xkey: env.XPAY_API_KEY || '', cid: env.XPAY_COMMUNITY_ID || '', owner: env.OWNER_EMAIL || '',
    methods: String(env.XPAY_METHODS || 'card').split(',').map((m) => m.trim()).filter(Boolean),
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
function normPhone(s) {
  let p = String(s || '').replace(/[\s()-]/g, '');
  if (/^01\d{9}$/.test(p)) p = '+2' + p;          // Egyptian mobile typed without the country code
  if (/^00\d{8,15}$/.test(p)) p = '+' + p.slice(2);
  return /^\+\d{8,15}$/.test(p) ? p : '';
}

async function checkout(c, f, req) {
  const u = await member(c, f, req);
  if (!u) return { status: 401, body: { error: 'signed_out' } };
  let body = {}; try { body = await req.json(); } catch (_) {}
  const plan = PLANS[body.plan];
  if (!plan) return { status: 400, body: { error: 'bad_plan' } };
  const mobile = normPhone(body.mobile);
  if (!mobile) return { status: 400, body: { error: 'bad_mobile' } };
  const meta = u.user_metadata || {};
  let name = String(body.name || meta.full_name || meta.name || '').trim().replace(/\s+/g, ' ').slice(0, 80);
  if (!name) name = u.email.split('@')[0];
  if (name.indexOf(' ') < 0) name += ' Member';      // XPay asks for first and last name
  const token = randomToken();
  const rows = await db(c, f, 'xpay_orders', { method: 'POST', headers: { prefer: 'return=representation' }, body: JSON.stringify({
    token, user_id: u.id, email: u.email.toLowerCase(), plan: body.plan, amount_egp: plan.amount, days: plan.days }) });
  const order = rows[0];
  const fnUrl = c.sb + '/functions/v1/xpay';
  const r = await f(c.xbase + '/api/orders/create-direct-order/', {
    method: 'POST', headers: { 'x-api-key': c.xkey, 'content-type': 'application/json' },
    body: JSON.stringify({
      name: plan.name, community_id: c.cid, amount: { amount: plan.amount, currency: 'EGP' },
      payment_methods: c.methods,
      customer_name: name, customer_email: u.email, customer_mobile: mobile,
      order_description: plan.name + ' (' + plan.days + ' days)',
      redirect_url: c.site + '/membership.html?paid=' + token,
      callback_url: fnUrl + '?action=callback&o=' + token,
    }) });
  let x = null; try { x = await r.json(); } catch (_) {}
  const d = x && x.data;
  if (!r.ok || !d || !d.payment_link) {
    await patchOrder(c, f, order.id, { status: 'failed', error: 'create: ' + r.status + ' ' + JSON.stringify(x && (x.status || x)).slice(0, 300) });
    return { status: 502, body: { error: 'xpay_unavailable' } };
  }
  await patchOrder(c, f, order.id, { xpay_payment_id: String(d.payment_id || '') });
  return { status: 200, body: { url: d.payment_link, order: token } };
}

// Never trust what arrives in a callback or a redirect: ask XPay about the transaction.
async function verifyAndGrant(c, f, order, tx) {
  if (order.status === 'granted') return 'granted';
  if (order.status === 'pending' || order.status === 'failed') {
    if (!tx || !/^[0-9a-fA-F-]{16,64}$/.test(tx)) return order.status;
    const r = await f(c.xbase + '/api/v1/communities/' + encodeURIComponent(c.cid) + '/transactions/' + encodeURIComponent(tx) + '/', { headers: { 'x-api-key': c.xkey } });
    let x = null; try { x = await r.json(); } catch (_) {}
    const t = x && x.data;
    if (!r.ok || !t) return order.status;
    const paidOk = String(t.status || '').toUpperCase() === 'SUCCESSFUL';
    const piasters = Number(t.total_amount_piasters != null ? t.total_amount_piasters : Number(t.total_amount) * 100);
    const amountOk = piasters >= Math.round(Number(order.amount_egp) * 100);
    const cur = String(t.total_amount_currency || 'EGP').toUpperCase() === 'EGP';
    const created = Date.parse(t.created || '');
    const timeOk = isNaN(created) || created >= Date.parse(order.created_at) - 10 * 60 * 1000;
    if (!(paidOk && amountOk && cur && timeOk)) {
      if (paidOk) await patchOrder(c, f, order.id, { error: 'mismatch: ' + piasters + ' ' + t.total_amount_currency + ' ' + t.created });
      return order.status;
    }
    try { await patchOrder(c, f, order.id, { status: 'paid', paid_at: new Date().toISOString(), transaction_uuid: String(t.uuid || tx) }); }
    catch (e) { await patchOrder(c, f, order.id, { error: 'tx reuse? ' + String(e.message).slice(0, 200) }).catch(() => {}); return order.status; }
  }
  try {
    await db(c, f, 'rpc/xpay_apply_grant', { method: 'POST', body: JSON.stringify({ p_order: order.id, p_owner_email: c.owner }) });
    return 'granted';
  } catch (e) {
    await patchOrder(c, f, order.id, { error: 'grant: ' + String(e.message).slice(0, 300) }).catch(() => {});
    return 'paid';
  }
}

async function callback(c, f, req, url) {
  const order = await getOrder(c, f, url.searchParams.get('o') || '');
  if (!order) return { status: 404, body: { ok: false } };
  let body = {}; try { body = await req.json(); } catch (_) {}
  const tx = String(body.transaction_uuid || body.transaction_id || '');
  const s = await verifyAndGrant(c, f, order, tx);
  return { status: 200, body: { ok: true, status: s } };
}

async function status(c, f, req, url) {
  const u = await member(c, f, req);
  if (!u) return { status: 401, body: { error: 'signed_out' } };
  const order = await getOrder(c, f, url.searchParams.get('o') || '');
  if (!order || order.user_id !== u.id) return { status: 404, body: { error: 'not_found' } };
  const s = await verifyAndGrant(c, f, order, url.searchParams.get('tx') || '');
  return { status: 200, body: { status: s, plan: order.plan, days: order.days } };
}

export async function handle(req, env, f) {
  const c = cfg(env); f = f || fetch;
  const h = cors(c, req);
  if (req.method === 'OPTIONS') return new Response('ok', { headers: h });
  if (!c.sb || !c.secret || !c.xkey || !c.cid || !c.owner) return json({ error: 'not_configured' }, 503, h);
  const url = new URL(req.url);
  const action = url.searchParams.get('action') || '';
  try {
    let out;
    if (action === 'checkout' && req.method === 'POST') out = await checkout(c, f, req);
    else if (action === 'callback' && req.method === 'POST') out = await callback(c, f, req, url);
    else if (action === 'status' && req.method === 'GET') out = await status(c, f, req, url);
    else out = { status: 404, body: { error: 'unknown' } };
    return json(out.body, out.status, h);
  } catch (e) {
    console.error('xpay', e && e.message);
    return json({ error: 'server' }, 500, h);
  }
}

if (typeof Deno !== 'undefined' && Deno.serve) Deno.serve((req) => handle(req, Deno.env.toObject()));
