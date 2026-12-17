#!/usr/bin/env python3
"""Fold field-level Step 1 payloads (option trims, new containers) into the served chunk.

Two shapes are handled, both from rows[].changes:
  {"field":"options","index":N,"before":T,"after":T}  replace one option's text at index N
  {"field":"<name>","before":V,"after":V}             write a whole field; before null means the key must
                                                      be ABSENT on the served row (a declared addition)

usage: fold_step1_fields_2026-12-16.py --payload F [--payload F ...] [--allow gained:field] [--write]
"""
import argparse, collections, datetime, hashlib, json, os, re, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version_write import bump_label, next_build, write_version

ROOT = '/downloads/z299'
GEN = 'dev/fold_step1_fields_2026-12-16.py'


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


# Rows this lane will not fold without an explicit decision from main naming the row. A freeze is a
# deploy refusal, not a gate refusal: it happens before any before-value is read, and it exists because
# two payloads from two lanes disagreed about one row three times in one day (z898 removed a lure
# sentence, z909 put a reworded one back, z910 deleted it again) and nothing arbitrated between them.
# A payload may lift a freeze only by carrying main's decision itself, in a top-level "main_decision"
# or "decision" string that names the row id. Silence is a refusal.
FROZEN = {
    's1-psy-10': 'distractors moved three times on 2026-12-17 (z898 trim, z909 lure re-added reworded, '
                 'z910 delete); main froze the row and owns the next decision',
}


def frozen_refusal(d, rid):
    """Return the refusal line for a frozen row, or None when this payload carries main's decision."""
    if rid not in FROZEN:
        return None
    for k in ('main_decision', 'decision'):
        v = d.get(k)
        if isinstance(v, str) and rid in v:
            print('FROZEN LIFTED  %s: the payload carries a decision naming it' % rid)
            return None
    return ('REFUSED: %s is FROZEN in this lane - %s. A payload may fold it only when it carries main\'s '
            'decision in a top-level "main_decision" or "decision" string naming the row. Take it to main.'
            % (rid, FROZEN[rid]))


def build_registry(items):
    counts = collections.Counter(x.get('chapter') for x in items)
    modules = [{'ch': k, 'count': v} for k, v in counts.most_common()]
    # Do not emit a bank filename. The app does not read it, and a fold can
    # rename the Step 1 chunk without rebuilding the registry, leaving a stale
    # pointer that looks authoritative.
    reg = {'generated_by': GEN, 'items': len(items),
           'banks': {'ug': {'items': len(items),
                            'sections': [{'sec': 'ug', 'modules': modules, 'total': len(items)}],
                            'packed_by': GEN}}}
    return 'window.__REGISTRY=' + json.dumps(reg, separators=(',', ':'))


def unwrap(v):
    """Take a payload value that the toolchain lane wrapped as {text, sha256}.

    The 17 December OPH payloads carry every field value as {text, sha256}: the text the lane means,
    beside the hash of that text, so a payload can prove its own copy is intact. The bank stores the
    text itself, so the wrapper is stripped here and its hash is checked on the way through - a
    wrapped value that does not hash to its own sha256 is a corrupted payload, not a shape to accept.
    """
    if isinstance(v, dict) and set(v) == {'text', 'sha256'}:
        t = v['text']
        # Two conventions are in use on 17 December: the ECHO payload hashes the text's utf-8 bytes,
        # the OPH-06 payload hashes json.dumps of the value with default separators. Both are accepted
        # and nothing else is: a wrapped value that matches NEITHER is refused, because that is what a
        # payload edited after it was quoted looks like.
        cands = []
        if isinstance(t, str):
            cands.append(('utf8', t.encode()))
        cands.append(('json-default', json.dumps(t, ensure_ascii=False).encode()))
        cands.append(('json-compact', json.dumps(t, ensure_ascii=False, separators=(',', ':')).encode()))
        for label, b in cands:
            if hashlib.sha256(b).hexdigest() == v['sha256']:
                return t
        raise SystemExit('STOP: a wrapped value does not hash to its own sha256 under any known '
                         'convention (utf8, json-default, json-compact): %r' % (str(t)[:70],))
    return v


