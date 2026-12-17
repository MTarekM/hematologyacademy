/* Integration-ready UI. Mount: PaywallUI.mount(el, {adapter, config}). No payment is simulated here.
   adapter: { getSession(), getEntitlement(), redeem(code), startCheckout(planId, method) }
            Any of these may return a value or a Promise; both are supported.
   config:  { paymentsActive:false, promoActive:false, plans:[{id,name,amountEgp,period}],
              methods:[{id,label,available}], support:'' }
   Adapter errors may carry .code = 'not_active' | 'rate_limited' | 'bad_code' | 'expired' | 'used_up'
   | 'already_redeemed' | 'not_member' | 'signed_out' to choose the message shown. */
(function (root) {
  function h(t, a, c) { var e = document.createElement(t); a = a || {}; Object.keys(a).forEach(function (k) { if (k === 'text') e.textContent = a[k]; else if (k.slice(0, 2) === 'on') e.addEventListener(k.slice(2), a[k]); else e.setAttribute(k, a[k]); }); (c || []).forEach(function (x) { e.appendChild(typeof x === 'string' ? document.createTextNode(x) : x); }); return e; }
  function fmtDate(ms) { return new Date(ms).toISOString().slice(0, 10); }
  function money(n) { return 'EGP ' + n.toLocaleString('en-US'); }
  function settle(v) { return Promise.resolve(v); }
  var MESSAGES = {
    not_active: 'Promo codes are not active yet. Nothing can be redeemed now.',
    rate_limited: 'Too many attempts. Please wait ten minutes and try again.',
    bad_code: 'That code is not valid.',
    expired: 'That code has expired.',
    used_up: 'That code has already been used.',
    already_redeemed: 'You have already used this code.',
    not_member: 'This page is for approved department members. Ask the course owner to approve your email first.',
    signed_out: 'Please sign in first.'
  };
  function mount(el, o) {
    var A = o.adapter, C = o.config, tab = 'plans'; el.classList.add('pw');
    function status() {
      return h('div', { class: 'pw-status' + (C.paymentsActive ? ' live' : ''), role: 'status' }, [h('span', { text: C.paymentsActive ? 'Payments are active.' : 'Payments are not active yet. Checkout opens once the payment account is connected. Nothing can be charged now.' })]);
    }
    function plans() {
      var wrap = h('div', { class: 'pw-plans' });
      C.plans.forEach(function (p) {
        var best = p.id === 'yearly';
        var btn = h('button', { class: 'pw-btn', text: C.paymentsActive ? 'Subscribe' : 'Checkout not open yet', onclick: function () { checkout(p); } });
        if (!C.paymentsActive) btn.setAttribute('disabled', 'disabled');
        wrap.appendChild(h('div', { class: 'pw-card' + (best ? ' best' : '') }, [
          best ? h('span', { class: 'pw-badge', text: 'Best value' }) : h('span'),
          h('h2', { text: p.name }), h('div', { class: 'pw-price' }, [money(p.amountEgp), h('small', { text: ' / ' + p.period }), p.usd ? h('small', { class: 'pw-usd', text: ' ' + p.usd }) : h('span')]),
          h('div', { class: 'pw-note', text: best ? '12 months of access, 12 for the price of 10' : 'One month of access' }),
          h('ul', {}, [h('li', { text: 'All four exam tracks' }), h('li', { text: 'Study planner and progress tracking' }), h('li', { text: 'Department members only' })]), btn]));
      });
      var box = h('div', { class: 'pw-box' }, [h('h2', { text: 'Payment methods' }), h('div', { class: 'pw-methods' }, C.methods.map(function (m) { return h('span', { class: 'pw-method', text: m.label + (m.available ? '' : ' (not connected yet)') }); })),
        (function(){ var mn = h('div', { class: 'pw-note' }); mn.innerHTML = C.methodsNote || 'Payment details and renewal terms will appear here once payments are connected.'; return mn; })()]);
      return h('div', {}, [wrap, h('div', { style: 'height:14px' }), box]);
    }
    function checkout(p) { settle(A.startCheckout(p.id, 'card')).then(function (r) { if (r && r.url) location.href = r.url; }); }
    function access() {
      var box = h('div', { class: 'pw-box' }, [h('h2', { text: 'My access' }), h('p', { class: 'pw-note', text: 'Checking your access…' })]);
      settle(A.getSession()).then(function (s) {
        if (!s) { box.innerHTML = ''; box.appendChild(h('h2', { text: 'My access' })); box.appendChild(h('p', { text: 'Sign in to see your access.' })); return; }
        return settle(A.getEntitlement()).then(function (e) {
          box.innerHTML = ''; box.appendChild(h('h2', { text: 'My access' }));
          box.appendChild(h('p', { text: 'Signed in as ' + (s.email || s.userId) }));
          box.appendChild(h('p', { text: e ? ('Active until ' + fmtDate(e.endsAt) + (e.amountEgp ? '' : ' (free access)')) : 'No active access.' }));
        });
      }).catch(function (x) { box.innerHTML = ''; box.appendChild(h('h2', { text: 'My access' })); box.appendChild(h('p', { text: 'Access could not be checked right now.' })); });
      return box;
    }
    function promo() {
      if (!C.promoActive) {
        return h('div', { class: 'pw-box' }, [h('h2', { text: 'Have a code?' }),
          h('p', { class: 'pw-note', text: 'Promo codes are not active yet. When they open, the course owner will give you a personal code and you can enter it here.' }),
          h('div', { class: 'pw-row' }, [h('input', { placeholder: 'Enter your code', autocomplete: 'off', disabled: 'disabled' }), h('button', { class: 'pw-btn ghost', text: 'Not active yet', disabled: 'disabled' })])]);
      }
      var inp = h('input', { placeholder: 'Enter your code', autocomplete: 'off' }), msg = h('div', { class: 'pw-msg' });
      var b = h('button', { class: 'pw-btn ghost', text: 'Redeem', onclick: function () {
        msg.className = 'pw-msg'; msg.textContent = 'Checking…';
        settle((function () { try { return A.redeem(inp.value); } catch (x) { return Promise.reject(x); } })()).then(function (r) {
          msg.className = 'pw-msg ok'; msg.textContent = 'Code accepted. Free access until ' + fmtDate(r.endsAt) + '.';
        }).catch(function (x) {
          msg.className = 'pw-msg err';
          msg.textContent = (x && x.code && MESSAGES[x.code]) ? MESSAGES[x.code] : ('That code could not be used: ' + ((x && x.message) || 'unknown error') + '.');
        });
      } });
      return h('div', { class: 'pw-box' }, [h('h2', { text: 'Have a code?' }), h('p', { class: 'pw-note', text: 'Free-access codes are issued personally by the course owner.' }), h('div', { class: 'pw-row' }, [inp, b]), msg]);
    }
    function render() {
      el.innerHTML = '';
      el.appendChild(h('h1', { text: 'Membership' })); el.appendChild(h('p', { class: 'pw-sub', text: 'Structured haematology exam preparation for the department.' }));
      el.appendChild(status());
      var tabs = h('div', { class: 'pw-tabs', role: 'tablist' });
      [['plans', 'Plans'], ['access', 'My access'], ['promo', 'Promo code']].forEach(function (t) { tabs.appendChild(h('button', { class: 'pw-tab', role: 'tab', 'aria-selected': String(tab === t[0]), text: t[1], onclick: function () { tab = t[0]; render(); } })); });
      el.appendChild(tabs);
      el.appendChild(tab === 'plans' ? plans() : tab === 'access' ? access() : promo());
      el.appendChild(h('div', { class: 'pw-foot', text: 'Questions about access or billing: ' + (C.support || 'contact the course owner') + '. Access is for approved department members only.' }));
    }
    render(); return { render: render, setTab: function (t) { tab = t; render(); } };
  }
  root.PaywallUI = { mount: mount };
})(this);
