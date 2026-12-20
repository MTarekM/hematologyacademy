import gzip
import json

pt = open('/tmp/ug-pack-plain.bin', 'rb').read()
d = gzip.decompress(pt)
print('gunzipped', len(d), 'bytes')
o = json.loads(d)
print('type', type(o).__name__)
if isinstance(o, dict):
    print('keys', list(o)[:8])
    for k, v in list(o.items())[:4]:
        print(' ', k, type(v).__name__, (len(v) if hasattr(v, '__len__') else v))
        if isinstance(v, list) and v and isinstance(v[0], dict):
            print('   first row fields:', sorted(v[0]))
            print('   sample:', json.dumps(v[0])[:320])
        elif isinstance(v, list) and v and isinstance(v[0], str):
            print('   sample str:', v[0][:160])
elif isinstance(o, list):
    print('rows', len(o), 'fields', sorted(o[0]))
    print('sample:', json.dumps(o[0])[:320])
