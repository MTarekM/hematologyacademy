#!/usr/bin/env python3
"""z1061: new morph-reports chunk (served table byte-for-byte + new keys appended), app chunk spliced to import it
and to say "No report has been written for this image yet." once reports are loaded and a key has none, entry
re-pointed. Content-addressed names (first 16 hex of sha256). Old files stay for rollback.
usage: splice.py <new_reports.json>"""
import hashlib, json, sys
A = 'assets/'
def h16(b): return hashlib.sha256(b).hexdigest()[:16]
def rep(b, old, new, n=1):
    c = b.count(old)
    if c != n: raise SystemExit('expected %d of %r, found %d' % (n, old[:80], c))
    return b.replace(old, new)

new = json.load(open(sys.argv[1]))
old_rep = open(A + 'morph-reports-n8zUmApA.js', 'rb').read()
tail = b'};export{e as Ro};'
assert old_rep.endswith(tail) or old_rep.rstrip().endswith(tail)
body = old_rep.rstrip()[:-len(tail)]
add = b''.join(b',' + json.dumps(k, ensure_ascii=False).encode() + b':' + json.dumps(v, ensure_ascii=False).encode() for k, v in new.items())
rep_b = body + add + tail
assert rep_b.startswith(body)                         # served table untouched
rep_name = 'morph-reports-%s.js' % h16(rep_b)
open(A + rep_name, 'wb').write(rep_b)

app_old = 'app-b8abb84d05187343.js'
app = open(A + app_old, 'rb').read()
app = rep(app, b'"./morph-reports-n8zUmApA.js"', b'"./' + rep_name.encode() + b'"')
app = rep(app, b'o==="failed"?"The report for this image could not be loaded.":"Loading the report..."',
          b'o==="failed"?"The report for this image could not be loaded.":o==="ready"?"No report has been written for this image yet.":"Loading the report..."')
app_name = 'app-%s.js' % h16(app)
open(A + app_name, 'wb').write(app)

ent_old = 'index-8a784d9ccbb4187a.js'
ent = open(A + ent_old, 'rb').read()
ent = rep(ent, app_old.encode(), app_name.encode(), 3)
ent_name = 'index-%s.js' % h16(ent)
open(A + ent_name, 'wb').write(ent)
print(json.dumps({'reports': rep_name, 'new_keys': len(new), 'app': app_name, 'entry': ent_name, 'entry_old': ent_old}))
