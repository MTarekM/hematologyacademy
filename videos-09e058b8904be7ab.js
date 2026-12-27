/* ha-videos v3 (z1104): every ASH-SAP chapter's videos, played from the app's own files (video-files branch via jsDelivr); YouTube ids still work.
   v2 (z1079): a "Videos" main tab for the rapid-review video lectures, and the videos on each lecture page.
   - Adds one nav pill, "Videos", after "Conference Updates" in the main nav bar (re-added if React redraws the bar).
   - A press opens a full-screen Videos screen over the app (like the Morphology AI reporter) with two sections,
     "Video lectures" (each chapter's parts and full lecture) and "Shorts". Pressing a video starts it at once.
   - On a lecture page whose lecture id (window.__haLecPH.id, confirmed by the page's own LECTURE heading) is a
     chapter's key or alias, a "Watch this chapter" strip goes under the lecture's title card; a press plays there.
   - Videos are unlisted YouTube videos, played through youtube-nocookie.com. Thumbnails come from i.ytimg.com,
     the connections are warmed when the screen opens, and the player loads with autoplay on the press itself.
   - Remembers on this device which videos were watched and where each one stopped, and resumes from there.
   - Content is read from one JSON file named in DATA_URL. A video with an empty id is not shown. While no video
     has an id, the pill shows only to the owner (the nav bar has an Admin pill), with a "coming soon" screen.
   Touches no data, no other script's state and no React-managed element except adding its own pill. */
