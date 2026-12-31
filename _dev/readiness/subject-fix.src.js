/* Hematology Academy: Step 1 subjects. Runs after the Step 1 bank and every batch added to it.
   1. Moves rows filed under the wrong subject (subject-fixes.json, from the subject checks of Dec 29-30 2026).
   2. Files every Step 1 row under its own subject in the First Aid layout the USMLE module groups by
      (faS section, faL section name, faC order, faH subject), so no row falls into "Other" and no subject
      or section is split in two. The subject is the row's own chapter. */
(function () {
  var F = __FIXES__;
  var GP = 'SECTION II \u00b7 High-Yield General Principles', OS = 'SECTION III \u00b7 High-Yield Organ Systems';
  var FA = {
    'Biochemistry, Metabolism and Nutrition': [1, GP, 1], 'Molecular Biology': [1, GP, 2], 'Genetics': [1, GP, 3],
    'Immunology': [1, GP, 4], 'Microbiology': [1, GP, 5], 'Pathology': [1, GP, 6], 'Pharmacology': [1, GP, 7],
    'Public Health Sciences': [1, GP, 8],
    'Cardiovascular': [2, OS, 7], 'Endocrine': [2, OS, 8], 'Gastrointestinal': [2, OS, 9], 'Hematology and Oncology': [2, OS, 10],
    'Musculoskeletal, Skin and Connective Tissue': [2, OS, 11], 'Neurology and Special Senses': [2, OS, 12], 'Psychiatry': [2, OS, 13],
    'Renal': [2, OS, 14], 'Reproductive': [2, OS, 15], 'Respiratory': [2, OS, 16], 'Multisystem processes and disorders': [2, OS, 20]
  };
  function run() {
    try {
      var u = window.__UGDATA; if (!Array.isArray(u)) return;
      var n = 0, m = 0;
      for (var i = 0; i < u.length; i++) {
        var r = u[i]; if (!r) continue;
        var to = F[r.id];
        if (to && r.chapter !== to) { r.chapter = to; r.ch = to; n++; }
        var f = FA[r.chapter];
        if (f && (r.faS !== f[0] || r.faL !== f[1] || r.faC !== f[2] || r.faH !== r.chapter)) { r.faS = f[0]; r.faL = f[1]; r.faC = f[2]; r.faH = r.chapter; m++; }
      }
      if (n || m) { try { window.__poolCache = null; } catch (e) {} }
      window.__haSubjectFix = n; window.__haSubjectFiled = (window.__haSubjectFiled || 0) + m;
    } catch (e) {}
  }
  run();
  // Rows a later batch adds are filed too.
  try { window.addEventListener('load', run); setTimeout(run, 4000); } catch (e) {}
})();
