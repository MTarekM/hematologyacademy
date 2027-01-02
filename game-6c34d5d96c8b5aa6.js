/* ha-game v1 (Jan 2027) - learning score, levels, badges and prizes.
   For signed-in members:
   - a small score chip (level, points, streak, today's goal) at the bottom left, above the Exam
     readiness button, on every screen except sign-in and Exam mode; "+15" pops up as they answer;
   - a profile card at the top of My Progress (and in a sheet when the chip is tapped): level and
     title, points to the next level, questions solved, accuracy, streak, today's goal, where they
     stand among all members (private rank and percentile, no names), exam readiness, the
     leaderboard (members join under a nickname they pick, off by default, can leave any time),
     badges earned and still to earn, and certificates to open and print.
   Points: 10 for each question answered for the first time, 5 more if right, up to 1,000 for each
   exam group's readiness, 50 for each day of the best streak, 20 for each day studied.
   Counted on the device from the app's own answers (tabank.profiles.v1, read only), so it works
   offline; saved to the member's account through game_sync (table member_game) when online. The
   server checks the numbers and keeps the highest, so points already earned are never lost, even
   after "Reset my progress". Nobody else sees a member's score. Source: _dev/game. */
(function () {
  if (window.__haGame) return;
  var cfg = window.ACADEMY_ADMIN || {};
  function now() { return Date.now(); }
  function gj(k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }
  function pj(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } }
  function hash(s) { var h = 2166136261; for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function dayOf(t) { var d = new Date(t); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function fmt(n) { return Math.round(n || 0).toLocaleString('en-GB'); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function session() {
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i) || '';
        if (k.indexOf('sb-') === 0 && k.indexOf('-auth-token') > 0) {
          var raw = JSON.parse(localStorage.getItem(k)); var s = raw && (raw.currentSession || raw);
          if (s && s.access_token && s.user && s.user.id) {
            var md = s.user.user_metadata || {};
            return { token: s.access_token, exp: +s.expires_at || 0, uid: String(s.user.id), name: md.full_name || md.name || '', email: s.user.email || '' };
          }
        }
      }
    } catch (e) {}
    return null;
  }
  function profile() { try { var P = JSON.parse(localStorage.getItem('tabank.profiles.v1') || 'null'); return P && P.profiles && P.profiles[P.cur]; } catch (e) { return null; } }

  /* ---------- levels, titles, prizes ---------- */
  var TITLES = [[1, 'Student', '#8a94a3'], [2, 'Intern', '#b87333'], [4, 'Resident', '#b87333'], [6, 'Senior resident', '#8d99a8'],
    [9, 'Registrar', '#8d99a8'], [12, 'Fellow', '#c99a06'], [15, 'Consultant', '#c99a06'], [20, 'Professor', '#1f9e9e'], [25, 'Master of Haematology', '#7c5cff']];
  function lvAt(score) { return Math.max(1, Math.floor((1 + Math.sqrt(1 + 8 * score / 250)) / 2)); }
  function ptsFor(lv) { return 250 * lv * (lv - 1) / 2; }
  function title(lv) { var t = TITLES[0]; for (var i = 0; i < TITLES.length; i++) if (lv >= TITLES[i][0]) t = TITLES[i]; return { name: t[1], color: t[2], from: t[0] }; }

  /* ---------- badges (the server works out the same ids) ---------- */
  var BADGES = [];
  function B(id, icon, name, how) { BADGES.push({ id: id, icon: icon, name: name, how: how }); }
  B('a1', '\u{1F331}', 'First step', 'Answer your first question');
  B('a50', '\u{1F4D8}', 'Warming up', 'Answer 50 questions');
  B('a100', '\u{1F4AF}', 'Century', 'Answer 100 questions');
  B('a250', '\u{1F4DA}', 'Bookworm', 'Answer 250 questions');
  B('a500', '\u{1F3C3}', 'Half a thousand', 'Answer 500 questions');
  B('a1000', '\u{1F3C6}', 'Thousand club', 'Answer 1,000 questions');
  B('a2500', '\u{1F48E}', 'Marathoner', 'Answer 2,500 questions');
  B('a5000', '\u{1F451}', 'Bank breaker', 'Answer 5,000 questions');
  B('a10000', '\u{1F30B}', 'Ten thousand', 'Answer 10,000 questions');
  B('a20000', '\u{1F320}', 'Legend', 'Answer 20,000 questions');
  B('acc80', '\u{1F3AF}', 'Sharp eye', '80% right over at least 100 questions');
  B('acc90', '\u{1F9E0}', 'Master mind', '90% right over at least 250 questions');
  B('st3', '\u{1F525}', '3-day streak', 'Solve questions 3 days in a row');
  B('st7', '\u{1F525}', 'Week streak', 'Solve questions 7 days in a row');
  B('st14', '\u{1F525}', 'Fortnight streak', 'Solve questions 14 days in a row');
  B('st30', '\u{1F31F}', 'Month streak', 'Solve questions 30 days in a row');
  B('st100', '\u{1F3C5}', '100-day streak', 'Solve questions 100 days in a row');
  B('d30', '\u26A1', 'Busy day', 'Answer 30 questions in one day');
  B('d50', '\u26A1', 'Power day', 'Answer 50 questions in one day');
  B('d100', '\u{1F680}', 'Rocket day', 'Answer 100 questions in one day');
  B('d200', '\u{1F6F8}', 'Unstoppable', 'Answer 200 questions in one day');
  B('t1', '\u23F1\uFE0F', 'Test taker', 'Finish a timed progress test');
  B('tp1', '\u2705', 'Test passed', 'Score 70% or more in a timed test');
  B('t10', '\u{1F4CB}', 'Test veteran', 'Finish 10 timed tests');
  B('sec3', '\u{1F9ED}', 'Explorer', 'Answer questions in 3 different banks');
  B('sec5', '\u{1F310}', 'All-rounder', 'Answer questions in 5 different banks');
  function examBadge(id) {
    var m = /^(rt|rr)_(.+)$/.exec(id); if (!m) return null;
    var spec = null; try { (window.__haReadiness.specs || []).forEach(function (e) { if (e.id === m[2]) spec = e; }); } catch (e) {}
    var nm = spec ? spec.name : m[2];
    return m[1] === 'rt' ? { id: id, icon: '\u{1F4C8}', name: 'On track: ' + nm, how: 'Reach "on track" for ' + nm + ' in Exam readiness' }
      : { id: id, icon: '\u{1F393}', name: 'Ready: ' + nm, how: 'Reach "ready" for ' + nm + ' in Exam readiness' };
  }

  /* ---------- the member's record on this device ---------- */
  var G = null;   // {uid, key, ak:Set, ck:Set, days:{}, sec:{}, t, tp, rd:{}, rs:{}, srv, goal, met, seen:{badges,level}}
  function load(uid) {
    if (!uid) { G = null; return; }
    var key = 'ha-game.v1.' + uid, x = gj(key) || {};
    G = { uid: uid, key: key, ak: new Set((x.a || '').split(' ').filter(Boolean)), ck: new Set((x.c || '').split(' ').filter(Boolean)),
      days: x.days || {}, sec: x.sec || {}, t: x.t || 0, tp: x.tp || 0, rd: x.rd || {}, rs: x.rs || {}, srv: x.srv || null,
      goal: x.goal || 30, met: x.met || '', seen: x.seen || null, dirty: x.dirty !== false, rdAt: 0 };
  }
  function save() {
    if (!G) return;
    pj(G.key, { a: Array.from(G.ak).join(' '), c: Array.from(G.ck).join(' '), days: G.days, sec: G.sec, t: G.t, tp: G.tp,
      rd: G.rd, rs: G.rs, srv: G.srv, goal: G.goal, met: G.met, seen: G.seen, dirty: G.dirty });
  }
  function scan() {
    var pr = profile(); if (!G || !pr) return { a: 0, c: 0 };
    var recs = pr.recs || {}, seed = G.ak.size === 0, da = 0, dc = 0, today = dayOf(now());
    for (var k in recs) {
      var r = recs[k]; if (!r || !(r.c >= 0)) continue;
      var h = hash(k);
      if (!G.ak.has(h)) {
        G.ak.add(h); da++;
        var d = seed ? (r.t ? dayOf(r.t) : null) : today;
        if (d) G.days[d] = (G.days[d] || 0) + 1;
      }
      if (r.ok && !G.ck.has(h)) { G.ck.add(h); dc++; }
      if (r.s) G.sec[String(r.s).slice(0, 12)] = 1;
    }
    var tests = (pr.tests || []).filter(function (t) { return t && t.total; });
    var tp = tests.filter(function (t) { return (t.right || 0) / t.total >= 0.7; }).length;
    if (tests.length > G.t || tp > G.tp) { G.t = Math.max(G.t, tests.length); G.tp = Math.max(G.tp, tp); G.dirty = true; }
    if (da || dc) G.dirty = true;
    return { a: seed ? 0 : da, c: seed ? 0 : dc };
  }
  function readiness(force) {
    var R = window.__haReadiness; if (!G || !R || !R.state) return;
    if (!force && now() - G.rdAt < 120e3) return; G.rdAt = now();
    try {
      (R.specs || []).forEach(function (e) {
        var s = R.state(e.id); if (!s || !s.o || !s.o.done) return;
        var vol = s.f ? s.fastDone / e.fast : s.o.done / e.min;
        var pass = (s.lastTwo || []).filter(function (p) { return p >= e.target; }).length;
        var pct = Math.round(100 * (0.7 * Math.min(1, vol) + 0.3 * Math.min(1, pass / 2)));
        var g = e.heme ? 'heme-' + e.heme : e.id;
        if (pct > (G.rd[g] || 0)) { G.rd[g] = pct; G.dirty = true; }
        if ((s.st === 'track' || s.st === 'ready') && G.rs[e.id] !== 'ready' && G.rs[e.id] !== s.st) { G.rs[e.id] = s.st; G.dirty = true; }
      });
    } catch (e) {}
  }
  function streakOf(days) {
    var d = new Date(), n = 0;
    if (!(days[dayOf(d)] > 0)) d.setDate(d.getDate() - 1);
    while (days[dayOf(d)] > 0) { n++; d.setDate(d.getDate() - 1); }
    return n;
  }
  function calc() {
    if (!G) return null;
    var a = G.ak.size, c = G.ck.size, srv = G.srv || {}, days = G.days, dact = 0, bday = 0;
    for (var d in days) if (days[d] > 0) { dact++; if (days[d] > bday) bday = days[d]; }
    var streak = Math.max(streakOf(days), srv.streak && srv.at && dayOf(Date.parse(srv.at)) === dayOf(now()) ? srv.streak : 0);
    var rdp = 0; for (var g in G.rd) rdp += Math.min(100, G.rd[g]) * 10;
    var X = { a: Math.max(a, srv.a || 0), c: Math.max(c, srv.c || 0), t: Math.max(G.t, srv.t || 0), tp: Math.max(G.tp, srv.tp || 0),
      s: Math.max(Object.keys(G.sec).length, srv.s || 0), streak: streak, today: days[dayOf(now())] || 0 };
    X.c = Math.min(X.c, X.a);
    X.best_streak = Math.max(streak, srv.best_streak || 0); X.best_day = Math.max(bday, srv.best_day || 0);
    X.days_active = Math.max(dact, srv.days_active || 0);
    rdp = Math.min(rdp, X.a * 2);
    X.score = Math.max(X.a * 10 + X.c * 5 + rdp + X.best_streak * 50 + X.days_active * 20, srv.score || 0);
    X.level = lvAt(X.score);
    var rs = {}, k; for (k in (srv.rs || {})) rs[k] = srv.rs[k]; for (k in G.rs) if (rs[k] !== 'ready') rs[k] = G.rs[k];
    X.rs = rs;
    var b = {};
    [1, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 20000].forEach(function (n) { if (X.a >= n) b['a' + n] = 1; });
    if (X.a >= 100 && X.c >= X.a * 0.8) b.acc80 = 1;
    if (X.a >= 250 && X.c >= X.a * 0.9) b.acc90 = 1;
    [3, 7, 14, 30, 100].forEach(function (n) { if (X.best_streak >= n) b['st' + n] = 1; });
    [30, 50, 100, 200].forEach(function (n) { if (X.best_day >= n) b['d' + n] = 1; });
    if (X.t >= 1) b.t1 = 1; if (X.t >= 10) b.t10 = 1; if (X.tp >= 1) b.tp1 = 1;
    if (X.s >= 3) b.sec3 = 1; if (X.s >= 5) b.sec5 = 1;
    for (k in rs) { if (X.a >= 300) b['rt_' + k] = 1; if (rs[k] === 'ready' && X.a >= 800 && X.tp >= 1) b['rr_' + k] = 1; }
    (srv.badges || []).forEach(function (id) { b[id] = 1; });
    X.badges = b;
    return X;
  }

  /* ---------- saving to the account ---------- */
  var busy = false, lastSync = 0;
  function sync(keep) {
    if (busy || !G || !cfg.url || !cfg.anonKey || navigator.onLine === false) return;
    var s = session();
    if (!s || s.uid !== G.uid || (s.exp && s.exp * 1000 < now() + 30e3)) return;
    if (!G.dirty && now() - lastSync < 600e3) return;
    var days = {}, cut = dayOf(now() - 35 * 864e5);
    for (var d in G.days) if (d >= cut && G.days[d] > 0) days[d] = G.days[d];
    var body = { p: { a: G.ak.size, c: G.ck.size, days: days, rd: G.rd, rs: G.rs, t: G.t, tp: G.tp, s: Object.keys(G.sec).length } };
    busy = true; lastSync = now(); var uid = G.uid; G.dirty = false;
    fetch(cfg.url + '/rest/v1/rpc/game_sync', {
      method: 'POST', keepalive: !!keep,
      headers: { apikey: cfg.anonKey, Authorization: 'Bearer ' + s.token, 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    }).then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); }).then(function (out) {
      if (!G || G.uid !== uid || !out || typeof out !== 'object') return;
      G.srv = out; save(); refresh(true);
    }, function () { if (G && G.uid === uid) G.dirty = true; }).then(function () { busy = false; });
  }

  function rpc(name, body) {
    var s = session();
    if (!cfg.url || !cfg.anonKey || !s || !G || s.uid !== G.uid || navigator.onLine === false) return Promise.reject('offline');
    return fetch(cfg.url + '/rest/v1/rpc/' + name, {
      method: 'POST', headers: { apikey: cfg.anonKey, Authorization: 'Bearer ' + s.token, 'Content-Type': 'application/json' },
      body: JSON.stringify(body || {})
    }).then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); });
  }

  /* ---------- where you stand (private) and the leaderboard (opt-in) ---------- */
  var ST = { stand: null, standAt: 0, board: null, boardAt: 0, kind: 'all', draft: '', edit: false, msg: '', busy: false, hide: '' };
  var WHY = { length: 'Use 3 to 20 characters.', chars: 'Use letters, numbers, spaces, dots, dashes or underscores, not an email or phone number.',
    word: 'Please pick another nickname.', taken: 'That nickname is taken. Please pick another.', soon: 'You can change your nickname once an hour.' };
  function fetchSocial(force) {
    if (!G || ST.busy || navigator.onLine === false) return;
    var t = now(), need = [];
    if (force || t - ST.standAt > 300e3) { ST.standAt = t; need.push(rpc('game_standing').then(function (x) { ST.stand = x; })); }
    if (force || t - ST.boardAt > 180e3 || ST.reqKind !== ST.kind) {
      ST.boardAt = t; ST.reqKind = ST.kind;
      need.push(rpc('game_board', { p_kind: ST.kind }).then(function (x) { ST.board = x; }));
    }
    if (!need.length) return;
    ST.busy = true;
    Promise.all(need.map(function (p) { return p.catch(function () {}); })).then(function () { ST.busy = false; refresh(false); });
  }
  function standHTML() {
    var x = ST.stand;
    if (!x) return '<div class="hag-small" style="margin:0">' + (navigator.onLine === false ? 'Your rank shows when you are online.' : 'Working out your rank\u2026') + '</div>';
    if (!x.rank) return '<div class="hag-small" style="margin:0">Your rank shows once your score is saved to your account.</div>';
    var h = '<div class="hag-rd">Points<span>#' + fmt(x.rank) + ' of ' + fmt(x.members) + ' members, ahead of ' + x.ahead + '%</span></div>';
    h += '<div class="hag-bar"><b style="width:' + x.ahead + '%"></b></div>';
    if (x.week_rank) h += '<div class="hag-rd">This week: ' + fmt(x.week) + ' questions<span>#' + fmt(x.week_rank) + ' of ' + fmt(x.week_members) + ', ahead of ' + x.week_ahead + '%</span></div><div class="hag-bar"><b style="width:' + x.week_ahead + '%"></b></div>';
    else h += '<div class="hag-small" style="margin-top:4px">Solve a question this week to get a weekly rank too.</div>';
    return h + '<div class="hag-small">Only you see this. It compares your numbers with every member\'s, with no names.</div>';
  }
  function boardHTML() {
    var b = ST.board, j = b && b.joined || {}, h = '';
    h += '<div class="hag-tabs"><button type="button" data-kind="all" class="' + (ST.kind === 'all' ? 'on' : '') + '">All time points</button><button type="button" data-kind="week" class="' + (ST.kind === 'week' ? 'on' : '') + '">Questions this week</button></div>';
    if (!b) h += '<div class="hag-small" style="margin:0">' + (navigator.onLine === false ? 'The leaderboard needs a connection.' : 'Loading the leaderboard\u2026') + '</div>';
    else if (!b.rows.length || b.kind !== ST.kind) h += '<div class="hag-small" style="margin:0">' + (b.kind !== ST.kind ? 'Loading\u2026' : 'Nobody has joined yet. Be the first.') + '</div>';
    else {
      h += '<ol class="hag-lb">' + b.rows.slice(0, 20).map(function (r) {
        return '<li class="' + (r.me ? 'me' : '') + '"><b>' + r.r + '</b><span>' + esc(r.n) + ' <em>Lv ' + r.l + '</em></span><i>' + (ST.kind === 'week' ? fmt(r.w) + ' q' : fmt(r.s) + ' pts') + '</i>'
          + (b.owner && !r.me ? '<button type="button" class="hag-rm" data-hide="' + esc(r.n) + '">' + (ST.hide === r.n ? 'Remove?' : 'Remove') + '</button>' : '') + '</li>';
      }).join('') + '</ol>';
      var me = b.me; if (me && me.r > 20) h += '<ol class="hag-lb"><li class="me"><b>' + me.r + '</b><span>' + esc(me.n) + ' <em>Lv ' + me.l + '</em></span><i>' + (ST.kind === 'week' ? fmt(me.w) + ' q' : fmt(me.s) + ' pts') + '</i></li></ol>';
    }
    var form = '<div class="hag-join"><input type="text" maxlength="20" autocomplete="off" placeholder="Nickname, 3 to 20 characters" value="' + esc(ST.draft || (j.nick || '')) + '" aria-label="Nickname"><button type="button" class="hag-btn" data-join>' + (j.board ? 'Save' : 'Join') + '</button></div>';
    if (b && j.board && !ST.edit) h += '<div class="hag-small">You are on the leaderboard as <b>' + esc(j.nick) + '</b>. <button type="button" class="hag-link" data-edit>Change nickname</button> \u00B7 <button type="button" class="hag-link" data-leave>Leave the leaderboard</button></div>';
    else if (b) h += '<div class="hag-small">' + (j.board ? 'Pick a new nickname.' : 'Joining is up to you. You appear only under the nickname you pick, never your name or email, and you can leave any time.') + '</div>' + form;
    if (ST.msg) h += '<div class="hag-small" style="color:#d93025;opacity:1">' + esc(ST.msg) + '</div>';
    return h;
  }
  function social(act, el) {
    if (ST.busy) return;
    var p, a = document.activeElement;
    if (a && a.tagName === 'INPUT' && a.closest('.hag-join')) { ST.draft = a.value; a.blur(); }
    if (act === 'join') {
      var inp = el.closest('.hag-card').querySelector('.hag-join input'), nk = (inp ? inp.value : ST.draft).trim();
      if (nk.length < 3) { ST.msg = WHY.length; refresh(false); return; }
      p = rpc('game_board_set', { p_on: true, p_nick: nk }).then(function (x) { if (x && x.ok) { ST.msg = ''; ST.draft = ''; ST.edit = false; } else ST.msg = WHY[x && x.why] || 'Please try another nickname.'; });
    } else if (act === 'leave') p = rpc('game_board_set', { p_on: false }).then(function () { ST.msg = ''; });
    else if (act === 'hide') {
      var n = el.getAttribute('data-hide');
      if (ST.hide !== n) { ST.hide = n; refresh(false); return; }
      ST.hide = ''; p = rpc('game_board_hide', { p_nick: n });
    }
    if (!p) return;
    ST.busy = true;
    p.catch(function () { ST.msg = 'That needs a connection. Please try again when you are online.'; }).then(function () { ST.busy = false; fetchSocial(true); refresh(false); });
  }

  /* ---------- view ---------- */
  var CSS = ''
    + '.hag-chip{position:fixed;left:12px;bottom:12px;z-index:2147482990;display:flex;align-items:center;gap:7px;border:0;border-radius:20px;'
    + 'padding:5px 11px 5px 5px;font:600 13px/1.2 system-ui,-apple-system,sans-serif;background:var(--surface,#fff);color:var(--ds-ink,#1f2328);'
    + 'box-shadow:0 2px 10px rgba(0,0,0,.22);cursor:pointer;max-width:calc(100vw - 90px);white-space:nowrap;-webkit-user-select:none;user-select:none}'
    + '.hag-chip[hidden]{display:none}.hag-lv{display:inline-flex;align-items:center;justify-content:center;width:28px;height:28px;border-radius:50%;'
    + 'color:#fff;font-weight:800;font-size:13px;background:conic-gradient(var(--hag-c) var(--hag-p),rgba(0,0,0,.12) 0)}'
    + '.hag-lv i{display:flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:50%;background:var(--hag-c);font-style:normal}'
    + '.hag-chip .hag-f{color:#e8590c}.hag-chip .hag-g{font-weight:500;opacity:.8}'
    + '.hag-pop{position:fixed;z-index:2147483001;left:20px;pointer-events:none;font:800 16px system-ui,-apple-system,sans-serif;color:#1f9d55;'
    + 'text-shadow:0 1px 2px rgba(255,255,255,.9);animation:hag-up 1.3s ease-out forwards}'
    + '@keyframes hag-up{0%{opacity:0;transform:translateY(6px) scale(.8)}15%{opacity:1;transform:translateY(0) scale(1.1)}100%{opacity:0;transform:translateY(-46px) scale(1)}}'
    + '.hag-toast{position:fixed;left:50%;top:14px;transform:translateX(-50%);z-index:2147483002;max-width:min(92vw,420px);display:flex;gap:10px;align-items:center;'
    + 'padding:10px 14px;border-radius:14px;background:#1d2733;color:#fff;font:14px/1.35 system-ui,-apple-system,sans-serif;box-shadow:0 6px 24px rgba(0,0,0,.3);animation:hag-in .35s ease-out}'
    + '.hag-toast b{display:block}.hag-toast .hag-ic{font-size:26px}@keyframes hag-in{from{opacity:0;transform:translate(-50%,-12px)}to{opacity:1;transform:translate(-50%,0)}}'
    + '.hag-card{border:1px solid var(--ds-hairline,#d9dde3);border-radius:14px;padding:14px;margin:10px 0 14px;background:var(--surface,#fff);color:var(--ds-ink,inherit);font-size:14px;line-height:1.45}'
    + '.hag-head{display:flex;gap:12px;align-items:center}.hag-big{flex:0 0 auto;width:62px;height:62px;border-radius:50%;display:flex;align-items:center;justify-content:center;'
    + 'background:conic-gradient(var(--hag-c) var(--hag-p),rgba(0,0,0,.1) 0)}.hag-big i{width:52px;height:52px;border-radius:50%;background:var(--hag-c);color:#fff;'
    + 'display:flex;flex-direction:column;align-items:center;justify-content:center;font:800 20px/1 system-ui,sans-serif;font-style:normal}.hag-big i small{font-size:9px;font-weight:600;letter-spacing:.5px}'
    + '.hag-ttl{font-size:17px;font-weight:800}.hag-sc{font-size:13px;opacity:.85}.hag-bar{height:8px;border-radius:4px;background:rgba(0,0,0,.09);margin:6px 0 2px;overflow:hidden}'
    + '.hag-bar b{display:block;height:100%;border-radius:4px;background:var(--hag-c)}'
    + '.hag-k{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin:12px 0}.hag-k div{background:rgba(0,0,0,.04);border-radius:9px;padding:7px 8px;font-size:12px}'
    + '.hag-k b{display:block;font-size:17px}@media(max-width:520px){.hag-k{grid-template-columns:repeat(2,1fr)}}'
    + '.hag-card h4{margin:14px 0 6px;font-size:14px}.hag-goal select{font:inherit;padding:2px 4px;border-radius:6px;border:1px solid rgba(0,0,0,.2);background:inherit;color:inherit}'
    + '.hag-rd{display:flex;justify-content:space-between;font-size:13px;margin-top:6px}.hag-rd span{opacity:.75}'
    + '.hag-bd{display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:7px}.hag-bd div{text-align:center;border-radius:10px;padding:7px 4px;background:rgba(0,0,0,.04);font-size:11.5px;line-height:1.25}'
    + '.hag-bd div em{display:block;font-size:24px;font-style:normal;margin-bottom:2px}.hag-bd div.off{opacity:.45;filter:grayscale(1)}.hag-bd div.off em{opacity:.6}'
    + '.hag-pz{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:6px 0;border-top:1px solid var(--ds-hairline,#e6e9ee);font-size:13px}'
    + '.hag-btn{border:1px solid var(--hag-c,#0f766e);background:var(--hag-c,#0f766e);color:#fff;border-radius:14px;padding:4px 11px;font:600 12px system-ui,sans-serif;cursor:pointer}'
    + '.hag-small{font-size:12px;opacity:.75;margin-top:8px}.hag-card details{margin-top:8px;font-size:12.5px}'
    + '.hag-sheet{position:fixed;inset:0;z-index:2147483003;background:rgba(0,0,0,.45);display:flex;align-items:flex-end;justify-content:center}'
    + '.hag-sheet>div{width:min(560px,100vw);max-height:88vh;overflow:auto;border-radius:16px 16px 0 0;background:var(--surface,#fff);padding:4px 10px 18px}'
    + '.hag-x{float:right;border:0;background:none;font-size:24px;line-height:1;cursor:pointer;color:inherit;padding:6px}'
    + '.hag-cert{position:fixed;inset:0;z-index:2147483004;background:rgba(0,0,0,.6);overflow:auto;padding:16px}'
    + '.hag-cert .hag-paper{max-width:760px;margin:0 auto;background:#fffdf6;color:#2b2b2b;border:10px double var(--hag-c);padding:34px 28px;text-align:center;font-family:Georgia,"Times New Roman",serif}'
    + '.hag-paper h2{margin:0 0 6px;font-size:30px;letter-spacing:1px}.hag-paper .nm{font-size:28px;font-weight:700;margin:14px 0;border-bottom:1px solid #bbb;display:inline-block;padding:0 16px 4px}'
    + '.hag-paper p{margin:8px 0;font-size:16px}.hag-certbar{max-width:760px;margin:10px auto 0;display:flex;gap:8px;justify-content:center}'
    + '.hag-tabs{display:flex;gap:6px;margin:2px 0 8px}.hag-tabs button{flex:1;border:1px solid var(--ds-hairline,#d9dde3);background:none;color:inherit;border-radius:14px;padding:5px 8px;font:600 12px system-ui,sans-serif;cursor:pointer}'
    + '.hag-tabs button.on{background:var(--hag-c);border-color:var(--hag-c);color:#fff}.hag-lb{list-style:none;margin:0;padding:0}'
    + '.hag-lb li{display:flex;align-items:center;gap:8px;padding:6px 4px;border-top:1px solid var(--ds-hairline,#eceff3);font-size:13px}.hag-lb li b{width:26px;text-align:right;opacity:.8}'
    + '.hag-lb li span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.hag-lb li em{font-style:normal;font-size:11px;opacity:.65;margin-left:4px}.hag-lb li i{font-style:normal;font-weight:700}'
    + '.hag-lb li.me{background:color-mix(in srgb,var(--hag-c) 14%,transparent);border-radius:8px}.hag-rm{border:0;background:none;color:#d93025;font-size:11px;cursor:pointer}'
    + '.hag-join{display:flex;gap:6px;margin-top:6px}.hag-join input{flex:1;min-width:0;font:inherit;padding:5px 9px;border-radius:10px;border:1px solid rgba(0,0,0,.25);background:inherit;color:inherit}'
    + '.hag-link{border:0;background:none;padding:0;color:inherit;text-decoration:underline;font:inherit;cursor:pointer}'
    + '@media print{body>*:not(.hag-cert){display:none!important}.hag-cert{position:static;background:none;padding:0}.hag-certbar{display:none}}';
  var chip = null, lastX = null, inCard = null, sheet = null;
  function ensure() {
    if (chip) return;
    var st = document.createElement('style'); st.id = 'ha-game-css'; st.textContent = CSS; document.head.appendChild(st);
    chip = document.createElement('button'); chip.type = 'button'; chip.className = 'hag-chip'; chip.hidden = true;
    chip.setAttribute('aria-label', 'Your score, level and badges');
    chip.addEventListener('click', openSheet);
    document.body.appendChild(chip);
  }
  function ringVars(X) {
    var t = title(X.level), a = ptsFor(X.level), b = ptsFor(X.level + 1), p = Math.max(0, Math.min(100, Math.round(100 * (X.score - a) / (b - a))));
    return { t: t, p: p, need: b - X.score, style: '--hag-c:' + t.color + ';--hag-p:' + p + '%' };
  }
  function chipHTML(X) {
    var r = ringVars(X);
    chip.style.setProperty('--hag-c', r.t.color); chip.style.setProperty('--hag-p', r.p + '%');
    return '<span class="hag-lv"><i>' + X.level + '</i></span><span>' + fmt(X.score) + ' pts</span>'
      + (X.streak ? '<span class="hag-f">\u{1F525}' + X.streak + '</span>' : '')
      + '<span class="hag-g">' + (X.today >= G.goal ? '\u2705' : Math.min(X.today, G.goal) + '/' + G.goal) + '</span>';
  }
  function allBadges(X) {
    var list = BADGES.slice(), seen = {};
    list.forEach(function (b) { seen[b.id] = 1; });
    var ex = []; try { ex = window.__haReadiness.specs || []; } catch (e) {}
    ex.forEach(function (e) { ['rt_', 'rr_'].forEach(function (p) { if (!seen[p + e.id]) { seen[p + e.id] = 1; list.push(examBadge(p + e.id)); } }); });
    for (var id in X.badges) if (!seen[id]) { var eb = examBadge(id); if (eb) list.push(eb); }
    return list;
  }
  function badgeById(id) { for (var i = 0; i < BADGES.length; i++) if (BADGES[i].id === id) return BADGES[i]; return examBadge(id); }
  function cardHTML(X) {
    var r = ringVars(X), pct = X.a ? Math.round(100 * X.c / X.a) : 0, h = '';
    h += '<div class="hag-head"><div class="hag-big"><i>' + X.level + '<small>LEVEL</small></i></div><div style="flex:1;min-width:0">'
      + '<div class="hag-ttl">' + esc(r.t.name) + '</div><div class="hag-sc"><b>' + fmt(X.score) + '</b> points</div>'
      + '<div class="hag-bar"><b style="width:' + r.p + '%"></b></div><div class="hag-sc">' + fmt(r.need) + ' points to level ' + (X.level + 1) + '</div></div></div>';
    h += '<div class="hag-k"><div><b>' + fmt(X.a) + '</b>questions solved</div><div><b>' + (X.a ? pct + '%' : '-') + '</b>right</div>'
      + '<div><b>' + X.streak + (X.streak === 1 ? ' day' : ' days') + '</b>streak (best ' + X.best_streak + ')</div>'
      + '<div class="hag-goal"><b>' + X.today + ' / ' + G.goal + '</b>today\'s goal <select aria-label="Daily goal">'
      + [10, 20, 30, 50, 100].map(function (n) { return '<option' + (n === G.goal ? ' selected' : '') + '>' + n + '</option>'; }).join('') + '</select></div></div>';
    h += '<h4>Where you stand</h4>' + standHTML();
    var rows = '', R = window.__haReadiness, specs = []; try { specs = R.specs || []; } catch (e) {}
    var shown = {};
    specs.forEach(function (e) {
      var g = e.heme ? 'heme-' + e.heme : e.id, p = G.rd[g] || ((G.srv && G.srv.rd) || {})[g] || 0; if (!p) return;
      var nm = e.heme ? (e.heme === 'ch' ? 'Haematology exams (ABIM, FRCPath, EHA)' : e.name) : e.name; if (shown[nm]) return; shown[nm] = 1;
      var st = X.rs[e.id]; rows += '<div class="hag-rd">' + esc(nm) + '<span>' + p + '%' + (st === 'ready' ? ', ready' : st === 'track' ? ', on track' : '') + ' (' + p * 10 + ' pts)</span></div><div class="hag-bar"><b style="width:' + p + '%"></b></div>';
    });
    h += '<h4>Exam readiness</h4>' + (rows || '<div class="hag-small" style="margin:0">Solve questions in an exam\'s bank to start its readiness. Each exam group earns up to 1,000 points.</div>');
    h += '<h4>Leaderboard</h4>' + boardHTML();
    var all = allBadges(X), got = all.filter(function (b) { return X.badges[b.id]; }), list = got.concat(all.filter(function (b) { return !X.badges[b.id]; }));
    h += '<h4>Badges: ' + got.length + ' of ' + list.length + '</h4><div class="hag-bd">'
      + list.map(function (b) { var on = !!X.badges[b.id]; return '<div class="' + (on ? '' : 'off') + '" title="' + esc(b.how) + '"><em>' + b.icon + '</em>' + esc(b.name) + (on ? '' : '<br><span style="opacity:.8">' + esc(b.how) + '</span>') + '</div>'; }).join('') + '</div>';
    h += '<h4>Prizes</h4>';
    var nextDone = false;
    TITLES.slice(1).forEach(function (t) {
      if (X.level >= t[0]) h += '<div class="hag-pz"><span>\u{1F4DC} Certificate: ' + esc(t[1]) + ' (level ' + t[0] + ')</span><button type="button" class="hag-btn" data-cert="' + t[0] + '">Open</button></div>';
      else if (!nextDone) { nextDone = true; h += '<div class="hag-pz"><span style="opacity:.7">\u{1F512} Certificate: ' + esc(t[1]) + ' (level ' + t[0] + ')</span><span style="opacity:.7">' + fmt(ptsFor(t[0]) - X.score) + ' points to go</span></div>'; }
    });
    h += '<div class="hag-small">Your level colour changes as you move up: bronze, silver, gold, teal, then violet.</div>';
    h += '<details><summary>How points work</summary>10 points for each question you answer for the first time, 5 more if you get it right. Up to 1,000 points for each exam group as its readiness grows. 50 points for each day of your best streak, and 20 for each day you study. Points you have earned stay yours, even if you reset your progress.</details>';
    var srv = G.srv; h += '<div class="hag-small">' + (G.dirty ? 'Saved on this device. It goes to your account when you are online.' : srv ? 'Saved to your account.' : '') + ' Only you can see your score.</div>';
    return '<div style="' + r.style + '">' + h + '</div>';
  }
  function wire(root) {
    root.addEventListener('change', function (e) { if (e.target.matches('.hag-goal select')) { G.goal = +e.target.value || 30; save(); refresh(true); } });
    root.addEventListener('click', function (e) {
      var b = e.target.closest('[data-cert],[data-kind],[data-join],[data-leave],[data-edit],[data-hide]'); if (!b) return;
      if (b.hasAttribute('data-cert')) cert(+b.getAttribute('data-cert'));
      else if (b.hasAttribute('data-kind')) { ST.kind = b.getAttribute('data-kind'); fetchSocial(false); refresh(false); }
      else if (b.hasAttribute('data-join')) social('join', b);
      else if (b.hasAttribute('data-leave')) social('leave', b);
      else if (b.hasAttribute('data-edit')) { ST.edit = true; ST.msg = ''; refresh(false); }
      else social('hide', b);
    });
    root.addEventListener('input', function (e) { if (e.target.matches('.hag-join input')) { ST.draft = e.target.value; ST.msg = ''; } });
    root.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target.matches('.hag-join input')) social('join', e.target); });
  }
  function openSheet() {
    if (sheet || !G) return;
    readiness(true);
    var X = calc(); if (!X) return;
    sheet = document.createElement('div'); sheet.className = 'hag-sheet';
    sheet.innerHTML = '<div role="dialog" aria-label="Your score and badges"><button type="button" class="hag-x" aria-label="Close">\u00D7</button><div class="hag-card" style="border:0;padding:8px 4px"></div></div>';
    fetchSocial(false);
    sheet.querySelector('.hag-card').innerHTML = cardHTML(X);
    sheet.addEventListener('click', function (e) { if (e.target === sheet || e.target.closest('.hag-x')) closeSheet(); });
    wire(sheet); document.body.appendChild(sheet);
  }
  function closeSheet() { if (sheet && sheet.parentNode) sheet.parentNode.removeChild(sheet); sheet = null; }
  function cert(lv) {
    var X = calc(); if (!X || X.level < lv) return;
    var t = title(lv), s = session() || {}, nm = s.name || (s.email || '').split('@')[0] || 'Member';
    var el = document.createElement('div'); el.className = 'hag-cert'; el.setAttribute('style', '--hag-c:' + t.color);
    el.innerHTML = '<div class="hag-paper"><div style="font-size:13px;letter-spacing:3px;text-transform:uppercase">Hematology Academy</div>'
      + '<h2>Certificate of achievement</h2><p>This certifies that</p><div class="nm">' + esc(nm) + '</div>'
      + '<p>has reached <b>level ' + lv + ', ' + esc(t.name) + '</b>,</p><p>with ' + fmt(X.a) + ' questions solved (' + (X.a ? Math.round(100 * X.c / X.a) : 0) + '% right) and ' + fmt(X.score) + ' points.</p>'
      + '<p style="margin-top:22px;font-size:14px">' + new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' }) + '</p></div>'
      + '<div class="hag-certbar"><button type="button" class="hag-btn" data-p>Print or save as PDF</button><button type="button" class="hag-btn" data-c style="background:#555;border-color:#555">Close</button></div>';
    el.addEventListener('click', function (e) { if (e.target.closest('[data-p]')) { try { window.print(); } catch (x) {} } else if (e.target.closest('[data-c]') || e.target === el) el.parentNode.removeChild(el); });
    document.body.appendChild(el);
  }
  function pop(txt) {
    if (!chip || chip.hidden) return;
    var r = chip.getBoundingClientRect(), p = document.createElement('div'); p.className = 'hag-pop'; p.textContent = txt;
    p.style.top = Math.max(8, r.top - 26) + 'px'; p.style.left = (r.left + 30) + 'px';
    document.body.appendChild(p); setTimeout(function () { if (p.parentNode) p.parentNode.removeChild(p); }, 1400);
  }
  var tq = [], tBusy = false;
  function toast(icon, head, sub) { tq.push([icon, head, sub]); if (!tBusy) nextToast(); }
  function nextToast() {
    var x = tq.shift(); if (!x) { tBusy = false; return; } tBusy = true;
    var t = document.createElement('div'); t.className = 'hag-toast'; t.setAttribute('role', 'status');
    t.innerHTML = '<span class="hag-ic">' + x[0] + '</span><span><b>' + esc(x[1]) + '</b>' + esc(x[2] || '') + '</span>';
    t.addEventListener('click', function () { if (t.parentNode) t.parentNode.removeChild(t); });
    document.body.appendChild(t); setTimeout(function () { if (t.parentNode) t.parentNode.removeChild(t); nextToast(); }, 3200);
  }
  function placeChip(show) {
    var exam = document.querySelector('.hxs-q'), signin = document.querySelector('.en-card');
    chip.hidden = !show || !!exam || !!signin || !!sheet;
    if (chip.hidden) return;
    // sit above anything fixed at the bottom left (the Exam readiness button, the app's download or update bar)
    var b = 12, x = 30, tries = 0;
    while (tries++ < 4) {
      var y = innerHeight - b - 14, hit = null, els = document.elementsFromPoint ? document.elementsFromPoint(x, y) : [];
      for (var i = 0; i < els.length && !hit; i++) {
        var e = els[i], k = 0;
        if (chip.contains(e) || e === document.body || e === document.documentElement) continue;
        while (e && e !== document.body && k++ < 6) { if (getComputedStyle(e).position === 'fixed') { hit = e; break; } e = e.parentElement; }
      }
      if (!hit || hit.classList.contains('hag-pop') || hit.classList.contains('hag-toast')) break;
      var r = hit.getBoundingClientRect(); if (r.top < innerHeight / 2) break;
      b = Math.round(innerHeight - r.top + 8);
    }
    chip.style.bottom = b + 'px';
  }
  function progHead() {
    var hs = document.getElementsByTagName('h2');
    for (var i = 0; i < hs.length; i++) if (hs[i].textContent === 'My Progress') return hs[i].parentNode;
    return null;
  }
  function typing(root) { var a = document.activeElement; return !!(a && a.tagName === 'INPUT' && root.contains(a)); }
  function placeCard(X) {
    var head = progHead();
    if (!head && inCard && inCard.parentNode) inCard.parentNode.removeChild(inCard);
    if (!head || !head.parentNode) { inCard = null; return; }
    if (!inCard) { inCard = document.createElement('div'); inCard.className = 'hag-card'; inCard.setAttribute('data-hag', ''); wire(inCard); }
    if (inCard.previousSibling !== head) head.parentNode.insertBefore(inCard, head.nextSibling);
    fetchSocial(false);
    if (typing(inCard)) return;
    var html = cardHTML(X);
    if (inCard.__h !== html) { inCard.__h = html; inCard.innerHTML = html; }
  }
  function refresh(celebrate, gained) {
    if (!G) return;
    var X = calc(); if (!X) return;
    ensure();
    var html = chipHTML(X); if (chip.__h !== html) { chip.__h = html; chip.innerHTML = html; }
    var seen = G.seen;
    if (!seen) { G.seen = { level: X.level, badges: Object.keys(X.badges) }; save(); }
    else if (celebrate !== false) {
      if (gained && gained > 0) pop('+' + gained);
      if (X.level > seen.level) { var t = title(X.level); toast('\u{1F389}', 'Level ' + X.level + '!', (t.from === X.level ? ' You are now a ' + t.name + '. A new certificate is waiting in My Progress.' : ' ' + fmt(ptsFor(X.level + 1) - X.score) + ' points to the next level.')); }
      Object.keys(X.badges).forEach(function (id) { if (seen.badges.indexOf(id) < 0) { var b = badgeById(id); if (b) toast(b.icon, 'New badge: ' + b.name, ' ' + b.how + '.'); } });
      var td = dayOf(now());
      if (X.today >= G.goal && G.met !== td) { G.met = td; toast('\u{1F3AF}', 'Daily goal done', ' ' + X.today + ' questions today. Keep the streak going tomorrow.'); }
      if (X.level !== seen.level || Object.keys(X.badges).length !== seen.badges.length) G.seen = { level: X.level, badges: Object.keys(X.badges) };
      save();
    }
    placeCard(X);
    if (sheet && !typing(sheet)) { var c = sheet.querySelector('.hag-card'), hh = cardHTML(X); if (c.__h !== hh) { c.__h = hh; c.innerHTML = hh; } }
    lastX = X;
    try { window.dispatchEvent(new CustomEvent('ha-game', { detail: X })); } catch (e) {}
  }

  /* ---------- loop ---------- */
  var timer = 0;
  function check() {
    timer = 0;
    if (!G) return;
    var d = scan();
    if (d.a || d.c) { save(); refresh(true, d.a * 10 + d.c * 5); setTimeout(sync, 4000); }
    else if (G.dirty) save();
  }
  function soon(ms) { if (!timer) timer = setTimeout(check, ms || 350); }
  function tick() {
    var s = session(), uid = s ? s.uid : null;
    if (!G || G.uid !== uid) { load(uid); if (G) { scan(); readiness(true); save(); refresh(false); sync(); } }
    if (!chip && !G) return;
    ensure();
    placeChip(!!G);
    if (G) { var h = progHead(); if (h && (!inCard || !inCard.isConnected || inCard.previousSibling !== h) || !h && inCard && inCard.isConnected) refresh(false); }
  }
  function start() {
    if (!document.body || !document.head) return setTimeout(start, 200);
    new MutationObserver(function (l) {
      for (var i = 0; i < l.length; i++) { var t = l[i].target; if (t.closest && t.closest('.qb-options')) { soon(); return; } }
    }).observe(document.body, { subtree: true, attributes: true, attributeFilter: ['aria-pressed', 'class'] });
    tick();
    setInterval(tick, 1500);
    setInterval(function () { if (!document.hidden && G) { soon(10); readiness(false); if (G.dirty) refresh(false); sync(); } }, 60e3);
    addEventListener('online', function () { sync(); });
    addEventListener('storage', function (e) { if (e.key === 'tabank.profiles.v1') soon(); });
    document.addEventListener('visibilitychange', function () { if (document.hidden) { check(); if (G && G.dirty) sync(true); } else sync(); });
  }
  window.__haGame = { get: function () { return lastX; }, open: openSheet, sync: sync };
  start();
})();
