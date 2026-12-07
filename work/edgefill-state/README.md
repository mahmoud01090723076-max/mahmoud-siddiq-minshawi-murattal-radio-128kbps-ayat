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

## spans_039 as written (ladder applied)
152 row-editions: 103 clean, 49 cleared, none failed, none negative.

Clean, by the loosest rung the row needed: 68 exact on both edges, 26 skeleton, 3 containment,
6 edit-distance. So 35 row-editions pass only at the skeleton rung or looser, named here so nobody has
to re-derive how much of the clean total rests on the loose end: 039002 (both), 039005 (both), 039015
(both), 039017 (64 only), 039018 (both), 039020 (128 only), 039045 (both), 039055 (both), 039058
(both), 039059 (both), 039061 (both), 039063 (both), 039064 (both), 039065 (both), 039066 (both),
039071 (64 only), 039072 (both), 039074 (both), 039075 (both).

Cleared, split by what cleared it: 4 row-editions cleared on an edge - 039009 in both editions (first
word heard اما against امن, below every rung) and 039038 in both editions (ولان against ولئن, ratio
0.750, below the 0.8 edit-distance rung). The other 45 are cleared on the count alone, both edges
passing a rung. That split is the answer to "how much of this is an edge problem": four, and two files.

## Parameter evidence: condition_on_previous_text
vadoff.py passes condition_on_previous_text=False explicitly. Before that it inherited the library
default True. The lane's evidence that the setting does not move verdicts here is a 20-read sample
(10 files x 2 editions) chosen for class spread: 3 clean, 3 whose last edge was a spelling variant,
3 cleared or flagged (039009, 039059, 039071), 1 more clean. Re-read with the flag False, verdicts
compared rather than token counts: 0 verdict moves, 20 of 20 identical, 039009 and 039071 cleared on
both settings. A sample of clean files only would have proved nothing.

## The count-cleared rows of spans_039, accounted token by token
47 row-editions are cleared on the token count with both edges passing a rung (the 45 count-clears plus
039038 in both editions, which is also an edge clear). Each delta was aligned token by token against the
reference with difflib and classified as fusion (one heard token covering several reference words),
splitting (one reference word heard as several tokens), or substitution (count-neutral).

Result: residual 0 on all 47. Not most - all. 22 fusion tokens, 46 split tokens and 106 count-neutral
substitutions across the 47, and every delta is fully accounted for by the named classes. Examples:
أفمن heard اف من (split, 8 rows), ياعباد heard يا عباد (split), فسلكه heard فسلك هو (split),
الا لله heard الال الله (fusion), الا هو فانيا heard فاننا (fusion). The largest delta, +6 on 039071 at
128k, is six splits.

So part 39 has two edge files (039009 and 039038) and no count problem: the deltas are the reader's
tokenisation, not missing or extra recitation.

## The head window (new standing instrument, spans_039)
What it is: a whole-file read's first token can be a mishearing of the ayah's opening word - the reader
loses the head in the middle of a long transcript. The head window reads only the first N seconds of the
delivered file, VAD off, condition_on_previous_text=False, and asks whether the ayah's first word is
there. It is the mirror of the tail window and the two are not interchangeable: the tail window asks
whose words a surplus is, the head window asks whether the opening word is present.

Settings: 3.0 s first, then 6.0 s only if the 3 s window returns nothing. VAD off. The envelope check
that goes with it uses 10 ms frames at -45 dB, and the envelope is what says whether the cut sits in a
pause.

Rule that travels with it: a window that returns nothing is not evidence of absence, and a window that
returns something which is not the word is not evidence of presence. Those are three different facts -
heard the word, heard something else, heard nothing - and the record must not let one stand in for
another.

Applied to every row whose first edge was not exact, not only to the rows it was expected to rescue:
27 row-editions, 23 recovered the word (7 at the exact rung, 7 skeleton, 9 containment), 4 did not
(039022 and 039038, both editions). The strict head-edge set - first edge below every rung - is 4
row-editions over 2 files: 039009, recovered by the window on the text امنه at the containment rung,
and 039038, which the window did not recover.
