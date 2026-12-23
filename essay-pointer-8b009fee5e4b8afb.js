/* ha-essay-pointer v1 (z1061): on a lecture page the "Essay questions" control no longer opens the questions at the
   top of the lecture. When the lecture's essay section has been placed at the end (section[data-ha-essays-end],
   from essays-end-*.js), the control only points there: its label reads "Essay questions (at the end)" and a press
   scrolls to that section. Any essay panel left open at the top of that lecture is removed.
   Pages with no end section (ASH-SAP chapters, a lecture whose set is missing) keep the old behaviour.
   Conference cards (.cf) are left alone. Touches no data and no other script's state. */
(function () {
  if (window.__haEssayPointer) return;
  window.__haEssayPointer = 1;
  var LABEL = 'Essay questions (at the end)';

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
      if (end) {
        if (b.getAttribute('data-ha-pointer') !== '1') {
          b.setAttribute('data-ha-pointer', '1');
          b.setAttribute('data-ha-pointer-label', b.textContent);
        }
        if (b.textContent !== LABEL) b.textContent = LABEL;
        b.title = 'Go to the essay questions at the end of this lecture';
      } else if (b.getAttribute('data-ha-pointer') === '1') {
        b.textContent = b.getAttribute('data-ha-pointer-label') || 'Essay questions';
        b.removeAttribute('data-ha-pointer'); b.removeAttribute('title');
      }
    }
    if (end) {
      var ps = document.querySelectorAll('[data-ha-essay-panel]');
      for (i = 0; i < ps.length; i++) {
        var p = ps[i];
        if (p.closest && p.closest('.cf')) continue;
        if (end.contains(p)) continue;
        if (p.parentNode) p.parentNode.removeChild(p);
      }
    }
  }
  document.addEventListener('click', function (ev) {
    var t = ev.target && ev.target.closest ? ev.target.closest('[data-ha-essay]') : null;
    if (!isLectureControl(t)) return;
    var end = endSection();
    if (!end) return;                       /* no section at the end: the old control still works */
    ev.preventDefault();
    ev.stopImmediatePropagation();
    tidy();
    try { end.scrollIntoView({ block: 'start', behavior: 'smooth' }); } catch (e) { end.scrollIntoView(); }
    end.style.transition = 'box-shadow .3s';
    end.style.boxShadow = '0 0 0 3px var(--ds-teal, #0f766e)';
    setTimeout(function () { end.style.boxShadow = ''; }, 1600);
  }, true);
  var pending = false;
  function schedule() { if (pending) return; pending = true; setTimeout(function () { pending = false; try { tidy(); } catch (e) {} }, 150); }
  function start() {
    try { new MutationObserver(schedule).observe(document.body, { childList: true, subtree: true }); } catch (e) {}
    schedule();
  }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
