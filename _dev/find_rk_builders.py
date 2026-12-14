import re

text = open('/downloads/z299/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()
print('occurrences of rk: template assignments:')
for m in re.finditer(r'rk:`', text):
    print('  at', m.start(), text[max(0, m.start() - 120):m.start() + 90].replace('\n', ' '))
print()
print('occurrences of ashIndex / io as a filter (new Map(io):')
for m in re.finditer(r'new Map\(io', text):
    print('  at', m.start(), text[max(0, m.start() - 200):m.start() + 260].replace('\n', ' '))
print()
print('__poolExtraRaw uses:', len(re.findall(r'__poolExtraRaw', text)))
for m in re.finditer(r'__poolExtraRaw', text):
    print('  at', m.start(), text[max(0, m.start() - 100):m.start() + 120].replace('\n', ' '))
