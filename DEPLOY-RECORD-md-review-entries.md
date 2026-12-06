# Deploy record: MD1/MD2 lecture series moved from Browse By Module to Review

Build: ugx-2026-12-06p
App chunk: assets/App-121a1d30.js
Entry: assets/index-e80a46d4.js

What changed, and nothing else:

1. The 34 generated MD1/MD2 entries (20 MD1, 14 MD2, 839 questions) were removed from the tail of the M2 module array (`wy`), which had been giving them the group label "M2 EBMT exam prep" and listing them as EBMT exam-prep modules under Browse By Module.
2. The same 34 entries now live in their own array (`mdEntries`), used only by the derived Chimera view so that view keeps every question it had.
3. 34 Review entries were appended to the Review data (`ms`) as `md1-01` ... `md2-14`: same heading, same source note, questions shown inline under the entry heading, section buttons as question groups, rendered by the existing question component. They use the Review page branch that already exists for entries without lecture text, so no new page layout.
4. The Review tab's group list gained `MD1` and `MD2` so those two groups are listed.

Question text, options, answers, explanations and every other page are untouched; the payload (.bin chunks) was not rebuilt.
