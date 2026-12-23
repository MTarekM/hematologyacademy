#!/usr/bin/env python3
"""Build the z1069 offline files from the served z1068 page. Run from the repository root:

    python3 -I _dev/offline/build.py            # write
    python3 -I _dev/offline/build.py --manifest # only rewrite offline-files.json

What it writes (every new file named by the first 16 hex of its own sha256):
  assets/index-<h>.js       served entry + _dev/offline/entry-helper.js prepended + 2 splices
  essays-panel-<h>.js       essays panel, key falls back to the offline grant on network error
  essays-end-<h>.js         essays end section, same fallback
  offline-<h>.js            copy of _dev/offline/offline.js
  offline-files.json        the shell, essays packs and atlas files, with sizes (rebuild it
                            whenever index.html, the entry or the app chunk names new files)
and re-points index.html, version.json, build.json, and appends to keep-list.txt.
Old files are left in place for rollback.
"""
import hashlib, json, os, re, sys, datetime

ROOT = os.getcwd()
HERE = os.path.join(ROOT, '_dev', 'offline')
BUILD = 'z1070'
OLD_ENTRY = 'assets/index-eeb71cc21b44390d.js'
OLD_PANEL = 'essays-panel-bf9c62309fb06031.js'
OLD_END = 'essays-end-9b757721232333b7.js'


def rd(p, mode='r'):
    with open(os.path.join(ROOT, p), mode) as f:
        return f.read()


def wr(p, data):
    mode = 'wb' if isinstance(data, bytes) else 'w'
    with open(os.path.join(ROOT, p), mode) as f:
        f.write(data)


def h16(b):
    return hashlib.sha256(b).hexdigest()[:16]


def splice(text, old, new, name):
    n = text.count(old)
    if n != 1:
        sys.exit('refused: %s found %d times in %s' % (old[:60], n, name))
    return text.replace(old, new)


def hashed(prefix, ext, text, folder=''):
    b = text.encode('utf-8')
    name = '%s%s-%s.%s' % (folder, prefix, h16(b), ext)
    wr(name, b)
    return name


# ---------- offline-files.json ----------
ROOT_NAME = re.compile(r'["\'](?:\./)?([A-Za-z0-9_][A-Za-z0-9_.\-]*\.(?:json|js|css|webmanifest|png|ico|html))["\'?]')
STATIC_IMP = re.compile(r'(?:from|import)\s*"(\.{1,2}/[^"]+)"')
DYN_IMP = re.compile(r'import\(\s*"(\.{1,2}/[^"]+)"\s*\)')
MAPDEPS = re.compile(r'm\.f=\[([^\]]*)\]')
SKIP_ROOT = {'sw.js', 'smoke.html', 'presence.html', 'essays.html', 'essays2.html', 'essays3.html'}


def exists(p):
    return os.path.isfile(os.path.join(ROOT, p))


def manifest(entry, html):
    shell = set()
    # 1. what the page names
    for m in re.finditer(r'<script[^>]*\ssrc="([^"]+)"', html):
        p = m.group(1).split('?')[0].lstrip('./')
        if exists(p):
            shell.add(p)
    for m in re.finditer(r'<link[^>]*\shref="([^"]+)"', html):
        p = m.group(1).split('?')[0]
        if p.startswith('http'):
            continue
        p = p.lstrip('./')
        if exists(p):
            shell.add(p)
    im = re.search(r'<script type="importmap">(.*?)</script>', html, re.S)
    if im:
        for v in json.loads(im.group(1))['imports'].values():
            shell.add(v.lstrip('./'))
    shell.add(entry)
    # 2. module graph from the entry: static imports everywhere; dynamic imports and the
    #    vite preload list only from the served entry and the app chunk it loads (the second
    #    entry copy the app chunk imports has a gate that never runs).
    queue, seen = [entry], set()
    dyn_ok = {entry}
    while queue:
        p = queue.pop()
        if p in seen or not p.endswith('.js'):
            continue
        seen.add(p)
        t = rd(p, 'rb').decode('utf-8', 'replace')
        base = os.path.dirname(p)
        found = [m.group(1) for m in STATIC_IMP.finditer(t)]
        if p in dyn_ok:
            found += [m.group(1) for m in DYN_IMP.finditer(t)]
            for m in MAPDEPS.finditer(t):
                found += re.findall(r'"(\./[^"]+)"', m.group(1))
        for f in found:
            q = os.path.normpath(os.path.join(base, f))
            if exists(q):
                shell.add(q)
                if p == entry and re.search(r'/app-[0-9a-f]{16}\.js$', q):
                    dyn_ok.add(q)
                queue.append(q)
    # 3. root files fetched by name at run time (config.json, meta.json, review-alias-map.json,
    #    the conference data, the icons in the web manifest, ...)
    texts = [html, rd('manifest.webmanifest')] + [rd(p, 'rb').decode('utf-8', 'replace') for p in sorted(shell) if p.endswith('.js') and ('/' not in p or p in dyn_ok) and not p.startswith('registry-')]
    for t in texts:
        for m in ROOT_NAME.finditer(t):
            n = m.group(1)
            if n in SKIP_ROOT or not exists(n):
                continue
            shell.add(n)
    for n in ['index.html', 'config.json', 'version.json', 'build.json', 'meta.json', 'essays-index.json', 'manifest.webmanifest']:
        shell.add(n)
    shell.discard('sw.js')
    out = {
        'v': 1,
        'build': BUILD,
        'note': 'Files the offline copy needs besides meta.json parts. Rebuild with _dev/offline/build.py --manifest when the page, entry or app chunk names new files.',
        'shell': [{'p': p, 'sz': os.path.getsize(os.path.join(ROOT, p))} for p in sorted(shell)],
        'essays': [{'p': x['n'], 'sz': os.path.getsize(os.path.join(ROOT, x['n']))} for x in json.loads(rd('essays-index.json'))['packs'] if exists(x['n'])],
        'atlas': [],
    }
    for d, _, fs in os.walk(os.path.join(ROOT, 'atlas')):
        for f in sorted(fs):
            full = os.path.join(d, f)
            out['atlas'].append({'p': os.path.relpath(full, ROOT), 'sz': os.path.getsize(full)})
    out['atlas'].sort(key=lambda x: x['p'])
    wr('offline-files.json', json.dumps(out, indent=0, separators=(',', ':')) + '\n')
    return out