def normalise(d):
    """Normalise the payload shapes, then strip the {text, sha256} wrapper off every value."""
    rows = _normalise(d)
    for r in rows:
        for c in r['changes']:
            c['before'] = unwrap(c.get('before'))
            c['after'] = unwrap(c.get('after'))
    return rows


def _normalise(d):
    """Accept the three payload shapes this lane has been handed, and return rows[] of {id, changes[]}.

    A: rows = [{id, changes:[{field, ...}]}]                        the original shape
    B: changes = [{id, field, before, after}]                       a flat list, one change per entry
    C: changes = [{id, fields:{name:{before, after}}}]              one entry per row, fields named
    Nothing is rewritten on disk; the payload's own bytes are what the gates below read.
    """
    rows = d.get('rows')
    if isinstance(rows, list) and rows and isinstance(rows[0], dict) and 'changes' in rows[0]:
        # a row may carry human-readable 'changes' beside whole-field before/after maps; when the change
        # entries have no before/after of their own, the edit is the row's before -> after per changed field
        out = []
        for r in rows:
            chs = r['changes']
            if chs and not any('before' in c or 'from' in c for c in chs) or (chs and all('before' not in c for c in chs)):
                if isinstance(r.get('before'), dict) and isinstance(r.get('after'), dict):
                    fields = r.get('fields_changed') or list(r['after'])
                    out.append({'id': r['id'], 'changes': [
                        {'field': f, 'before': r['before'].get(f), 'after': r['after'].get(f)} for f in fields]})
                    continue
            out.append(r)
        return out
    if isinstance(rows, list) and rows and isinstance(rows[0], dict) and 'fields_changed' in rows[0] \
            and isinstance(rows[0].get('before'), dict) and isinstance(rows[0].get('after'), dict):
        # rows[] carrying the changed field names beside whole-field before/after maps
        return [{'id': r['id'], 'changes': [
            {'field': f, 'before': (r['before'] or {}).get(f), 'after': (r['after'] or {}).get(f)}
            for f in (r.get('fields_changed') or list(r['after']))]} for r in rows]
    if isinstance(rows, list) and rows and isinstance(rows[0], dict) and 'field' in rows[0] and 'before' in rows[0]:
        # a flat list of per-row edits: [{id, field, before, after}]
        out = {}
        for c in rows:
            slot = out.setdefault(c['id'], {'id': c['id'], 'changes': []})
            b, af = c.get('before'), c.get('after')
            fld = c['field']
            # a row may carry its values bare or wrapped in a {field: value} map; both name the same edit
            if isinstance(b, dict):
                b = b.get(fld)
            if isinstance(af, dict):
                af = af.get(fld)
            slot['changes'].append({'field': fld, 'before': b, 'after': af})
        return list(out.values())
    out = {}
    for c in d.get('changes') or []:
        rid = c['id']
        slot = out.setdefault(rid, {'id': rid, 'changes': []})
        if 'fields' in c and isinstance(c['fields'], dict):
            for f, v in c['fields'].items():
                slot['changes'].append({'field': f, 'before': v.get('before'), 'after': v.get('after')})
        elif 'field' in c:
            slot['changes'].append({'field': c['field'], 'before': c.get('before'), 'after': c.get('after')})
    if not out:
        raise SystemExit('STOP: payload carries neither rows[] nor a readable changes[]')
    return list(out.values())



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--payload', action='append', required=True)
    ap.add_argument('--allow', action='append', default=[])
    ap.add_argument('--expect-bank-sha', required=True,
                    help='sha256 of the Step 1 chunk the payload was built on. Required: a payload built on '
                         'an older bank can revert work done since, and the gate cannot see it because the '
                         'gate has no access to the bank being folded into.')
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    allowed = set(a.allow)

    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    names = set(re.findall(r'step1-[0-9a-f]+\.js', html))
    if len(names) != 1:
        raise SystemExit('STOP: index.html names %r chunks' % sorted(names))
    served_name = names.pop()
    bank_sha = sha256(os.path.join(ROOT, served_name))
    if bank_sha != a.expect_bank_sha:
        raise SystemExit('REFUSING: the payload was built on bank %s, the served chunk is %s (%s). A fold '
                         'input must be built on the bank it is folded into; a payload built on an older bank '
                         'can revert work done since, and no count would show it.'
                         % (a.expect_bank_sha[:16], bank_sha[:16], served_name))
    print('bank base %s matches the served chunk %s' % (bank_sha[:16], served_name))
    raw = open(os.path.join(ROOT, served_name), encoding='utf-8').read()
    items = json.loads(raw[len('window.__UGDATA='):])
    by = {x['id']: x for x in items}
    before_keys = {x['id']: set(x) for x in items}
    print('served chunk %s, %d items, sha256 %s' % (served_name, len(items), sha256(os.path.join(ROOT, served_name))[:16]))

    plan = []
    satisfied = []
    for p in a.payload:
        d = json.load(open(p, encoding='utf-8'))
        rows = normalise(d)
        print('  payload %s sha %s rows %d' % (os.path.basename(p)[:44], sha256(p)[:16], len(rows)))
        for r in rows:
            rid = r['id']
            why = frozen_refusal(d, rid)
            if why:
                raise SystemExit(why)
            row = by.get(rid)
            if row is None:
                raise SystemExit('STOP: %s is not in the served chunk' % rid)
            for c in r['changes']:
                f = c['field']
                if f == 'options' and 'index' in c:
                    i = c['index']
                    if row['options'][i] != c['before']:
                        raise SystemExit('STOP: %s option %d does not read the recorded before' % (rid, i))
                    plan.append((rid, 'option', i, c['before'], c['after']))
                else:
                    if c['before'] is None:
                        if f in row:
                            raise SystemExit('STOP: %s already carries %r; the payload says it is absent' % (rid, f))
                        if ('gained:' + f) not in allowed:
                            raise SystemExit('STOP: %s would gain %r and this run did not declare it' % (rid, f))
                    elif row.get(f) != c['before']:
                        if row.get(f) == c['after']:
                            # the edit is already in place: a later fold applied it first. Proving that the
                            # served value IS the payload's after is stronger than skipping on absence.
                            print('  ALREADY SATISFIED  %s %s reads the payload\'s after-value; not re-applied' % (rid, f))
                            satisfied.append((rid, f))
                            continue
                        raise SystemExit('STOP: %s %s does not read the recorded before' % (rid, f))
                    plan.append((rid, 'field', f, c['before'], c['after']))
    if not plan and satisfied:
        raise SystemExit('STOP: every change in this payload is ALREADY SATISFIED and none applies - that is a '
                         'stale payload to be re-cut, not a fold to be receipted as complete')
    print('GATES  %d changes across %d rows: every before-value held, every addition declared: PASS'
          % (len(plan), len({p[0] for p in plan})))

    for rid, kind, k, before, after in plan:
        if kind == 'option':
            by[rid]['options'][k] = after
        else:
            by[rid][k] = after
    for rid, kind, k, before, after in reversed(plan):
        if kind == 'option':
            by[rid]['options'][k] = before
        else:
            if before is None:
                by[rid].pop(k, None)
            else:
                by[rid][k] = before
    if 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False) != raw:
        raise SystemExit('STOP: restoring the before-values does not reproduce the served chunk')
    print('REVERSAL  restoring every before-value reproduces the served chunk byte for byte: PASS')
    for rid, kind, k, before, after in plan:
        if kind == 'option':
            by[rid]['options'][k] = after
        else:
            by[rid][k] = after

    after_keys = {x['id']: set(x) for x in items}
    gained = {rid: sorted(after_keys[rid] - before_keys[rid]) for rid in after_keys if after_keys[rid] != before_keys[rid]}
    lost = {rid: sorted(before_keys[rid] - after_keys[rid]) for rid in before_keys if before_keys[rid] != after_keys[rid]}
    print('  key sets changed on %d rows; gained %s; lost %s'
          % (len(gained), sorted({g for v in gained.values() for g in v}) or 'none',
             sorted({g for v in lost.values() for g in v}) or 'none'))
    for v in gained.values():
        for g in v:
            if ('gained:' + g) not in allowed:
                raise SystemExit('STOP: undeclared key gain %r' % g)

    chunk = 'window.__UGDATA=' + json.dumps(items, separators=(',', ':'), ensure_ascii=False)
    name = 'step1-%s.js' % hashlib.sha256(chunk.encode()).hexdigest()[:16]
    regtext = build_registry(items)
    regname = 'registry-%s.js' % hashlib.sha256(regtext.encode()).hexdigest()[:16]
    print('BUILD  chunk %s (%d chars), registry %s' % (name, len(chunk), regname))
    if not a.write:
        print('dry run: nothing written')
        return 0

    open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(chunk)
    if not os.path.exists(os.path.join(ROOT, name)):
        raise SystemExit('STOP: the chunk named on the BUILD line was not written to the tree')
    open(os.path.join(ROOT, regname), 'w', encoding='utf-8').write(regtext)
    oldreg = re.findall(r'registry-[0-9a-f]+\.js', html)
    if len(set(oldreg)) != 1:
        raise SystemExit('STOP: index.html names %r registries' % sorted(set(oldreg)))
    html2 = html.replace('./' + served_name, './' + name).replace('./' + oldreg[0], './' + regname)
    nb = os.path.getsize(os.path.join(ROOT, name))
    banks = sorted(set(re.findall(r's2data-[0-9a-f]+\.js', html)))
    bb = os.path.getsize(os.path.join(ROOT, banks[0]))
    total = nb + bb
    gz = (len(zlib.compress(open(os.path.join(ROOT, name), 'rb').read(), 9))
          + len(zlib.compress(open(os.path.join(ROOT, banks[0]), 'rb').read(), 9)))
    for rx, rep in [(r'step1-[0-9a-f]{16}\.js [\d,]+ B', '%s %s B' % (name, format(nb, ','))),
                    (r'[\d,]+ B on disk, [\d,]+ B together',
                     '%s B on disk, %s B together' % (format(bb, ','), format(total, ','))),
                    (r'[\d,]+ B of that is what', '%s B of that is what' % format(gz, ',')),
                    (r'the [\d.,]+ (?:MB|B) cannot compete', 'the %s B cannot compete' % format(total, ','))]:
        html2, n = re.subn(rx, rep, html2, count=1)
        if n != 1:
            # At z885 the page stopped printing bank sizes in this comment on purpose: a number in a comment
            # is a second copy of a fact whose home is served-bank.json. A pattern that is not there is
            # therefore skipped, not fatal - but the NAME substitution below is fatal if it does not land.
            print('  comment pattern absent from this page, skipped: %r' % rx)
    if ('./' + name) not in html2 or ('./' + served_name) in html2:
        raise SystemExit('STOP: index.html does not name %s and drop %s' % (name, served_name))
    print('  page names ./%s and no longer names ./%s' % (name, served_name))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html2)
    nxt = next_build(ROOT)
    bump_label(ROOT, nxt)
    write_version(ROOT, nxt, datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'))
    print('  label %s' % nxt)
    back = json.loads(open(os.path.join(ROOT, name), encoding='utf-8').read()[len('window.__UGDATA='):])
    bb2 = {x['id']: x for x in back}
    ok = all((bb2[rid]['options'][k] if kind == 'option' else bb2[rid].get(k)) == after
             for rid, kind, k, before, after in plan)
    print('READ BACK  every after-value reads back from the built chunk: %s' % ok)
    if not ok:
        raise SystemExit('STOP: read-back failed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
