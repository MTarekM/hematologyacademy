/* Member usage (Jan 2027; z1205: list sits open as the second Admin card). Two parts:
   1. Every signed-in member: counts opens (the app in use after a 30-minute gap), active time
      (the app on screen and in use in the last 5 minutes, or playing audio/video or reading aloud),
      questions solved and correct on the current profile, and the device kind, Android app
      version and site build. Kept in localStorage while offline and sent to the admin-only
      database function note_usage at most every 5 minutes, when the app is hidden, and when the
      connection comes back. Sends no question content, no page names and no email.
   2. Admin screen: a "Most active members" list (admin-only function owner_usage), loaded only
      when the panel is opened or Refresh is pressed; sortable by each column. */
(function () {
  var cfg = window.ACADEMY_ADMIN || {};
  if (!cfg.url || !cfg.anonKey) return;
  var QK = 'ha-usage-q', GAP = 30 * 60e3, IDLE = 5 * 60e3, EVERY = 5 * 60e3, TICK = 15e3;

  function rd() { try { var x = JSON.parse(localStorage.getItem(QK) || 'null'); if (x && typeof x.o === 'number') return x; } catch (e) {} return { o: 0, ms: 0, t: 0 }; }
  function wr(x) { try { localStorage.setItem(QK, JSON.stringify(x)); } catch (e) {} }
  function session() {
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i) || '';
        if (k.indexOf('sb-') === 0 && k.indexOf('-auth-token') > 0) {
          var raw = JSON.parse(localStorage.getItem(k)); var s = raw && (raw.currentSession || raw);
          if (s && s.access_token && s.user && s.user.id) return { token: s.access_token, exp: +s.expires_at || 0 };
        }
      }
    } catch (e) {}
    return null;
  }
  function ios() { try { return /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1); } catch (e) { return false; } }
  function inApp() { try { return /HAApp\//.test(navigator.userAgent || '') || !!window.HAApp; } catch (e) { return false; } }
  function standalone() { try { return (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true; } catch (e) { return false; } }
  function device() {
    var ua = navigator.userAgent || '', pad = /iPad/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
    if (inApp()) return 'Android app';
    if (ios()) return (pad ? 'iPad' : 'iPhone') + (standalone() ? ' home screen' : ' browser');
    if (/Android/.test(ua)) return standalone() ? 'Android installed' : 'Android browser';
    return standalone() ? 'Computer installed' : 'Computer browser';
  }
  function appVersion() { try { return inApp() && HAApp.version ? (+HAApp.version() || null) : null; } catch (e) { return null; } }
  function build() { try { var m = document.querySelector('meta[name="ha-build"]'); return (m && m.content) || null; } catch (e) { return null; } }
  function solved() {
    try {
      var st = JSON.parse(localStorage.getItem('tabank.profiles.v1') || 'null'), p = st && st.profiles && st.profiles[st.cur];
      if (!p || !p.recs) return null;
      var a = 0, c = 0, r = p.recs;
      for (var k in r) { var v = r[k]; if (v && v.c >= 0) { a++; if (v.ok) c++; } }
      return { a: a, c: c };
    } catch (e) { return null; }
  }

  /* counting */
  var lastAct = Date.now(), lastTick = Date.now();
  function visible() { return document.visibilityState !== 'hidden'; }
  function media() {
    try {
      if (window.speechSynthesis && speechSynthesis.speaking) return true;
      var els = document.querySelectorAll('audio,video');
      for (var i = 0; i < els.length; i++) if (!els[i].paused && !els[i].ended) return true;
    } catch (e) {}
    return false;
  }
  function touch() { lastAct = Date.now(); }
  function openCheck() { var x = rd(), now = Date.now(); if (!x.t || now - x.t > GAP) x.o += 1; x.t = now; wr(x); }
  function tick() {
    var now = Date.now(), dt = Math.min(now - lastTick, TICK * 2); lastTick = now;
    if (!visible()) return;
    if (now - lastAct < IDLE || media()) { var x = rd(); x.ms += dt; x.t = now; wr(x); }
    if (now - lastSent > EVERY) send(false);
  }

  /* sending */
  var lastSent = 0, busy = false, sentMeta = false;
  function send(leaving) {
    if (busy || navigator.onLine === false || !window.fetch) return;
    var s = session(); if (!s || (s.exp && s.exp * 1000 < Date.now() + 30e3)) return;
    var x = rd(), so = Math.min(x.o, 50), ss = Math.min(Math.floor(x.ms / 1000), 7200);
    if (!so && ss < 30 && sentMeta) return;
    var q = leaving ? null : solved(), body = { p_opens: so, p_seconds: ss, p_device: device(), p_app: appVersion(), p_build: build() };
    if (q) { body.p_answered = q.a; body.p_correct = q.c; }
    busy = true; lastSent = Date.now();
    fetch(cfg.url + '/rest/v1/rpc/note_usage', {
      method: 'POST', keepalive: !!leaving,
      headers: { 'Content-Type': 'application/json', apikey: cfg.anonKey, Authorization: 'Bearer ' + s.token },
      body: JSON.stringify(body)
    }).then(function (r) {
      if (r.ok) { var y = rd(); y.o = Math.max(0, y.o - so); y.ms = Math.max(0, y.ms - ss * 1000); wr(y); sentMeta = true; }
    }).catch(function () {}).then(function () { busy = false; });
  }

  openCheck();
  ['pointerdown', 'keydown', 'wheel', 'touchstart', 'scroll'].forEach(function (ev) { window.addEventListener(ev, touch, { capture: true, passive: true }); });
  document.addEventListener('visibilitychange', function () {
    if (visible()) { lastTick = Date.now(); touch(); openCheck(); }
    else { tick(); send(true); }
  });
  window.addEventListener('pagehide', function () { send(true); });
  window.addEventListener('online', function () { setTimeout(function () { send(false); }, 3000); });
  setInterval(tick, TICK);
  setTimeout(function () { send(false); }, 20e3);

  /* Admin list */
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function dur(sec) { sec = +sec || 0; if (sec < 60) return sec ? '<1 min' : ''; var m = Math.round(sec / 60); if (m < 60) return m + ' min'; var h = Math.floor(m / 60); return h + ' h ' + (m % 60) + ' min'; }
  function ago(s) {
    if (!s) return ''; var d = new Date(s); if (isNaN(d)) return ''; var m = (Date.now() - d) / 60e3;
    if (m < 2) return 'now'; if (m < 60) return Math.round(m) + ' min ago'; if (m < 1440) return Math.round(m / 60) + ' h ago';
    return d.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
  }
  function zNum(b) { var m = /^z(\d+)$/.exec(String(b || '')); return m ? +m[1] : 0; }
  var COLS = [
    ['email', 'Email'], ['opens', 'Visits'], ['seconds', 'Time'], ['days_active', 'Days active'], ['last_seen', 'Last seen'],
    ['answered', 'Solved'], ['pct', 'Correct'], ['device', 'Device'], ['build', 'Build']
  ];
  function panel(sec) {
    sec.innerHTML = '<summary>Most active members</summary>'
      + '<div class="hap-row"><select class="hap-in" data-p aria-label="Period"><option value="0">All time</option><option value="30">Last 30 days</option><option value="7">Last 7 days</option><option value="1">Today</option></select>'
      + '<input class="hap-in" data-f type="search" placeholder="Search email" aria-label="Search email" style="flex:1;min-width:160px">'
      + '<button type="button" class="hap-btn sec" data-r>Refresh</button></div>'
      + '<div class="hap-msg" data-m></div><div class="hap-box" data-b></div>'
      + '<p class="hap-note" data-n>Tap a column name to sort. Visits, time, solved questions and device are counted from the version that added this list; days active and last seen go back further. Solved and correct are from the member\'s current profile on their latest device.</p>';
    var sel = sec.querySelector('[data-p]'), f = sec.querySelector('[data-f]'), msg = sec.querySelector('[data-m]'), box = sec.querySelector('[data-b]');
    var tries = 0, rows = [], key = 'seconds', dir = -1, latestApp = 0, loaded = false, cur = zNum(build());
    function say(t, k) { msg.textContent = t || ''; msg.className = 'hap-msg' + (k ? ' ' + k : ''); }
    function val(r, k) {
      if (k === 'pct') return r.answered ? r.correct / r.answered : -1;
      if (k === 'last_seen') return r.last_seen ? +new Date(r.last_seen) : 0;
      if (k === 'build') return zNum(r.build);
      if (k === 'email' || k === 'device') return String(r[k] || '').toLowerCase();
      return r[k] == null ? -1 : +r[k];
    }
    function draw() {
      var q = f.value.trim().toLowerCase(), list = rows.filter(function (r) { return !q || String(r.email).toLowerCase().indexOf(q) >= 0; });
      list.sort(function (a, b) { var x = val(a, key), y = val(b, key); if (x === y) return val(b, 'seconds') - val(a, 'seconds'); return (x < y ? -1 : 1) * dir; });
      var used = rows.filter(function (r) { return r.opens || r.seconds || r.answered; }).length;
      var h = '<table class="hap-t"><thead><tr><th>#</th>' + COLS.map(function (c) {
        return '<th><button type="button" data-k="' + c[0] + '" style="all:unset;cursor:pointer;font-weight:700">' + esc(c[1]) + (key === c[0] ? (dir < 0 ? ' ▼' : ' ▲') : '') + '</button></th>';
      }).join('') + '</tr></thead><tbody>';
      h += list.slice(0, 1000).map(function (r, i) {
        var dv = esc(r.device || ''), bd = esc(r.build || '');
        if (r.device === 'Android app' && r.app_version) dv += ' v' + esc(r.app_version) + (latestApp && r.app_version < latestApp ? ' <b style="color:var(--bad,#b00020)">(old)</b>' : '');
        if (r.build && cur && zNum(r.build) < cur) bd += ' <span style="opacity:.6">(older)</span>';
        return '<tr><td>' + (i + 1) + '</td><td>' + esc(r.email) + '</td><td>' + (r.opens || '') + '</td><td>' + dur(r.seconds) + '</td><td>' + (r.days_active || '') + '</td><td>' + esc(ago(r.last_seen))
          + '</td><td>' + (r.answered || '') + '</td><td>' + (r.answered ? Math.round(100 * r.correct / r.answered) + '%' : '') + '</td><td>' + dv + '</td><td>' + bd + '</td></tr>';
      }).join('') + '</tbody></table>';
      box.innerHTML = h;
      say(used + ' of ' + rows.length + ' members have usage counted' + (list.length > 1000 ? '; showing the first 1,000' : '') + '.', '');
    }
    function load() {
      if (typeof window.__haAdminRpc !== 'function') { if (!tries++) { setTimeout(load, 1500); return; } say('Open the Admin screen again.', 'err'); return; }
      say('Loading…');
      window.__haAdminRpc('owner_usage', { p_days: +sel.value }).then(function (r) {
        if (r && r.error) throw new Error(r.error.message || String(r.error));
        rows = (r && r.data) || []; loaded = true; draw();
      }).catch(function (e) { say(/could not find|does not exist/i.test(String(e && e.message)) ? 'The usage list is not switched on in the database yet.' : 'Could not load: ' + (e && e.message || e), 'err'); });
    }
    fetch('app/app-version.json?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { latestApp = +(j && j.code) || 0; if (loaded) draw(); }).catch(function () {});
    box.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('[data-k]'); if (!b) return;
      var k = b.getAttribute('data-k'); if (key === k) dir = -dir; else { key = k; dir = (k === 'email' || k === 'device') ? 1 : -1; } draw();
    });
    f.addEventListener('input', function () { if (loaded) draw(); });
    sel.addEventListener('change', load);
    sec.querySelector('[data-r]').addEventListener('click', load);
    sec.addEventListener('toggle', function () { if (sec.open && !loaded) load(); });
  }
  var queued = false;
  function place() {
    var people = document.querySelector('section[aria-label="People"]');
    if (!people || !people.parentNode) return;
    var root = people.parentNode;
    fixNote(root);
    if (root.querySelector('[data-hau]')) return;
    /* z1205: sit inside the statistics panels as the second card, open, with the same look */
    var wrap = root.querySelector('[data-hap-panels]'), first = wrap && wrap.firstElementChild;
    var sec = document.createElement('details'); sec.className = 'hap-sec'; sec.setAttribute('data-hau', ''); sec.setAttribute('aria-label', 'Most active members');
    panel(sec);
    if (first) {
      wrap.insertBefore(sec, first.nextSibling);
      try {
        sec.style.cssText = first.style.cssText;
        var s1 = first.querySelector('summary'), s2 = sec.querySelector('summary');
        if (s1 && s2) s2.style.cssText = s1.style.cssText;
      } catch (e) {}
    } else root.insertBefore(sec, people);
    sec.open = true;
  }
  /* the statistics note said question use stays on devices; now counts do reach this list */
  function fixNote(root) {
    var notes = root.querySelectorAll('.hap-note');
    for (var i = 0; i < notes.length; i++) if (/question-bank use and quiz scores stay/.test(notes[i].textContent)) notes[i].textContent = 'Which sections people open and quiz scores stay on each learner\'s device. Visits, time and questions solved per member are in Most active members below.';
  }
  function soon() { if (queued) return; queued = true; requestAnimationFrame(function () { queued = false; try { place(); } catch (e) {} }); }
  function start() { soon(); new MutationObserver(soon).observe(document.body, { childList: true, subtree: true }); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
