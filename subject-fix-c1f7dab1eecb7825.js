/* Hematology Academy: subject corrections for USMLE Step 1 rows filed under the wrong subject.
   Source: _dev/readiness (subject check of 29 Dec 2026). Runs after the Step 1 bank and its additions. */
(function () {
  var F = {"s1-car-1258": "Respiratory", "s1-car-1265": "Respiratory", "s1-car-1294": "Respiratory", "s1-car-1379": "Endocrine", "s1-endo-3001": "Endocrine", "s1-mt-4013": "Hematology and Oncology", "s1-mt-4014": "Hematology and Oncology", "s1-skin-035": "Hematology and Oncology"};
  try {
    var u = window.__UGDATA; if (!Array.isArray(u)) return;
    var n = 0;
    for (var i = 0; i < u.length; i++) {
      var r = u[i], to = r && F[r.id];
      if (to && r.chapter !== to) { r.chapter = to; r.ch = to; n++; }
    }
    if (n) { try { window.__poolCache = null; } catch (e) {} }
    window.__haSubjectFix = n;
  } catch (e) {}
})();
