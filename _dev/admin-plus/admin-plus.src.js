/* Admin Console additions (z1096, theme and countries z1103, replies and internet-address countries z1104): app statistics,
   access renewal (one by one, everyone, automatic), email all members, replies to Contact us messages, and scrolling, searchable lists. Owner/admin screen only: every call goes to an
   admin-only database function (is_owner() on the server), through the app's own signed-in client
   (window.__haAdminRpc, set by the Admin screen). Nothing here polls: data loads when a panel opens
   or when a button is pressed. Statistics come from a summary the server keeps for 10 minutes. */
(function () {
  /* Colours come from the app's own theme variables, so the panels follow light, sepia, night and the red brand theme. */
  var INK = 'var(--ds-ink,#1b2430)', LINE = 'var(--ds-hairline,#d9dde3)', SURF = 'var(--surface,#fff)', ACC = 'var(--ds-teal,var(--brand,#b3141f))', SOFT = 'var(--accent-soft,rgba(179,20,31,.06))';
  var CSS = '[data-ha-admin] table:not(.hap-t){display:block;max-height:min(62vh,560px);overflow:auto;-webkit-overflow-scrolling:touch}'
    + '[data-ha-admin] table:not(.hap-t) thead th{position:sticky;top:0;background:' + SURF + ';z-index:1}'
    + '.hap-sec{color:' + INK + '}.hap-sec>summary{cursor:pointer;list-style:revert;margin:0 0 6px}'
    + '.hap-note{font-size:13px;opacity:.75;margin:6px 0}'
    + '.hap-msg{font-size:13.5px;margin:6px 0;min-height:1em}.hap-msg.err{color:var(--bad,#b00020)}.hap-msg.ok{color:var(--ok,#0f766e)}'
    + '.hap-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;margin:8px 0}'
    + '.hap-card{border:1px solid ' + LINE + ';border-radius:4px;padding:8px 10px;background:' + SURF + '}'
    + '.hap-card b{display:block;font-size:22px;line-height:1.2;color:' + ACC + '}.hap-card span{font-size:12.5px;opacity:.8}'
    + '.hap-h{margin:14px 0 4px;font-size:15px;font-weight:700}'
    + '.hap-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:6px 0}'
    + '.hap-in{min-height:40px;padding:7px 9px;border:1px solid ' + LINE + ';border-radius:4px;font:inherit;font-size:14px;background:' + SURF + ';color:' + INK + ';box-sizing:border-box}'
    + '.hap-box{max-height:min(62vh,560px);overflow:auto;border:1px solid ' + LINE + ';border-radius:4px;margin-top:6px}'
    + '.hap-t{border-collapse:collapse;width:100%;font-size:13.5px}.hap-t th,.hap-t td{padding:6px 8px;border-bottom:1px solid ' + LINE + ';text-align:left;vertical-align:middle}'
    + '.hap-t th{position:sticky;top:0;background:' + SURF + ';z-index:1}.hap-bar{display:inline-block;height:8px;background:' + ACC + ';border-radius:4px;margin-left:6px;vertical-align:middle;opacity:.7}'
    + '.hap-btn{font:inherit;font-size:14px;min-height:44px;padding:8px 12px;border-radius:4px;border:1px solid ' + ACC + ';background:' + ACC + ';color:' + SURF + ';font-weight:600;cursor:pointer}'
    + '.hap-btn.sec{background:' + SURF + ';color:' + ACC + ';border-color:' + LINE + '}.hap-btn[disabled]{opacity:.5;cursor:default}'
    + '.hap-btn.warn{background:var(--bad,#b00020);border-color:var(--bad,#b00020);color:#fff}'
    + '.hap-filter{display:flex;gap:8px;align-items:center;margin:6px 0;font-size:13px}.hap-filter span{opacity:.75}'
    + '.hap-reply{border:1px solid ' + LINE + ';border-radius:4px;padding:8px 10px;margin:8px 0;background:' + SOFT + ';color:' + INK + '}'
    + '.hap-reply textarea{width:100%;min-height:130px;resize:vertical;line-height:1.45}.hap-reply .hap-in{width:100%}'
    + '.hap-chip{display:inline-block;border:1px solid ' + LINE + ';background:' + SOFT + ';border-radius:999px;padding:3px 10px;margin:3px 6px 3px 0;font-size:13px}';

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function num(n) { return n == null ? '–' : Number(n).toLocaleString(); }
  function rpc(name, args) {
    if (typeof window.__haAdminRpc !== 'function') return Promise.reject(new Error('Open the Admin screen again.'));
    return window.__haAdminRpc(name, args || {}).then(function (r) {
      if (r && r.error) throw new Error(r.error.message || String(r.error));
      return r ? r.data : null;
    });
  }
  function say(el, text, kind) { el.textContent = text || ''; el.className = 'hap-msg' + (kind ? ' ' + kind : ''); }
  function fmtDate(s) { if (!s) return ''; var d = new Date(s); return isNaN(d) ? '' : d.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }); }
  function daysLeft(s) { if (!s) return null; return Math.ceil((new Date(s) - Date.now()) / 86400000); }
  /* a button that needs a second press within 6 seconds */
  function twoStep(btn, label, confirmLabel, run) {
    var armed = 0, t = null;
    btn.textContent = label();
    btn.onclick = function () {
      if (!armed) { armed = 1; btn.textContent = confirmLabel(); btn.classList.add('warn'); t = setTimeout(reset, 6000); return; }
      reset(); run();
    };
    function reset() { armed = 0; clearTimeout(t); btn.classList.remove('warn'); btn.textContent = label(); }
    return reset;
  }

  /* ---------- statistics ---------- */
  function statsPanel(sec) {
    sec.innerHTML = '<summary>App statistics</summary><div class="hap-msg" data-m></div><div data-body></div>'
      + '<div class="hap-row"><button type="button" class="hap-btn sec" data-r>Refresh</button><span class="hap-note" data-at></span></div>'
      + '<p class="hap-note">Which sections people open, question-bank use and quiz scores stay on each learner\'s device, so they are not counted here.</p>';
    var msg = sec.querySelector('[data-m]'), body = sec.querySelector('[data-body]'), at = sec.querySelector('[data-at]'), btn = sec.querySelector('[data-r]');
    function card(v, label) { return '<div class="hap-card"><b>' + num(v) + '</b><span>' + esc(label) + '</span></div>'; }
    function adminsHtml(list) {
      if (!list.length) return '';
      return '<div class="hap-h">Admins (' + list.length + ')</div><div>' + list.map(function (x) {
        return '<span class="hap-chip">' + esc(x.email) + (x.role === 'owner' ? ' · owner' : ' · admin') + '</span>'; }).join('') + '</div>';
    }
    function ccName(code) {
      try { if (window.Intl && Intl.DisplayNames) { var n = new Intl.DisplayNames(['en'], { type: 'region' }).of(code); if (n && n !== code) return n; } } catch (e) {}
      return code;
    }
    function ipCountriesHtml(d) {
      var rows = d.ip_countries || [], known = d.ip_known || 0, all = d.ip_members || 0, req = d.ip_requests || [];
      var since = d.ip_since ? fmtDate(d.ip_since) : '';
      var h = '<div class="hap-h">Members by country, from internet address (' + rows.length + ')</div>'
        + '<p class="hap-note">Counted when a member opens the app' + (since ? ', starting ' + esc(since) : ' from now on') + '. '
        + num(known) + ' of ' + num(all) + ' members are counted so far; the rest appear once they open the app again. Only the country is kept, never the address.</p>';
      if (rows.length) {
        var mx = Math.max.apply(null, [1].concat(rows.map(function (x) { return x.members || 0; })));
        h += '<div class="hap-box"><table class="hap-t"><thead><tr><th>Country</th><th>Members</th><th>With access now</th></tr></thead><tbody>'
          + rows.map(function (x) { return '<tr><td>' + esc(ccName(x.code)) + '</td><td>' + num(x.members) + '<span class="hap-bar" style="width:' + Math.round(60 * (x.members || 0) / mx) + 'px"></span></td><td>' + num(x.active) + '</td></tr>'; }).join('')
          + '</tbody></table></div>';
      }
      if (req.length) {
        h += '<div class="hap-h">New access requests by country, from internet address</div><div class="hap-box"><table class="hap-t"><thead><tr><th>Country</th><th>Requests</th></tr></thead><tbody>'
          + req.map(function (x) { return '<tr><td>' + esc(ccName(x.code)) + '</td><td>' + num(x.requests) + '</td></tr>'; }).join('') + '</tbody></table></div>';
      }
      return h;
    }
    function countriesHtml(rows) {
      if (!rows.length) return '';
      var mx = Math.max.apply(null, [1].concat(rows.map(function (x) { return x.members || 0; })));
      return '<div class="hap-h">Members by country, from WhatsApp number (' + rows.length + ')</div>'
        + '<p class="hap-note">From the country code of the WhatsApp number in each member\'s latest access request. "Not given" means no number was left.</p>'
        + '<div class="hap-box"><table class="hap-t"><thead><tr><th>Country</th><th>Members</th><th>With access now</th></tr></thead><tbody>'
        + rows.map(function (x) { return '<tr><td>' + esc(x.country) + '</td><td>' + num(x.members) + '<span class="hap-bar" style="width:' + Math.round(60 * (x.members || 0) / mx) + 'px"></span></td><td>' + num(x.active) + '</td></tr>'; }).join('')
        + '</tbody></table></div>';
    }
    function draw(d) {
      var m = d.members || {}, a = d.access || {}, r = d.requests || {}, c = d.codes || {}, ml = d.mail || {}, ac = d.activity || {}, dv = d.devices || {}, ct = d.content || {}, ms = d.messages || {};
      var senders = ml.by_sender_24h || {}, sk = Object.keys(senders);
      var h = '<div class="hap-h">Members and access</div><div class="hap-cards">'
        + card(m.total, 'members') + card(a.active, 'with access now') + card(a.expiring_7d, 'access ends within 7 days')
        + card(a.expired, 'access ended') + card(a.never_redeemed, 'approved, no code used yet') + card(m.never_signed_in, 'approved, never signed in')
        + card(a.auto_renew_on, 'set to renew automatically') + card(m.registered, 'Google accounts signed in') + card(m.admins, 'admins') + '</div>'
        + adminsHtml(d.admin_list || []) + ipCountriesHtml(d) + countriesHtml(d.countries || [])
        + '<div class="hap-h">Learning activity</div><div class="hap-cards">'
        + card(ac.today, 'learners active today') + card(ac.last_7d, 'active in the last 7 days') + card(ac.last_30d, 'active in the last 30 days')
        + card(dv.active, 'devices registered') + card(dv.seen_24h, 'devices used in 24 hours') + card(ct.downloads_7d, 'downloads in 7 days')
        + card(ct.downloaders_7d, 'people who downloaded, 7 days') + card(ct.ai_questions_7d, 'AI tutor questions, 7 days') + card(ct.morph_uploads_7d, 'morphology uploads, 7 days') + '</div>'
        + '<div class="hap-h">Requests, codes and emails</div><div class="hap-cards">'
        + card(r.last_24h, 'access requests in 24 hours') + card(r.open, 'requests waiting') + card(c.redeemed_24h, 'codes used in 24 hours')
        + card(c.redeemed_total, 'codes used in total') + card(ml.codes_waiting, 'code emails waiting') + card(ml.broadcast_waiting, 'member emails waiting')
        + card(ml.sent_24h, 'emails sent in 24 hours') + card(ml.codes_failed, 'code emails that failed 5 times')
        + sk.map(function (k) { return card(senders[k], 'sent by ' + k + ' (24 h)'); }).join('') + '</div>'
        + '<div class="hap-h">Support and payments</div><div class="hap-cards">'
        + card(ms.unread, 'unread messages') + card(ms.not_done, 'messages not done') + card(ct.flags_open, 'flagged questions open')
        + card(a.paid_orders, 'paid orders') + card(a.paid_egp, 'EGP paid in total') + card(a.paid_orders_30d, 'paid orders, 30 days') + card(ct.shared_tabs, 'shared tabs') + '</div>';
      var days = (d.daily || []).slice().reverse(), max = {};
      ['signups', 'requests', 'redeemed', 'emails', 'active', 'downloads'].forEach(function (k) { max[k] = Math.max.apply(null, [1].concat(days.map(function (x) { return x[k] || 0; }))); });
      function cell(x, k) { return '<td>' + num(x[k]) + '<span class="hap-bar" style="width:' + Math.round(40 * (x[k] || 0) / max[k]) + 'px"></span></td>'; }
      h += '<div class="hap-h">Last 14 days (Cairo time)</div><div class="hap-box"><table class="hap-t"><thead><tr><th>Day</th><th>New sign-ins</th><th>Requests</th><th>Codes used</th><th>Emails sent</th><th>Active learners</th><th>Downloads</th></tr></thead><tbody>'
        + days.map(function (x) { return '<tr><td>' + esc(fmtDate(x.day)) + '</td>' + cell(x, 'signups') + cell(x, 'requests') + cell(x, 'redeemed') + cell(x, 'emails') + cell(x, 'active') + cell(x, 'downloads') + '</tr>'; }).join('')
        + '</tbody></table></div>';
      body.innerHTML = h;
      at.textContent = d.computed_at ? 'Figures from ' + new Date(d.computed_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) + '. They are kept for 10 minutes.' : '';
    }
    function load(refresh) {
      say(msg, 'Loading statistics...'); btn.disabled = true;
      rpc('owner_stats', { p_refresh: !!refresh }).then(function (d) { say(msg, ''); draw(d || {}); }, function (e) { say(msg, 'Statistics did not load: ' + e.message, 'err'); })
        .then(function () { btn.disabled = false; });
    }
    btn.onclick = function () { load(true); };
    var done = false;
    sec.addEventListener('toggle', function () { if (sec.open && !done) { done = true; load(false); } });
    if (sec.open) { done = true; load(false); }
  }

  /* ---------- access and renewal ---------- */
  var GROUPS = [['active', 'Members with access now'], ['expiring7', 'Access ends within 7 days'], ['expired30', 'Access ended in the last 30 days'],
    ['expired', 'Everyone whose access has ended'], ['all_signed_in', 'Every member who has signed in']];
  function accessPanel(sec) {
    sec.innerHTML = '<summary>Access and renewal</summary>'
      + '<div class="hap-h">Automatic renewal</div>'
      + '<div class="hap-row"><label><input type="checkbox" data-auto> Renew every member automatically when their access ends</label>'
      + '<label>Days <input class="hap-in" data-days type="number" min="1" max="365" value="30" style="width:80px"></label>'
      + '<button type="button" class="hap-btn" data-save>Save</button></div>'
      + '<p class="hap-note">Runs once a day at 2:15 AM Cairo time. It renews members whose access ends within the next day or ended in the last 3 days. In the list below, each member can follow this switch, always renew, or never renew.</p>'
      + '<div class="hap-msg" data-m1></div>'
      + '<div class="hap-h">Add days to a group</div>'
      + '<div class="hap-row"><select class="hap-in" data-g>' + GROUPS.map(function (g) { return '<option value="' + g[0] + '">' + esc(g[1]) + '</option>'; }).join('') + '</select>'
      + '<label>Days <input class="hap-in" data-gd type="number" min="1" max="365" value="30" style="width:80px"></label>'
      + '<button type="button" class="hap-btn sec" data-count>Count</button><button type="button" class="hap-btn" data-go disabled>Add days</button></div>'
      + '<p class="hap-note">Days are added to each member\'s current end date if their access is still running, or from today if it has ended.</p>'
      + '<div class="hap-msg" data-m2></div>'
      + '<div class="hap-h">Members</div>'
      + '<div class="hap-row"><input class="hap-in" data-q placeholder="Search email" style="flex:1;min-width:180px">'
      + '<select class="hap-in" data-f><option value="">Everyone</option><option value="on">With access</option><option value="soon">Access ends within 7 days</option><option value="ended">Access ended</option><option value="none">No code used yet</option><option value="out">Never signed in</option><option value="auto">Renews automatically</option></select>'
      + '<button type="button" class="hap-btn sec" data-reload>Reload</button></div>'
      + '<div class="hap-filter" data-count-line></div><div class="hap-msg" data-m3></div>'
      + '<div class="hap-box"><table class="hap-t"><thead><tr><th>Email</th><th>Access ends</th><th>Days left</th><th>Last seen</th><th>Renews</th><th></th></tr></thead><tbody data-rows></tbody></table></div>';
    var $ = function (s) { return sec.querySelector(s); };
    var rows = [], settings = { auto_renew_all: false, renew_days: 30 }, loaded = false;
    function effectiveAuto(r) { return r.auto_renew === true || (r.auto_renew == null && settings.auto_renew_all); }
    function match(r) {
      var q = $('[data-q]').value.trim().toLowerCase(), f = $('[data-f]').value, dl = daysLeft(r.access_end);
      if (r.removed) return false;
      if (q && r.email.indexOf(q) < 0) return false;
      if (f === 'on') return dl != null && dl > 0;
      if (f === 'soon') return dl != null && dl > 0 && dl <= 7;
      if (f === 'ended') return dl != null && dl <= 0;
      if (f === 'none') return !r.access_end && r.signed_in;
      if (f === 'out') return !r.signed_in;
      if (f === 'auto') return effectiveAuto(r);
      return true;
    }
    function draw() {
      var list = rows.filter(match), live = rows.filter(function (r) { return !r.removed; }).length;
      $('[data-count-line]').textContent = 'Showing ' + list.length.toLocaleString() + ' of ' + live.toLocaleString() + ' members.';
      $('[data-rows]').innerHTML = list.map(function (r) {
        var dl = daysLeft(r.access_end), sel = r.auto_renew === true ? 'on' : r.auto_renew === false ? 'off' : '';
        return '<tr data-e="' + esc(r.email) + '"><td>' + esc(r.email) + (r.is_admin ? ' <small>(admin)</small>' : '') + '</td>'
          + '<td>' + (r.access_end ? esc(fmtDate(r.access_end)) : (r.signed_in ? 'no code used' : 'not signed in')) + '</td>'
          + '<td>' + (dl == null ? '' : dl > 0 ? dl : 'ended') + '</td><td>' + esc(fmtDate(r.last_seen)) + '</td>'
          + '<td><select class="hap-in" data-auto-one aria-label="Automatic renewal for ' + esc(r.email) + '">'
          + '<option value=""' + (sel === '' ? ' selected' : '') + '>Follow switch (' + (settings.auto_renew_all ? 'on' : 'off') + ')</option>'
          + '<option value="on"' + (sel === 'on' ? ' selected' : '') + '>Always</option><option value="off"' + (sel === 'off' ? ' selected' : '') + '>Never</option></select></td>'
          + '<td>' + (r.signed_in ? '<button type="button" class="hap-btn sec" data-plus>+' + settings.renew_days + ' days</button>' : '') + '</td></tr>';
      }).join('');
    }
    function loadAll() {
      say($('[data-m3]'), 'Loading members...');
      return Promise.all([rpc('owner_access_settings'), rpc('owner_access_list')]).then(function (res) {
        settings = res[0] || settings; rows = (res[1] || []).map(function (r) { r.email = String(r.email || '').toLowerCase(); return r; });
        $('[data-auto]').checked = !!settings.auto_renew_all; $('[data-days]').value = settings.renew_days; $('[data-gd]').value = settings.renew_days;
        say($('[data-m3]'), ''); draw();
      }, function (e) { say($('[data-m3]'), 'Members did not load: ' + e.message, 'err'); });
    }
    $('[data-q]').oninput = draw; $('[data-f]').onchange = draw; $('[data-reload]').onclick = loadAll;
    $('[data-save]').onclick = function () {
      var d = parseInt($('[data-days]').value, 10);
      if (!(d >= 1 && d <= 365)) { say($('[data-m1]'), 'Days must be 1 to 365.', 'err'); return; }
      rpc('owner_set_access_settings', { p_auto_renew_all: $('[data-auto]').checked, p_renew_days: d }).then(function (s) {
        settings = s || settings; say($('[data-m1]'), 'Saved. Automatic renewal is ' + (settings.auto_renew_all ? 'on' : 'off') + ' for members who follow the switch, ' + settings.renew_days + ' days each time.', 'ok'); draw();
      }, function (e) { say($('[data-m1]'), 'Not saved: ' + e.message, 'err'); });
    };
    var pending = null;
    function gdays() { return parseInt($('[data-gd]').value, 10); }
    var go = $('[data-go]');
    var resetGo = twoStep(go, function () { return pending ? 'Add ' + gdays() + ' days to ' + pending.toLocaleString() + ' members' : 'Add days'; },
      function () { return 'Press again to add ' + gdays() + ' days to ' + (pending || 0).toLocaleString(); }, function () {
        var g = $('[data-g]').value, d = gdays(); go.disabled = true;
        rpc('owner_renew_all', { p_scope: g, p_days: d, p_dry_run: false }).then(function (r) {
          say($('[data-m2]'), 'Done. ' + num(r && r.count) + ' members got ' + d + ' more days.', 'ok'); pending = null; resetGo(); loadAll();
        }, function (e) { say($('[data-m2]'), 'Not done: ' + e.message, 'err'); go.disabled = false; });
      });
    function invalidate() { pending = null; go.disabled = true; resetGo(); say($('[data-m2]'), ''); }
    $('[data-g]').onchange = invalidate; $('[data-gd]').oninput = invalidate;
    $('[data-count]').onclick = function () {
      var d = gdays();
      if (!(d >= 1 && d <= 365)) { say($('[data-m2]'), 'Days must be 1 to 365.', 'err'); return; }
      rpc('owner_renew_all', { p_scope: $('[data-g]').value, p_days: d, p_dry_run: true }).then(function (r) {
        pending = r && r.count || 0; go.disabled = !pending; resetGo();
        say($('[data-m2]'), pending ? pending.toLocaleString() + ' members are in this group.' : 'Nobody is in this group right now.');
      }, function (e) { say($('[data-m2]'), 'Could not count: ' + e.message, 'err'); });
    };
    $('[data-rows]').addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-plus]'); if (!b) return;
      var email = b.closest('tr').getAttribute('data-e'); b.disabled = true;
      rpc('owner_renew', { p_email: email, p_days: settings.renew_days }).then(function (end) {
        rows.forEach(function (r) { if (r.email === email) r.access_end = end; });
        say($('[data-m3]'), email + ' now has access until ' + fmtDate(end) + '.', 'ok'); draw();
      }, function (e) { say($('[data-m3]'), 'Not renewed: ' + e.message, 'err'); b.disabled = false; });
    });
    $('[data-rows]').addEventListener('change', function (ev) {
      var s = ev.target.closest('[data-auto-one]'); if (!s) return;
      var email = s.closest('tr').getAttribute('data-e'), v = s.value === 'on' ? true : s.value === 'off' ? false : null;
      rpc('owner_set_auto_renew', { p_email: email, p_value: v }).then(function () {
        rows.forEach(function (r) { if (r.email === email) r.auto_renew = v; });
        say($('[data-m3]'), 'Saved for ' + email + '.', 'ok');
      }, function (e) { say($('[data-m3]'), 'Not saved: ' + e.message, 'err'); });
    });
    sec.addEventListener('toggle', function () { if (sec.open && !loaded) { loaded = true; loadAll(); } });
  }

  /* ---------- email all members ---------- */
  var AUD = [['members', 'All members'], ['active', 'Members with access now'], ['expiring7', 'Access ends within 7 days'], ['expired', 'Access ended'], ['no_access', 'Members without access now']];
  function mailPanel(sec) {
    sec.innerHTML = '<summary>Email all members</summary>'
      + '<p class="hap-note">The message goes from your two Gmail senders, one email per person, so nobody sees the other addresses. Gmail lets them send about 200 emails a day in all, shared with the access-code emails.</p>'
      + '<div class="hap-row"><select class="hap-in" data-a>' + AUD.map(function (g) { return '<option value="' + g[0] + '">' + esc(g[1]) + '</option>'; }).join('') + '</select><span class="hap-note" data-n></span></div>'
      + '<div class="hap-row"><input class="hap-in" data-s maxlength="150" placeholder="Subject" style="flex:1;min-width:220px"></div>'
      + '<textarea class="hap-in" data-b rows="8" maxlength="10000" placeholder="Message (plain text). The site link is added at the end." style="width:100%;box-sizing:border-box"></textarea>'
      + '<div class="hap-note" data-est></div>'
      + '<div class="hap-row"><button type="button" class="hap-btn" data-send disabled>Send</button></div><div class="hap-msg" data-m></div>'
      + '<div class="hap-h">Sent messages</div><div class="hap-box"><table class="hap-t"><thead><tr><th>Started</th><th>Subject</th><th>To</th><th>Sent</th><th>Waiting</th><th>Failed</th><th></th></tr></thead><tbody data-list></tbody></table></div>';
    var $ = function (s) { return sec.querySelector(s); }, info = null, loaded = false;
    function est() {
      if (!info) { $('[data-est]').textContent = ''; return; }
      var perDay = info.codes_waiting > 0 ? 65 : 100 * Math.max(1, info.senders || 2);
      var queue = (info.broadcast_waiting || 0) + (info.count || 0), days = Math.max(1, Math.ceil(queue / perDay));
      $('[data-n]').textContent = num(info.count) + ' people';
      $('[data-est]').textContent = 'About ' + days + (days === 1 ? ' day' : ' days') + ' to reach everyone, at around ' + perDay + ' a day'
        + (info.codes_waiting > 0 ? ' while ' + num(info.codes_waiting) + ' code emails are also waiting' : '')
        + (info.broadcast_waiting ? ', after ' + num(info.broadcast_waiting) + ' emails still going out from an earlier message' : '') + '.';
    }
    function ready() { var ok = info && info.count > 0 && $('[data-s]').value.trim().length >= 3 && $('[data-b]').value.trim().length >= 10; send.disabled = !ok; if (!ok) resetSend(); }
    function preview() {
      $('[data-n]').textContent = 'Counting...';
      return rpc('owner_broadcast_preview', { p_audience: $('[data-a]').value }).then(function (d) { info = d; est(); ready(); resetSend(); },
        function (e) { info = null; $('[data-n]').textContent = ''; say($('[data-m]'), 'Could not count: ' + e.message, 'err'); });
    }
    function list() {
      return rpc('owner_broadcast_list').then(function (rs) {
        $('[data-list]').innerHTML = (rs || []).map(function (r) {
          var aud = (AUD.filter(function (a) { return a[0] === r.audience; })[0] || [0, r.audience])[1];
          return '<tr><td>' + esc(fmtDate(r.created_at)) + '</td><td>' + esc(r.subject) + '</td><td>' + esc(aud) + ' (' + num(r.total) + ')</td><td>' + num(r.sent) + '</td><td>'
            + (r.status === 'cancelled' ? 'stopped' : num(r.waiting)) + '</td><td>' + num(r.failed) + '</td><td>'
            + (r.status === 'sending' ? '<button type="button" class="hap-btn sec" data-stop="' + r.id + '">Stop</button>' : '') + '</td></tr>';
        }).join('') || '<tr><td colspan="7">Nothing sent yet.</td></tr>';
      }, function (e) { say($('[data-m]'), 'The list did not load: ' + e.message, 'err'); });
    }
    var send = $('[data-send]');
    var resetSend = twoStep(send, function () { return info && info.count ? 'Send to ' + info.count.toLocaleString() + ' people' : 'Send'; },
      function () { return 'Press again to send to ' + (info ? info.count : 0).toLocaleString() + ' people'; }, function () {
        send.disabled = true;
        rpc('owner_broadcast_send', { p_subject: $('[data-s]').value.trim(), p_body: $('[data-b]').value, p_audience: $('[data-a]').value }).then(function (r) {
          say($('[data-m]'), 'Queued for ' + num(r && r.total) + ' people. The Gmail senders start within a minute.', 'ok');
          $('[data-s]').value = ''; $('[data-b]').value = ''; preview(); list();
        }, function (e) { say($('[data-m]'), 'Not sent: ' + e.message, 'err'); send.disabled = false; });
      });
    $('[data-a]').onchange = preview; $('[data-s]').oninput = ready; $('[data-b]').oninput = ready;
    $('[data-list]').addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-stop]'); if (!b) return;
      if (b.getAttribute('data-armed') !== '1') { b.setAttribute('data-armed', '1'); b.textContent = 'Press again to stop'; return; }
      b.disabled = true;
      rpc('owner_broadcast_cancel', { p_id: Number(b.getAttribute('data-stop')) }).then(function () { say($('[data-m]'), 'Stopped. Emails already sent stay sent.', 'ok'); list(); preview(); },
        function (e) { say($('[data-m]'), 'Not stopped: ' + e.message, 'err'); b.disabled = false; });
    });
    sec.addEventListener('toggle', function () { if (sec.open && !loaded) { loaded = true; preview(); list(); } });
  }

  /* ---------- reply by email to a Contact us message ---------- */
  var replied = null, repliesAt = 0, repliesBusy = false;
  function loadReplies(force) {
    if (repliesBusy || (!force && replied && Date.now() - repliesAt < 120000)) return;
    repliesBusy = true;
    rpc('owner_contact_replies').then(function (rs) {
      replied = {}; (rs || []).forEach(function (r) { replied[r.message_id] = r; }); repliesAt = Date.now(); labelReplies();
    }, function () { replied = replied || {}; repliesAt = Date.now(); }).then(function () { repliesBusy = false; });
  }
  function replyLabel(r) {
    if (!r) return 'Reply by email';
    var st = r.sent_at ? '' : r.failed ? ' (not sent)' : ' (sending)';
    return 'Replied ' + fmtDate(r.replied_at) + st + ' · reply again';
  }
  function labelReplies() {
    if (!replied) return;
    var bs = document.querySelectorAll('button[data-ha-reply]');
    for (var i = 0; i < bs.length; i++) {
      var t = replyLabel(replied[bs[i].getAttribute('data-ha-reply')]);
      if (bs[i].textContent !== t) bs[i].textContent = t;
    }
  }
  window.__haReply = function (m, btn) {
    if (!m || !m.id || !btn) return;
    var row = btn.parentNode, card = row && row.parentNode;
    if (!card) return;
    var open = card.querySelector('.hap-reply');
    if (open) { open.parentNode.removeChild(open); return; }
    if (!document.getElementById('hap-css')) { var st = document.createElement('style'); st.id = 'hap-css'; st.textContent = CSS; document.head.appendChild(st); }
    var first = String(m.name || '').trim().split(/\s+/)[0] || '';
    var box = document.createElement('div'); box.className = 'hap-reply';
    box.innerHTML = '<div class="hap-note" style="margin-top:0">To ' + esc(m.email) + '</div>'
      + '<input class="hap-in" data-s maxlength="150" aria-label="Subject">'
      + '<textarea class="hap-in" data-b maxlength="9000" aria-label="Your reply" style="margin-top:6px"></textarea>'
      + '<div class="hap-row"><button type="button" class="hap-btn" data-go>Send reply</button><button type="button" class="hap-btn sec" data-x>Cancel</button></div>'
      + '<div class="hap-msg" data-m></div>'
      + '<p class="hap-note">It goes from the academy Gmail within a few minutes, with their message quoted below your words. When they answer, it comes to your Gmail.</p>';
    card.appendChild(box);
    var sj = box.querySelector('[data-s]'), bd = box.querySelector('[data-b]'), go = box.querySelector('[data-go]'), msg = box.querySelector('[data-m]');
    sj.value = 'Re: ' + (m.topic ? m.topic : 'your message to Hematology Academy');
    bd.value = 'Hi' + (first ? ' ' + first : '') + ',\n\n';
    bd.focus(); try { bd.setSelectionRange(bd.value.length, bd.value.length); } catch (e) {}
    box.querySelector('[data-x]').onclick = function () { box.parentNode && box.parentNode.removeChild(box); };
    go.onclick = function () {
      var subject = sj.value.trim(), body = bd.value.trim();
      if (subject.length < 3) { say(msg, 'Add a subject of at least 3 characters.', 'err'); return; }
      if (body.replace(/^hi\b[^\n]*,?/i, '').trim().length < 2) { say(msg, 'Write your reply first.', 'err'); return; }
      go.disabled = true; say(msg, 'Sending...');
      rpc('owner_reply_contact', { p_id: m.id, p_subject: subject, p_body: body }).then(function (r) {
        say(msg, 'Reply queued for ' + ((r && r.email) || m.email) + '. It usually goes out within a few minutes.', 'ok');
        sj.disabled = true; bd.disabled = true; go.style.display = 'none';
        replied = replied || {}; replied[m.id] = { message_id: m.id, replied_at: new Date().toISOString(), sent_at: null, failed: false };
        labelReplies(); setTimeout(function () { loadReplies(true); }, 90000);
      }, function (e) { say(msg, 'Not sent: ' + e.message, 'err'); go.disabled = false; });
    };
  };

  /* ---------- search boxes over the console's own long lists ---------- */
  function filterTables(root) {
    var ts = root.querySelectorAll('table:not(.hap-t)');
    for (var i = 0; i < ts.length; i++) {
      var t = ts[i], body = t.tBodies[0];
      if (!body) continue;
      var box = t.previousElementSibling && t.previousElementSibling.hasAttribute('data-ha-filter') ? t.previousElementSibling : null;
      if (!box) {
        if (body.rows.length < 8) continue;
        box = document.createElement('div'); box.setAttribute('data-ha-filter', ''); box.className = 'hap-filter';
        box.innerHTML = '<input class="hap-in" type="search" placeholder="Search this list" style="flex:1;max-width:320px"><span></span>';
        t.parentNode.insertBefore(box, t);
        box.querySelector('input').addEventListener('input', function () { applyFilter(this.parentNode.nextElementSibling, this.parentNode); });
      }
      applyFilter(t, box);
    }
  }
  function applyFilter(t, box) {
    if (!t || !t.tBodies || !t.tBodies[0]) return;
    var q = box.querySelector('input').value.trim().toLowerCase(), rs = t.tBodies[0].rows, shown = 0;
    for (var i = 0; i < rs.length; i++) {
      var hit = !q || rs[i].textContent.toLowerCase().indexOf(q) >= 0;
      if ((rs[i].style.display === 'none') === hit) rs[i].style.display = hit ? '' : 'none';
      if (hit) shown++;
    }
    var span = box.querySelector('span'), txt = q ? shown + ' of ' + rs.length + ' rows' : rs.length + ' rows';
    if (span.textContent !== txt) span.textContent = txt;
  }

  /* ---------- look: copy the console's own section and heading style ---------- */
  function matchLook(ref, secs) {
    try {
      var cs = getComputedStyle(ref), h = ref.querySelector('h3'), hs = h ? getComputedStyle(h) : null;
      secs.forEach(function (sec) {
        ['border', 'borderRadius', 'padding', 'background', 'boxShadow', 'margin', 'fontFamily'].forEach(function (k) { if (cs[k]) sec.style[k] = cs[k]; });
        var sm = sec.querySelector('summary');
        if (sm && hs) ['fontSize', 'fontWeight', 'fontFamily', 'color', 'letterSpacing'].forEach(function (k) { if (hs[k]) sm.style[k] = hs[k]; });
      });
    } catch (e) {}
  }

  /* ---------- placing ---------- */
  function place() {
    var people = document.querySelector('section[aria-label="People"]');
    if (!people || !people.parentNode) return;
    var root = people.parentNode;
    if (!root.hasAttribute('data-ha-admin')) root.setAttribute('data-ha-admin', '');
    if (!document.getElementById('hap-css')) { var st = document.createElement('style'); st.id = 'hap-css'; st.textContent = CSS; document.head.appendChild(st); }
    if (!root.querySelector('[data-hap-panels]')) {
      var wrap = document.createElement('div'); wrap.setAttribute('data-hap-panels', '');
      var a = document.createElement('details'); a.className = 'hap-sec'; a.open = true; a.setAttribute('aria-label', 'App statistics');
      var b = document.createElement('details'); b.className = 'hap-sec'; b.setAttribute('aria-label', 'Access and renewal');
      var c = document.createElement('details'); c.className = 'hap-sec'; c.setAttribute('aria-label', 'Email all members');
      wrap.appendChild(a); wrap.appendChild(b); wrap.appendChild(c);
      root.insertBefore(wrap, people);
      statsPanel(a); accessPanel(b); mailPanel(c);
      matchLook(people, [a, b, c]);
    }
    filterTables(root);
    if (root.querySelector('button[data-ha-reply]')) { loadReplies(false); labelReplies(); }
  }
  var queued = false;
  function soon() { if (queued) return; queued = true; requestAnimationFrame(function () { queued = false; try { place(); } catch (e) {} }); }
  function start() { soon(); new MutationObserver(soon).observe(document.body, { childList: true, subtree: true }); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
