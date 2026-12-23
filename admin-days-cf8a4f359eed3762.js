/* Admin: codes and grants can never give more than 10 years, and a code's Days and expiry date stay in step (z1069).
   A Days value in the millions made the database's redeem step fail with "timestamp out of range", so a code
   could not open the bank. Owner screen only; it changes what the boxes hold, nothing else. */
(function () {
  var MAXD = 3650, DAY = 86400000, BUSY = false;
  var setVal = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
  function put(el, v) {
    if (!el || el.value === String(v)) return;
    BUSY = true;
    try { setVal.call(el, String(v)); el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); }
    finally { BUSY = false; }
  }
  /* the other box is filled after the app has taken this keystroke, so neither change is lost */
  function later(el, v) { setTimeout(function () { put(el, v); }, 0); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function ymd(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function today0() { var d = new Date(); d.setHours(0, 0, 0, 0); return d; }
  function dateFromDays(n) { var d = today0(); d.setDate(d.getDate() + n); return ymd(d); }
  function daysFromDate(s) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(s || ''));
    if (!m) return null;
    var d = new Date(+m[1], +m[2] - 1, +m[3]);
    return Math.round((d - today0()) / DAY);
  }
  function note(el) {
    var box = el.parentNode;
    if (!box || box.querySelector('[data-ha-days-note]')) return;
    var p = document.createElement('span');
    p.setAttribute('data-ha-days-note', '');
    p.style.cssText = 'font-size:12px;opacity:.75;flex-basis:100%';
    p.textContent = 'Days and expiry date move together. Up to 3650 days (10 years).';
    box.appendChild(p);
  }
  function maxDate() { return dateFromDays(MAXD); }
  function sib(el, label) { var box = el.parentNode; return box ? box.querySelector('input[aria-label="' + label + '"]') : null; }
  function prep() {
    var i, els = document.querySelectorAll('input[aria-label="Days the code gives"],input[aria-label="Days of access"]');
    for (i = 0; i < els.length; i++) { els[i].max = String(MAXD); if (els[i].getAttribute('aria-label') === 'Days the code gives') note(els[i]); }
    els = document.querySelectorAll('input[aria-label="Code expiry date"],input[aria-label="New expiry date"]');
    for (i = 0; i < els.length; i++) els[i].max = maxDate();
  }
  document.addEventListener('input', function (e) {
    if (BUSY) return;
    var el = e.target, lab = el && el.getAttribute && el.getAttribute('aria-label');
    if (!lab) return;
    if (lab === 'Days the code gives' || lab === 'Days of access') {
      var n = parseInt(el.value, 10);
      if (!isNaN(n) && n > MAXD) { n = MAXD; put(el, n); }
      if (lab === 'Days the code gives' && !isNaN(n) && n >= 1) later(sib(el, 'Code expiry date'), dateFromDays(n));
    } else if (lab === 'Code expiry date' || lab === 'New expiry date') {
      var d = daysFromDate(el.value);
      if (d == null) return;
      if (d > MAXD) { d = MAXD; put(el, maxDate()); }
      if (lab === 'Code expiry date' && d >= 1) later(sib(el, 'Days the code gives'), d);
    }
  }, true);
  var q = false;
  function soon() { if (q) return; q = true; requestAnimationFrame(function () { q = false; prep(); }); }
  function start() { prep(); new MutationObserver(soon).observe(document.body, { childList: true, subtree: true }); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
