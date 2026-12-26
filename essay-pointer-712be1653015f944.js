/* ha-essay-pointer v2 (z1080): on a lecture page the "Essay questions" button opens the lecture's
   essay questions in a pop-up over the top of the lecture, wherever he is on the page.
   - When the lecture's essay section sits at the end (section[data-ha-essays-end], from
     essays-end-*.js), that same section is shown in the pop-up and goes back to the end when the
     pop-up closes, so answers opened in one place stay open in the other.
   - Otherwise (ASH-SAP chapters and other lectures with no end section) the panel the essays tab
     opens is shown in the pop-up, and closing the pop-up closes the panel.
   Close with the Close button, the Escape key or a tap outside. Conference cards (.cf) keep their
   inline panel. Touches no data and no other script's state. (v1 only scrolled to the end.) */
(function () {
  if (window.__haEssayPointer) return;
  window.__haEssayPointer = 2;
  var LABEL = 'Essay questions';
  var POP = null;      /* { wrap, box, node, mark, btn, kind } while open */
  var SELF = false;    /* our own click on the essays tab's button */

  function endSection() { return document.querySelector('section[data-ha-essays-end]'); }
  function isLectureControl(el) {
    return el && el.matches && el.matches('[data-ha-essay]') && !(el.closest && el.closest('.cf'));
  }
  function tidy() {
    var end = endSection(), i;
    var bs = document.querySelectorAll('[data-ha-essay]');
    for (i = 0; i < bs.length; i++) {
      var b = bs[i];
      if (!isLectureControl(b)) continue;
      if (b.getAttribute('data-ha-pointer') === '1') {   /* v1 label, put back */
        b.textContent = b.getAttribute('data-ha-pointer-label') || LABEL;
        b.removeAttribute('data-ha-pointer'); b.removeAttribute('data-ha-pointer-label');
      }
      if (/at the end/.test(b.textContent || '')) b.textContent = LABEL;
      b.title = 'Open the essay questions for this lecture';
    }
    if (end) {
      var ps = document.querySelectorAll('[data-ha-essay-panel]');
      for (i = 0; i < ps.length; i++) {
        var p = ps[i];
        if (p.closest && p.closest('.cf')) continue;
        if (end.contains(p)) continue;
        if (POP && POP.node === p) continue;
        if (p.parentNode) p.parentNode.removeChild(p);
      }
    }
    if (POP && (!POP.node || !POP.node.isConnected || !POP.box.contains(POP.node))) close(true);
  }
  function shell() {
    var wrap = document.createElement('div');
    wrap.setAttribute('data-ha-essay-pop', '1');
    wrap.setAttribute('role', 'dialog');
    wrap.setAttribute('aria-modal', 'true');
    wrap.setAttribute('aria-label', 'Essay questions');
    wrap.style.cssText = 'position:fixed;inset:0;z-index:2147483000;background:rgba(20,10,12,.55);display:flex;align-items:flex-start;justify-content:center;padding:max(10px,env(safe-area-inset-top)) 8px 10px;overflow:auto;-webkit-overflow-scrolling:touch';
    var box = document.createElement('div');
    box.style.cssText = 'position:relative;width:100%;max-width:860px;margin:8px auto 24px;background:var(--ds-surface,#fff);color:var(--ds-ink,#2a1a1c);border-radius:14px;box-shadow:0 12px 40px rgba(0,0,0,.35);padding:12px 12px 16px';
    var bar = document.createElement('div');
    bar.style.cssText = 'position:sticky;top:0;z-index:1;display:flex;justify-content:space-between;align-items:center;gap:8px;margin:-12px -12px 8px;padding:10px 12px;background:inherit;border-radius:14px 14px 0 0;border-bottom:1px solid rgba(0,0,0,.08)';
    var h = document.createElement('strong');
    h.textContent = 'Essay questions';
    h.style.cssText = 'font:600 16px/1.3 inherit';
    var x = document.createElement('button');
    x.type = 'button';
    x.className = 'qb-toggle';
    x.textContent = 'Close';
    x.addEventListener('click', function (ev) { ev.preventDefault(); ev.stopPropagation(); close(false); });
    bar.appendChild(h); bar.appendChild(x);
    box.appendChild(bar);
    wrap.appendChild(box);
    wrap.addEventListener('click', function (ev) { if (ev.target === wrap) close(false); });
    return { wrap: wrap, box: box };
  }
  function open(node, kind, btn) {
    if (!node) return;
    if (POP) close(true);
    var s = shell(), mark = document.createComment('ha-essay-pop');
    if (node.parentNode) node.parentNode.insertBefore(mark, node);
    s.box.appendChild(node);
    document.body.appendChild(s.wrap);
    POP = { wrap: s.wrap, box: s.box, node: node, mark: mark, btn: btn, kind: kind, ov: document.body.style.overflow };
    document.body.style.overflow = 'hidden';
    try { s.wrap.scrollTop = 0; } catch (e) {}
  }
  function close(quiet) {
    var P = POP;
    if (!P) return;
    POP = null;
    try { document.body.style.overflow = P.ov || ''; } catch (e) {}
    if (P.kind === 'end') {
      if (P.node && P.mark && P.mark.parentNode) P.mark.parentNode.insertBefore(P.node, P.mark);
    } else if (!quiet && P.btn && P.btn.isConnected) {
      /* the essays tab's own toggle closes its panel */
      SELF = true;
      try { P.btn.click(); } catch (e) {} finally { SELF = false; }
    }
    if (P.kind !== 'end' && P.node && P.node.isConnected && P.box.contains(P.node)) {
      if (P.mark && P.mark.parentNode) P.mark.parentNode.insertBefore(P.node, P.mark);   /* never lose it */
    }
    if (P.mark && P.mark.parentNode) P.mark.parentNode.removeChild(P.mark);
    if (P.wrap.parentNode) P.wrap.parentNode.removeChild(P.wrap);
  }
  function panelOf() {
    var ps = document.querySelectorAll('[data-ha-essay-panel]'), i;
    for (i = 0; i < ps.length; i++) if (!(ps[i].closest && ps[i].closest('.cf'))) return ps[i];
    return null;
  }
  document.addEventListener('click', function (ev) {
    if (SELF) return;
    var t = ev.target && ev.target.closest ? ev.target.closest('[data-ha-essay]') : null;
    if (!isLectureControl(t)) return;
    var end = endSection();
    if (end) {
      ev.preventDefault();
      ev.stopImmediatePropagation();
      tidy();
      open(end, 'end', t);
      return;
    }
    /* No end section: the essays tab opens its panel as before; it is then shown in the pop-up.
       A second press while it is open is the tab's own close, and the pop-up goes with it. */
    if (POP && POP.kind === 'panel') { ev.preventDefault(); ev.stopImmediatePropagation(); close(false); return; }
    setTimeout(function () {
      var p = panelOf();
      if (p && !POP) open(p, 'panel', t);
    }, 0);
  }, true);
  document.addEventListener('keydown', function (ev) { if (POP && (ev.key === 'Escape' || ev.key === 'Esc')) close(false); });
  var pending = false;
  function schedule() { if (pending) return; pending = true; setTimeout(function () { pending = false; try { tidy(); } catch (e) {} }, 150); }
  function start() {
    try { new MutationObserver(schedule).observe(document.body, { childList: true, subtree: true }); } catch (e) {}
    schedule();
  }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
