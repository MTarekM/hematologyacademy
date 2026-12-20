#!/usr/bin/env python3
"""Prepare, never apply, the retention deletion list.

Rules (approved by the parent, revised at 01:44 to target the PUBLISHED FILE TOTAL under 1 GB with at
least 100 MB of headroom, because every build adds about 29 MB):

  store parts     keep any part named by meta.json, by preview/meta.json, or by any of the last N
                  published meta.json versions (N=3); list the rest
  step1 chunks    keep the newest 2 by commit time
  app chunks      keep the newest 3 (both the 16-hex and the legacy 8-hex names are one family)
  s2data feeds    keep the newest 2
  everything else keep, including preview/ (a separate mini-site), the atlas images, every entry,
                  registry and taxonomy file, the docs, icons and tests

Nothing is deleted, staged or committed here. The markdown it writes is for review.
"""
import datetime, os, re, subprocess

ROOT = '/downloads/z299'
OUT = '/downloads/deletion-list-2026-12-14.md'
PART_VERSIONS = 3
KEEP_STEP1, KEEP_APP, KEEP_S2 = 2, 3, 2


def git(*a):
    return subprocess.run(['git'] + list(a), cwd=ROOT, capture_output=True, text=True).stdout


def refs(t):
    return set(re.findall(r'[0-9a-f]{16}\.bin', t))


def ctime(f):
    o = git('log', '-1', '--format=%ct', '--', f).strip()
    return int(o) if o else 0


def sz(f):
    p = os.path.join(ROOT, f)
    return os.path.getsize(p) if os.path.exists(p) else 0


def family(f):
    b = os.path.basename(f)
    if f.startswith('preview/'):
        return 'preview'
    if re.fullmatch(r'[0-9a-f]{16}\.bin', b):
        return 'parts'
    if b.startswith('step1-') and not b.startswith('step1-subtopics-'):
        return 'step1'
    if b.startswith('app-') or b.startswith('App-'):
        return 'app'
    if b.startswith('s2data-'):
        return 's2data'
    if b.startswith('entry-') or b.startswith('registry-') or b.startswith('step1-subtopics-'):
        return 'entry/registry/taxonomy'
    if b.endswith('.jpg'):
        return 'atlas jpgs'
    return 'everything else'


