a = open('/tmp/served.css', 'rb').read()
b = open('/downloads/index-CP0sVxOR.final-81e932ee.css', 'rb').read()
print('bytes %d -> %d (%+d)' % (len(a), len(b), len(b) - len(a)))
n = min(len(a), len(b))
p = 0
while p < n and a[p] == b[p]:
    p += 1
s = 0
while s < n - p and a[len(a) - 1 - s] == b[len(b) - 1 - s]:
    s += 1
print('common prefix %d, common suffix %d' % (p, s))
print('\nBASE span (replaced):')
print(repr(a[p:len(a) - s].decode('utf-8', 'replace')))
print('\nNEW span (replacement plus appended):')
print(repr(b[p:len(b) - s].decode('utf-8', 'replace')))
