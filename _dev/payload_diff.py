#!/usr/bin/env python3
"""payload_diff: every field a payload row changes against its served row, and a refusal when one was not declared.

WHY. On 2026-12-15 a cut script applied edits only to options, explanation, distractors, ask and stem, so two payloads went out
with the distractors string corrected while option_notes still carried the archived figure. The gate caught it as a note-index
disagreement - the gate doing its job on a field the script's author had forgotten existed.

THE RULE THIS IMPLEMENTS: an edit script that names the fields it touches measures the fields its author REMEMBERED, not the
fields a reviewer reads. So the declaration is checked from the other side: this tool computes the set of fields that actually
differ, and refuses when that set contains anything the caller did not declare editable.

USAGE
  python3 payload_diff.py --payload P.json --served S.json --editable stem,options,explanation
Exit 0 when every changed field was declared; 1 when an undeclared field changed; 3 on a usage or shape error.
"""
import argparse, json, sys

def load(path):
    raw = open(path, encoding='utf-8').read()
    i = raw.find('['); j = raw.rfind(']')
    if raw.lstrip().startswith('window.') or (i >= 0 and raw[:i].strip().endswith('=')):
        raw = raw[i:j+1]
    d = json.loads(raw)
    return d.get('items', d) if isinstance(d, dict) else d

ap = argparse.ArgumentParser()
ap.add_argument('--payload', required=True)
ap.add_argument('--served', required=True)
ap.add_argument('--editable', default='', help='comma-separated fields the caller declares it edits')
ap.add_argument('--id-field', default='id')
ap.add_argument('--show', type=int, default=20)
a = ap.parse_args()
editable = {f.strip() for f in a.editable.split(',') if f.strip()}

pay = load(a.payload); srv = {r.get(a.id_field): r for r in load(a.served)}
if not pay: print('REFUSED: the payload holds no rows'); sys.exit(3)
if not srv: print('REFUSED: the served file holds no rows'); sys.exit(3)

compared = 0; changed_rows = 0; field_hits = {}; undeclared = []
for row in pay:
    rid = row.get(a.id_field)
    base = srv.get(rid)
    if base is None:
        print('  %-18s NOT IN SERVED - cannot be diffed, and that is a finding, not a pass' % str(rid)); undeclared.append((rid,'<row absent from served>')); continue
    compared += 1
    diffs = [k for k in row if k in base and row[k] != base[k]]
    extra = [k for k in row if k not in base]
    if diffs or extra: changed_rows += 1
    for k in diffs:
        field_hits[k] = field_hits.get(k,0) + 1
        if k not in editable: undeclared.append((rid,k))
    for k in extra:
        field_hits[k+'(new field)'] = field_hits.get(k+'(new field)',0) + 1
        if k not in editable: undeclared.append((rid,k+'(new field)'))

print('ROWS COMPARED: %d of %d payload row(s) | ROWS CHANGED: %d' % (compared, len(pay), changed_rows))
print('FIELDS THAT ACTUALLY DIFFER: %s' % (', '.join('%s x%d' % (k,v) for k,v in sorted(field_hits.items(), key=lambda kv:-kv[1])) or 'none'))
print('DECLARED EDITABLE: %s' % (', '.join(sorted(editable)) or '(none declared)'))
if undeclared:
    print('UNDECLARED CHANGE: %d row/field pair(s) changed a field the caller did not declare. An edit script that names its fields measures what its author remembered.' % len(undeclared))
    for rid,k in undeclared[:a.show]: print('   %-18s %s' % (str(rid),k))
    sys.exit(1)
print('OK: every changed field was declared editable, and no field outside the declaration moved.')
