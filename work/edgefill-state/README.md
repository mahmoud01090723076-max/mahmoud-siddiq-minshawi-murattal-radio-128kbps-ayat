# Edge-fill state (spans_039-047), VAD-off delivered-file reads

State files, resumable:
- out_128.json, out_64.json : one record per delivered file read so far, keyed "<edition>|<file>".
- phase_128.json, phase_64.json : the item list, 576 files per edition (526 rows that store no edge
  words in spans_039-047, plus the 50 files carrying the 88 last-edge rows in 029-037).

Continue:
    python3 vadoff.py phase_128.json out_128.json 2 &
    python3 vadoff.py phase_64.json  out_64.json  2 &
Resumable by key. Two workers, cpu_threads 2 each; a third was OOM-killed on this 2 GB box.

When every row of a table is read:
    cd /tmp/r64 && python3 write_edges.py <table>
    then spangate --require-reads in both clones, diffguard, commit, push.

Grading: exact / prefix-split (يا against يايها, اف against افمن) / orthographic (>= 0.8) /
wrong-word, plus reader-surplus: a tail phrase the reader invents (شكرا لكم) after the ayah's own last
word is a reader surplus, not a cut - the grade checks whether the ayah's last word appears among the
last four heard tokens. Muqatta'at rows (الم heard الف لاميم) fail the raw single-token test by construction.
A surplus at a tail never authorises a re-cut; the envelope decides whether anything is there and a
tail-window read decides whose words they are.

## Rule 149 (gate, tree-wide) applied here
A tail miss is a SCREEN, never a verdict. If the ayah's last word is not among the last four heard
tokens the row is written UNEXAMINED, not failed. If it is among them and a surplus follows, the class
is reader-surplus and a pass needs a window read naming whose words the surplus is; without one the row
stays unexamined. Nothing here authorises a re-cut. A window returning the next ayah's first word over
voiced audio is a late cut and goes to main.

## Rule 150
Name the field you mean, read prose too when the fact is recorded as prose, and print could-not-check
rather than a count when the screen cannot tell.
