/* Membership page: optional support payment through XPay (card); access itself is free. Shown only when pay-config.json says xpay:true.
   The price and the days come from the server; this page only picks the plan. The member must be
   signed in to the app on this device, so the payment is tied to their own account email. */
(function () {
  var box, sb = null;
  function el(t, a, kids) { var e = document.createElement(t); for (var k in (a || {})) { if (k === 'text') e.textContent = a[k]; else e.setAttribute(k, a[k]); } (kids || []).forEach(function (c) { e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); }); return e; }
  function say(msg, links) { var p = box.querySelector('[data-pay-msg]'); p.textContent = msg; (links || []).forEach(function (l) { p.appendChild(document.createTextNode(' ')); p.appendChild(el('a', { href: l[1], text: l[0] })); }); }
  function client(cfg) {
    if (sb) return Promise.resolve(sb);
    return import('./assets/dist-DszU2M6f.js').then(function (m) { sb = m.createClient(cfg.url, cfg.anonKey); return sb; });
  }
  function token(cfg) { return client(cfg).then(function (c) { return c.auth.getSession(); }).then(function (r) { var s = r && r.data && r.data.session; return s ? { t: s.access_token, email: s.user && s.user.email } : null; }); }
  function api(cfg, path, t, body) {
    return fetch(cfg.fn + path, { method: body ? 'POST' : 'GET', headers: { authorization: 'Bearer ' + t, apikey: cfg.anonKey, 'content-type': 'application/json' }, body: body ? JSON.stringify(body) : undefined })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { j._s = r.status; return j; }); });
  }
  function build(cfg, who) {
    var card = document.querySelector('.card'), plans = card.querySelector('.plans');
    box = el('div', { class: 'box', 'data-xpay': '' });
    var sel = el('select', { 'aria-label': 'Plan' }, [el('option', { value: 'monthly', text: 'EGP 250 (one month)' }), el('option', { value: 'yearly', text: 'EGP 2,500 (one year)' })]);
    var tel = el('input', { type: 'tel', inputmode: 'tel', autocomplete: 'tel', placeholder: 'Mobile, e.g. 010 1234 5678', 'aria-label': 'Mobile number' });
    var go = el('button', { type: 'button', text: 'Support with card' });
    [sel, tel].forEach(function (x) { x.style.cssText = 'font:inherit;padding:8px;border:1px solid var(--line);border-radius:8px;background:var(--surface);color:var(--ink);margin:4px 0;width:100%'; });
    go.style.cssText = 'margin:6px 0 0;width:100%';
    box.appendChild(el('b', { text: 'Support Hematology Academy (optional)' }));
    if (who) {
      box.appendChild(el('p', { class: 'muted', text: 'Access is free. If you would like to support the project, you can pay by card through XPay; the support is linked to ' + who.email + '.' }));
      box.appendChild(sel); box.appendChild(tel); box.appendChild(go);
    }
    box.appendChild(el('p', { class: 'muted', 'data-pay-msg': '' }));
    plans.parentNode.insertBefore(box, plans.nextSibling);
    if (!who) { say('Access is free. To support the project by card, sign in to the question bank on this device first, then come back here.', [['Open the question bank', './']]); return; }
    go.onclick = function () {
      go.disabled = true; say('Opening the XPay payment page…');
      token(cfg).then(function (s) {
        if (!s) throw { m: 'Please sign in to the question bank again first.' };
        return api(cfg, '?action=checkout', s.t, { plan: sel.value, mobile: tel.value });
      }).then(function (j) {
        if (j.url && /^https:\/\/[a-z0-9.-]*xpay\.app\//.test(j.url)) { location.href = j.url; return; }
        var m = { bad_mobile: 'Please enter a mobile number, for example 010 1234 5678.', signed_out: 'Please sign in to the question bank again first.' }[j.error];
        throw { m: m || 'Online payment is not available right now. You can still support through InstaPay below.' };
      }).catch(function (e) { go.disabled = false; say((e && e.m) || 'Could not reach the payment service. Check your connection and try again.'); });
    };
  }
  function back(cfg, order, tx) {
    Array.prototype.forEach.call(box.querySelectorAll('select,input,button'), function (x) { x.style.display = 'none'; });
    var n = 0;
    (function poll() {
      token(cfg).then(function (s) {
        if (!s) { say('Sign in to the question bank to see your payment.', [['Open the question bank', './']]); return; }
        return api(cfg, '?action=status&o=' + encodeURIComponent(order) + (tx ? '&tx=' + encodeURIComponent(tx) : ''), s.t).then(function (j) {
          if (j.status === 'granted') { say('Thank you, your support payment was received.', [['Open the question bank', './']]); return; }
          if (j.status === 'paid') { say('Thank you, your support payment was received.'); return; }
          if (++n < 10) { say('Checking your payment…'); setTimeout(poll, 3000); return; }
          say('The payment has not shown up yet. If you were charged, send your XPay receipt on WhatsApp to the number below.');
        });
      }).catch(function () { say('Could not check the payment just now. Reload this page in a minute.'); });
    })();
  }
  fetch('./pay-config.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (cfg) {
    if (!cfg || !cfg.xpay) return;
    return token(cfg).catch(function () { return null; }).then(function (who) {
      build(cfg, who);
      var q = new URLSearchParams(location.search), order = q.get('paid');
      if (order && who) back(cfg, order, q.get('transaction_uuid') || q.get('transaction_id') || '');
    });
  }).catch(function () {});
})();
