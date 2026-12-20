#!/usr/bin/env python3
"""Fingerprint the served app chunk and check a served chunk against a recorded baseline.

usage:
  check_served_markers.py record  <label>      fetch the served chunk, record its fingerprint
  check_served_markers.py check   <label>      fetch the served chunk, compare to a baseline
  check_served_markers.py check-file <path> <label>
  check_served_markers.py gate       <path> <label>   refuse a candidate that drops a baseline marker

WHY: two lanes splice the same app chunk on the same night. After each build the question
is not only "did the new change land" but "is the previous lane's change still in it". A
splice that silently reverts an earlier patch looks like a clean build, so the check has to
be mechanical and it has to name what it looked for.

A fingerprint is the multiset of function names, the multiset of ha* identifiers, and a
list of named marker strings with their counts. Nothing is judged here: the tool prints
what is present, what is missing and what changed count, so a person reads the difference.
"""
import hashlib, json, os, re, sys, urllib.request

SITE = 'https://mtarekm.github.io/hematologyacademy/'
ROOT = '/downloads/z299'
STORE = os.path.join(ROOT, '_dev', 'app-chunk-fingerprints.json')

# what the served chunk is expected to carry, by lane and by night. Add to this list when a
# lane's change lands; never remove an entry, because the point is to notice a revert.
MARKERS = {
    'z463/z465/z466/z468 bookmark locator': [
        'haLocRow', 'haRoll', '__haLoc', '__haLocMap', 'ha.jump.v1', 'ha.lastloc.v1',
        'onPick:haP', 'initial:haI', 'z.__loc?',
        'localStorage.getItem("ha.lastloc.v1")', 'localStorage.setItem("ha.lastloc.v1"',
    ],
    'z469 Blitz scoping (lane A)': [
        'haBlitzN', 'haBlitzU', 'haBlitzM', '__filtUg',
    ],
    'z470 student notes (lane B)': [
        'haNoteBox', '&&!w.note', '||w.note', 'Note saved', 'Note removed',
    ],
    'z471 Step 1 default (lane A)': ['haPickCh', 'haDEFPICK'],
    'z476 morphology pathology report': ['haMorphReports', 'qb-report'],
    'z475 pool id/ak and chapter bucket key': [
        'id:o.id,ak:o.ak', 'chaps.get(haCK)', 'String(R.faH||"Unfiled")',
    ],
    'card renderer and pointer row': [
        '(0,e.jsxs)("div",{id:"home-q-"+K,"data-hk":Le(z.q),',
    ],
}


def served_chunk():
    idx = urllib.request.urlopen(SITE + 'index.html').read().decode('utf-8')
    # meta ha-entry is the authority; the import map's first entry is a cached KEY whose
    # contents are never fetched, so reading it can fingerprint an orphan build.
    m = re.search(r'name="ha-entry" content="\./assets/(entry-[0-9a-f]+\.js)"', idx)
    if not m:
        raise SystemExit('STOP: index.html has no meta ha-entry')
    entry = m.group(1)
    ebytes = urllib.request.urlopen(SITE + 'assets/' + entry).read()
    name = re.search(rb'\./(app-[0-9a-f]+\.js)', ebytes).group(1).decode()
    chunk = urllib.request.urlopen(SITE + 'assets/' + name).read()
    return entry, hashlib.sha256(ebytes).hexdigest(), name, chunk


def fingerprint(chunk_bytes):
    s = chunk_bytes.decode('utf-8', errors='surrogateescape')
    fns = sorted(re.findall(r'function ([A-Za-z_$][\w$]*)\(', s))
    ids = sorted(re.findall(r'\b(ha[A-Z][A-Za-z0-9]*|__ha[A-Za-z0-9]*)\b', s))
    markers = {}
    for lane, keys in MARKERS.items():
        for k in keys:
            markers[k] = s.count(k)
    return {
        'bytes': len(chunk_bytes),
        'sha256': hashlib.sha256(chunk_bytes).hexdigest(),
        'function_count': len(fns),
        'function_set_sha256': hashlib.sha256('\n'.join(fns).encode()).hexdigest(),
        'identifier_set_sha256': hashlib.sha256('\n'.join(ids).encode()).hexdigest(),
        'markers': markers,
    }


def load():
    try:
        return json.load(open(STORE))
    except Exception:
        return {}


def record(label, fp):
    db = load()
    db[label] = fp
    json.dump(db, open(STORE, 'w'), indent=1, sort_keys=True)
    print('recorded %s: %s %d B sha %s, %d functions, %d marker(s) tracked'
          % (label, 'chunk', fp['bytes'], fp['sha256'][:16], fp['function_count'], len(fp['markers'])))
    missing = [k for k, v in fp['markers'].items() if v == 0]
    if missing:
        print('  markers at zero in this baseline: %s' % ', '.join(missing))


def check(label, fp):
    db = load()
    base = db.get(label)
    if not base:
        raise SystemExit('STOP: no baseline recorded for %r; recorded: %s' % (label, sorted(db)))
    print('baseline %s: %d B sha %s' % (label, base['bytes'], base['sha256'][:16]))
    print('served   now: %d B sha %s' % (fp['bytes'], fp['sha256'][:16]))
    same = base['sha256'] == fp['sha256']
    print('chunk unchanged since the baseline: %s' % same)
    lost = [(k, base['markers'][k], fp['markers'].get(k, 0)) for k in base['markers']
            if fp['markers'].get(k, 0) < base['markers'][k]]
    if lost:
        print('REVERTED MARKERS, baseline count -> served count:')
        for k, a, b in lost:
            print('   %-48s %d -> %d' % (k, a, b))
    else:
        print('every baseline marker is present at its baseline count or higher')
    if base['function_set_sha256'] != fp['function_set_sha256']:
        print('note: the function set changed (baseline %d functions, served %d). A splice is '
              'expected to add functions; a function that disappeared is the thing to look at.'
              % (base['function_count'], fp['function_count']))
    return 0 if not lost else 1


def main():
    mode = sys.argv[1]
    if mode in ('check-file','gate'):
        path, label = sys.argv[2], sys.argv[3]
        fp = fingerprint(open(path, 'rb').read())
        fp['source'] = path
    else:
        label = sys.argv[2]
        entry, esha, name, chunk = served_chunk()
        fp = fingerprint(chunk)
        fp.update({'entry': entry, 'entry_sha256': esha, 'chunk': name})
        print('served entry %s sha %s -> chunk %s' % (entry, esha[:16], name))
    if mode == 'gate':
        # THE GATE, not the backstop: a candidate that would drop any baseline marker is
        # refused before it is written, so the second lane rebases instead of quietly
        # shipping a chunk that loses the first lane's change.
        rc = check(label, fp)
        if rc != 0:
            print('\nREFUSED: this candidate would drop a marker the served chunk carries. '
                  'Do not splice it. Send it back to the lane that built it and ask for a '
                  'rebuild against the served chunk.')
        else:
            print('\nPASS: every baseline marker survives in this candidate.')
        return rc
    if mode in ('record', 'check-file-record'):
        record(label, fp)
        return 0
    return check(label, fp)


if __name__ == '__main__':
    sys.exit(main())
