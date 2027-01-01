/* ha-clinexam v1 - Clinical examination section inside "Guidelines and Lectures".
   Adds a "Clinical examination" card above the lectures search box. Pressing it opens a
   full-screen reader: a chapter list, then each chapter (a self-contained page) in a frame.
   Chapter pages are built by _dev/clinexam/build.py; their names are filled in below. */
(function () {
  if (window.__haClinExam) return;
  window.__haClinExam = 1;
  var CH = [{"f": "clinexam-ch1-general-2841ebfbab715da7.html", "t": "General examination", "d": "The bedside route, vital signs, colour, neck veins, hands, nails, legs, lymph nodes"}, {"f": "clinexam-ch2-cardiology-ab3e6508342ce697.html", "t": "Cardiovascular examination", "d": "Cardiac symptoms, the precordium, heart sounds, murmurs, valve and congenital disease"}, {"f": "clinexam-ch3-chest-eb858dc9640902a7.html", "t": "Chest examination", "d": "Chest symptoms, the four steps, the signs grid, COPD, bronchiectasis, ILD, effusion"}, {"f": "clinexam-ch4-abdomen-2462cd96a5e635dc.html", "t": "Abdominal examination", "d": "Liver failure signs, liver, spleen, kidneys, ascites, hepatosplenomegaly"}, {"f": "clinexam-ch5-neurology-db75f7b9f3dacf71.html", "t": "Neurological examination", "d": "Higher functions, motor, reflexes, sensation, cranial nerves, localisation, long cases"}, {"f": "clinexam-ch6-rheumatology-c69ba5ad3bb77ba0.html", "t": "Rheumatological examination", "d": "GALS, the hand, joint patterns, RA, SLE, spondyloarthritis, scleroderma, gout"}, {"f": "clinexam-ch7-heme-renal-endo-74444d44d004d662.html", "t": "Hematology, renal and endocrine examination", "d": "Blood syndromes and signs, bleeding, blood long cases, kidney, thyroid, pituitary, stature"}];
  var KEY = 'ha.ce.last';
  var OV = null, FR = null, LIST = null, TITLE = null, BACK = null;
  function el(t, css, txt) { var e = document.createElement(t); if (css) e.style.cssText = css; if (txt != null) e.textContent = txt; return e; }
  function store(k, v) { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) {} }
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }

  function build() {
    OV = el('div', 'position:fixed;inset:0;z-index:2147483000;background:var(--surface,#fff);color:var(--ink,#1B2430);display:none;flex-direction:column');
    OV.setAttribute('role', 'dialog'); OV.setAttribute('aria-label', 'Clinical examination');
    var bar = el('div', 'display:flex;align-items:center;gap:8px;padding:10px 12px;border-bottom:1px solid var(--ds-hairline,#DFE5EC);background:#B3141F;color:#fff');
    BACK = el('button', 'display:none;border:1px solid rgba(255,255,255,.6);background:transparent;color:#fff;border-radius:8px;padding:6px 10px;font:inherit;font-size:14px;cursor:pointer', '‹ Chapters');
    BACK.type = 'button'; BACK.onclick = showList;
    TITLE = el('b', 'flex:1;font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis', 'Clinical examination');
    var x = el('button', 'border:0;background:transparent;color:#fff;font-size:26px;line-height:1;padding:2px 8px;cursor:pointer', '×');
    x.type = 'button'; x.setAttribute('aria-label', 'Close'); x.onclick = close;
    bar.appendChild(BACK); bar.appendChild(TITLE); bar.appendChild(x);
    LIST = el('div', 'flex:1;overflow:auto;padding:16px;max-width:860px;width:100%;margin:0 auto;box-sizing:border-box');
    var intro = el('p', 'margin:0 0 14px;color:var(--ds-muted,#5B6470);font-size:15px;line-height:1.5', 'From the general examination to every system, in one bedside route. Illustrated, with model presentations and a self-check at the end of each chapter.');
    LIST.appendChild(intro);
    var last = read(KEY);
    CH.forEach(function (c, i) {
      var b = el('button', 'display:block;width:100%;text-align:left;margin:0 0 10px;padding:12px 14px;border-radius:12px;border:1px solid var(--ds-hairline,#DFE5EC);background:var(--surface,#fff);color:inherit;font:inherit;cursor:pointer');
      b.type = 'button';
      var t = el('b', 'display:block;color:#7A0C14;font-size:15.5px', 'Chapter ' + (i + 1) + ' · ' + c.t);
      var d = el('span', 'display:block;font-size:13.5px;color:var(--ds-muted,#5B6470);margin-top:2px', c.d);
      b.appendChild(t); b.appendChild(d);
      if (last === c.f) { var m = el('span', 'display:inline-block;margin-top:6px;font-size:12px;color:#0F766E;font-weight:700', 'Last opened'); b.appendChild(m); }
      var pg = el('span', 'display:block;margin-top:4px;font-size:12px;color:#0F766E'); pg.setAttribute('data-ce-k', c.f.replace(/-[0-9a-f]{16}\.html$/, '')); b.appendChild(pg);
      b.onclick = function () { openChapter(c); };
      LIST.appendChild(b);
    });
    FR = el('iframe', 'flex:1;width:100%;border:0;display:none;background:#fff');
    FR.title = 'Clinical examination chapter';
    OV.appendChild(bar); OV.appendChild(LIST); OV.appendChild(FR);
    document.body.appendChild(OV);
  }
  function progress() {
    [].forEach.call(LIST.querySelectorAll('[data-ce-k]'), function (sp) {
      var v = null; try { v = JSON.parse(localStorage.getItem('ha.q.' + sp.getAttribute('data-ce-k')) || 'null'); } catch (e) {}
      var n = v ? Object.keys(v).length : 0; sp.textContent = n ? 'Self-check: ' + n + ' answered, saved on this device' : '';
    });
  }
  function open() { if (!OV) build(); OV.style.display = 'flex'; showList(); }
  function close() { if (OV) { OV.style.display = 'none'; FR.src = 'about:blank'; } }
  function showList() { FR.style.display = 'none'; FR.src = 'about:blank'; LIST.style.display = 'block'; BACK.style.display = 'none'; progress(); TITLE.textContent = 'Clinical examination'; }
  function openChapter(c) { store(KEY, c.f); FR.src = (window.__base || './') + c.f; FR.style.display = 'block'; LIST.style.display = 'none'; BACK.style.display = 'inline-block'; TITLE.textContent = c.t; }
  window.__haClinExamOpen = open;

  function card() {
    var b = document.createElement('button');
    b.type = 'button'; b.setAttribute('data-ha-ce', '1'); b.className = 'qb-toggle home-card';
    b.style.cssText = 'display:block;width:100%;max-width:520px;text-align:left;margin:4px 0 8px;padding:10px 14px;border-radius:12px;border:1px solid var(--ds-teal,#0F766E);background:var(--accent-soft,#b3141f0f);color:inherit;font:inherit;cursor:pointer';
    var t = document.createElement('b'); t.textContent = 'Clinical examination'; t.style.cssText = 'display:block;color:var(--ds-teal,#0F766E);font-size:15px';
    var s = document.createElement('span'); s.textContent = '7 illustrated chapters with worked long cases and read-aloud: general examination, heart, chest, abdomen, nervous system, joints, blood, kidney and glands';
    s.style.cssText = 'display:block;font-size:12.5px;opacity:.85;margin-top:2px';
    b.appendChild(t); b.appendChild(s);
    b.onclick = open;
    return b;
  }
  function place() {
    var inp = document.querySelector('input[aria-label="Search lectures and guidelines"]');
    if (!inp || !inp.parentNode) return;
    var prev = inp.previousElementSibling;
    if (prev && prev.getAttribute && prev.getAttribute('data-ha-ce')) return;
    var stray = inp.parentNode.querySelector('[data-ha-ce]');
    if (stray) stray.remove();
    inp.parentNode.insertBefore(card(), inp);
  }
  var pending = false;
  function tick() { if (pending) return; pending = true; requestAnimationFrame(function () { pending = false; try { place(); } catch (e) {} }); }
  function start() { new MutationObserver(tick).observe(document.body, { childList: true, subtree: true }); tick(); }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
