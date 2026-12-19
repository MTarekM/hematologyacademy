import re

s = open('/downloads/z299/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()
for pat in ['morph/deck', 'morph/questions', 'image:', 'plate:', '__poolExtraRaw', 'haMorphReports[t']:
    idx = [m.start() for m in re.finditer(re.escape(pat), s)]
    print('%-18s %3d %s' % (pat, len(idx), idx[:6]))
i = s.find('morph/deck')
if i > 0:
    print('\ncontext:', s[max(0, i - 700):i + 500].replace('\n', ' '))
i = s.find('image:')
print('\nfirst image: context:', s[max(0, i - 400):i + 300].replace('\n', ' '))
