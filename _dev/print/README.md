# Print builders, committed so a lane expiry cannot take them

Both of these existed only inside an agent sandbox in /downloads. mkprint's own docstring records the last time
that happened: the builder that made the served lecture prints died with the lane that made it, and the guideline
half then had to be reassembled from three Drive uploads.

Copy them out, do not rewrite them. The shas below are the copies committed here.

| file | sha256 | what it is |
|---|---|---|
| mkprint-2026-12-12-canonical-d65b8fbb.py | d65b8fbbf83bbb2139b2e5b44d1b13da23083cd7a9ccfd9bab31a391df9ffd33 | house A4 print builder, one file, embeds inkslice.py ae5aa446af0f6a38afbd6c80f4838a45f8a99af4ad7cd6427358a32bd9240075 and slice.py 4b5e3c2f52c6e4881d98d05710e6e68d24c8ef2db7ed3a712f57225cf5afdb9a; `--version` prints all three |
| render-lecture-formats-110839c2.py | 34cf675344a3300dce00bf6860cd68fdbb4ee54c9d957c257bcf8cbf83ab57ef | the review lane's renderer (reportlab), which produced the 267 served lecture prints |
| render-lecture-formats-223ddb82.py | 3c5b350e8cec3069b8fb0fbac6a51f0ce9d7f0fb0e15fcde3875621f8cd54b0d | earlier revision |
| render-lecture-formats-2433463f.py | c04a89490995378d1bf4623ca0672152b73abfcd63be25c238df80cb605e7f02 | earlier revision |
| render-lecture-formats-ae167783.py | 115d4dce1b3cc5ccf905bcd295feb9c9d5c7b3ec7704ae45c1f7e4ad3b4cccf1 | earlier revision |
| render-lecture-formats-orphanfix.py | d8ce23082bfba3406c44875cee580f41a1e7d0e6efbd1e789224cbf81473f14c | the orphan-heading fix variant |
| render-lecture-formats-ea5eed97.py | ea5eed973ce9b57ab5b6594a1fd56e04bcf72e999a39477838fcb593aa8a77c6 | the writer's revision before the provenance-tail fix |
| render-lecture-formats-accbe745.py | accbe745f6ca5fdda4d0a7ec0cceb933a685e906dd8531c72c4fbbf3e74f9241 | the writer's current revision: prints any non-empty provenance remainder, so a short tail cannot vanish |

Dependencies present in this estate: /usr/bin/wkhtmltopdf (0.12.6 / Qt 5.15.3), reportlab 3.6.8, pypdf 7.1.0.

Which renderer made what: the served prints carry Producer "ReportLab PDF Library", which is render-lecture-formats.py.
mkprint renders through wkhtmltopdf and carries Producer "Qt 5.15.3"; it is a working builder, not the path the 267 came from.
Neither is byte-identical to the other, and neither has been reconciled against a served part yet.

## The writer's revision chain

The writer keeps this chain in a revision log because its workspace has no repository. It belongs here so the
next person can see why accbe745 and not an earlier one:

  34cf6753 (held here as render-lecture-formats-110839c2.py) -> b489b36a (not held) -> ea5eed97 (held here)
  -> accbe745 (held here, the current revision)

What accbe745 changes, measured as a diff against ea5eed97 rather than taken on report: two conditions, the
provenance paragraph and its continuation, from `if len(rest.strip()) > 40:` to `if rest.strip():`. That is the
whole difference. The fault it fixes is that a continuation printed only when the remainder exceeded 40
characters, so a short tail was dropped silently - the same class as the clip it replaced, one layer down.
