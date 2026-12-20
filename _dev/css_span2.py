a = open('/tmp/served.css', 'rb').read()
b = open('/downloads/index-CP0sVxOR.final-81e932ee.css', 'rb').read()

marker = b'/* clears the fixed action buttons'
i = b.find(marker)
print('appended tail starts at byte %d of %d' % (i, len(b)))
print('appended tail: %r' % b[i:])
head = b[:i]

n = min(len(a), len(head))
p = 0
while p < n and a[p] == head[p]:
    p += 1
s = 0
while s < n - p and a[len(a) - 1 - s] == head[len(head) - 1 - s]:
    s += 1
print('after removing the tail: %d -> %d bytes' % (len(a), len(head)))
print('common prefix %d, common suffix %d' % (p, s))
print('BASE span: %r' % a[p:len(a) - s].decode('utf-8', 'replace')[:400])
print('NEW  span: %r' % head[p:len(head) - s].decode('utf-8', 'replace')[:400])
print('base remainder after span: %d bytes, new remainder: %d bytes'
      % (len(a) - p - s, len(head) - p - s))
