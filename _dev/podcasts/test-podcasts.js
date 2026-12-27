/* ha-podcasts v1: a "Podcasts" main tab with an audio episode for each ASH-SAP chapter, and the episode on each lecture page.
   - Adds one nav pill, "Podcasts", after "Videos" (or "Conference Updates") in the main nav bar (re-added if React redraws it).
   - A press opens a full-screen Podcasts screen over the app with a search box and one card per episode.
   - The player keeps playing when the screen is closed; a small "Now playing" button then reopens it.
     Controls: play/pause, back 15 s, forward 30 s, speed (0.8x to 2x), a seek bar, and a list of the episode's
     sections that jump to their start.
   - Remembers on this device where each episode stopped, and which were finished, and resumes from there.
   - On a lecture page whose lecture id (window.__haLecPH.id, confirmed by the page's LECTURE heading) is an
     episode's key or alias, a "Listen to this chapter" strip goes under the lecture's title card.
   - Episodes play from the Hematology Academy YouTube channel through youtube-nocookie.com, in a small player in the
     corner of the screen (YouTube asks that its player stays visible). The data file gives each episode's YouTube id (yt).
     Controls talk to that player with postMessage; nothing is cached offline. Lock-screen controls are not available.
   - Content is read from one JSON file named in DATA_URL. While no episode has a file, the pill shows only to the
     owner (the nav bar has an Admin pill), with a "coming soon" screen.
   Touches no data, no other script's state and no React-managed element except adding its own pill. */
