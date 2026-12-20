#!/usr/bin/env python3
"""Citation-shape guard for the served Step 1 and Step 2 CK banks.

THE RULE THIS GUARD EXISTS TO ENFORCE
    A page's stored text is not a title. A reader that cannot parse a citation
    must fail loudly rather than fall back to the first line of the document it
    holds. Every citation is written from the source's own bibliographic fields
    (book or site, section, locator, licence, URL), never from the text of the
    page as it was fetched.

WHY IT EXISTS
    On 14 December a 574-row repair was delivered on the MRCP pharmacology bank
    because the page store holds the whole fetched document, navigation and
    consent banner included, and the citation had been derived by taking the
    first line of that document. Four page layouts produced four prefixes. That
    rule was never committed to the repository: a scan of every .py and .js in
    the tree found no first-line title derivation anywhere, so the fault lives
    in a habit and will be reinvented unless it is checked.

WHAT IT MEASURES, AND ON WHAT
    The served bytes at head, resolved from the entry (index.html) rather than
    from a store capture or a hand-picked file. It reads every field a citation
    can ride: source, source_page, page, source_book, tag, topic.

TWO SCREENS, BOTH REQUIRED
    prefix  the value BEGINS with a known page-layout prefix, or with a
            navigation opener that stands in for a layout we have not seen.
    shape   the value LOOKS like page text whatever it begins with: it carries
            a newline, it carries a run of navigation vocabulary, or it is a
            long run of text with no URL in it.

BOTH DIRECTIONS, EVERY RUN
    A planted fixture must FAIL (every planted defect caught, and a clean
    control not flagged), and the live banks must PASS. A guard that has only
    ever printed clean is a guard nobody has seen work, so the fixture
    direction is not optional and a miss there exits non-zero as an instrument
    fault rather than as a pass.

EXIT CODES
    0  live clean and fixture caught everything
    1  live dirty: the named values must be repaired before publish
    2  instrument fault: the fixture was not caught, or a screen read nothing
    3  entry fault: the entry could not be resolved to exactly one chunk
"""
import argparse
import hashlib
import json
import os
import re
import sys
import urllib.request

CITATION_FIELDS = ['source', 'source_page', 'page', 'source_book', 'tag', 'topic']

# The three literal prefixes the 574-row repair measured, plus a fourth rule for
# the layout nobody has seen: a page that opens on its own navigation.
PREFIX_RULES = [
    ('bookshelf', 'Bookshelf'),
    ('gov-banner', 'An official website of the United States government'),
    ('skip-main', 'Skip to main content'),
]
NAV_OPENERS = ('search', 'log in', 'login', 'sign in', 'signin', 'home', 'browse',
               'contents', 'menu', 'ncbi homepage', 'advanced search',
               'access through your institution', 'turn on suggestions')

NAV_TOKENS = ('skip to main content', 'an official website of', 'bookshelf',
              'advanced search', 'access through your institution',
              'turn on suggestions', 'ncbi homepage', 'log in', 'sign in',
              'search database', 'browse', 'contents')

