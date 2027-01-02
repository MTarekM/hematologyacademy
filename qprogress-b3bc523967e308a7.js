/* ha-qprogress: live progress bar over every question-bank chapter or submodule.
   One square per question: green = answered correctly, red = answered wrongly, grey = not yet.
   The percentage (correct out of answered) updates as the member answers, re-answers or
   clears an answer, because it is read from the question cards the app itself draws, and
   those come from the member's saved answers (profile store), so it is right on first open.
   Also colours the tick green and the cross red on each answered question.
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
    + '.hapb{position:sticky;top:0;z-index:4;margin:0 0 12px;padding:9px 11px 8px;border-radius:12px;'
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
    + '.hapb-sub .g{color:var(--hapb-ok);font-weight:700}.hapb-sub .r{color:var(--hapb-bad);font-weight:700}';
  var st = document.createElement('style'); st.id = 'ha-qprogress-css'; st.textContent = css;
  (document.head || document.documentElement).appendChild(st);

  var bars = [];   // {el, cards, root}
  var timer = 0, busy = false;

  function isQ(card) { return card.querySelector('ol.qb-options') && !card.closest('.hxs-q,[role="dialog"],.hapb'); }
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
    if (bar.__sig === sig) return;
    bar.__sig = sig;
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
      var card = b.cards[i], top = card.getBoundingClientRect().top + window.scrollY - el.offsetHeight - 10;
      try { window.scrollTo({ top: top, behavior: 'smooth' }); } catch (x) { window.scrollTo(0, top); }
      var cur = seg.querySelector('i.cur'); if (cur) cur.classList.remove('cur');
      if (seg.children[i]) seg.children[i].classList.add('cur');
    });
    return el;
  }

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
      if (t && t.closest && t.closest('.hapb')) continue;
      if (list[i].type === 'attributes' && list[i].attributeName === 'data-hapb-ok') continue;
      soon(); return;
    }
  });
  function start() {
    mo.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['class', 'aria-pressed', 'open', 'style', 'hidden'] });
    update();
    window.addEventListener('ha-open-tab', soon);
    window.addEventListener('qb-packs', soon);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
