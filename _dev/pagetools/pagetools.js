/* ha-pagetools v1 - shared by Clinical examination and High-yield notes pages.
   1) Self-check answers are saved on this device (localStorage) and shown again next time,
      with a score line and a "Clear my answers" button.
   2) "Listen" reads the page aloud from the part on screen: play, pause, stop, speed.
      Uses the browser's own voice (speechSynthesis); inside the Android app, the phone's
      voice through HAApp.speak. Nothing is sent anywhere, and it works offline. */
(function () {
  if (window.__haPT) return; window.__haPT = 1;
  var KEY = (location.pathname.split('/').pop() || 'page').replace(/-[0-9a-f]{16}\.html$/, '').replace(/\.html$/, '');
  function get(k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }
  function put(k, v) { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function el(t, css, txt) { var e = document.createElement(t); if (css) e.style.cssText = css; if (txt != null) e.textContent = txt; return e; }

  /* ---------- 1. self-check memory ---------- */
  var QK = 'ha.q.' + KEY, qs = [].slice.call(document.querySelectorAll('.q')), saved = get(QK) || {};
  var score = null;
  function mark(q, i) {
    var a = +q.dataset.a, bs = q.querySelectorAll('button');
    q.classList.add('done'); if (bs[i]) bs[i].classList.add(i === a ? 'ok' : 'no'); if (bs[a]) bs[a].classList.add('ok');
  }
  function refresh() {
    if (!score) return;
    var n = qs.length, d = 0, r = 0;
    qs.forEach(function (q, k) { if (saved[k] != null) { d++; if (+saved[k] === +q.dataset.a) r++; } });
    score.firstChild.textContent = d ? ('Your answers on this device: ' + d + ' of ' + n + ' done, ' + r + ' right.') : ('Your answers are saved on this device as you go (' + n + ' questions).');
    score.lastChild.style.display = d ? 'inline-block' : 'none';
  }
  qs.forEach(function (q, k) {
    q.querySelectorAll('button').forEach(function (b, i) {
      b.onclick = function () {
        if (q.classList.contains('done')) return;
        mark(q, i); saved[k] = i; put(QK, saved); refresh();
      };
    });
    if (saved[k] != null) mark(q, +saved[k]);
  });
  if (qs.length) {
    score = el('div', 'margin:10px 0;padding:10px 12px;border-radius:10px;background:#ECFDF8;border:1px solid #0F766E;font-size:14.5px;color:#0F766E');
    score.appendChild(el('span', '', ''));
    var clr = el('button', 'margin-left:10px;border:1px solid #0F766E;background:#fff;color:#0F766E;border-radius:8px;padding:4px 10px;font:inherit;font-size:13px;cursor:pointer', 'Clear my answers');
    clr.type = 'button';
    clr.onclick = function () {
      saved = {}; put(QK, null);
      qs.forEach(function (q) { q.classList.remove('done'); q.querySelectorAll('button').forEach(function (b) { b.classList.remove('ok', 'no'); }); });
      refresh();
    };
    score.appendChild(clr);
    qs[0].parentNode.insertBefore(score, qs[0]);
    refresh();
  }
  /* reading place: remember the section in view, offer to go back to it */
  var PK = 'ha.pos.' + KEY, heads = [].slice.call(document.querySelectorAll('main h2[id]'));
  var pos = get(PK);
  if (pos && pos.id && pos.id !== (heads[0] && heads[0].id)) {
    var tgt = document.getElementById(pos.id);
    if (tgt) {
      var chip = el('button', 'position:fixed;left:12px;bottom:72px;z-index:20;border:0;border-radius:999px;padding:9px 14px;background:#7A0C14;color:#fff;font:inherit;font-size:14px;box-shadow:0 2px 8px rgba(0,0,0,.25);cursor:pointer', 'Continue at: ' + [].filter.call(tgt.childNodes, function (n) { return !(n.classList && n.classList.contains('n')); }).map(function (n) { return n.textContent; }).join('').trim().slice(0, 38));
      chip.type = 'button';
      chip.onclick = function () { tgt.scrollIntoView({ behavior: 'smooth' }); chip.remove(); };
      document.body.appendChild(chip);
      setTimeout(function () { if (chip.parentNode) chip.remove(); }, 12000);
    }
  }
  var st = 0;
  function inView() { var cur = null; for (var i = 0; i < heads.length; i++) { if (heads[i].getBoundingClientRect().top < 140) cur = heads[i]; else break; } return cur; }
  addEventListener('scroll', function () {
    if (st) return; st = setTimeout(function () { st = 0; var h = inView(); if (h) put(PK, { id: h.id, t: Date.now() }); }, 700);
  }, { passive: true });

  /* ---------- 2. read aloud ---------- */
  var SS = window.speechSynthesis && window.SpeechSynthesisUtterance ? window.speechSynthesis : null;
  var APP = null;
  try { APP = (window.HAApp && window.HAApp.speak) ? window.HAApp : (window.top && window.top.HAApp && window.top.HAApp.speak ? window.top.HAApp : null); } catch (e) {}
  var SEL = 'main h2, main h3, main h4, main p, main li, main tr, main .box, main figcaption, main summary, main .chip, main .q';
  var blocks = null, idx = 0, playing = false, rate = +(get('ha.tts.rate') || 1), token = 0, voice = null, cur = null;
  function clean(t) { return String(t || '').replace(/\s+/g, ' ').replace(/→/g, ' then ').replace(/≤/g, ' up to ').replace(/≥/g, ' at least ').replace(/×/g, ' by ').replace(/°/g, ' degrees ').replace(/\s([,.;:])/g, '$1').trim(); }
  function textOf(e) {
    if (e.matches('tr')) return [].map.call(e.cells, function (c) { return clean(c.textContent); }).filter(Boolean).join('. ');
    if (e.matches('.q')) { var t = clean((e.querySelector('b') || e).textContent); [].forEach.call(e.querySelectorAll('button'), function (b, i) { t += ' Option ' + 'ABCDEF'.charAt(i) + ': ' + clean(b.textContent) + '.'; }); return t; }
    return clean(e.textContent);
  }
  function build() {
    var all = [].slice.call(document.querySelectorAll(SEL)), out = [];
    all.forEach(function (e) {
      if (e.closest('svg')) return;
      for (var p = e.parentElement; p; p = p.parentElement) if (out.indexOf(p) >= 0) return;
      var d = e.closest('details'); if (d && !d.open && !e.matches('summary')) return;
      if (textOf(e)) out.push(e);
    });
    return out;
  }
  function parts(t) { var r = [], s = t.match(/[^.!?]+[.!?]*\s*/g) || [t], b = ''; s.forEach(function (x) { if ((b + x).length > 220 && b) { r.push(b); b = ''; } b += x; }); if (b.trim()) r.push(b); return r; }
  function pickVoice() {
    if (!SS || voice) return; var vs = SS.getVoices() || [];
    voice = vs.filter(function (v) { return /^en-GB/i.test(v.lang); })[0] || vs.filter(function (v) { return /^en/i.test(v.lang); })[0] || null;
  }
  if (SS && SS.onvoiceschanged !== undefined) SS.onvoiceschanged = function () { voice = null; pickVoice(); };
  function hi(e) {
    if (cur) cur.style.outline = cur.__o || ''; cur = e;
    if (e) { e.__o = e.style.outline; e.style.outline = '3px solid #F2B8BD'; e.style.outlineOffset = '2px'; var r = e.getBoundingClientRect(); if (r.top < 60 || r.bottom > innerHeight - 90) e.scrollIntoView({ block: 'center', behavior: 'smooth' }); }
  }
  function sayParts(ps, k, my, done) {
    if (my !== token) return; if (k >= ps.length) return done();
    if (APP) {
      var id = 'u' + my + '_' + k;
      try { (window.top || window).__haTtsDone = function (got) { if (got === id) sayParts(ps, k + 1, my, done); }; } catch (e) { window.__haTtsDone = function (got) { if (got === id) sayParts(ps, k + 1, my, done); }; }
      try { APP.speak(id, ps[k], rate); } catch (e) { stop(); }
      return;
    }
    var u = new SpeechSynthesisUtterance(ps[k]); pickVoice(); if (voice) u.voice = voice; u.lang = voice ? voice.lang : 'en-GB'; u.rate = rate;
    u.onend = function () { sayParts(ps, k + 1, my, done); };
    u.onerror = function (ev) { if (ev && (ev.error === 'interrupted' || ev.error === 'canceled')) return; sayParts(ps, k + 1, my, done); };
    SS.speak(u);
  }
  function next() {
    if (!playing) return;
    if (idx >= blocks.length) { stop(); return; }
    var e = blocks[idx], my = token; hi(e);
    sayParts(parts(textOf(e)), 0, my, function () { if (my !== token) return; idx++; next(); });
  }
  function halt() { token++; try { if (SS) SS.cancel(); if (APP && APP.stop) APP.stop(); } catch (e) {} }
  function startHere() {
    blocks = build(); idx = 0;
    var h = inView(); if (h) { for (var i = 0; i < blocks.length; i++) { if (blocks[i] === h || (h.compareDocumentPosition(blocks[i]) & 4)) { idx = i; break; } } }
  }
  function play() { if (!APP && (!SS || /HAApp\//.test(navigator.userAgent))) { note.style.display = 'block'; return; } if (!blocks) startHere(); playing = true; halt(); next(); paint(); }
  function pause() { playing = false; halt(); paint(); }
  function stop() { playing = false; halt(); hi(null); blocks = null; paint(); }
  var bar = el('div', 'position:fixed;right:12px;bottom:14px;z-index:21;display:flex;gap:6px;align-items:center;background:#fff;border:1px solid #DFE5EC;border-radius:999px;padding:5px;box-shadow:0 2px 10px rgba(0,0,0,.18);font:14px/1 Inter,Arial,sans-serif');
  function btn(txt, lab, fn) { var b = el('button', 'border:0;border-radius:999px;padding:9px 13px;background:#B3141F;color:#fff;font:inherit;font-weight:700;cursor:pointer;min-width:40px', txt); b.type = 'button'; b.setAttribute('aria-label', lab); b.onclick = fn; return b; }
  var bPlay = btn('▶ Listen', 'Read this page aloud', function () { playing ? pause() : play(); });
  var bStop = btn('■', 'Stop reading', stop); bStop.style.background = '#5B6470';
  var bRate = btn(rate + '×', 'Reading speed', function () { var r = [0.8, 1, 1.25, 1.5]; rate = r[(r.indexOf(rate) + 1) % r.length] || 1; put('ha.tts.rate', rate); paint(); if (playing) { halt(); playing = true; next(); } });
  bRate.style.background = '#0F766E';
  var note = el('div', 'display:none;position:fixed;right:12px;bottom:70px;z-index:21;max-width:280px;background:#FFF7ED;border:1px solid #B45309;color:#7A3A05;border-radius:10px;padding:10px 12px;font:13.5px/1.4 Inter,Arial,sans-serif', 'Reading aloud needs the newest Hematology Academy app, or Chrome on your phone or computer.');
  note.onclick = function () { note.style.display = 'none'; };
  function paint() { bPlay.textContent = playing ? '❚❚ Pause' : (blocks ? '▶ Resume' : '▶ Listen'); bStop.style.display = blocks ? 'inline-block' : 'none'; bRate.textContent = rate + '×'; }
  bar.appendChild(bPlay); bar.appendChild(bStop); bar.appendChild(bRate); paint();
  document.body.appendChild(bar); document.body.appendChild(note);
  document.body.style.paddingBottom = '70px';
  addEventListener('pagehide', function () { halt(); });
  document.addEventListener('visibilitychange', function () { if (document.hidden && playing && !APP) pause(); });
})();