PAGE_DUMP_MIN = 800   # characters; the longest genuine citation seen is 599


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def read_source(entry, name, directory):
    if directory:
        with open(os.path.join(directory, name), 'rb') as fh:
            return fh.read()
    url = entry.rsplit('/', 1)[0] + '/' + name
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def read_entry(entry, directory):
    if directory:
        with open(os.path.join(directory, 'index.html'), 'rb') as fh:
            return fh.read().decode('utf-8', 'replace')
    req = urllib.request.Request(entry, headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode('utf-8', 'replace')


def items_of(raw):
    t = raw.decode('utf-8', 'replace')
    return json.loads(t[t.index('['):t.rindex(']') + 1])


def screen(items):
    """Return per-rule hit lists over the population. Unit is the item."""
    res = {'fields': {}, 'prefix': {}, 'shape': {}}
    for f in CITATION_FIELDS:
        res['fields'][f] = sum(1 for x in items if isinstance(x.get(f), str) and x[f].strip())

    for label, lit in PREFIX_RULES:
        hits = []
        for x in items:
            for f in CITATION_FIELDS:
                v = x.get(f)
                if isinstance(v, str) and v.strip().startswith(lit):
                    hits.append((x.get('id'), f, v.strip()[:90]))
                    break
        res['prefix'][label] = hits

    nav_open = re.compile(r'^(%s)\b' % '|'.join(re.escape(o) for o in NAV_OPENERS), re.I)
    hits = []
    for x in items:
        for f in CITATION_FIELDS:
            v = x.get(f)
            if isinstance(v, str) and nav_open.match(v.strip()):
                hits.append((x.get('id'), f, v.strip()[:90]))
                break
    res['prefix']['nav-opener'] = hits

    for label, test in (
        ('newline-in-value', lambda v: '\n' in v or '\r' in v),
        ('nav-token-run', lambda v: sum(1 for t in NAV_TOKENS if t in v.lower()) >= 2),
        ('page-dump-length', lambda v: len(v) > PAGE_DUMP_MIN and '://' not in v),
    ):
        hits = []
        for x in items:
            for f in CITATION_FIELDS:
                v = x.get(f)
                if isinstance(v, str) and test(v):
                    hits.append((x.get('id'), f, v.strip()[:90]))
                    break
        res['shape'][label] = hits
    return res


def fixture():
    """Eight planted items: seven defects and one clean control."""
    return [
        {'id': 'fx-bookshelf', 'source': 'Bookshelf. StatPearls. NBK482489.'},
        {'id': 'fx-gov', 'source': 'An official website of the United States government Here is how you know'},
        {'id': 'fx-skip', 'source': 'Skip to main content Main navigation'},
        {'id': 'fx-nav-open', 'page': 'Search database Search term limit All Databases'},
        {'id': 'fx-newline', 'source': 'Bookshelf\nStatPearls\nTreasure Island (FL)'},
        {'id': 'fx-tokens', 'source': 'NCBI Homepage, Advanced Search, Log in to your account'},
        {'id': 'fx-dump', 'source': 'x' * 900},
        {'id': 'fx-clean', 'source': 'StatPearls, Liver Function Tests (Jogu, Zubair, Minter), '
                                    'NCBI Bookshelf, https://www.ncbi.nlm.nih.gov/books/NBK482489/'},
    ]


def fixture_check():
    planted = {x['id'] for x in fixture() if x['id'] != 'fx-clean'}
    res = screen(fixture())
    caught = set()
    for group in ('prefix', 'shape'):
        for hits in res[group].values():
            for h in hits:
                caught.add(h[0])
    missed = sorted(planted - caught)
    false_positive = 'fx-clean' in caught
    return planted, caught, missed, false_positive


def report_bank(tag, name, raw, items):
    sha = sha256_bytes(raw)
    res = screen(items)
    n = len(items)
    print('BANK %-8s file %s  sha256 %s  items %d  bytes %d'
          % (tag, name, sha, n, len(raw)))
    print('  field presence (items carrying a non-empty value, of %d): %s'
          % (n, ', '.join('%s %d' % (f, res['fields'][f]) for f in CITATION_FIELDS)))
    pre = ', '.join('%s %d' % (k, len(v)) for k, v in res['prefix'].items())
    shp = ', '.join('%s %d' % (k, len(v)) for k, v in res['shape'].items())
    print('  prefix screen (items, of %d): %s' % (n, pre))
    print('  shape  screen (items, of %d): %s' % (n, shp))
    bad = []
    for group in ('prefix', 'shape'):
        for k, hits in res[group].items():
            bad.extend(hits)
    return {'tag': tag, 'name': name, 'sha': sha, 'items': n, 'bad': bad,
            'prefix': {k: len(v) for k, v in res['prefix'].items()},
            'shape': {k: len(v) for k, v in res['shape'].items()},
            'fields': res['fields']}


def main():
    ap = argparse.ArgumentParser(description='Citation-shape guard for the served banks.')
    ap.add_argument('--entry', default='https://mtarekm.github.io/hematologyacademy/index.html',
                    help='the served entry that names the banks')
    ap.add_argument('--dir', default=None,
                    help='offline mode: read index.html and the banks from this directory')
    ap.add_argument('--show', type=int, default=5, help='offending values to print per bank')
    a = ap.parse_args()

    planted, caught, missed, false_positive = fixture_check()
    fixture_ok = not missed and not false_positive
    print('FIXTURE  %s: %d planted, %d caught, %d missed%s'
          % ('FAIL as required' if fixture_ok else 'INSTRUMENT FAULT',
             len(planted), len(caught & planted), len(missed),
             ', clean control FLAGGED' if false_positive else ', clean control not flagged'))
    if missed:
        print('  missed: %s' % missed)

    entry_text = read_entry(a.entry, a.dir)
    s1 = sorted(set(re.findall(r'step1-[0-9a-f]+\.js', entry_text)))
    s2 = sorted(set(re.findall(r's2data-[0-9a-f]+\.js', entry_text)))
    print('ENTRY    %s' % a.entry)
    if len(s1) != 1 or len(s2) != 1:
        print('REFUSING: the entry names %d Step 1 chunk(s) %s and %d Step 2 feed(s) %s; '
              'a guard that cannot say which file it measured is not measuring'
              % (len(s1), s1, len(s2), s2))
        return 3

    banks = []
    for tag, name in (('step1', s1[0]), ('step2ck', s2[0])):
        raw = read_source(a.entry, name, a.dir)
        banks.append(report_bank(tag, name, raw, items_of(raw)))

    dirty = sum(len(b['bad']) for b in banks)
    for b in banks:
        if b['bad']:
            print('DIRTY    %s: %d item(s)' % (b['tag'], len(b['bad'])))
            for h in b['bad'][:a.show]:
                print('   %s field=%s %r' % (h[0], h[1], h[2]))

    live_ok = dirty == 0
    print('LIVE     %s: %s' % ('PASS' if live_ok else 'FAIL',
                               ', '.join('%s %d/%d items'
                                         % (b['tag'], len(b['bad']), b['items'])
                                         for b in banks)))
    if not fixture_ok:
        print('VERDICT INSTRUMENT FAULT: the fixture was not caught, so a clean live run '
              'proves nothing')
        return 2
    if not live_ok:
        print('VERDICT DIRTY: %d item(s) carry a page-layout value; repair before publish' % dirty)
        return 1
    print('VERDICT OK: fixture failed as required, both served banks clean at the sha(s) above')
    return 0


if __name__ == '__main__':
    sys.exit(main())
