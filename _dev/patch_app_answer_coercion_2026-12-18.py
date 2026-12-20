#!/usr/bin/env python3
"""Coerce the answer field at the three sites main named, and drop the row instead of defaulting to 0.

Ordered 17 December 2026 (21:45, scope settled 21:46, widened to three sites at 21:47). The twelve
sites that default a bad answer to index 0 are listed in _dev/NOTE-step1-answer-coercion-2026-12-18.md.
Three change: the pack-row view model oa(), the Step 1 bank loop (__UGDATA) and the Step 2 CK bank
loop (__S2DATA). The other nine keep the default because their input is local data no fold writes.

WHY THE TWO GUARDS AROUND oa(): oa() now returns null for a row whose answer is not a number in range.
Three call sites dereference its result without a guard, so the drop is completed rather than left to
crash: the question renderer Mn() returns nothing for a null row, the two filter predicates test the
row before reading it, and Ia() gains the null test its callers already assumed. A drop that throws is
not a refusal, it is a blank page.

usage: patch_app_answer_coercion_2026-12-18.py --in FILE --out FILE
"""
import argparse, re, subprocess, sys

BEFORE = {
 'oa_head':   'function oa(a){let t=String(a.step||"")',
 'oa_answer': 'answer:typeof a.answer=="number"?a.answer:0,rationale:a.explanation||""',
 'Mn':        'function Mn({q:a}){return(0,e.jsx)(Je,{q:a})}',
 'Ia':        'function Ia(a){let t=a&&typeof ',
 'ug_loop':   '(window.__UGDATA||[]).forEach(o=>{t.push({id:o.id,ak:o.ak,q:{n:o.n,topic:o.topic,stem:o.stem,ask:o.ask,options:o.options,answer:typeof o.answer=="number"?o.answer:0,',
 's2_loop':   '(window.__S2DATA||[]).forEach(o=>{t.push({id:o.id,ak:o.ak,q:{n:o.n,topic:o.topic,stem:o.stem,ask:o.ask,options:o.options,answer:typeof o.answer=="number"?o.answer:0,',
 'pred_ug':   'let v=oa(E);return Mt(w,Za(v))&&Ct(C,Ia(v))',
 'pred_mrcp': 'let B=oa(x);return Mt(p,Za(B))&&Ct(f,Ia(B))',
}
# Number(null) is 0 and Number("") is 0, so a plain Number() coercion would turn an ABSENT answer into
# option A - the same plausible wrong answer this change exists to remove, wearing a number. The raw
# value must be a number or a non-blank numeric string before it is coerced at all.
COERCE = ('let _v=%s&&%s.answer,_a=(typeof _v=="number"||typeof _v=="string"&&_v.trim()!="")?Number(_v):NaN;'
          'if(!isFinite(_a)||_a<0||_a>=(%s&&%s.options?%s.options.length:0))return;')
AFTER = {
 'oa_head':   'function oa(a){let _v=a&&a.answer,_a=(typeof _v=="number"||typeof _v=="string"&&_v.trim()!="")?Number(_v):NaN;if(!isFinite(_a)||_a<0||_a>=(a&&a.options?a.options.length:0))return null;let t=String(a.step||"")',
 'oa_answer': 'answer:_a,rationale:a.explanation||""',
 'Mn':        'function Mn({q:a}){return a?(0,e.jsx)(Je,{q:a}):null}',
 'Ia':        'function Ia(a){if(!a)return"";let t=a&&typeof ',
 'ug_loop':   '(window.__UGDATA||[]).forEach(o=>{' + (COERCE % ('o','o','o','o','o')) + 't.push({id:o.id,ak:o.ak,q:{n:o.n,topic:o.topic,stem:o.stem,ask:o.ask,options:o.options,answer:_a,',
 's2_loop':   '(window.__S2DATA||[]).forEach(o=>{' + (COERCE % ('o','o','o','o','o')) + 't.push({id:o.id,ak:o.ak,q:{n:o.n,topic:o.topic,stem:o.stem,ask:o.ask,options:o.options,answer:_a,',
 'pred_ug':   'let v=oa(E);return v&&Mt(w,Za(v))&&Ct(C,Ia(v))',
 'pred_mrcp': 'let B=oa(x);return B&&Mt(p,Za(B))&&Ct(f,Ia(B))',
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--in', dest='inp', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    s = open(a.inp, encoding='utf-8').read()
    for k, v in BEFORE.items():
        n = s.count(v)
        if n != 1:
            raise SystemExit('STOP: the %s site occurs %d times, expected exactly 1 - the chunk is not the one this patch was written against' % (k, n))
    for k, v in BEFORE.items():
        s = s.replace(v, AFTER[k], 1)
    left = s.count('answer:typeof')
    if left != 11:
        raise SystemExit('STOP: %d default sites remain, expected 11 (14 before, 3 changed)' % left)
    for k, v in AFTER.items():
        if s.count(v) != 1:
            raise SystemExit('STOP: the %s change is not present exactly once after patching' % k)
    print('patched    3 sites coerced and dropping, 2 guards (Mn, Ia) and 2 predicates added')
    print('           answer:typeof sites 14 -> %d, the other nine untouched as ordered' % left)
    open(a.out, 'w', encoding='utf-8').write(s)
    print('written    %s (%d B)' % (a.out, len(s.encode())))


if __name__ == '__main__':
    main()