(function () {
  if (window.__haVideos) return;
  window.__haVideos = 1;

  var DATA_URL = './videos-data-caafa6aea27fbeaa.json';
  var EMBED = 'https://www.youtube-nocookie.com/embed/';
  var LS = 'ha.vid.';
  var DATA = null, LOADING = null, LOADERR = '';
  var SCREEN = null, PILL = null, CUR = null, LASTSAVE = 0, PUSHED = false, Q = '';
  var VIEW = 'lec';
  try { VIEW = localStorage.getItem('ha.vid.view') === 'short' ? 'short' : 'lec'; } catch (e) {}
  var OPEN = {};
  try { OPEN = JSON.parse(localStorage.getItem(LS + 'open') || '{}') || {}; } catch (e) { OPEN = {}; }

  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]; }); }
  function okId(id) { return /^[A-Za-z0-9_-]{11}$/.test(String(id || '')); }
  function okSrc(u) { return /^[A-Za-z0-9_\/.-]+\.mp4$/i.test(String(u || '')) && String(u).indexOf('..') < 0; }
  function base() { var b = String((DATA && DATA.base) || ''); return /^https:\/\/cdn\.jsdelivr\.net\/gh\/MTarekM\/hematologyacademy@[0-9a-f]{40}\/$/.test(b) ? b : './'; }
  function thumb(v) { return v.src ? (v.poster && okSrc(String(v.poster).replace(/\.jpg$/i, '.mp4')) ? base() + v.poster : '') : 'https://i.ytimg.com/vi/' + v.id + '/' + (v.kind === 'short' ? 'hqdefault' : 'mqdefault') + '.jpg'; }
  function thImg(v) { var t = thumb(v); return t ? '<img src="' + esc(t) + '" alt="" loading="lazy" decoding="async">' : ''; }
  function dur(s) { s = Math.round(+s || 0); var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ':' + (m < 10 ? '0' : '') : '') + m + ':' + (x < 10 ? '0' : '') + x; }
  function lsGet(k) { try { return localStorage.getItem(LS + k); } catch (e) { return null; } }
  function lsSet(k, v) { try { if (v == null) localStorage.removeItem(LS + k); else localStorage.setItem(LS + k, String(v)); } catch (e) {} }
  function watched(id) { return lsGet('w.' + id) === '1'; }
  function pos(id) { var p = +(lsGet('p.' + id) || 0); return p > 5 ? Math.floor(p) : 0; }

  function load() {
    if (DATA || LOADING) return LOADING;
    LOADING = fetch(DATA_URL, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (j) { DATA = j; LOADERR = ''; tidyPill(); try { tidyLecture(); } catch (x) {} if (SCREEN) render(); })
      .catch(function (e) { LOADERR = 'The video list could not be loaded right now. Check your connection and open Videos again.'; LOADING = null; try { console.warn('[videos]', e); } catch (x) {} if (SCREEN) render(); });
    return LOADING;
  }
  function chapters() {
    var out = [], cs = (DATA && DATA.chapters) || [];
    for (var i = 0; i < cs.length; i++) {
      var c = cs[i], vs = [];
      for (var j = 0; j < (c.videos || []).length; j++) { var x = c.videos[j]; if (okId(x.id)) x._u = x.id; else if (okSrc(x.src)) x._u = c.key + '/' + String(x.src).replace(/^.*\//, '').replace(/\.mp4$/i, ''); else continue; vs.push(x); }
      if (vs.length) out.push({ key: c.key, aliases: c.aliases || [], book: c.book || '', title: c.title || '', videos: vs });
    }
    return out;
  }
  function hasVideos() { return chapters().length > 0; }
  function isOwner(grid) { var bs = grid.querySelectorAll('button.nav-pill'); for (var i = 0; i < bs.length; i++) if (bs[i].textContent === 'Admin') return true; return false; }

  /* ---- fast start: warm the connections the player needs ---- */
  var WARM = false;
  function warm() {
    if (WARM) return; WARM = true;
    ['https://www.youtube-nocookie.com', 'https://i.ytimg.com', 'https://www.google.com', 'https://www.gstatic.com'].forEach(function (h) {
      try { var l = document.createElement('link'); l.rel = 'preconnect'; l.href = h; l.crossOrigin = ''; document.head.appendChild(l); } catch (e) {}
    });
  }

  /* ---- the nav pill ---- */
  function tidyPill() {
    var grid = document.querySelector('nav.nav-bar .nav-grid');
    if (!grid) return;
    var show = hasVideos() || (DATA && isOwner(grid));
    var have = grid.querySelector('button[data-ha-videos]');
    if (!show) { if (have && have.parentNode) have.parentNode.removeChild(have); return; }
    if (have) { PILL = have; return; }
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'nav-pill' + (SCREEN && SCREEN.style.display !== 'none' ? ' on' : ''); b.textContent = 'Videos';
    b.setAttribute('data-ha-videos', '1');
    b.addEventListener('pointerenter', warm);
    b.addEventListener('touchstart', warm, { passive: true });
    b.addEventListener('click', function () { openScreen(); });
    var after = null, bs = grid.querySelectorAll('button.nav-pill');
    for (var i = 0; i < bs.length; i++) if (bs[i].textContent === 'Conference Updates') after = bs[i];
    if (after && after.parentNode === grid) grid.insertBefore(b, after.nextSibling); else grid.appendChild(b);
    PILL = b;
  }

  /* ---- the screen ---- */
  function openScreen(playId) {
    warm();
    if (!SCREEN) {
      SCREEN = document.createElement('div');
      SCREEN.id = 'ha-videos'; SCREEN.setAttribute('role', 'dialog'); SCREEN.setAttribute('aria-label', 'Videos');
      SCREEN.style.cssText = 'position:fixed;inset:0;z-index:99998;background:var(--surface,#fff);overflow-y:auto;-webkit-overflow-scrolling:touch';
      SCREEN.addEventListener('click', onClick);
      SCREEN.addEventListener('input', function (e) { if (e.target && e.target.getAttribute('data-v') === 'q') { Q = e.target.value; renderList(); } });
      document.body.appendChild(SCREEN);
    }
    SCREEN.style.display = 'block';
    try { document.documentElement.style.overflow = 'hidden'; } catch (e) {}
    if (PILL) { PILL.classList.add('on'); PILL.setAttribute('aria-current', 'page'); }
    if (!PUSHED) { try { history.pushState({ haVideos: 1 }, ''); PUSHED = true; } catch (e) {} }
    render(); load();
    if (playId) { var pf = find(playId); if (pf) { VIEW = pf.v.kind === 'short' ? 'short' : 'lec'; renderList(); play(playId); } }
  }
  function closeScreen(fromPop) {
    if (!SCREEN) return;
    stop();
    SCREEN.style.display = 'none';
    try { document.documentElement.style.overflow = ''; } catch (e) {}
    if (PILL) { PILL.classList.remove('on'); PILL.removeAttribute('aria-current'); }
    if (PUSHED) { PUSHED = false; if (!fromPop) { try { if (history.state && history.state.haVideos) history.back(); } catch (e) {} } }
  }
  window.addEventListener('popstate', function () { if (SCREEN && SCREEN.style.display !== 'none') closeScreen(true); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && SCREEN && SCREEN.style.display !== 'none') closeScreen(false); });

  var CSS = '#ha-videos{color:var(--ds-ink,#1b2430);font:inherit}' +
    '#ha-videos .hv-wrap{max-width:1000px;margin:0 auto;padding:12px 16px 48px}' +
    '#ha-videos .hv-top{display:flex;align-items:center;gap:10px;flex-wrap:wrap;position:sticky;top:0;background:var(--surface,#fff);padding:6px 0 8px;z-index:2}' +
    '#ha-videos h2{margin:6px 0;flex:1}' +
    '#ha-videos .hv-btn{padding:8px 14px;border-radius:10px;border:1px solid var(--ds-hairline,#d9dde3);background:var(--surface,#fff);color:var(--ds-teal,#b3141f);font:inherit;font-weight:600;cursor:pointer}' +
    '#ha-videos .hv-btn.pri{background:var(--ds-teal,#b3141f);color:#fff;border-color:var(--ds-teal,#b3141f)}' +
    '#ha-videos .hv-tabs{display:flex;gap:4px;border-bottom:1px solid var(--ds-hairline,#d9dde3);margin:0 0 14px}' +
    '#ha-videos .hv-tabs button{flex:0 0 auto;padding:10px 14px;border:0;border-bottom:3px solid transparent;background:none;font:inherit;font-weight:700;color:var(--ds-ink-2,#5b6470);cursor:pointer}' +
    '#ha-videos .hv-tabs button[aria-selected="true"]{color:var(--ds-teal,#b3141f);border-bottom-color:var(--ds-teal,#b3141f)}' +
    '#ha-videos .hv-note{color:var(--ds-ink-2,#5b6470);margin:2px 0 12px;font-size:14px}' +
    '#ha-videos .hv-player{margin:0 0 18px}' +
    '#ha-videos .hv-frame{position:relative;width:100%;background:#000;border-radius:12px;overflow:hidden}' +
    '#ha-videos .hv-frame.w{aspect-ratio:16/9}#ha-videos .hv-frame.t{aspect-ratio:9/16;max-width:380px;margin:0 auto}' +
    '#ha-videos .hv-frame iframe,#ha-videos .hv-frame video{position:absolute;inset:0;width:100%;height:100%;border:0;background:#000}' +
    '#ha-videos .hv-th img,.hv-lec .hv-th img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}' +
    '#ha-videos .hv-ptitle{font-weight:700;margin:10px 0 4px}' +
    '#ha-videos .hv-pbar{display:flex;gap:8px;flex-wrap:wrap;align-items:center}' +
    '#ha-videos .hv-q{width:100%;box-sizing:border-box;padding:10px 12px;border-radius:10px;border:1px solid var(--ds-hairline,#d9dde3);font:inherit;margin:0 0 14px;background:var(--surface,#fff);color:inherit}' +
    '#ha-videos .hv-ch{border:1px solid var(--ds-hairline,#d9dde3);border-radius:14px;margin:0 0 14px;overflow:hidden}' +
    '#ha-videos .hv-chh{display:flex;width:100%;text-align:left;gap:10px;align-items:center;padding:12px 14px;background:var(--accent-soft,rgba(179,20,31,.06));border:0;font:inherit;color:inherit;cursor:pointer}' +
    '#ha-videos .hv-chh b{display:block}#ha-videos .hv-chh small{color:var(--ds-ink-2,#5b6470)}' +
    '#ha-videos .hv-chb{padding:10px 14px 14px}' +
    '#ha-videos .hv-sec{font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:var(--ds-ink-2,#5b6470);margin:10px 0 8px}' +
    '#ha-videos .hv-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px}' +
    '#ha-videos .hv-grid.t{grid-template-columns:repeat(auto-fill,minmax(130px,1fr))}' +
    '#ha-videos .hv-card{display:block;width:100%;text-align:left;padding:0;border:1px solid var(--ds-hairline,#d9dde3);border-radius:12px;background:var(--surface,#fff);color:inherit;font:inherit;cursor:pointer;overflow:hidden}' +
    '#ha-videos .hv-card.cur{outline:3px solid var(--ds-teal,#b3141f)}' +
    '#ha-videos .hv-th{display:block;position:relative;background:#111 center/cover no-repeat;aspect-ratio:16/9}' +
    '#ha-videos .hv-grid.t .hv-th{aspect-ratio:9/16}' +
    '#ha-videos .hv-th i{position:absolute;right:6px;bottom:6px;background:rgba(0,0,0,.78);color:#fff;font-style:normal;font-size:12px;padding:1px 6px;border-radius:6px}' +
    '#ha-videos .hv-th u{position:absolute;left:50%;top:50%;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;background:rgba(179,20,31,.92);text-decoration:none}' +
    '#ha-videos .hv-th u:after{content:"";position:absolute;left:18px;top:14px;border-style:solid;border-width:9px 0 9px 15px;border-color:transparent transparent transparent #fff}' +
    '#ha-videos .hv-th em{position:absolute;left:6px;top:6px;background:#0f766e;color:#fff;font-style:normal;font-size:11px;font-weight:700;padding:2px 7px;border-radius:6px}' +
    '#ha-videos .hv-bar{position:absolute;left:0;bottom:0;height:3px;background:var(--ds-teal,#b3141f)}' +
    '#ha-videos .hv-ct{display:block;padding:8px 10px 10px;font-size:14px;line-height:1.3}#ha-videos .hv-ct b{display:block}' +
    '#ha-videos .hv-ct small{color:var(--ds-ink-2,#5b6470)}' +
    '.hv-lec .hv-row{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(170px,210px);gap:10px;overflow-x:auto;scroll-snap-type:x mandatory;padding-bottom:6px}' +
    '.hv-lec .hv-row.t{grid-auto-columns:minmax(110px,130px)}.hv-lec .hv-row > *{scroll-snap-align:start}' +
    '.hv-lec .hv-sec{font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:var(--ds-ink-2,#5b6470);margin:8px 0 6px}' +
    '.hv-lec .hv-btn{padding:6px 12px;border-radius:10px;border:1px solid var(--ds-hairline,#d9dde3);background:var(--surface,#fff);color:var(--ds-teal,#b3141f);font:inherit;font-weight:600;cursor:pointer}' +
    '.hv-lec .hv-card{display:block;width:100%;text-align:left;padding:0;border:1px solid var(--ds-hairline,#d9dde3);border-radius:12px;background:var(--surface,#fff);color:inherit;font:inherit;cursor:pointer;overflow:hidden}' +
    '.hv-lec .hv-th{display:block;position:relative;background:#111 center/cover no-repeat;aspect-ratio:16/9}.hv-lec .hv-row.t .hv-th{aspect-ratio:9/16}' +
    '.hv-lec .hv-th i{position:absolute;right:6px;bottom:6px;background:rgba(0,0,0,.78);color:#fff;font-style:normal;font-size:12px;padding:1px 6px;border-radius:6px}' +
    '.hv-lec .hv-th u{position:absolute;left:50%;top:50%;width:40px;height:40px;margin:-20px 0 0 -20px;border-radius:50%;background:rgba(179,20,31,.92)}' +
    '.hv-lec .hv-th u:after{content:"";position:absolute;left:15px;top:12px;border-style:solid;border-width:8px 0 8px 13px;border-color:transparent transparent transparent #fff}' +
    '.hv-lec .hv-th em{position:absolute;left:6px;top:6px;background:#0f766e;color:#fff;font-style:normal;font-size:11px;font-weight:700;padding:2px 7px;border-radius:6px}' +
    '.hv-lec .hv-ct{display:block;padding:7px 9px 9px;font-size:13.5px;line-height:1.3}.hv-lec .hv-ct b{display:block}.hv-lec .hv-ct small{color:var(--ds-ink-2,#5b6470)}';

  function render() {
    if (!SCREEN) return;
    if (!document.getElementById('ha-videos-css')) { var s = document.createElement('style'); s.id = 'ha-videos-css'; s.textContent = CSS; document.head.appendChild(s); }
    if (!SCREEN.firstChild) {
      SCREEN.innerHTML = '<div class="hv-wrap"><div class="hv-top"><h2>Videos</h2><button type="button" class="hv-btn" data-v="close">Close</button></div>' +
        '<p class="hv-note" data-v="note"></p><div class="hv-player" data-v="player" hidden></div>' +
        '<div class="hv-tabs" role="tablist"><button type="button" role="tab" data-v="view" data-w="lec">Video lectures</button><button type="button" role="tab" data-v="view" data-w="short">Shorts</button></div>' +
        '<div data-v="list"></div></div>';
    }
    var note = SCREEN.querySelector('[data-v="note"]');
    var off = (typeof navigator !== 'undefined' && navigator.onLine === false);
    note.textContent = off ? 'You are offline. The videos play from YouTube, so they need an internet connection.' :
      'Rapid-review video lectures and shorts for every ASH-SAP chapter. Press a chapter to open it, then any video to play it; it picks up where you stopped last time.';
    renderList();
  }
  function renderList() {
    var box = SCREEN && SCREEN.querySelector('[data-v="list"]');
    if (!box) return;
    if (!DATA) { box.innerHTML = LOADERR ? '<p class="hv-note">' + esc(LOADERR) + '</p>' : '<p class="hv-note">Loading the videos…</p>'; return; }
    var tb = SCREEN.querySelectorAll('[data-v="view"]');
    for (var ti = 0; ti < tb.length; ti++) tb[ti].setAttribute('aria-selected', tb[ti].getAttribute('data-w') === VIEW ? 'true' : 'false');
    var cs = chapters();
    if (!cs.length) { box.innerHTML = '<p class="hv-note">The first video lectures are coming soon.</p>'; return; }
    var q = Q.trim().toLowerCase(), html = cs.length > 1 ? '<input class="hv-q" data-v="q" type="search" placeholder="Search videos" value="' + esc(Q) + '">' : '';
    var shown = 0;
    for (var i = 0; i < cs.length; i++) {
      var c = cs[i], vs = c.videos;
      if (q) { var hay = (c.book + ' ' + c.title).toLowerCase(); vs = hay.indexOf(q) >= 0 ? vs : vs.filter(function (v) { return String(v.title).toLowerCase().indexOf(q) >= 0; }); }
      if (!vs.length) continue;
      shown++;
      var open = q || cs.length === 1 || (cs.length > 3 ? OPEN[c.key] === 1 : OPEN[c.key] !== 0), tot = 0, nw = 0, parts = [], full = [], shorts = [];
      for (var j = 0; j < vs.length; j++) { var v = vs[j]; if (v.kind === 'short') shorts.push(v); else if (v.kind === 'full') full.push(v); else { parts.push(v); tot += +v.sec || 0; if (watched(v._u)) nw++; } }
      if (VIEW === 'short') { parts = []; full = []; } else shorts = [];
      if (!parts.length && !full.length && !shorts.length) { shown--; continue; }
      html += '<section class="hv-ch"><button type="button" class="hv-chh" data-v="ch" data-k="' + esc(c.key) + '" aria-expanded="' + (open ? 'true' : 'false') + '">' +
        '<span style="flex:1"><small>' + esc(c.book) + '</small><b>' + esc(c.title) + '</b><small>' +
        (parts.length ? parts.length + (parts.length === 1 ? ' part · ' : ' parts · ') + dur(tot) + (nw ? ' · ' + nw + ' watched' : '') : '') +
        (shorts.length ? shorts.length + (shorts.length === 1 ? ' short' : ' shorts') : '') + '</small></span><span aria-hidden="true">' + (open ? '▾' : '▸') + '</span></button>';
      if (open) {
        html += '<div class="hv-chb">';
        if (parts.length) html += '<div class="hv-sec">Lecture parts</div><div class="hv-grid">' + parts.map(function (v) { return card(c, v, 'Part ' + (v.n || '')); }).join('') + '</div>';
        if (full.length) html += '<div class="hv-sec">Full lecture</div><div class="hv-grid">' + full.map(function (v) { return card(c, v, ''); }).join('') + '</div>';
        if (shorts.length) html += '<div class="hv-grid t">' + shorts.map(function (v) { return card(c, v, ''); }).join('') + '</div>';
        html += '</div>';
      }
      html += '</section>';
    }
    if (!shown) html += '<p class="hv-note">' + (q ? 'No video matches that search.' : (VIEW === 'short' ? 'No shorts yet.' : 'No video lectures yet.')) + '</p>';
    var had = box.querySelector('[data-v="q"]'), focused = had && document.activeElement === had;
    box.innerHTML = html;
    if (focused) { var n = box.querySelector('[data-v="q"]'); if (n) { n.focus(); try { n.setSelectionRange(n.value.length, n.value.length); } catch (e) {} } }
  }
  function card(c, v, tag) {
    var p = pos(v._u), w = watched(v._u), pct = v.sec ? Math.min(100, Math.round(p / v.sec * 100)) : 0;
    var cur = CUR && CUR.v._u === v._u;
    return '<button type="button" class="hv-card' + (cur ? ' cur' : '') + '" data-v="play" data-id="' + esc(v._u) + '" aria-label="Play ' + esc((tag ? tag + ': ' : '') + v.title) + '">' +
      '<span class="hv-th">' + thImg(v) + '<u></u>' +
      (w ? '<em>Watched</em>' : '') + (v.sec ? '<i>' + dur(v.sec) + '</i>' : '') + (p && !w ? '<span class="hv-bar" style="width:' + pct + '%"></span>' : '') + '</span>' +
      '<span class="hv-ct">' + (tag ? '<small>' + esc(tag) + '</small>' : '') + '<b>' + esc(v.title) + '</b>' + (p && !w ? '<small>Resume at ' + dur(p) + '</small>' : '') + '</span></button>';
  }
  function find(id) {
    var cs = chapters();
    for (var i = 0; i < cs.length; i++) for (var j = 0; j < cs[i].videos.length; j++) if (cs[i].videos[j]._u === id) return { c: cs[i], v: cs[i].videos[j] };
    return null;
  }
  function nextOf(f) {
    if (!f || f.v.kind !== 'part') return null;
    var vs = f.c.videos, best = null;
    for (var i = 0; i < vs.length; i++) if (vs[i].kind === 'part' && (+vs[i].n) > (+f.v.n) && (!best || (+vs[i].n) < (+best.n))) best = vs[i];
    return best ? { c: f.c, v: best } : null;
  }
  function onClick(e) {
    var t = e.target && e.target.closest ? e.target.closest('[data-v]') : null;
    if (!t) return;
    var a = t.getAttribute('data-v');
    if (a === 'close') closeScreen(false);
    else if (a === 'ch') { var k = t.getAttribute('data-k'); OPEN[k] = t.getAttribute('aria-expanded') === 'true' ? 0 : 1; lsSet('open', JSON.stringify(OPEN)); renderList(); }
    else if (a === 'play') play(t.getAttribute('data-id'));
    else if (a === 'next') play(t.getAttribute('data-id'));
    else if (a === 'stop') { stop(); renderList(); }
    else if (a === 'view') { VIEW = t.getAttribute('data-w') === 'short' ? 'short' : 'lec'; lsSet('view', VIEW); renderList(); }
  }

  /* ---- the player ---- */
  function play(id) {
    var f = find(id);
    if (!f || !SCREEN) return;
    stop(true);
    CUR = f; LASTSAVE = 0;
    if (OPEN[f.c.key] !== 1) { OPEN[f.c.key] = 1; lsSet('open', JSON.stringify(OPEN)); }
    var start = watched(id) ? 0 : pos(id);
    var mp4 = !!f.v.src;
    var src = mp4 ? base() + f.v.src : EMBED + f.v.id + '?autoplay=1&playsinline=1&rel=0&modestbranding=1&enablejsapi=1&origin=' + encodeURIComponent(location.origin) + (start ? '&start=' + start : '');
    var box = SCREEN.querySelector('[data-v="player"]');
    var nx = nextOf(f);
    box.hidden = false;
    box.innerHTML = '<div class="hv-frame ' + (f.v.kind === 'short' ? 't' : 'w') + '">' + (mp4 ? '<video controls autoplay playsinline preload="auto"' + (thumb(f.v) ? ' poster="' + esc(thumb(f.v)) + '"' : '') + ' src="' + esc(src) + '"></video>' : '<iframe title="' + esc(f.v.title) + '" src="' + esc(src) + '" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>') + '</div>' +
      '<div class="hv-ptitle">' + esc((f.v.kind === 'part' ? 'Part ' + f.v.n + ': ' : '') + f.v.title) + '</div>' +
      '<div class="hv-pbar"><span class="hv-note" style="margin:0;flex:1">' + esc(f.c.book + ' · ' + f.c.title) + '</span>' +
      (nx ? '<button type="button" class="hv-btn" data-v="next" data-id="' + esc(nx.v._u) + '">Next: Part ' + esc(nx.v.n) + '</button>' : '') +
      '<button type="button" class="hv-btn" data-v="stop">Close player</button></div>';
    var fr = box.querySelector('iframe'), vd = box.querySelector('video');
    if (fr) fr.addEventListener('load', function () { listen(fr); });
    if (vd) wireVideo(vd, f, start, nx);
    var top = box.getBoundingClientRect().top + SCREEN.scrollTop - 60;
    try { SCREEN.scrollTo({ top: Math.max(0, top), behavior: 'smooth' }); } catch (x) { SCREEN.scrollTop = Math.max(0, top); }
    renderList();
  }
  function stop(keep) {
    if (!SCREEN) return;
    var box = SCREEN.querySelector('[data-v="player"]');
    if (box) { box.innerHTML = ''; box.hidden = true; }
    if (!keep) CUR = null;
  }
  /* Progress for the app's own files: the video element's own events. A part that ends moves on to the next part. */
  function wireVideo(vd, f, start, nx) {
    var u = f.v._u, err = 0;
    vd.addEventListener('loadedmetadata', function () { if (start && start < (vd.duration || 0) - 5) { try { vd.currentTime = start; } catch (e) {} } });
    vd.addEventListener('timeupdate', function () {
      var now = Date.now(), t = vd.currentTime || 0, d = vd.duration || f.v.sec || 0;
      if (now - LASTSAVE > 4000) { LASTSAVE = now; if (t > 5) lsSet('p.' + u, Math.floor(t)); }
      if (d && t > d * 0.92 && !watched(u)) { lsSet('w.' + u, '1'); lsSet('p.' + u, null); }
    });
    vd.addEventListener('ended', function () {
      lsSet('w.' + u, '1'); lsSet('p.' + u, null);
      var b = SCREEN && SCREEN.querySelector('[data-v="next"]');
      if (b) { b.classList.add('pri'); b.textContent = 'Playing next in 5 s: Part ' + nx.v.n; setTimeout(function () { if (b.isConnected && CUR && CUR.v._u === u) play(nx.v._u); }, 5000); }
    });
    vd.addEventListener('error', function () {
      if (err < 2) { var at = vd.currentTime || start || 0; err++; setTimeout(function () { if (!vd.isConnected) return; vd.src = String(vd.currentSrc || vd.src).replace(/[?#].*$/, '') + '?r=' + err; start = at; try { vd.load(); var pr = vd.play(); if (pr && pr.catch) pr.catch(function () {}); } catch (x) {} }, 1200 * err); return; }
      if (err++ > 2) return;
      var n = document.createElement('p'); n.className = 'hv-note';
      n.textContent = navigator.onLine === false ? 'You are offline, so this video cannot play now.' : 'This video could not load. Check your connection and press it again.';
      if (vd.parentNode && vd.parentNode.parentNode) vd.parentNode.parentNode.insertBefore(n, vd.parentNode.nextSibling);
    });
    try { var pr = vd.play(); if (pr && pr.catch) pr.catch(function () {}); } catch (e) {}
  }
  /* Progress: the YouTube player posts infoDelivery messages once told we are listening (no API script needed). */
  function listen(fr) {
    var n = 0;
    (function ping() { if (!fr.contentWindow || !fr.isConnected || n++ > 8) return; try { fr.contentWindow.postMessage(JSON.stringify({ event: 'listening', id: 'ha-videos', channel: 'widget' }), '*'); } catch (e) {} setTimeout(ping, 700); })();
  }
  window.addEventListener('message', function (e) {
    if (!CUR || !/^https:\/\/www\.youtube(-nocookie)?\.com$/.test(e.origin)) return;
    var d = e.data; if (typeof d === 'string') { try { d = JSON.parse(d); } catch (x) { return; } }
    if (!d || d.event !== 'infoDelivery' || !d.info) return;
    var id = CUR.v._u, info = d.info;
    if (typeof info.currentTime === 'number') {
      var now = Date.now();
      if (now - LASTSAVE > 4000) { LASTSAVE = now; lsSet('p.' + id, Math.floor(info.currentTime)); }
      if (CUR.v.sec && info.currentTime > CUR.v.sec * 0.92 && !watched(id)) { lsSet('w.' + id, '1'); lsSet('p.' + id, null); }
    }
    if (info.playerState === 0) {
      lsSet('w.' + id, '1'); lsSet('p.' + id, null);
      var b = SCREEN && SCREEN.querySelector('[data-v="next"]');
      if (b) { b.classList.add('pri'); try { b.focus(); } catch (x) {} }
    }
  });


  /* ---- videos on a lecture page ---- */
  function canon(k) { return String(k || '').toLowerCase().trim().replace(/^data\//, '').replace(/^(sap\d+)-0+(\d)/, '$1-$2'); }
  function chapterForLecture() {
    var P = window.__haLecPH;
    if (!P || typeof P !== 'object' || typeof P.id !== 'string' || !P.id) return null;
    var id = canon(P.id), cs = chapters();
    for (var i = 0; i < cs.length; i++) {
      var ks = [cs[i].key].concat(cs[i].aliases);
      for (var j = 0; j < ks.length; j++) if (canon(ks[j]) === id) return cs[i];
    }
    return null;
  }
  function lectureHeadCard(label) {
    /* the app's lecture title card: a .qb-card holding the "LECTURE" kicker and an h2 equal to the lecture's title */
    function nt(x) { return String(x || '').replace(/[*_`#]/g, '').replace(/\s+/g, ' ').trim().toLowerCase(); }
    var want = nt(label);
    if (!want) return null;
    var hs = document.querySelectorAll('.qb-card > h2');
    for (var i = 0; i < hs.length; i++) {
      var h = hs[i], card = h.parentNode, k = h.previousElementSibling;
      if (nt(h.textContent) !== want) continue;
      if (!k || String(k.textContent || '').trim() !== 'LECTURE') continue;
      if (SCREEN && SCREEN.contains(card)) continue;
      return card;
    }
    return null;
  }
  function tidyLecture() {
    var old = document.querySelectorAll('[data-ha-videos-lec]'), c = DATA ? chapterForLecture() : null, card = c ? lectureHeadCard((window.__haLecPH || {}).label) : null, i;
    for (i = 0; i < old.length; i++) {
      var keep = card && old[i].previousElementSibling === card && old[i].getAttribute('data-ha-videos-lec') === c.key;
      if (!keep && old[i].parentNode) old[i].parentNode.removeChild(old[i]);
    }
    if (!card || !card.parentNode) return;
    if (card.nextElementSibling && card.nextElementSibling.getAttribute('data-ha-videos-lec') === c.key) return;
    if (!document.getElementById('ha-videos-css')) { var st = document.createElement('style'); st.id = 'ha-videos-css'; st.textContent = CSS; document.head.appendChild(st); }
    var parts = [], shorts = [], tot = 0;
    for (i = 0; i < c.videos.length; i++) { var v = c.videos[i]; if (v.kind === 'short') shorts.push(v); else if (v.kind === 'part') { parts.push(v); tot += +v.sec || 0; } else parts.push(v); }
    var sec = document.createElement('section');
    sec.className = 'qb-card hv-lec'; sec.id = 'ha-videos-lec';
    sec.setAttribute('data-ha-videos-lec', c.key);
    sec.style.cssText = 'padding:14px 16px;margin:0 0 14px';
    sec.innerHTML = '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:0 0 10px"><h3 style="margin:0;font-size:17px;flex:1">Watch this chapter</h3>' +
      '<button type="button" class="hv-btn" data-v="all">All videos</button></div>' +
      (parts.length ? '<div class="hv-sec">Video lecture' + (tot ? ' · ' + dur(tot) : '') + '</div><div class="hv-row">' + parts.map(function (v) { return card2(v, v.kind === 'part' ? 'Part ' + v.n : ''); }).join('') + '</div>' : '') +
      (shorts.length ? '<div class="hv-sec">Shorts</div><div class="hv-row t">' + shorts.map(function (v) { return card2(v, ''); }).join('') + '</div>' : '');
    sec.addEventListener('pointerenter', warm);
    sec.addEventListener('touchstart', warm, { passive: true });
    sec.addEventListener('click', function (e) {
      var t = e.target && e.target.closest ? e.target.closest('[data-v]') : null;
      if (!t) return;
      if (t.getAttribute('data-v') === 'all') openScreen();
      else if (t.getAttribute('data-v') === 'play') openScreen(t.getAttribute('data-id'));
    });
    card.parentNode.insertBefore(sec, card.nextSibling);
  }
  function card2(v, tag) {
    var w = watched(v._u), p = pos(v._u);
    return '<button type="button" class="hv-card" data-v="play" data-id="' + esc(v._u) + '" aria-label="Play ' + esc((tag ? tag + ': ' : '') + v.title) + '">' +
      '<span class="hv-th">' + thImg(v) + '<u></u>' +
      (w ? '<em>Watched</em>' : '') + (v.sec ? '<i>' + dur(v.sec) + '</i>' : '') + '</span>' +
      '<span class="hv-ct">' + (tag ? '<small>' + esc(tag) + '</small>' : '') + '<b>' + esc(v.title) + '</b>' + (p && !w ? '<small>Resume at ' + dur(p) + '</small>' : '') + '</span></button>';
  }

  /* The CDN can fail the first request for a file it has not cached yet; a second request succeeds. */
  document.addEventListener('error', function (e) {
    var t = e.target;
    if (!t || t.tagName !== 'IMG' || !t.closest || !t.closest('.hv-th')) return;
    var n = +(t.getAttribute('data-r') || 0);
    if (n >= 2) { t.style.visibility = 'hidden'; return; }
    t.setAttribute('data-r', n + 1);
    var u = String(t.src).replace(/[?#].*$/, '');
    setTimeout(function () { t.src = u + '?r=' + (n + 1); }, 1200 * (n + 1));
  }, true);

  /* ---- keep the pill in the nav bar ---- */
  var pending = false;
  function schedule() { if (pending) return; pending = true; setTimeout(function () { pending = false; try { if (document.querySelector('nav.nav-bar .nav-grid') || (window.__haLecPH && window.__haLecPH.id)) { if (!DATA && !LOADING) load(); tidyPill(); tidyLecture(); } } catch (e) {} }, 200); }
  function start() {
    try { new MutationObserver(schedule).observe(document.body, { childList: true, subtree: true }); } catch (e) {}
    schedule();
  }
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
