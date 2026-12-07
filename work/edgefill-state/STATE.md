# State at the pause, Monday 7 December 2026, 07:47 EET

Branch wI-edgefill-039-047, both clones (/tmp/out128 = 128k, /tmp/r64 = 64k), working tree clean.

## WARNING - read this before you touch a table
Do not run write_edges.py for a table until all its rows are read in both editions. The writer fills every
row it holds a record for, so a half-read table lands with a partial clean count that reads exactly like a
finished one and survives review. Read the rows, then write.

## The one thing to know before resuming
Nothing here is finished and nothing is broken. spans_039, spans_040 and spans_041 are written, gated and
pushed. spans_042 onward are part-read. Do not run write_edges.py for a table whose rows are not all read
in both editions: it writes every row it has a record for, and a half-read table would land with a partial
clean count that reads like a finished one. Read the rows first, then write.

041025 in both editions is unexamined and stays that way, decided by main: its last word is heard as
خاصرين against the reference خسرين, one substitution plus the dagger alef spoken, and the ladder folds
neither, so the pair sits below every rung and the tail window does not recover it. No class is named for
it, because a rule that explains a near miss stops being a rule and becomes a licence, and one row is not
a body of evidence. What would clear it is the same substitution plus spoken dagger alef recurring across
several rows in several parts and always resolving to the same word - then the class has evidence behind
it and is worth naming. Two unexamined out of a hundred and ten is a recorded, honest state.

## Where the reads stand
128k 272 of 576 with 041 complete (55 rows) and 042 at 15. 64k 266 of 576 with 041 complete. Both readers
were stopped cleanly and are resumable by key, so nothing already read is lost.

## Resume, in order
1. One ASR process only (2 GB box): python3 /tmp/vo/vadoff.py /tmp/vo/phase_128.json /tmp/vo/out_128.json 2
   while 128k is behind, the 64k twin when 64k is. Never two at once.
2. When all 86 rows of a table are read in BOTH editions, in this order:
   python3 /tmp/vo/headwin.py <table>   (head window on every row whose first edge is not exact)
   python3 /tmp/vo/tailwin.py <table>   (tail window, only rows whose last edge is below every rung)
   cd /tmp/r64 && python3 /tmp/vo/write_edges.py <table>
   spangate --require-reads in both clones, diffguard --against origin/main, commit, push, report.
3. Never re-cut. A tail surplus is a reader surplus. A word missing from a file that turns up at the head
   of the next one is a cut fault: report it to main and stop.

## What is already settled and must not be re-derived
Rule 151 (ladder applied to a joined run, anchored at the edge), rule 152 in its two-condition form
(work/tools/muqattaat.py, one implementation, 14 forms including عسق, vowel test on the RAW word), the
head window (3 s then 6 s, 27 of 27 recovered on 039), the tail window (15 s then 25 s, only on a miss),
and the rule-151 regrade of the seven other-lane tables closed at 153 rows: 40 grade movements, 10
pass-line crossings, 6 verdict movements in 2 named classes, 0 downward - reproducible from the
transcripts in /tmp/vo/spot_*.json with /tmp/vo/spotagg.py.

## The wake
wakeschedule-01M979VJPTQNEZVM98PBRGG6ZC, every 15 minutes, opens with the regrade check and the resume
order above. Delete it when 041-047 are pushed.
