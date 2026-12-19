s = open('/downloads/z299/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()
for pos in (9034990, 9192959):
    print('=== at', pos)
    print(s[max(0, pos - 500):pos + 400].replace('\n', ' '))
    print()
# where are the deck question pools consumed?
for name in ('qf', 'Lf', 'Cf', 'vf', 'Mf'):
    i = s.find(name + ',')
    print(name, 'first use at', i)
