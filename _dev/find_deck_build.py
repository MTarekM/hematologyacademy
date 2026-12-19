import re

s = open('/downloads/z299/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()
for name in ['deckMorphQuestions', 'morphQuestions', 'deckMorphImages', 'deck2Questions', 'morphImages']:
    idx = [m.start() for m in re.finditer(name, s)]
    print('%-20s %3d %s' % (name, len(idx), idx[:8]))
i = s.find('qf.forEach')
print('\nqf.forEach at', i)
if i > 0:
    print(s[i:i + 900].replace('\n', ' '))
i = s.find('Lf.forEach')
print('\nLf.forEach at', i)
if i > 0:
    print(s[i:i + 700].replace('\n', ' '))
i = s.find('Cf.forEach')
print('\nCf.forEach at', i)
if i > 0:
    print(s[i:i + 700].replace('\n', ' '))
