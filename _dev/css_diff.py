import difflib

a = open('/tmp/served.css', encoding='utf-8', errors='replace').read()
b = open('/downloads/index-CP0sVxOR.final-81e932ee.css', encoding='utf-8', errors='replace').read()
print('bytes served %d -> built %d (%+d)' % (len(a), len(b), len(b) - len(a)))
print('braces { served %d built %d' % (a.count('{'), b.count('{')))
print('semicolon count served %d built %d' % (a.count(';'), b.count(';')))
lines = list(difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm='', n=1))
print('--- unified diff (%d lines) ---' % len(lines))
for l in lines:
    print(l[:200])
