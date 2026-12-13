# The five pool report keys and the loops that build them

Correction to the z480 commit message (259c11c), which mislabelled four of the five. The file is
correct and the deploy stands; only the labels in that message were wrong, and a shifted label is how a
report ends up bound to the wrong picture later, so the mapping is written down here with its evidence.

Measured from the served z479 chunk's own declarations, not from position in a list:

| key | loop | the variable is bound to | pool |
| --- | --- | --- | --- |
| `ash:${o.id}:${o.qn}` | `gr.forEach` | `var gr=[...window.__D["data/imgsbaAsh21"].imgSbaAsh21,...]` | ASH Image Bank, written pool |
| `cha:${o.id}:${o.qn}` | `hl.forEach` | `hl=window.__D["data/atlassba"].atlasSba` | Clinical Hematology Atlas |
| `bca:${o.plate}:${o.n}` | `ml.forEach` | `ml=window.__D["data/bcatlas"].bcAtlas` | Blood Cells Atlas |
| `bly:${o.plate}:${o.n}` | `oo.forEach` | `ss=window.__D["data/bainatlas"], oo=ss.bainLym` | Bain lymphoid |
| `bmy:${o.plate}:${o.n}` | `lo.forEach` | `lo=ss.bainMye` | Bain myeloid |

Owner uploads carries no `rk` at all by design: its push (`sec:"ch", grp:"Owner uploads"`) is the one
immediately before `hl.forEach`, which is exactly how a reader scanning backwards attributes `cha:` to
the wrong loop. Read the binding, not the neighbour.
