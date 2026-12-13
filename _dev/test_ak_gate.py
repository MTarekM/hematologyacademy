import importlib.util

spec = importlib.util.spec_from_file_location('g', '/downloads/z299/_dev/ak_shape_gate.py')
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
pack = g.rows_of('/tmp/ug-pack-plain.bin')
sh = g.shapes_of(pack)
print('ck families:', sorted(sh))
print('ck pack clean:', g.check(pack, 'ck pack', shapes=sh))
print('nr refused:', not g.check(g.rows_of('/tmp/fixture-nr-ak.json'), 'nr', known={}, shapes=sh))
print('dup refused:', not g.check(g.rows_of('/tmp/fixture-dup-ak.json'), 'dup', known={}, shapes=sh))
print('nine accepted:', g.check(g.rows_of('/tmp/fixture-nine.json'), 'nine', known={}, shapes=sh))
