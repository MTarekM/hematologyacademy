import re

s = open('/downloads/z299/assets/app-8aa95b89ffcb5f1b.js', encoding='utf-8', errors='replace').read()

# how gr (the ash row array the card builder walks) is defined
for m in re.finditer(r'\bgr=', s):
    print('--- gr= at', m.start())
    print(s[m.start():m.start() + 900].replace('\n', ' ')[:900])
    print()

print('=== occurrences of ashIndex ===')
for m in list(re.finditer(r'ashIndex', s))[:10]:
    print(m.start(), s[max(0, m.start() - 160):m.start() + 200].replace('\n', ' '))
    print()
