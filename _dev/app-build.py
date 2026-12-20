#!/usr/bin/env python3
import argparse,hashlib,json,re
from pathlib import Path

def digest(b):return hashlib.sha256(b).hexdigest()
def checked(b,w):
 if digest(b)!=w:raise SystemExit(f'bad SHA: {digest(b)} != {w}')
def apply(b,step,reverse=False):
 checked(b,step['afterSha256' if reverse else 'beforeSha256']); edits=step['edits']; out=[]; prev=0; offset=0
 for v in edits:
  a=v['before'].encode(); c=v['after'].encode(); i=v['byteOffset'];
  if reverse:i+=offset;offset+=len(c)-len(a);a,c=c,a
  if i<prev or b[i:i+len(a)]!=a:raise SystemExit('overlap or changed before-text: '+step['name'])
  out.extend((b[prev:i],c));prev=i+len(a)
 out.append(b[prev:]); result=b''.join(out);checked(result,step['beforeSha256' if reverse else 'afterSha256']);return result

def measure(b):
 values=[m.group(1) for m in re.finditer(rb'[{,]\s*answer:\s*([^,}\n]+)',b)]
 return sum(v==b'0' for v in values),sum(b'?' in v and v.endswith(b':0') for v in values),b.count(rb'\bof these\b')

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True);parser.add_argument('--recipe',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);a=parser.parse_args(); spec=json.loads(a.recipe.read_text()); b=(a.root/spec['base']).read_bytes()
 for step in spec['deltas']:
  result=apply(b,step)
  if apply(result,step,True)!=b:raise SystemExit('inversion mismatch')
  b=result;print(f"{step['name']}: {step['beforeSha256']} -> {step['afterSha256']}; reversal exact")
 counts=measure(b);print('image-bank check: unguarded literal-zero %d; guarded zero fallbacks %d; bare alternative %d'%counts)
 if tuple(spec['requiredCounts'])!=counts:raise SystemExit('image-bank assertion failed')
 a.out.write_bytes(b)
if __name__=='__main__':main()
