/* Presence tracking for the Academy. Broadcasts only an opaque auth user id,
   the current page and a heartbeat. No email, name or role leaves the browser.
   Fails silently: if the session or the library is unavailable, nothing runs. */
(function () {
  var cfg = window.ACADEMY_ADMIN || {};
  if (!cfg.url || !cfg.anonKey) return;

  function userId() {
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i) || '';
        if (k.indexOf('sb-') === 0 && k.indexOf('-auth-token') > 0) {
          var raw = JSON.parse(localStorage.getItem(k));
          var s = raw && (raw.currentSession || raw);
          if (s && s.user && s.user.id) return s.user.id;
        }
      }
    } catch (e) {}
    return null;
  }

  var uid = userId();
  if (!uid) return;

  function pageName() {
    var p = location.pathname.split('/').pop() || 'index.html';
    var h = location.hash.replace(/^#\/?/, '');
    return h ? p + '#' + h : p;
  }

  import('https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm').then(function (mod) {
    var client = mod.createClient(cfg.url, cfg.anonKey, { auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false, storageKey: "ha-presence" } });
    var ch = client.channel('academy-presence', { config: { presence: { key: uid } } });
    var timer = null;
    function beat() {
      ch.track({ uid: uid, page: pageName(), last_seen: new Date().toISOString() });
    }
    ch.subscribe(function (status) {
      if (status === 'SUBSCRIBED') {
        beat();
        if (timer) clearInterval(timer);
        timer = setInterval(beat, 15000);
      }
    });
    window.addEventListener('hashchange', beat);
    window.addEventListener('popstate', beat);
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState === 'visible') beat();
    });
    window.addEventListener('beforeunload', function () { try { ch.untrack(); } catch (e) {} });
  }).catch(function () {});
})();
