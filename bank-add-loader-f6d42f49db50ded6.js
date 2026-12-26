/* Adds the open MRCP additions to the members' MRCP bank wherever the app asks for "mrcp-items".
   The data file is fetched only when MRCP questions are first needed. Source: _dev/bank-add. */
(function () {
  var SRC = './bank-add-f03f7d6c46034eec.js';
  var p = null;
  function load() {
    if (window.__HA_BANKADD) return Promise.resolve(window.__HA_BANKADD);
    if (p) return p;
    p = new Promise(function (res) {
      var s = document.createElement('script');
      s.src = SRC; s.async = true;
      s.onload = function () { res(window.__HA_BANKADD || null); };
      s.onerror = function () { p = null; res(null); };
      document.head.appendChild(s);
    });
    return p;
  }
  function merge(base, add) {
    if (!Array.isArray(base) || !Array.isArray(add) || !add.length) return base;
    if (base.__haAdd) return base;
    var seen = {}, out = base.slice();
    for (var i = 0; i < base.length; i++) { var r = base[i]; if (r && r.id) seen[r.id] = 1; }
    for (var j = 0; j < add.length; j++) { var q = add[j]; if (q && q.id && !seen[q.id]) out.push(q); }
    try { Object.defineProperty(out, '__haAdd', { value: 1 }); } catch (e) {}
    return out;
  }
  function fixMemo() {
    try {
      var m = window.__bankMemo;
      if (m && Array.isArray(m.mrcp) && m.mrcp.length && !m.mrcp.__haAdd) {
        load().then(function (a) { if (a && a.mrcp && m.mrcp && !m.mrcp.__haAdd) m.mrcp = merge(m.mrcp, a.mrcp); });
      }
    } catch (e) {}
  }
  function wrap() {
    var g = window.__getConf;
    if (typeof g !== 'function') return false;
    if (g.__haAdd) return true;
    var w = function (k) {
      var r = g.apply(this, arguments);
      if (k !== 'mrcp-items' || !r || typeof r.then !== 'function') return r;
      return r.then(function (base) {
        return load().then(function (a) { return a && a.mrcp ? merge(base, a.mrcp) : base; }, function () { return base; });
      });
    };
    w.__haAdd = 1;
    window.__getConf = w;
    return true;
  }
  var n = 0;
  var iv = setInterval(function () {
    wrap(); fixMemo();
    if (++n > 1200) clearInterval(iv);
  }, 100);
  wrap();
})();