def main():
    html = rd('index.html')
    if '--manifest' in sys.argv:
        entry = re.search(r'<meta name="ha-entry" content="\./([^"]+)"', html).group(1)
        m = manifest(entry, html)
        print('offline-files.json: shell %d, essays %d, atlas %d' % (len(m['shell']), len(m['essays']), len(m['atlas'])))
        return

    # entry
    t = rd(OLD_ENTRY)
    t = splice(t, 'let C=await tt(_);n(C);', 'let C=await tt(_);C=window.__haOffWrap?window.__haOffWrap(C):C;n(C);', 'entry')
    t = splice(t, '_=await tt(window.__CFG||{})', '_=await tt(window.__CFG||{}),_=window.__haOffWrap?window.__haOffWrap(_):_', 'entry')
    helper = rd('_dev/offline/entry-helper.js')
    entry = hashed('index', 'js', helper + '\n' + t, 'assets/')

    # essays scripts
    old_err = """      }, function (e) {
        DIAGLOG.ckErr = String((e && e.message) || e).slice(0, 90);
        throw new Error('key');
      });"""
    new_err = """      }, function (e) {
        DIAGLOG.ckErr = String((e && e.message) || e).slice(0, 90);
        /* z1069: no network at all, so use the key this device kept from its last online open. */
        var off = window.__haOfflineKey ? window.__haOfflineKey() : Promise.resolve(null);
        return off.then(function (k) {
          if (!k) throw new Error('key');
          DIAGLOG.ckErr += ' (offline copy used)';
          return { key: k };
        }, function () { throw new Error('key'); });
      });"""
    panel = hashed('essays-panel', 'js', splice(rd(OLD_PANEL), old_err, new_err, OLD_PANEL))
    end = hashed('essays-end', 'js', splice(rd(OLD_END), old_err, new_err, OLD_END))
    off = hashed('offline', 'js', rd('_dev/offline/offline.js'))

    # index.html
    h = html
    h = splice(h, '<meta name="ha-build" content="z1068"/>', '<meta name="ha-build" content="%s"/>' % BUILD, 'index.html')
    h = splice(h, '<meta name="ha-entry" content="./%s"/>' % OLD_ENTRY, '<meta name="ha-entry" content="./%s"/>' % entry, 'index.html')
    im = re.search(r'<script type="importmap">(.*?)</script>', h, re.S)
    imap = json.loads(im.group(1))
    for k in list(imap['imports']):
        imap['imports'][k] = './' + entry
    imap['imports']['./' + OLD_ENTRY] = './' + entry
    h = h[:im.start(1)] + json.dumps(imap) + h[im.end(1):]
    h = splice(h, '<script defer src="./%s">' % OLD_PANEL, '<script defer src="./%s">' % panel, 'index.html')
    h = splice(h, '<script defer src="./%s">' % OLD_END, '<script defer src="./%s">' % end, 'index.html')
    tag = '<script defer src="./admin-sealer-06f0a4a2e9c0c0d8.js"></script>'
    h = splice(h, tag, tag + '\n<script defer src="./%s"></script>' % off, 'index.html')
    if OLD_ENTRY in h.replace('"./%s":' % OLD_ENTRY, ''):
        sys.exit('refused: old entry still named in index.html')
    wr('index.html', h)

    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    wr('version.json', json.dumps({'build': BUILD, 'entry': entry}, separators=(',', ':')))
    wr('build.json', json.dumps({'build': BUILD, 'entry': entry, 'at': now}, separators=(',', ':')))

    m = manifest(entry, h)

    keep = rd('keep-list.txt').rstrip('\n') + '\n' + '\n'.join([
        '%-42s # served entry (z1069, offline grant)' % entry,
        '%-42s # ROLLBACK - entry of z1061 to z1068' % OLD_ENTRY,
        '%-42s # named by the served page (script src, essays panel, z1069)' % panel,
        '%-42s # named by the served page (script src, essays end section, z1069)' % end,
        '%-42s # named by the served page (script src, offline use, z1069)' % off,
        '%-42s # read by %s (offline file list)' % ('offline-files.json', off),
    ]) + '\n'
    wr('keep-list.txt', keep)
    print(json.dumps({'entry': entry, 'panel': panel, 'end': end, 'offline': off,
                      'shell': len(m['shell']), 'shell_bytes': sum(x['sz'] for x in m['shell']),
                      'essays': len(m['essays']), 'essays_bytes': sum(x['sz'] for x in m['essays']),
                      'atlas': len(m['atlas']), 'atlas_bytes': sum(x['sz'] for x in m['atlas'])}, indent=1))


if __name__ == '__main__':
    main()
