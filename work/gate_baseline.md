# Known gate baseline, and two corrections

`tools/coverage.py --gate` on main prints these. Any lane should expect **rc 20** until they are worked through.

| exit | count | what it says |
|---|---|---|
| 20 | 24 units | deficit units, pair as the unit - 21 short in both editions, 3 master-edition rows short beside a 64k twin that is not short |
| 37 | 573 | cleared row-editions citing neither a number nor an owner message id |
| 38 | 25 | positive verdicts on a pass that stops more than 1.5 s before the end of the audio |
| 39 | 686 | positive verdict with a count BELOW the ayah on a whole-file pass only |
| 40 | 308 | rows naming "unknown" as the method that produced their count |
| 31 | 1279 | recorded reference sha(s) that are not the committed reference |

A work/-only branch cannot move published audio, so these FAILs are main's and not the branch's.

## Correction 1: parts 7 to 11 do have span rows

I reported them absent from a truncated listing. They are there: part 7 has 81 rows, part 8 67, part 9 53,
part 10 52, part 11 64. The boundary listening check therefore covers parts 1 to 11.

## Correction 2: the 24 per cent provenance figure is withdrawn as an inference

Counting each candidate read's word midpoints inside each of spans_002's 286 ayah windows: 002001.json
286/286, 002001.before_gaps.json 272/286, 002001.clean.json 68/286, 002001.restored.json 67/286. The counts
are real; the conclusion drawn from them was not. A subset read that drops 580 words spread across most
ayahs matches only on the ayahs with no drop, which is exactly what 68 of 286 looks like. Re-measurement by
another lane shows all four carry the same sha1_12 and read_at, every pair matches at 98.7 to 100 per cent,
and clean is a strict subset of base (6,324 of 6,325 normalised words in sequence).

What survives: clean carries 580 named `dropped_tokens` entries with reasons against a 128-word difference
from its base, so its own ledger overstates the drop by 452 and reconciles to no single file pair. **The file
cannot be audited from its own record.** That is a record defect, not an audio one - 002 has no published
audio.

Open between two lanes: one reports the cut used restored.json, while the per-ayah count puts base at 286/286
and restored at 67/286. Either tokens_heard was not derived from the read that cut, or restored was rebuilt
after the cut. Settling it needs the read's own hash on the span row, and the row does not carry one.
