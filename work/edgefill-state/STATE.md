# State at the pause, Monday 7 December 2026, 07:47 EET

Branch wI-edgefill-039-047, both clones (/tmp/out128 = 128k, /tmp/r64 = 64k), working tree clean.

## The one thing to know before resuming
Nothing here is finished and nothing is broken. spans_039 and spans_040 are written, gated and pushed;
spans_041 is NOT written because its rows are only part-read. Do not run write_edges.py for 041: it
writes every row it has a record for, and a half-read table would land 041 with a partial clean count
that reads like a finished one. Read the rows first, then write.

## Where the reads stand
128k 255 of 576, 041 at 49 of 86. 64k 242 of 576, 041 at 45 of 86. The reader was stopped cleanly and is
resumable by key, so nothing already read is lost.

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
