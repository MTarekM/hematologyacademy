# `answer` is a zero-based index into `options`

Read this before you touch a keyed answer in either bank.

`answer: 0` means the first option. `answer: 4` means the fifth. There is no
one-based reading in this data, and there never was.

**Three independent proofs, any one of which settles it:**

1. **The value set.** No row in either bank carries `answer: 5`, and `answer: 0`
   is the commonest value in both. At z1027 the Step 1 bank read
   0=1602, 1=1080, 2=1064, 3=1113, 4=1071; the Step 2 CK bank read
   0=730, 1=589, 2=537, 3=556, 4=584. Under a one-based reading, 2,332 rows
   across the two banks would point at no option at all.

2. **The rows that print their own key.** 137 Step 1 rows carry the key in the
   distractor text, as `A: Correct. ...` or `A: Correct: ...`. Under a
   zero-based reading 137 of 137 agree with `answer` (136 of 137 before the
   z1027 rebuild); under a one-based reading, none of them do.

3. **The ITP pair, read correctly.** `s1-mt-4013` served `answer: 4` pointing at
   option 5, "Corticosteroids, because an adult under 30,000 with mucocutaneous
   signs is treated rather than observed", which is what its explanation argued
   for. `s2ck-he-45` served `answer: 1` pointing at option 2, "Splenectomy",
   which is what its explanation said the next step was. Both were correct
   before the rebuild.

**How this went wrong once, on 2026-12-21.** A census read `answer` as one-based
and reported that `s1-mt-4013` and `s2ck-he-45` keyed answers their explanations
contradicted. They did not. A rebuild went out at z1027 keying both at
`answer: "1"` (a string, which no other row uses, and one-based, which no other
row uses); z1028 corrected both to `answer: 0`. The real defect in those two
rows was the 2019 position - steroids alone as first line, splenectomy as the
next step - and nothing else.

**Also:** `answer` is a JSON number in every row. A string `"1"` is not a key,
it is a type error waiting for whichever comparison the app performs.
