#!/usr/bin/env python3
"""assert_verbatim: every sentence a payload asserts must be found on the page it names, and the report says whether it was found exactly or only after normalisation.

THE RULE, ruled 15 December 2026 and applying to every assertion in this pipeline:
  collapse every run of whitespace - space, tab, newline, carriage return - to a single space,
  trim both ends, apply NFC unicode normalisation, then compare exactly.
Nothing else is normalised: no case folding, no punctuation substitution, no dash or quote
equivalence, no word order. A page that sets its bullets on their own lines is a formatting
artefact of the capture, and a rule that refused a correct assertion over it would push writers
to reproduce formatting instead of words.

WHY THE TWO OUTCOMES ARE COUNTED SEPARATELY. An EXACT pass says nothing differed at all. A
NORMALISED pass says the words are on the page and the capture's formatting differed. Those are
different facts about a payload and a single "PASS" would hide the difference - which is the same
fault as a check that reads clean on the property it was not built to look at.

WHICH PAYLOAD SHAPES IT READS (and it says which one it used):
  patches   payload['patches'][i] with evidence.page and evidence.quotes[]
  de24      payload['rows'][0].page with distractor_note.restored_from_page_sentence / also_from_page
  claims    a file of [{"label","sentence","page"}] passed with --claims, for any other shape

USAGE
  python3 _dev/assert_verbatim.py --store reader-94f65f01.json --payload P.json [--payload Q.json]
  python3 _dev/assert_verbatim.py --store S --claims claims.json
EXIT 0 every claim found, 1 any claim missing, 2 nothing was tested.
"""
import argparse
import json
import re
import sys
import unicodedata


def norm(s):
    s = re.sub(r'[ \t\r\n]+', ' ', s)
    return unicodedata.normalize('NFC', s.strip())


def claims_from_payload(path):
    d = json.load(open(path, encoding='utf-8'))
    out = []
    if isinstance(d.get('patches'), list):
        for p in d['patches']:
            ev = p.get('evidence') or {}
            page = ev.get('page')
            for q in (ev.get('quotes') or []):
                out.append((p.get('id') or '?', q, page))
        if out:
            return out, 'patches'
    dn = d.get('distractor_note') or {}
    rows = d.get('rows') or []
    if dn and rows:
        page = rows[0].get('page')
        for field in ('restored_from_page_sentence', 'also_from_page'):
            if isinstance(dn.get(field), str):
                out.append(('%s.%s' % (rows[0].get('id') or 'row0', field), dn[field], page))
        if out:
            return out, 'de24'
    return out, 'none'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--store', required=True)
    ap.add_argument('--payload', action='append', default=[])
    ap.add_argument('--claims', default=None)
    a = ap.parse_args()

    store = json.load(open(a.store, encoding='utf-8'))
    nstore = {k: norm(v) for k, v in store.items() if isinstance(v, str)}

    allc = []
    for p in a.payload:
        c, shape = claims_from_payload(p)
        print('payload %s  (%d claim(s), shape "%s")' % (p, len(c), shape))
        allc.extend([(p.rsplit('/', 1)[-1],) + x for x in c])
    if a.claims:
        for row in json.load(open(a.claims, encoding='utf-8')):
            allc.append((a.claims.rsplit('/', 1)[-1], row['label'], row['sentence'], row['page']))

    if not allc:
        print('TESTED: 0 of 0 - no claim was found in the input')
        return 2

    exact = normed = miss = 0
    for src, label, sent, page in allc:
        text = store.get(page)
        if text is None:
            print('  MISS  %-46s page %-32s ABSENT from this store' % (label, page))
            miss += 1
            continue
        if sent in text:
            print('  EXACT %-46s page %-32s (bytes present verbatim)' % (label, page))
            exact += 1
            continue
        if norm(sent) in nstore[page]:
            print('  NORM  %-46s page %-32s (equal after whitespace collapse and NFC)' % (label, page))
            normed += 1
            continue
        print('  MISS  %-46s page %-32s NOT on the page' % (label, page))
        miss += 1

    total = len(allc)
    print('ASSERTIONS: %d tested of %d | EXACT %d | NORMALISED %d | MISS %d' % (total, total, exact, normed, miss))
    print('SCOPE: this says the sentence is on the named page in this store. It says nothing about whether the '
          'row it will be written into matches the served row, which is the pre-diff\'s question.')
    if miss:
        print('VERDICT: REFUSED - %d assertion(s) not found on the page they name' % miss)
        return 1
    print('VERDICT: PASS - every assertion found; %d exactly, %d after normalisation only' % (exact, normed))
    return 0


if __name__ == '__main__':
    sys.exit(main())
