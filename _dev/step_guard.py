#!/usr/bin/env python3
"""Guards every Step 1 chunk write runs before the file is minted.

THE STEP GUARD: an item whose step names a DIFFERENT bank must not be written into the Step 1 array.
A step-3 vignette in a step-1 array is a category error, and it is checkable at write time.

Note the shape of the check, because a strict `step == "1"` would refuse the bank as it stands: 2,499
of the served 5,529 items carry no step at all and 10 carry "step1". Those are the bank's normal
state, not a defect. What is refused is a FOREIGN step value - anything that names another bank -
and the population with no step is printed with its size rather than forced to agree.

THE COUNT GUARD: the produced count must equal the count the writer started from plus the ids it
appended, so a silent drop and a silent duplication both stop the write.
"""
FOREIGN = {'2', '2CK', 'usmle2', '3', 'usmle3', 'step2', 'step3', 'step2ck', 'mrcp1', 'mrcp2', '1ck'}
OWN = {'1', 'step1'}


def guard_step1(items, before=None, appended=0):
    foreign = [(x.get('id'), x.get('step')) for x in items if str(x.get('step')) in FOREIGN]
    if foreign:
        raise SystemExit('STOP: %d items in the Step 1 array carry a foreign step: %s'
                         % (len(foreign), foreign[:20]))
    nostep = sum(1 for x in items if str(x.get('step')) not in OWN | FOREIGN)
    ids = [x.get('id') for x in items]
    if len(set(ids)) != len(ids):
        dup = [i for i in set(ids) if ids.count(i) > 1]
        raise SystemExit('STOP: %d duplicated ids in the Step 1 array: %s' % (len(dup), dup[:20]))
    if before is not None and len(items) != before + appended:
        raise SystemExit('STOP: produced %d items from %d served plus %d appended'
                         % (len(items), before, appended))
    print('guard         step: 0 foreign, %d of %d carry no step (the bank\'s normal state), '
          '%d distinct ids' % (nostep, len(items), len(set(ids))))
    if before is not None:
        print('guard         count: %d served + %d appended = %d' % (before, appended, len(items)))
    return True
