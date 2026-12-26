/* Hematology Academy bank additions (MRCP + USMLE Step 1). Source: _dev/bank-add (rows/*.json).
   Served open until the target is reached; then sealed. Safe to run more than once. */
(function () {
  var D = window.__HA_BANKADD || /*DATA*/null;
  window.__HA_BANKADD = D;
  function push(target, rows) {
    if (!Array.isArray(target) || !Array.isArray(rows)) return 0;
    var seen = {}, n = 0;
    for (var i = 0; i < target.length; i++) { var r = target[i]; if (r && r.id) seen[r.id] = 1; }
    for (var j = 0; j < rows.length; j++) { var q = rows[j]; if (q && q.id && !seen[q.id]) { target.push(q); seen[q.id] = 1; n++; } }
    return n;
  }
  try {
    var n = push(window.__UGDATA, D && D.s1);
    if (n) { try { window.__poolCache = null; } catch (e) {} }
  } catch (e) {}
})();
