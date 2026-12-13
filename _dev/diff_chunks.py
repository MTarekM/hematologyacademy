import sys

a = open('/downloads/z299/assets/app-2fd71954e06dea4b.js', 'rb').read()
b = open('/downloads/app-d37eb3d7f1904ea8-cca155a1.js', 'rb').read()

i = j = 0
hunks = []
while i < len(a) and j < len(b):
    if a[i] == b[j]:
        i += 1
        j += 1
        continue
    resync = None
    for L in (512, 256, 128, 64, 32):
        k = b.find(a[i:i + L], j, min(len(b), j + 40000))
        if k >= 0:
            resync = (i, k, L)
            break
    if resync:
        ai, bj, L = resync
        hunks.append((ai, bj, a[i:ai], b[j:bj]))
        i, j = ai, bj
    else:
        i += 1

print('%d hunk(s) between the served z469 chunk and the delivered notes chunk' % len(hunks))
for n, (ai, bj, old, new) in enumerate(hunks, 1):
    print('\n=== hunk %d @base %d (%d B removed, %d B added) ===' % (n, ai, len(old), len(new)))
    print('  OLD:', repr(old.decode('utf-8', 'surrogateescape'))[:600])
    print('  NEW:', repr(new.decode('utf-8', 'surrogateescape'))[:900])
