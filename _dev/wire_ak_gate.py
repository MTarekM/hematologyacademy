import re

p = '/downloads/z299/_dev/fold_mrcp_backlog.py'
s = open(p).read()

if 'ak_shape_gate' in s:
    print('already wired')
    raise SystemExit(0)

# 1. import machinery + the hard requirement that the gate exists
anchor = "PACK_ROWS_BEFORE = 5669"
add = '''PACK_ROWS_BEFORE = 5669

# THE ak GATE IS CALLED FROM THE FOLD, NOT REMEMBERED. A row whose ak matches no shape the
# pack already holds, or that reuses an ak another item holds, fails the fold with the row
# named. If the gate file is missing the fold refuses to run at all, so it cannot quietly
# become a script nobody calls.
import importlib.util
GATE = os.path.join(ROOT, '_dev', 'ak_shape_gate.py')
if not os.path.exists(GATE):
    raise SystemExit('STOP: the ak shape gate is missing at %s; the fold will not run without it' % GATE)
_spec = importlib.util.spec_from_file_location('ak_shape_gate', GATE)
akg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(akg)'''
assert s.count(anchor) == 1
s = s.replace(anchor, add)

# 2. call it on every payload's rows, against the pack's own ak map
anchor2 = """        rows = payload_rows(f)"""
add2 = """        rows = payload_rows(f)
        if not akg.check(rows, os.path.basename(f), known=pack_ak):
            raise SystemExit('STOP: %s carries an ak the pack does not hold, or an ak another '
                             'item already holds. The offending row is named above; nothing was written.'
                             % os.path.basename(f))"""
assert s.count(anchor2) == 1
s = s.replace(anchor2, add2)

# 3. the pack's own ak map, built once the pack is loaded
anchor3 = """    by = {str(r.get('id')): r for r in pack}"""
add3 = """    by = {str(r.get('id')): r for r in pack}
    pack_ak = {str(r.get('ak')): str(r.get('id')) for r in pack if r.get('ak')}"""
assert s.count(anchor3) == 1
s = s.replace(anchor3, add3)

open(p, 'w').write(s)
print('fold_mrcp_backlog.py now calls the ak gate on every payload')