(function () {
  if (window.__haPodcasts) return;
  window.__haPodcasts = 1;

  var DATA_URL = '../../podcasts-data-870954451be7aee4.json';
  var LS = 'ha.pod.';
  var DATA = null, LOADING = null, LOADERR = '';
  var SCREEN = null, PILL = null, CHIP = null, AUDIO = null, CUR = null, PUSHED = false, Q = '', LASTSAVE = 0;
  var SPEEDS = [0.8, 1, 1.25, 1.5, 1.75, 2];
  var RETRY = 0, LASTT = 0, PAUSEDBYUSER = true;

  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]; }); }
  function dur(s) { s = Math.max(0, Math.round(+s || 0)); var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ':' + (m < 10 ? '0' : '') : '') + m + ':' + (x < 10 ? '0' : '') + x; }
  function lsGet(k) { try { return localStorage.getItem(LS + k); } catch (e) { return null; } }
  function lsSet(k, v) { try { if (v == null) localStorage.removeItem(LS + k); else localStorage.setItem(LS + k, String(v)); } catch (e) {} }
  function done(k) { return lsGet('d.' + k) === '1'; }
  function pos(k) { var p = +(lsGet('p.' + k) || 0); return p > 5 ? Math.floor(p) : 0; }
  function speed() { var s = +(lsGet('speed') || 1); return SPEEDS.indexOf(s) >= 0 ? s : 1; }

  function load() {
    if (DATA || LOADING) return LOADING;
    LOADING = fetch(DATA_URL, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (j) { DATA = j; LOADERR = ''; tidyPill(); try { tidyLecture(); } catch (x) {} if (SCREEN) render(); })
      .catch(function (e) { LOADERR = 'The podcast list could not be loaded right now. Check your connection and open Podcasts again.'; LOADING = null; try { console.warn('[podcasts]', e); } catch (x) {} if (SCREEN) render(); });
    return LOADING;
  }
  function src(ep) { var y = String(ep.yt || ''); return /^[A-Za-z0-9_-]{11}$/.test(y) ? y : ''; }
  function episodes() {
    var out = [], es = (DATA && DATA.episodes) || [];
    for (var i = 0; i < es.length; i++) if (es[i] && src(es[i])) out.push(es[i]);
    return out;
  }
  function find(k) { var es = episodes(); for (var i = 0; i < es.length; i++) if (es[i].key === k) return es[i]; return null; }
  function isOwner(grid) { var bs = grid.querySelectorAll('button.nav-pill'); for (var i = 0; i < bs.length; i++) if (bs[i].textContent === 'Admin') return true; return false; }

  /* ---- the nav pill ---- */
  function tidyPill() {
    var grid = document.querySelector('nav.nav-bar .nav-grid');
    if (!grid) return;
    var show = episodes().length > 0 || (DATA && isOwner(grid));
    var have = grid.querySelector('button[data-ha-podcasts]');
    if (!show) { if (have && have.parentNode) have.parentNode.removeChild(have); return; }
    if (have) { PILL = have; return; }
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'nav-pill' + (SCREEN && SCREEN.style.display !== 'none' ? ' on' : ''); b.textContent = 'Podcasts';
    b.setAttribute('data-ha-podcasts', '1');
    b.addEventListener('click', function () { openScreen(); });
    var after = grid.querySelector('button[data-ha-videos]'), bs = grid.querySelectorAll('button.nav-pill');
    if (!after) for (var i = 0; i < bs.length; i++) if (bs[i].textContent === 'Conference Updates') after = bs[i];
    if (after && after.parentNode === grid) grid.insertBefore(b, after.nextSibling); else grid.appendChild(b);
    PILL = b;
  }

  /* ---- the player: a YouTube embed kept outside the screen, wrapped so it behaves like an audio element ---- */
  function audio() {
    if (AUDIO) return AUDIO;
    var box = document.createElement('div'), fr = null, ready = false, H = {}, vid = '', want = false, lastInfo = 0;
    box.setAttribute('data-ha-podcasts-player', '1');
    box.style.cssText = 'position:fixed;right:10px;bottom:calc(66px + env(safe-area-inset-bottom,0px));width:min(320px,62vw);aspect-ratio:16/9;z-index:99999;border-radius:10px;overflow:hidden;box-shadow:0 6px 20px rgba(0,0,0,.3);background:#000;display:none';
    document.body.appendChild(box);
    var A = { paused: true, duration: 0, _t: 0, _r: 1,
      addEventListener: function (n, f) { (H[n] = H[n] || []).push(f); },
      removeEventListener: function (n, f) { var a = H[n] || []; var i = a.indexOf(f); if (i >= 0) a.splice(i, 1); },
      play: function () { want = true; if (ready) cmd('playVideo'); box.style.display = 'block'; return null; },
      pause: function () { want = false; if (ready) cmd('pauseVideo'); return null; },
      hide: function () { box.style.display = 'none'; }
    };
    function fire(n) { (H[n] || []).slice().forEach(function (f) { try { f(); } catch (e) {} }); }
    function cmd(f, args) { try { fr.contentWindow.postMessage(JSON.stringify({ event: 'command', func: f, args: args || [] }), '*'); } catch (e) {} }
    Object.defineProperty(A, 'currentTime', { get: function () { return A._t; }, set: function (v) { v = Math.max(0, +v || 0); A._t = v; if (ready) cmd('seekTo', [v, true]); else A._start = v; } });
    Object.defineProperty(A, 'playbackRate', { get: function () { return A._r; }, set: function (v) { A._r = +v || 1; if (ready) cmd('setPlaybackRate', [A._r]); } });
    Object.defineProperty(A, 'src', { get: function () { return vid; }, set: function (v) {
      vid = String(v || ''); ready = false; A.paused = true; A._t = 0; A.duration = 0; A._start = 0;
      box.innerHTML = '';
      if (!vid) { box.style.display = 'none'; return; }
      setTimeout(function () {
        var st = Math.floor(A._start || 0);
        fr = document.createElement('iframe');
        fr.title = 'Podcast player';
        fr.allow = 'autoplay; encrypted-media; picture-in-picture';
        fr.setAttribute('referrerpolicy', 'strict-origin-when-cross-origin');
        fr.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;border:0';
        fr.src = 'https://www.youtube-nocookie.com/embed/' + vid + '?enablejsapi=1&playsinline=1&rel=0&modestbranding=1' + (want ? '&autoplay=1' : '') + (st ? '&start=' + st : '') + '&origin=' + encodeURIComponent(location.origin);
        fr.addEventListener('load', function () { var n = 0; (function ping() { if (ready || !fr.isConnected || n++ > 12) return; try { fr.contentWindow.postMessage(JSON.stringify({ event: 'listening', id: 'ha-podcasts', channel: 'widget' }), '*'); } catch (e) {} setTimeout(ping, 600); })(); });
        box.appendChild(fr); box.style.display = 'block';
      }, 0);
    } });
    window.addEventListener('message', function (e) {
      if (!fr || e.source !== fr.contentWindow || !/^https:\/\/www\.youtube(-nocookie)?\.com$/.test(e.origin)) return;
      var d = e.data; if (typeof d === 'string') { try { d = JSON.parse(d); } catch (x) { return; } }
      if (!d) return;
      if (d.event === 'onError') { var m = SCREEN && SCREEN.querySelector('[data-p="err"]'); if (m) m.textContent = 'This episode could not be played right now. Check your connection and press play again.'; return; }
      if (d.event === 'onReady' || d.event === 'initialDelivery') { if (!ready) { ready = true; if (A._r !== 1) cmd('setPlaybackRate', [A._r]); if (A._start && Math.abs(A._start - A._t) > 3) cmd('seekTo', [A._start, true]); if (want) cmd('playVideo'); } }
      var info = d.info; if (!info || typeof info !== 'object') return;
      if (!ready) ready = true;
      if (typeof info.duration === 'number' && info.duration > 0 && info.duration !== A.duration) { A.duration = info.duration; fire('loadedmetadata'); }
      if (typeof info.currentTime === 'number') { A._t = info.currentTime; fire('timeupdate'); }
      if (typeof info.playbackRate === 'number' && info.playbackRate > 0 && info.playbackRate !== A._r && Date.now() - lastInfo > 1500) { A._r = info.playbackRate; }
      if (typeof info.playerState === 'number') {
        var ps = info.playerState;
        if (ps === 1 && A.paused) { A.paused = false; fire('play'); }
        else if (ps === 2 && !A.paused) { A.paused = true; fire('pause'); }
        else if (ps === 0) { A.paused = true; want = false; fire('ended'); }
      }
    });
    AUDIO = A;
    A.addEventListener('timeupdate', onTime);
    A.addEventListener('play', function () { PAUSEDBYUSER = false; paint(); chip(); });
    A.addEventListener('pause', function () { save(true); paint(); chip(); });
    A.addEventListener('loadedmetadata', paint);
    A.addEventListener('ended', function () { if (CUR) { lsSet('d.' + CUR.key, '1'); lsSet('p.' + CUR.key, null); } paint(); chip(); if (SCREEN) renderList(); });
    return A;
  }
  function save(force) {
    if (!CUR || !AUDIO) return;
    var now = Date.now();
    if (!force && now - LASTSAVE < 5000) return;
    LASTSAVE = now;
    var t = AUDIO.currentTime || 0, d = AUDIO.duration || CUR.sec || 0;
    if (d && t > d - 20) { lsSet('d.' + CUR.key, '1'); lsSet('p.' + CUR.key, null); }
    else if (t > 5) lsSet('p.' + CUR.key, Math.floor(t));
  }
  function onTime() { if (AUDIO && AUDIO.currentTime > 0) LASTT = AUDIO.currentTime; save(false); paintTime(); }
  function play(k, at) {
    var ep = find(k); if (!ep) return;
    var a = audio();
    if (!CUR || CUR.key !== ep.key) {
      save(true);
      CUR = ep; lsSet('last', ep.key); LASTT = at != null ? at : pos(ep.key);
      var start = at != null ? at : pos(ep.key);
      a.play();
      a.src = src(ep);
      a._start = start || 0;
      a.playbackRate = speed();
    } else if (at != null) { try { a.currentTime = at; } catch (e) {} }
    a.play();
    if (SCREEN && SCREEN.style.display !== 'none') { renderPlayer(); renderList(); }
  }
  function toggle() { if (!AUDIO || !CUR) return; if (AUDIO.paused) AUDIO.play(); else { PAUSEDBYUSER = true; AUDIO.pause(); } }
  function skip(s) { if (!AUDIO || !CUR) return; try { AUDIO.currentTime = Math.max(0, Math.min((AUDIO.duration || 1e9) - 1, AUDIO.currentTime + s)); } catch (e) {} }
  function media(ep) {
    var ms = navigator.mediaSession; if (!ms) return;
    try {
      ms.metadata = new MediaMetadata({ title: ep.title, artist: 'Hematology Academy', album: ep.book || 'Podcasts' });
      ms.setActionHandler('play', function () { toggle(); });
      ms.setActionHandler('pause', function () { toggle(); });
      ms.setActionHandler('seekbackward', function () { skip(-15); });
      ms.setActionHandler('seekforward', function () { skip(30); });
    } catch (e) {}
  }

  /* ---- the "Now playing" chip, shown while the screen is closed ---- */
  function chip() {
    var show = CUR && AUDIO && !(SCREEN && SCREEN.style.display !== 'none') && (!AUDIO.paused || AUDIO.currentTime > 0);
    if (!show) { if (CHIP) CHIP.style.display = 'none'; return; }
    if (!CHIP) {
      CHIP = document.createElement('div');
      CHIP.setAttribute('data-ha-podcasts-chip', '1');
      CHIP.style.cssText = 'position:fixed;left:50%;transform:translateX(-50%);bottom:calc(14px + env(safe-area-inset-bottom,0px));z-index:99997;display:flex;gap:6px;align-items:center;background:var(--ds-teal,#b3141f);color:#fff;border-radius:999px;padding:6px 8px 6px 14px;box-shadow:0 6px 20px rgba(0,0,0,.25);max-width:92vw;font:inherit;font-size:14px';
      CHIP.addEventListener('click', function (e) {
        var t = e.target && e.target.closest ? e.target.closest('[data-c]') : null;
        if (t && t.getAttribute('data-c') === 'pp') { toggle(); return; }
        if (t && t.getAttribute('data-c') === 'x') { if (AUDIO) { AUDIO.pause(); AUDIO.hide(); } CHIP.style.display = 'none'; return; }
        openScreen();
      });
      document.body.appendChild(CHIP);
    }
    CHIP.innerHTML = '<span style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:52vw;cursor:pointer">' + (AUDIO.paused ? 'Paused: ' : 'Now playing: ') + esc(CUR.title) + '</span>' +
      '<button type="button" data-c="pp" aria-label="' + (AUDIO.paused ? 'Play' : 'Pause') + '" style="border:0;border-radius:999px;background:#fff;color:var(--ds-teal,#b3141f);font:inherit;font-weight:700;padding:5px 12px;cursor:pointer">' + (AUDIO.paused ? 'Play' : 'Pause') + '</button>' +
      '<button type="button" data-c="x" aria-label="Hide" style="border:0;background:none;color:#fff;font:inherit;font-size:18px;padding:0 6px;cursor:pointer">×</button>';
    CHIP.style.display = 'flex';
  }

  /* ---- the screen ---- */
  function openScreen(playKey) {
    if (!SCREEN) {
      SCREEN = document.createElement('div');
      SCREEN.id = 'ha-podcasts'; SCREEN.setAttribute('role', 'dialog'); SCREEN.setAttribute('aria-label', 'Podcasts');
      SCREEN.style.cssText = 'position:fixed;inset:0;z-index:99998;background:var(--surface,#fff);overflow-y:auto;-webkit-overflow-scrolling:touch';
      SCREEN.addEventListener('click', onClick);
      SCREEN.addEventListener('input', function (e) {
        var v = e.target && e.target.getAttribute('data-p');
        if (v === 'q') { Q = e.target.value; renderList(); }
        if (v === 'seek' && AUDIO) { try { AUDIO.currentTime = +e.target.value; } catch (x) {} }
      });
      document.body.appendChild(SCREEN);
    }
    SCREEN.style.display = 'block';
    try { document.documentElement.style.overflow = 'hidden'; } catch (e) {}
    if (PILL) { PILL.classList.add('on'); PILL.setAttribute('aria-current', 'page'); }
    if (!PUSHED) { try { history.pushState({ haPodcasts: 1 }, ''); PUSHED = true; } catch (e) {} }
    chip(); render(); load();
    if (playKey) { var go = function () { play(playKey); }; if (DATA) go(); else if (LOADING) LOADING.then(go); }
  }
  function closeScreen(fromPop) {
    if (!SCREEN) return;
    save(true);
    SCREEN.style.display = 'none';
    try { document.documentElement.style.overflow = ''; } catch (e) {}
    if (PILL) { PILL.classList.remove('on'); PILL.removeAttribute('aria-current'); }
    if (PUSHED) { PUSHED = false; if (!fromPop) { try { if (history.state && history.state.haPodcasts) history.back(); } catch (e) {} } }
    chip();
  }
  window.addEventListener('popstate', function () { if (SCREEN && SCREEN.style.display !== 'none') closeScreen(true); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && SCREEN && SCREEN.style.display !== 'none') closeScreen(false); });
  window.addEventListener('pagehide', function () { save(true); });

  var CSS = '#ha-podcasts{color:var(--ds-ink,#1b2430);font:inherit}' +
    '#ha-podcasts .hp-wrap{max-width:900px;margin:0 auto;padding:12px 16px 48px}' +
    '#ha-podcasts .hp-top{display:flex;align-items:center;gap:10px;position:sticky;top:0;background:var(--surface,#fff);padding:6px 0 8px;z-index:2}' +
    '#ha-podcasts h2{margin:6px 0;flex:1}' +
    '.hp-btn{padding:8px 14px;border-radius:10px;border:1px solid var(--ds-hairline,#d9dde3);background:var(--surface,#fff);color:var(--ds-teal,#b3141f);font:inherit;font-weight:600;cursor:pointer}' +
    '.hp-btn.pri{background:var(--ds-teal,#b3141f);color:#fff;border-color:var(--ds-teal,#b3141f)}' +
    '#ha-podcasts .hp-note{color:var(--ds-ink-2,#5b6470);margin:2px 0 12px;font-size:14px}' +
    '#ha-podcasts .hp-player{border:1px solid var(--ds-hairline,#d9dde3);border-radius:14px;padding:14px;margin:0 0 16px;background:var(--accent-soft,rgba(179,20,31,.05))}' +
    '#ha-podcasts .hp-ptitle{font-weight:700;font-size:17px;margin:0 0 2px}' +
    '#ha-podcasts .hp-pbook{color:var(--ds-ink-2,#5b6470);font-size:13px;margin:0 0 10px}' +
    '#ha-podcasts .hp-ctl{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:8px 0}' +
    '#ha-podcasts .hp-ctl .pp{min-width:84px}' +
    '#ha-podcasts input[type=range]{width:100%;accent-color:var(--ds-teal,#b3141f)}' +
    '#ha-podcasts .hp-time{display:flex;justify-content:space-between;font-size:12px;color:var(--ds-ink-2,#5b6470)}' +
    '#ha-podcasts .hp-secs{margin:10px 0 0;padding:0;list-style:none;max-height:260px;overflow-y:auto;border-top:1px solid var(--ds-hairline,#d9dde3)}' +
    '#ha-podcasts .hp-secs button{display:flex;width:100%;gap:10px;text-align:left;padding:8px 4px;border:0;border-bottom:1px solid var(--ds-hairline,#eef0f3);background:none;font:inherit;color:inherit;cursor:pointer}' +
    '#ha-podcasts .hp-secs button.on{color:var(--ds-teal,#b3141f);font-weight:700}' +
    '#ha-podcasts .hp-secs small{color:var(--ds-ink-2,#5b6470);min-width:48px}' +
    '#ha-podcasts .hp-q{width:100%;box-sizing:border-box;padding:10px 12px;border-radius:10px;border:1px solid var(--ds-hairline,#d9dde3);font:inherit;margin:0 0 14px;background:var(--surface,#fff);color:inherit}' +
    '.hp-card{display:flex;width:100%;gap:12px;align-items:center;text-align:left;padding:12px 14px;margin:0 0 10px;border:1px solid var(--ds-hairline,#d9dde3);border-radius:12px;background:var(--surface,#fff);color:inherit;font:inherit;cursor:pointer}' +
    '.hp-card.cur{outline:3px solid var(--ds-teal,#b3141f)}' +
    '.hp-ic{flex:0 0 44px;height:44px;border-radius:12px;background:var(--ds-teal,#b3141f);color:#fff;display:flex;align-items:center;justify-content:center;font-size:18px}' +
    '.hp-ct{flex:1;min-width:0}.hp-ct b{display:block}.hp-ct small{display:block;color:var(--ds-ink-2,#5b6470);font-size:13px}' +
    '.hp-tag{font-size:12px;font-weight:700;color:var(--ds-teal,#b3141f)}';

  function render() {
    if (!document.getElementById('ha-podcasts-css')) { var st = document.createElement('style'); st.id = 'ha-podcasts-css'; st.textContent = CSS; document.head.appendChild(st); }
    SCREEN.innerHTML = '<div class="hp-wrap"><div class="hp-top"><h2>Podcasts</h2><button type="button" class="hp-btn" data-p="close">Close</button></div>' +
      '<p class="hp-note">Audio episodes for each ASH-SAP chapter: a conversation between two Academy voices, from the basics to the bedside, with a recap at the end. Episodes play from our YouTube channel in the small player at the corner, and keep playing when you close this screen (on a phone, keep the screen on).</p>' +
      '<div data-p="player"></div><div data-p="list"></div></div>';
    renderPlayer(); renderList();
  }
  function renderPlayer() {
    var box = SCREEN && SCREEN.querySelector('[data-p="player"]'); if (!box) return;
    if (!CUR) { box.innerHTML = ''; return; }
    var a = audio(), secs = CUR.chapters || [];
    box.innerHTML = '<div class="hp-player"><div class="hp-ptitle">' + esc(CUR.title) + '</div><div class="hp-pbook">' + esc(CUR.book || '') + '</div>' +
      '<input type="range" min="0" step="1" value="0" data-p="seek" aria-label="Position in episode"><div class="hp-time"><span data-p="t">0:00</span><span data-p="d">' + dur(CUR.sec) + '</span></div>' +
      '<div class="hp-ctl"><button type="button" class="hp-btn" data-p="back" aria-label="Back 15 seconds">−15 s</button>' +
      '<button type="button" class="hp-btn pri pp" data-p="pp">' + (a.paused ? 'Play' : 'Pause') + '</button>' +
      '<button type="button" class="hp-btn" data-p="fwd" aria-label="Forward 30 seconds">+30 s</button>' +
      '<button type="button" class="hp-btn" data-p="speed" aria-label="Playback speed">' + speed() + '×</button></div>' +
      '<div data-p="err" class="hp-note" style="margin:0"></div>' +
      (secs.length ? '<ul class="hp-secs">' + secs.map(function (s, i) { return '<li><button type="button" data-p="sec" data-t="' + (+s.t || 0) + '" data-i="' + i + '"><small>' + dur(s.t) + '</small><span>' + esc(s.title) + '</span></button></li>'; }).join('') + '</ul>' : '') + '</div>';
    paintTime();
  }
  function paint() {
    if (!SCREEN || !CUR) return;
    var b = SCREEN.querySelector('[data-p="pp"]'); if (b && AUDIO) b.textContent = AUDIO.paused ? 'Play' : 'Pause';
    paintTime();
  }
  function paintTime() {
    if (!SCREEN || !CUR || !AUDIO || SCREEN.style.display === 'none') return;
    var t = AUDIO.currentTime || 0, d = AUDIO.duration || CUR.sec || 0;
    var r = SCREEN.querySelector('[data-p="seek"]'); if (r) { r.max = Math.floor(d); if (document.activeElement !== r) r.value = Math.floor(t); }
    var te = SCREEN.querySelector('[data-p="t"]'); if (te) te.textContent = dur(t);
    var de = SCREEN.querySelector('[data-p="d"]'); if (de) de.textContent = dur(d);
    var bs = SCREEN.querySelectorAll('[data-p="sec"]'), on = -1;
    for (var i = 0; i < bs.length; i++) if (+bs[i].getAttribute('data-t') <= t + 0.5) on = i;
    for (i = 0; i < bs.length; i++) bs[i].classList.toggle('on', i === on);
  }
  function renderList() {
    var box = SCREEN && SCREEN.querySelector('[data-p="list"]'); if (!box) return;
    if (!DATA) { box.innerHTML = '<p class="hp-note">' + esc(LOADERR || 'Loading the episodes…') + '</p>'; return; }
    var es = episodes();
    if (!es.length) { box.innerHTML = '<p class="hp-note">The first episodes are coming soon.</p>'; return; }
    var q = Q.trim().toLowerCase();
    var vis = es.filter(function (e) { return !q || ((e.book || '') + ' ' + e.title + ' ' + (e.summary || '')).toLowerCase().indexOf(q) >= 0; });
    box.innerHTML = '<input type="search" class="hp-q" data-p="q" placeholder="Search episodes" value="' + esc(Q) + '" aria-label="Search episodes">' +
      (vis.length ? vis.map(card).join('') : '<p class="hp-note">No episode matches that search.</p>');
    var qi = box.querySelector('[data-p="q"]'); if (qi && q) { try { qi.focus(); qi.setSelectionRange(qi.value.length, qi.value.length); } catch (e) {} }
  }
  function card(e) {
    var d = done(e.key), p = pos(e.key), cur = CUR && CUR.key === e.key;
    var sub = (e.book ? esc(e.book) + ' · ' : '') + dur(e.sec) + (d ? ' · Finished' : p ? ' · Resume at ' + dur(p) : '');
    return '<button type="button" class="hp-card' + (cur ? ' cur' : '') + '" data-p="play" data-k="' + esc(e.key) + '" aria-label="Play ' + esc(e.title) + '">' +
      '<span class="hp-ic" aria-hidden="true">' + (cur && AUDIO && !AUDIO.paused ? '❚❚' : '▶') + '</span>' +
      '<span class="hp-ct"><b>' + esc(e.title) + '</b><small>' + sub + '</small>' + (e.summary ? '<small>' + esc(e.summary) + '</small>' : '') + '</span></button>';
  }
  function onClick(e) {
    var t = e.target && e.target.closest ? e.target.closest('[data-p]') : null;
    if (!t) return;
    var v = t.getAttribute('data-p');
    if (v === 'close') closeScreen(false);
    else if (v === 'play') { var k = t.getAttribute('data-k'); if (CUR && CUR.key === k) toggle(); else play(k); renderList(); try { SCREEN.scrollTo({ top: 0, behavior: 'smooth' }); } catch (x) {} }
    else if (v === 'pp') toggle();
    else if (v === 'back') skip(-15);
    else if (v === 'fwd') skip(30);
    else if (v === 'speed') { var i = SPEEDS.indexOf(speed()); var s = SPEEDS[(i + 1) % SPEEDS.length]; lsSet('speed', s); if (AUDIO) AUDIO.playbackRate = s; t.textContent = s + '×'; }
    else if (v === 'sec' && CUR) play(CUR.key, +t.getAttribute('data-t'));
  }

  /* ---- the strip on a lecture page ---- */
  function canon(k) { return String(k || '').toLowerCase().trim().replace(/^data\//, '').replace(/^(sap\d+)-0+(\d)/, '$1-$2'); }
  function episodeForLecture() {
    var P = window.__haLecPH;
    if (!P || typeof P !== 'object' || typeof P.id !== 'string' || !P.id) return null;
    var id = canon(P.id), es = episodes();
    for (var i = 0; i < es.length; i++) {
      var ks = [es[i].key].concat(es[i].aliases || []);
      for (var j = 0; j < ks.length; j++) if (canon(ks[j]) === id) return es[i];
    }
    return null;
  }
  function lectureHeadCard(label) {
    function nt(x) { return String(x || '').replace(/[*_`#]/g, '').replace(/\s+/g, ' ').trim().toLowerCase(); }
    var want = nt(label);
    if (!want) return null;
    var hs = document.querySelectorAll('.qb-card > h2');
    for (var i = 0; i < hs.length; i++) {
      var h = hs[i], c = h.parentNode, k = h.previousElementSibling;
      if (nt(h.textContent) !== want) continue;
      if (!k || String(k.textContent || '').trim() !== 'LECTURE') continue;
      if (SCREEN && SCREEN.contains(c)) continue;
      return c;
    }
    return null;
  }
  function tidyLecture() {
    var old = document.querySelectorAll('[data-ha-podcasts-lec]'), ep = DATA ? episodeForLecture() : null, head = ep ? lectureHeadCard((window.__haLecPH || {}).label) : null, i;
    for (i = 0; i < old.length; i++) {
      var keep = head && old[i].getAttribute('data-ha-podcasts-lec') === ep.key && (old[i].previousElementSibling === head || (old[i].previousElementSibling && old[i].previousElementSibling.getAttribute('data-ha-videos-lec') && old[i].previousElementSibling.previousElementSibling === head));
      if (!keep && old[i].parentNode) old[i].parentNode.removeChild(old[i]);
    }
    if (!head || !head.parentNode || document.querySelector('[data-ha-podcasts-lec]')) return;
    if (!document.getElementById('ha-podcasts-css')) { var st = document.createElement('style'); st.id = 'ha-podcasts-css'; st.textContent = CSS; document.head.appendChild(st); }
    var sec = document.createElement('section');
    sec.className = 'qb-card'; sec.setAttribute('data-ha-podcasts-lec', ep.key);
    sec.style.cssText = 'padding:14px 16px;margin:0 0 14px';
    sec.innerHTML = '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:0 0 10px"><h3 style="margin:0;font-size:17px;flex:1">Listen to this chapter</h3>' +
      '<button type="button" class="hp-btn" data-l="all">All podcasts</button></div>' + card(ep).replace('data-p="play"', 'data-l="play"');
    sec.addEventListener('click', function (e) {
      var t = e.target && e.target.closest ? e.target.closest('[data-l]') : null;
      if (!t) return;
      if (t.getAttribute('data-l') === 'all') openScreen(); else openScreen(ep.key);
    });
    var after = head.nextElementSibling && head.nextElementSibling.getAttribute('data-ha-videos-lec') ? head.nextElementSibling : head;
    after.parentNode.insertBefore(sec, after.nextSibling);
  }

  /* ---- keep the pill in the nav bar ---- */
  var pending = false;
  function schedule() { if (pending) return; pending = true; setTimeout(function () { pending = false; try { if (document.querySelector('nav.nav-bar .nav-grid') || (window.__haLecPH && window.__haLecPH.id)) { if (!DATA && !LOADING) load(); tidyPill(); tidyLecture(); } } catch (e) {} }, 250); }
  function start() {
    try { new MutationObserver(schedule).observe(document.body, { childList: true, subtree: true }); } catch (e) {}
    schedule();
  }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
