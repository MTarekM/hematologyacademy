/* ha-qprogress: live progress bar over every question-bank chapter or submodule.
   One square per question: green = answered correctly, red = answered wrongly, grey = not yet.
   The percentage (correct out of answered) updates as the member answers, re-answers or
   clears an answer, because it is read from the question cards the app itself draws, and
   those come from the member's saved answers (profile store), so it is right on first open.
   A slim rail fixed on the right edge repeats the bar for the chapter in view, so it stays
   visible while scrolling (z1208); its squares carry the question number (z1210). Also colours the tick green and the cross red on each answered question.
   No changes to the app's own elements beyond one data attribute on the "answered" chip;
   the bar is a sibling placed before the chapter's first question. Source: _dev/qprogress. */
(function () {
  if (window.__haQp) return; window.__haQp = 1;
  var G = '#1f9d55', R = '#d93025';
  var css = ''
    + ':root{--hapb-ok:' + G + ';--hapb-bad:' + R + ';--hapb-todo:#d9dde3}'
    + '[data-theme=dark]{--hapb-ok:#3ecf7a;--hapb-bad:#ff6b6b;--hapb-todo:#3a434f}'
    + '.qb-options li.qb-correct{background:color-mix(in srgb,var(--hapb-ok) 14%,transparent)!important}'
    + '.qb-options li.qb-wrong{background:color-mix(in srgb,var(--hapb-bad) 14%,transparent)!important}'
    + '.qb-options li.qb-correct:after{content:" \\2714"!important;color:var(--hapb-ok)!important;font-weight:800}'
    + '.qb-options li.qb-wrong:after{content:" \\2718"!important;color:var(--hapb-bad)!important;font-weight:800}'
    + '.qb-options li.qb-correct .qb-mark{color:var(--hapb-ok);opacity:1;font-weight:700}'
    + '.qb-options li.qb-wrong .qb-mark{color:var(--hapb-bad);opacity:1;font-weight:700}'
    + '.qb-origin[data-hapb-ok="1"]{color:#fff!important;background:var(--hapb-ok)!important;border-color:var(--hapb-ok)!important}'
    + '.qb-origin[data-hapb-ok="0"]{color:#fff!important;background:var(--hapb-bad)!important;border-color:var(--hapb-bad)!important}'
    + '.qb-origin[data-hapb-ok="1"]:before{content:"\\2714  "}.qb-origin[data-hapb-ok="0"]:before{content:"\\2718  "}'
    + '.hapb{position:relative;margin:0 0 12px;padding:9px 11px 8px;border-radius:12px;'
    + 'background:var(--surface,#fff);border:1px solid var(--ds-hairline,#e0e4ea);box-shadow:0 2px 8px rgba(0,0,0,.07);'
    + 'font-size:13px;color:var(--ds-ink,inherit);-webkit-user-select:none;user-select:none}'
    + '.hapb-top{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin:0 0 6px}'
    + '.hapb-top b{font-size:12px;letter-spacing:.4px;text-transform:uppercase;opacity:.75}'
    + '.hapb-pct{font-size:17px;font-weight:800}'
    + '.hapb-seg{display:flex;gap:2px;height:14px;cursor:pointer;touch-action:manipulation}'
    + '.hapb-seg i{flex:1 1 0;min-width:1px;border-radius:3px;background:var(--hapb-todo);transition:background .2s}'
    + '.hapb-seg.dense{gap:0}.hapb-seg.dense i{border-radius:0}'
    + '.hapb-seg.dense i:first-child{border-radius:4px 0 0 4px}.hapb-seg.dense i:last-child{border-radius:0 4px 4px 0}'
    + '.hapb-seg i.ok{background:var(--hapb-ok)}.hapb-seg i.bad{background:var(--hapb-bad)}'
    + '.hapb-seg i.cur{outline:2px solid var(--ds-ink,#333);outline-offset:1px}'
    + '.hapb-sub{display:flex;flex-wrap:wrap;gap:4px 12px;margin:6px 0 0;font-size:12px;opacity:.9}'
    + '.hapb-sub .g{color:var(--hapb-ok);font-weight:700}.hapb-sub .r{color:var(--hapb-bad);font-weight:700}'
    + '.hapr{position:fixed;right:3px;top:72px;bottom:210px;z-index:2147483000;width:38px;display:none;flex-direction:column;align-items:center;gap:4px;'
    + 'padding:5px 0;border-radius:17px;background:var(--surface,#fff);border:1px solid var(--ds-hairline,#e0e4ea);box-shadow:0 2px 10px rgba(0,0,0,.14);'
    + 'font:700 11px/1.1 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--ds-ink,#222);-webkit-user-select:none;user-select:none;touch-action:manipulation}'
    + 'html.hapr-on .hapr{display:flex}'
    + '@media (max-width:820px){html.hapr-on body{padding-right:42px!important}}'
    + '.hapr-pct{font-size:11.5px;font-weight:800;text-align:center;letter-spacing:-.3px}'
    + '.hapr-seg{flex:1 1 auto;width:30px;display:flex;flex-direction:column;gap:3px;cursor:pointer;min-height:40px;overflow-y:auto;overscroll-behavior:contain;scrollbar-width:none;padding:2px 0}'
    + '.hapr-seg::-webkit-scrollbar{display:none}'
    + '.hapr-seg i{flex:0 0 20px;display:flex;align-items:center;justify-content:center;border-radius:5px;background:var(--hapb-todo);'
    + 'font:700 10px/1 system-ui,-apple-system,Segoe UI,sans-serif;font-style:normal;color:var(--ds-ink,#333);letter-spacing:-.4px;transition:background .2s}'
    + '.hapr-seg i.ok,.hapr-seg i.bad{color:#fff}'
    + '.hapr-seg i.ok{background:var(--hapb-ok)}.hapr-seg i.bad{background:var(--hapb-bad)}'
    + '.hapr-seg i.here{box-shadow:inset 0 0 0 2px var(--ds-ink,#333)}'
    + '.hapr-n{font-size:10px;font-weight:600;opacity:.8;text-align:center;line-height:1.15}';
  var st = document.createElement('style'); st.id = 'ha-qprogress-css'; st.textContent = css;
  (document.head || document.documentElement).appendChild(st);

  var bars = [];   // {el, cards, root}
  var timer = 0, busy = false;

  function isQ(card) { return card.querySelector('ol.qb-options') && !card.closest('.hxs-q,[role="dialog"],[data-hapb]'); }
  function shown(el) { return !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length); }
  function state(card) {
    var li = card.querySelector('ol.qb-options > li[aria-pressed="true"]');
    if (!li) return 0;
    return li.classList.contains('qb-correct') ? 1 : -1;
  }
  function childOf(root, node) { while (node && node.parentNode !== root) node = node.parentNode; return node; }

  function build() {
    var all = document.querySelectorAll('article.qb-card'), cards = [];
    for (var i = 0; i < all.length; i++) if (isQ(all[i]) && shown(all[i])) cards.push(all[i]);
    var cnt = new Map(), groups = new Map(), j, a;
    for (j = 0; j < cards.length; j++) for (a = cards[j].parentNode; a && a !== document; a = a.parentNode) cnt.set(a, (cnt.get(a) || 0) + 1);
    for (j = 0; j < cards.length; j++) {
      for (a = cards[j].parentNode; a && a !== document.body && (cnt.get(a) || 0) < 2; a = a.parentNode) {}
      if (!a || a === document.body || a === document) continue;
      if (!groups.has(a)) groups.set(a, []);
      groups.get(a).push(cards[j]);
    }
    return groups;
  }

  function render(bar, cards) {
    var ok = 0, bad = 0, sts = [];
    for (var i = 0; i < cards.length; i++) { var s = state(cards[i]); sts.push(s); if (s > 0) ok++; else if (s < 0) bad++; }
    var done = ok + bad, total = cards.length, pct = done ? Math.round(100 * ok / done) : 0;
    var sig = sts.join(',');
    bar.__d = { sts: sts, ok: ok, bad: bad, done: done, total: total, pct: pct };
    if (bar.__sig === sig) return;
    bar.__sig = sig; rail.__sig = '';
    var seg = bar.querySelector('.hapb-seg');
    seg.classList.toggle('dense', total > 80);
    while (seg.children.length > total) seg.removeChild(seg.lastChild);
    while (seg.children.length < total) seg.appendChild(document.createElement('i'));
    for (var j = 0; j < total; j++) seg.children[j].className = sts[j] > 0 ? 'ok' : sts[j] < 0 ? 'bad' : '';
    var pe = bar.querySelector('.hapb-pct');
    pe.textContent = done ? pct + '% correct' : 'Not started';
    pe.style.color = !done ? '' : pct >= 60 ? 'var(--hapb-ok)' : 'var(--hapb-bad)';
    bar.querySelector('.hapb-sub').innerHTML =
      '<span>' + done + ' of ' + total + ' answered</span>'
      + '<span class="g">\u2714 ' + ok + ' correct</span>'
      + '<span class="r">\u2718 ' + bad + ' incorrect</span>'
      + (total - done ? '<span>' + (total - done) + ' to go</span>' : '<span>Chapter done</span>');
    seg.setAttribute('aria-label', 'Progress: ' + ok + ' correct, ' + bad + ' incorrect, ' + (total - done) + ' not answered. Tap to jump to a question.');
  }

  function makeBar() {
    var el = document.createElement('div');
    el.className = 'hapb'; el.setAttribute('data-hapb', '');
    el.innerHTML = '<div class="hapb-top"><b>Your progress</b><span class="hapb-pct"></span></div>'
      + '<div class="hapb-seg" role="img"></div><div class="hapb-sub"></div>';
    el.querySelector('.hapb-seg').addEventListener('click', function (e) {
      var seg = e.currentTarget, rec = seg.getBoundingClientRect(), b = bars.find(function (x) { return x.el === el; });
      if (!b || !b.cards.length) return;
      var i = Math.min(b.cards.length - 1, Math.max(0, Math.floor((e.clientX - rec.left) / rec.width * b.cards.length)));
      go(b.cards[i]);
      var cur = seg.querySelector('i.cur'); if (cur) cur.classList.remove('cur');
      if (seg.children[i]) seg.children[i].classList.add('cur');
    });
    return el;
  }

  function go(card) { try { card.scrollIntoView({ behavior: 'smooth', block: 'start' }); } catch (x) { card.scrollIntoView(true); } }

  /* right-edge rail: the chapter in view */
  var rail = document.createElement('div'), active = null, raf = 0;
  rail.className = 'hapr'; rail.setAttribute('data-hapb', '');
  rail.innerHTML = '<div class="hapr-pct"></div><div class="hapr-seg" role="img"></div><div class="hapr-n"></div>';
  var rseg = rail.querySelector('.hapr-seg');
  rseg.addEventListener('click', function (e) {
    if (!active || !active.cards.length) return;
    var t = e.target, i = t && t.parentNode === rseg ? Array.prototype.indexOf.call(rseg.children, t) : -1;
    if (i >= 0 && active.cards[i]) go(active.cards[i]);
  });
  function pick() {
    var vh = window.innerHeight || 800, best = null, bv = 0;
    for (var i = 0; i < bars.length; i++) {
      var r = bars[i].root.getBoundingClientRect(), v = Math.min(r.bottom, vh) - Math.max(r.top, 0);
      if (v > bv) { bv = v; best = bars[i]; }
    }
    return bv > 80 ? best : null;
  }
  function railDraw() {
    raf = 0;
    var b = pick();
    if (b !== active) { active = b; rail.__sig = ''; }
    document.documentElement.classList.toggle('hapr-on', !!b);
    if (!b || !b.el.__d) return;
    var d = b.el.__d, sig = d.sts.join(','), i;
    if (rail.__sig !== sig) {
      rail.__sig = sig;
      while (rseg.children.length > d.total) rseg.removeChild(rseg.lastChild);
      while (rseg.children.length < d.total) { var q = document.createElement('i'); q.textContent = rseg.children.length + 1; rseg.appendChild(q); }
      for (i = 0; i < d.total; i++) rseg.children[i].className = d.sts[i] > 0 ? 'ok' : d.sts[i] < 0 ? 'bad' : '';
      var pe = rail.querySelector('.hapr-pct');
      pe.textContent = d.done ? d.pct + '%' : '0%';
      pe.style.color = !d.done ? '' : d.pct >= 60 ? 'var(--hapb-ok)' : 'var(--hapb-bad)';
      rail.querySelector('.hapr-n').innerHTML = d.done + '<br>/' + d.total;
      rseg.setAttribute('aria-label', 'Chapter progress: ' + d.ok + ' correct, ' + d.bad + ' incorrect, ' + (d.total - d.done) + ' not answered. Tap a number to jump to that question.');
      rail.__here = -1;
    }
    /* mark the question at the middle of the screen */
    var mid = (window.innerHeight || 800) / 2, here = -1;
    for (i = 0; i < b.cards.length; i++) { var r = b.cards[i].getBoundingClientRect(); if (r.bottom >= mid) { here = r.top <= mid ? i : Math.max(0, i - 1); break; } }
    if (here !== rail.__here) {
      var old = rseg.querySelector('i.here'); if (old) old.classList.remove('here');
      var hq = here >= 0 ? rseg.children[here] : null;
      if (hq) {
        hq.classList.add('here');
        /* keep the current square in view inside the rail, without moving the page */
        var top = hq.offsetTop - rseg.offsetTop, h = rseg.clientHeight;
        if (top < rseg.scrollTop + 4 || top + 20 > rseg.scrollTop + h - 4) rseg.scrollTop = Math.max(0, top - h / 2 + 10);
      }
      rail.__here = here;
    }
  }
  function railSoon() { if (!raf) raf = requestAnimationFrame(railDraw); }

  function colourChips() {
    var ch = document.querySelectorAll('article.qb-card .qb-origin');
    for (var i = 0; i < ch.length; i++) {
      var t = ch[i].textContent, v = t === 'answered: correct' ? '1' : t === 'answered: incorrect' ? '0' : null;
      if (v === null) { if (ch[i].hasAttribute('data-hapb-ok')) ch[i].removeAttribute('data-hapb-ok'); }
      else if (ch[i].getAttribute('data-hapb-ok') !== v) ch[i].setAttribute('data-hapb-ok', v);
    }
  }

  function update() {
    timer = 0; busy = true;
    try {
      colourChips();
      var groups = build(), keep = [];
      groups.forEach(function (cards, root) {
        if (cards.length < 2) return;
        var b = bars.find(function (x) { return x.root === root; });
        if (!b) { b = { el: makeBar(), root: root }; }
        b.cards = cards;
        var anchor = childOf(root, cards[0]);
        if (anchor && (b.el.parentNode !== root || b.el.nextSibling !== anchor)) root.insertBefore(b.el, anchor);
        render(b.el, cards);
        keep.push(b);
      });
      for (var i = 0; i < bars.length; i++) if (keep.indexOf(bars[i]) < 0 && bars[i].el.parentNode) bars[i].el.parentNode.removeChild(bars[i].el);
      bars = keep;
      if (!rail.parentNode) document.body.appendChild(rail);
      railDraw();
    } catch (e) {}
    try { mo.takeRecords(); } catch (e) {}
    busy = false;
  }
  function soon() { if (!timer) timer = setTimeout(update, 150); }

  var mo = new MutationObserver(function (list) {
    if (busy) return;
    for (var i = 0; i < list.length; i++) {
      var t = list[i].target;
      if (t.nodeType !== 1) t = t.parentNode;
      if (t && t.closest && t.closest('[data-hapb]')) continue;
      if (list[i].type === 'attributes' && list[i].attributeName === 'data-hapb-ok') continue;
      soon(); return;
    }
  });
  function start() {
    mo.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['class', 'aria-pressed', 'open', 'style', 'hidden'] });
    update();
    window.addEventListener('ha-open-tab', soon);
    window.addEventListener('qb-packs', soon);
    document.addEventListener('scroll', railSoon, { capture: true, passive: true });
    window.addEventListener('resize', railSoon);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
