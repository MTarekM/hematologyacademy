#!/usr/bin/env python3
"""Patch the answered block so the per-option notes print under the right letter.

Why: the packer builds the notes string in bank order ("A: <note for option 0>
B: ..."), the card permutes the option display order per session and numbers the
letters by display position, and then prints the string verbatim. So the letter
in front of a note names a different option than the one the student is looking
at. The fix is at render: print one line per note, under the display letter of
the option that note describes.

This script does the surgery on the built chunk and nothing else: it writes a
backup, replaces one exact substring, and prints the before and after so the
change is one revert.

    python3 dev/patch_notes_letters.py --chunk step1-xxxxxxxx.js --out /tmp/App-patched.js

Exit 0 patched, 1 target not found exactly once, 2 unusable input.
"""
import argparse, hashlib, os, sys

BEFORE = 'l.distractors?(0,L.jsx)(`p`,{className:`qb-distractors`,children:l.distractors}):null'

AFTER = (
    'l.distractors?(0,L.jsx)(`div`,{className:`qb-distractors`,children:(()=>{'
    'let __segs=String(l.distractors).split(/(?:^|\\s)([A-E])\\s*:\\s*/);'
    'if(__segs.length&&__segs[0].trim()===``)__segs=__segs.slice(1);'
    'let __pairs=[];for(let __i=0;__i+1<__segs.length;__i+=2)__pairs.push([__segs[__i],__segs[__i+1]]);'
    'let __bo=l.options||[];'
    'if(!__pairs.length||__pairs.length!==__bo.length)return l.distractors;'
    'return __pairs.map((__q)=>{let __bi=`ABCDEF`.indexOf(__q[0]),__di=c.opts.indexOf(__bo[__bi]);'
    'return{di:__di<0?__bi:__di,bi:__bi,t:__q[1].trim()}}).sort((__a,__b)=>__a.di-__b.di)'
    '.map((__n)=>(0,L.jsx)(`p`,{children:[(0,L.jsx)(`b`,{children:String.fromCharCode(65+__n.di)+`.`}),` `,__n.t]},__n.bi))'
    '})()}):null'
)


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chunk', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    if not os.path.exists(a.chunk):
        sys.exit('no such chunk: %s' % a.chunk)
    raw = open(a.chunk, 'rb').read()
    if raw.count(BEFORE.encode()) != 1:
        print('target appears %d times in %s' % (raw.count(BEFORE.encode()), a.chunk))
        sys.exit(1)
    backup = a.chunk + '.bak'
    open(backup, 'wb').write(raw)
    out = raw.replace(BEFORE.encode(), AFTER.encode())
    if out.count(AFTER.encode()) != 1 or out.count(BEFORE.encode()) != 0:
        sys.exit('REFUSING: replacement is not exactly once')
    open(a.out, 'wb').write(out)
    print('chunk in     %s  %d bytes  sha256 %s' % (a.chunk, len(raw), sha(a.chunk)))
    print('backup       %s' % backup)
    print('chunk out    %s  %d bytes  sha256 %s' % (a.out, len(out), sha(a.out)))
    print('delta        %+d bytes' % (len(out) - len(raw)))
    print('BEFORE       %s' % BEFORE)
    print('AFTER        %s' % AFTER)


if __name__ == '__main__':
    main()
