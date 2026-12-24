/* ha-lecture-finder (z1074) - when a tab's topic says "The lecture for this topic has not been
   written yet", look the lecture up by its name first: in the app's own lecture catalogue
   (opened in place, as the app's own Lecture button does), then in the lectures the essays tab
   carries (shown in the card). The message stays only when no lecture of that name exists. */
(function () {
  if (window.__haLectureFinder) return;
  window.__haLectureFinder = 1;
  var MSG = 'The lecture for this topic has not been written yet.';
  var STOP = { the: 1, of: 1, and: 1, in: 1, a: 1, an: 1, for: 1, to: 1, with: 1, on: 1, at: 1, by: 1, its: 1 };

  function norm(t) {
    return String(t == null ? '' : t).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '')
      .replace(/&/g, ' and ').replace(/\([^)]*\)/g, ' ')
      .replace(/^\s*(lecture|chapter|ch|topic)\s*\d+\s*[:.\-]?\s*/, '')
      .replace(/[^a-z0-9]+/g, ' ').trim();
  }
  function toks(t) { return norm(t).split(' ').filter(function (w) { return w && !STOP[w]; }); }
  function catalogue() {
    try {
      var D = window.__D, L = D && D['data/lectures'] && D['data/lectures'].LECTURES;
      return Object.prototype.toString.call(L) === '[object Array]' ? L : [];
    } catch (e) { return []; }
  }
  /* Same name first; otherwise the one lecture whose words cover the topic's words
     (or the other way round) best, and only when no other lecture comes as close. */
  function findIn(list, label, titleOf) {
    var n = norm(label), lt = toks(label), best = null, bestS = 0, second = 0, i, t, tt, inter, s, j, set;
    if (!n || !lt.length) return null;
    for (i = 0; i < list.length; i++) {
      t = titleOf(list[i]);
      if (!t) continue;
      if (norm(t) === n) return list[i];
      tt = toks(t);
      if (!tt.length) continue;
      set = {}; for (j = 0; j < tt.length; j++) set[tt[j]] = 1;
      inter = 0; for (j = 0; j < lt.length; j++) if (set[lt[j]]) inter++;
      if (inter < Math.min(2, lt.length)) continue;
      s = inter / Math.max(lt.length, tt.length);
      if (inter === lt.length || inter === tt.length) s = Math.max(s, 0.8 + 0.2 * inter / Math.max(lt.length, tt.length));
      if (s > bestS) { second = bestS; bestS = s; best = list[i]; } else if (s > second) second = s;
    }
    return best && bestS >= 0.75 && bestS - second >= 0.1 ? best : null;
  }
  function findLecture(label) {
    return findIn(catalogue(), label, function (x) { return x && (x.title || x.name) ? String(x.title || x.name) : ''; });
  }
  /* The app opens a lecture when it hears ha-open-tab with a fresh home record naming it.
     The record the person had is put back straight after, so nothing else changes. */
  function openLecture(key) {
    var KEY = 'tabank.profiles.v1', raw, P, C, prev;
    try { raw = localStorage.getItem(KEY); P = JSON.parse(raw || 'null'); } catch (e) { return false; }
    C = P && P.profiles && P.cur != null ? P.profiles[P.cur] : null;
    if (!C) return false;
    prev = Object.prototype.hasOwnProperty.call(C, 'home') ? C.home : undefined;
    C.home = { view: 'lecture', lecture: { k: key, g: null }, at: Date.now() };
    try {
      localStorage.setItem(KEY, JSON.stringify(P));
      window.dispatchEvent(new CustomEvent('ha-open-tab'));
    } catch (e) {}
    try {
      var P2 = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (P2 && P2.profiles && P2.profiles[P2.cur]) {
        if (prev === undefined) delete P2.profiles[P2.cur].home; else P2.profiles[P2.cur].home = prev;
        localStorage.setItem(KEY, JSON.stringify(P2));
      } else if (raw != null) localStorage.setItem(KEY, raw);
    } catch (e) { try { if (raw != null) localStorage.setItem(KEY, raw); } catch (e2) {} }
    return true;
  }
  function placeholderEl() {
    var ps = document.querySelectorAll('p'), i;
    for (i = 0; i < ps.length; i++) if (ps[i].textContent === MSG && !ps[i].hasAttribute('data-ha-lf')) return ps[i];
    return null;
  }
  var DONE = null;
  function handle(ph) {
    if (!ph || DONE === ph) return;
    var label = ph && ph.label;
    if (!label) return;
    DONE = ph;
    var hit = findLecture(label);
    if (hit && hit.key && openLecture(hit.key)) return;
    showEssayLecture(label, 0);
  }
  function showEssayLecture(label, tries) {
    var f = window.__haLectureByTitle, p = placeholderEl(), L = null;
    if (!p) { if (tries < 20) setTimeout(function () { showEssayLecture(label, tries + 1); }, 150); return; }
    try { L = typeof f === 'function' ? f(label) : null; } catch (e) { L = null; }
    if (!L && typeof window.__haEssaysEndLoad === 'function' && tries < 1) {
      window.__haEssaysEndLoad().then(function () { showEssayLecture(label, tries + 1); }, function () {});
      return;
    }
    if (!L || !L.html) return;
    var box = document.createElement('div');
    box.setAttribute('data-ha-lf', '1');
    box.innerHTML = L.html;
    p.setAttribute('data-ha-lf', '1');
    p.style.display = 'none';
    p.parentNode.insertBefore(box, p.nextSibling);
  }
  /* The app sets window.__haLecPH = {label} on a topic with no lecture link, and
     {id, label} while a real lecture is open. Only the first kind is looked up. */
  var CUR;
  try {
    CUR = window.__haLecPH;
    Object.defineProperty(window, '__haLecPH', {
      configurable: true,
      get: function () { return CUR; },
      set: function (v) {
        CUR = v;
        if (v && typeof v === 'object' && !v.id && v.label) setTimeout(function () { if (CUR === v) handle(v); }, 0);
      }
    });
  } catch (e) {}
  /* Section buttons inside a lecture shown outside the essays tab scroll to their section. */
  document.addEventListener('click', function (ev) {
    var t = ev.target && ev.target.closest ? ev.target.closest('[data-ha-lf] [data-ha-ash-jump], [data-ha-essay-panel] [data-ha-ash-jump]') : null;
    if (!t) return;
    var root = t.closest('[data-ha-lf]') || t.closest('[data-ha-essay-panel]');
    var el = root && root.querySelector('#' + t.getAttribute('data-ha-ash-jump'));
    if (el) { ev.preventDefault(); try { el.scrollIntoView({ behavior: 'smooth', block: 'start' }); } catch (e) { el.scrollIntoView(); } }
  }, true);
  window.__haLectureFinderTest = { norm: norm, findIn: findIn, openLecture: openLecture };
})();
