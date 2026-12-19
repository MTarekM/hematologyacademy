#!/usr/bin/env python3
"""What has this lane folded for a family, and when?

Answers from the lane's own git log, which is the record that already existed while two lanes measured pre-fold parts
this morning. Usage: folded-query.py <keyword> [--since YYYY-MM-DD] [--root /downloads/z299]
Prints one line per matching commit: short sha, date, and the subject.
"""
import argparse,subprocess,sys
ap=argparse.ArgumentParser(); ap.add_argument('keyword'); ap.add_argument('--since',default='today 00:00'); ap.add_argument('--root',default='/downloads/z299'); ap.add_argument('--max',type=int,default=40)
a=ap.parse_args()
out=subprocess.check_output(['git','-C',a.root,'log','--since',a.since,'--pretty=%h|%ad|%s','--date=format:%H:%M','--all'],text=True)
import re
toks=[t for t in re.split(r'[^a-z0-9]+',a.keyword.lower()) if t]
hits=[l for l in out.splitlines() if all(t in l.lower() for t in toks)]
print('%d commit(s) since %s mention all of %r'%(len(hits),a.since,toks))
for l in hits[:a.max]: print(' ',l)
if len(hits)>a.max: print('  ... %d more'%(len(hits)-a.max))
