import json, re, collections

s = open('/downloads/z299/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()

i = s.index('gr=[')
j = s.index(',Ig=6e5', i)
body = s[i + 4:j]
names = re.findall(r'\.\.\.\s*([A-Za-z_$][\w$]*|window\.__D\["[^"]+"\]\.[A-Za-z_$][\w$]*)', body)
print('gr spreads', len(names), 'distinct', len(set(names)))
inline = [n for n in names if n.startswith('window.')]
print('inline', len(inline), inline[:3])

packs = collections.Counter()
unresolved = []
for n in names:
    if n.startswith('window.'):
        packs[re.search(r'__D\["([^"]+)"\]', n).group(1)] += 1
        continue
    found = None
    for mm in re.finditer(r'[,;]' + re.escape(n) + r'=', s):
        tail = s[mm.end():mm.end() + 300]
        mm2 = re.search(r'__D\["([^"]+)"\]', tail)
        if mm2:
            found = mm2.group(1)
            break
    if found:
        packs[found] += 1
    else:
        unresolved.append(n)

print('packs referenced by gr:', len(packs))
for k, v in sorted(packs.items(), key=lambda x: x[0]):
    print('   %-24s x%d' % (k, v))
print('unresolved', len(unresolved), unresolved[:10])
json.dump({'names': names, 'packs': dict(packs), 'unresolved': unresolved}, open('/tmp/gr_packs.json', 'w'))
