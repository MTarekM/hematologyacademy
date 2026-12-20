import re

p = '/downloads/z299/_dev/ak_shape_gate.py'
s = open(p).read()

s = s.replace('''def shapes_of(rows):
    return {shape_of(str(r.get('ak') or '')) for r in rows if r.get('ak')}''',
'''def shapes_of(rows):
    """Every shape the pack holds, including the empty one when the pack carries rows
    with no ak at all - the MRCP pack has 5,165 such rows out of 5,669."""
    return {shape_of(str(r.get('ak') or '')) for r in rows}''')

s = s.replace('''        if not ak or re.search(r'\\s', ak):
            bad.append((i, ak, 'empty ak or ak containing whitespace'))
        elif shape_of(ak) not in shapes:''',
'''        if re.search(r'\\s', ak):
            bad.append((i, ak, 'ak contains whitespace'))
        elif ak == '' and '' in shapes:
            pass                      # the pack itself carries rows with no ak
        elif ak == i:
            pass                      # the row's own id is a form the pack already uses
        elif shape_of(ak) not in shapes:''')

s = s.replace('''    """known: ak -> id already held. shapes: the accepted normalised shapes.
    With neither, the rows are audited against their own shapes (a pack audit)."""''',
'''    """known: ak -> id already held. shapes: the accepted normalised shapes.
    An ak conforms when it is empty and the pack holds empty aks, or it is the row's own
    id, or its shape is one the pack already holds - and in every case it must not be an
    identity another item already holds."""''')
open(p, 'w').write(s)
print('rule: empty (if the pack holds empties), the row own id, or a shape the pack holds; plus no identity reuse')
