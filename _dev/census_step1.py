import json, subprocess

BASE = 'https://mtarekm.github.io/hematologyacademy/'


def get(n):
    subprocess.run(['curl', '-sS', '-L', '--max-time', '110', '-o', '/tmp/x.bin', BASE + n], capture_output=True)
    return open('/tmp/x.bin', 'rb').read().decode('utf-8', 'replace')


a = get('step1-8edc3281.js')
b = get('step1-subtopics-8ad99f21.js')
rows = json.loads(a[a.index('['):a.rindex(']') + 1])
st = json.loads(b[b.index('{'):b.rindex('}') + 1])
print('step1 rows', len(rows), 'distinct ids', len({r['id'] for r in rows}))
print('subtopics top keys', list(st.keys()))
for k, v in st.items():
    if isinstance(v, list):
        print('  list', k, len(v), (list(v[0].keys()) if v and isinstance(v[0], dict) else v[:2]))
    elif isinstance(v, dict):
        print('  dict', k, list(v.keys())[:6])
ids = {r['id'] for r in rows}
assigned = set(st.get('assignments') or {})
unfiled = set()
for key in ('unfiled',):
    for item in st.get(key) or []:
        if isinstance(item, dict):
            i = item.get('id') or item.get('row_id')
            if i:
                unfiled.add(i)
print('assigned', len(assigned), 'unfiled', len(unfiled))
print('rows with neither:', len(ids - assigned - unfiled))
print('assignments with no served row:', len(assigned - ids))
