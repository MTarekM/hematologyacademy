import json, re, collections

text = open('/tmp/c3.js', encoding='utf-8', errors='replace').read()
i = text.index('var haMorphReports=')
start = text.index('{', i)
depth = 0
for j in range(start, len(text)):
    if text[j] == '{':
        depth += 1
    elif text[j] == '}':
        depth -= 1
        if depth == 0:
            break
served = json.loads(text[start:j + 1])

def shape(k):
    if re.fullmatch(r'a6\d+', k):
        return 'a6<digits> (deck plate filename?)'
    if re.match(r'^(ash|bca|bly|bmy):', k):
        return k.split(':')[0] + ': prefix'
    if '#' in k:
        return 'name with #'
    return 'name'

c = collections.Counter(shape(k) for k in served)
for k, v in c.most_common():
    print('%-34s %4d' % (k, v))
print()
for k in sorted(served):
    if shape(k) in ('name', 'name with #'):
        print('  name key:', k)
print()
print('a6 keys sample:', sorted(k for k in served if shape(k).startswith('a6'))[:8])
print('a6 count:', sum(1 for k in served if shape(k).startswith('a6')))
