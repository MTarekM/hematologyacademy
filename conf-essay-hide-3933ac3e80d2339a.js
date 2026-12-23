/* ha-conf-essay-hide v1 (z1060) - Conference Updates only.
   The essays panel add-on puts an "Essay questions" control on each abstract card, and its
   page scan can put another one near the top of the screen. On Conference Updates these led
   nowhere useful, and the per-disease essays now live in the Conference key updates panel.
   This hides those controls and any essay panel they open, inside the Conference Updates
   screen (.cf) only. It hides rather than removes, so the panel add-on does not keep
   re-adding them. Lecture, guideline and ASH-SAP pages are untouched. */
(function () {
  if (window.__haConfEssayHide) return;
  window.__haConfEssayHide = 1;
  try {
    var s = document.createElement('style');
    s.setAttribute('data-ha-conf-essay-hide', '1');
    s.textContent = '.cf [data-ha-abstract],.cf [data-ha-essay],.cf [data-ha-essay-panel]{display:none!important}';
    (document.head || document.documentElement).appendChild(s);
  } catch (e) {}
})();