def main():
    tracked = git('ls-files').split()
    pub = [f for f in tracked
           if not any(p.startswith('_') or p.startswith('.') for p in f.split('/'))]
    size = {f: sz(f) for f in pub}

    cur = refs(open(os.path.join(ROOT, 'meta.json')).read())
    prev = refs(open(os.path.join(ROOT, 'preview/meta.json')).read())
    versions = git('log', '--format=%h', '-60', '--', 'meta.json').split()[:PART_VERSIONS]
    hist = set()
    for h in versions:
        hist |= refs(git('show', '%s:meta.json' % h))
    keep_parts = cur | prev | hist

    rows = []
    for f in pub:
        if family(f) == 'parts' and os.path.basename(f) not in keep_parts:
            rows.append((f, size[f],
                         'store part named by no index: not in meta.json (%d names), not in '
                         'preview/meta.json (%d), not in the last %d published meta.json versions '
                         '(%d names in union)' % (len(cur), len(prev), PART_VERSIONS, len(hist))))

    def cap(fam, keep, label, why):
        files = [f for f in pub if family(f) == fam]
        files.sort(key=lambda x: (ctime(x), x), reverse=True)
        for f in files[keep:]:
            rows.append((f, size[f], '%s beyond the newest %d kept (%s)' % (label, keep, why)))

    cap('step1', KEEP_STEP1, 'Step 1 chunk',
        'the live one plus one previous; a tab open across two Step 1 deploys loses a lazy load')
    cap('app', KEEP_APP, 'app chunk',
        'the live one plus two previous, about two hours of open tabs at tonight\'s build rate')
    cap('s2data', KEEP_S2, 'Step 2 CK feed', 'the feed changes less often than the app chunk')

    before = sum(size.values())
    freed = sum(r[1] for r in rows)
    after = before - freed

    keep_files = [f for f in pub if f not in {r[0] for r in rows}]
    comp = {}
    for f in keep_files:
        comp[family(f)] = comp.get(family(f), 0) + size[f]

    now = datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')
    L = []
    L.append('# Deletion list for review: %d files, %.2f GB' % (len(rows), freed / 1e9))
    L.append('')
    L.append('Prepared %s against served build z482 (commit 6915044). NOTHING HAS BEEN DELETED, staged '
             'or committed. One commit applies this after your word.' % now)
    L.append('')
    L.append('## Totals')
    L.append('')
    L.append('| | files | size |')
    L.append('| --- | --- | --- |')
    L.append('| published set now | %d | %.3f GB |' % (len(pub), before / 1e9))
    L.append('| this list removes | %d | %.3f GB |' % (len(rows), freed / 1e9))
    L.append('| published set after | %d | %.3f GB |' % (len(keep_files), after / 1e9))
    L.append('')
    L.append('Target was under 0.90 GB of published files, since the stated limit is 1 GB on the '
             'published site and each build adds about 29 MB across app and step1. At %.3f GB this '
             'leaves %.0f MB of headroom, roughly %d builds.'
             % (after / 1e9, (1e9 - after) / 1e6, int((1e9 - after) / 29e6)))
    L.append('')
    L.append('## The rule each row follows')
    L.append('')
    L.append('- Store parts: kept if named by `meta.json` (%d names), by `preview/meta.json` (%d names, '
             '%d of them named nowhere else), or by any of the last %d published `meta.json` versions '
             '(%d names in union).' % (len(cur), len(prev), len(prev - cur), PART_VERSIONS, len(hist)))
    L.append('- Step 1 chunks: newest %d kept. app chunks: newest %d, with the legacy 8-hex and `App-*` '
             'names counted in the same family. Step 2 CK feed: newest %d.'
             % (KEEP_STEP1, KEEP_APP, KEEP_S2))
    L.append('- Everything else is kept: `preview/` (a separate mini-site with its own index and its own '
             'parts), the 979 atlas images, every entry, registry and taxonomy file, the docs, icons '
             'and tests.')
    L.append('- Generation order is each file\'s last commit time, not its mtime, so the order is the '
             'order things shipped.')
    L.append('')
    L.append('## What is left, by family')
    L.append('')
    L.append('| family | size |')
    L.append('| --- | --- |')
    for k, v in sorted(comp.items(), key=lambda x: -x[1]):
        L.append('| %s | %.3f GB |' % (k, v / 1e9))
    L.append('')
    L.append('## The session window this costs')
    L.append('')
    L.append('`index.html`, entries and chunks are all served with `cache-control: max-age=600`, and '
             '`sw.js` stores nothing, so a browser picks up a new build within ten minutes of a page '
             'load. What the generation caps protect is the other case: a tab left open across a '
             'deploy keeps its entry in memory and can still ask for a chunk it had not yet loaded. '
             'Keeping %d Step 1 chunks covers a tab that began before the previous Step 1 deploy; '
             'keeping %d app chunks covers about two hours of tabs at tonight\'s rate of eight builds '
             'in five hours. Beyond that window a lazily loaded view fails and a reload fixes it, '
             'because the reload takes the new index.' % (KEEP_STEP1, KEEP_APP))
    L.append('')
    L.append('## The stale-index window, stated')
    L.append('')
    L.append('`meta.json` carries the same 600 second TTL. The keep set is the union of the current '
             'index, the preview index and the last %d published versions, and %d builds span hours '
             'rather than minutes, so any index a browser can still hold names only parts this list '
             'keeps. The window is zero by construction. The residual case: a browser offline or '
             'failing to revalidate can serve an arbitrarily old `meta.json` from its own cache and '
             'could ask for a part older than the last %d versions. That case exists today for every '
             'part ever replaced and this list does not widen it.' % (PART_VERSIONS, PART_VERSIONS,
                                                                      PART_VERSIONS))
    L.append('')
    L.append('## Revert')
    L.append('')
    L.append('```')
    L.append('git revert --no-edit <commit>')
    L.append('```')
    L.append('')
    L.append('A commit of deletions: every file comes back with its exact bytes and one redeploy. '
             'Nothing is rewritten, no clone breaks, and no force-push is involved.')
    L.append('')
    L.append('## The list')
    L.append('')
    L.append('| path | bytes | why |')
    L.append('| --- | --- | --- |')
    for f, s, why in sorted(rows, key=lambda r: -r[1]):
        L.append('| `%s` | %d | %s |' % (f, s, why))

    open(OUT, 'w').write('\n'.join(L) + '\n')
    print('wrote %s' % OUT)
    print('rows %d, removes %.3f GB, published set %.3f GB -> %.3f GB (%.0f MB headroom, ~%d builds)'
          % (len(rows), freed / 1e9, before / 1e9, after / 1e9, (1e9 - after) / 1e6,
             int((1e9 - after) / 29e6)))
    print('composition after:')
    for k, v in sorted(comp.items(), key=lambda x: -x[1]):
        print('   %-24s %7.3f GB' % (k, v / 1e9))


if __name__ == '__main__':
    main()
