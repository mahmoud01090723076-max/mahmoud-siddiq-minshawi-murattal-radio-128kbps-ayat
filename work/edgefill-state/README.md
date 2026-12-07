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
word heard اما against امن, below every rung, and the head window recovers the word at the containment
rung on امنه) and 039038 in both editions (ولان against ولئن, which is the ayah's own word split into
ولا ان with the hamza seat written as an alef: skeleton rung under rule 151, not below every rung).
The other 45 are cleared on the count alone, both edges passing a rung. That split is the answer to
"how much of this is an edge problem": four, and two files.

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
27 row-editions, and every one of them recovers the word: 7 at the exact rung, 5 light-normaliser,
12 skeleton, 3 containment. Nothing was left unrecovered once the ladder was applied to a joined run
(rule 151) - before that, 4 rows read as misses, and all 4 were splits the token-by-token ladder could
not see. The strict head-edge set - first edge below every rung - is now 2 row-editions over 1 file:
039009 in both editions, and the window recovers both, on امنه at the containment rung.

## Rule 151: the ladder is applied to a joined run, not to one heard token
The ladder in the token-by-token form can only compare one heard token with one reference word. A split
turns one reference word into several heard tokens - اف من for افمن, ولا ان for ولئن - so no single
heard token ever matches and the row reads as below every rung however plainly the word is there. That
is a defect of the instrument, not a fact about the audio, and it hid two head-edge rows.

The fix: grade every contiguous run of heard tokens up to four against the single reference word, join
the run, and take the best rung; on a tie take the shortest run, so a single exact token is never
reported as a long run that merely contains it. Anchoring matters - a first edge only tries runs that
start at the first heard token, a last edge only runs that end at the last one, otherwise a word from
the middle of the transcript gets credited as the edge.

The hamza seat is folded the way the rest of the pipeline folds it (ئ to ي, ؤ to و, as in
tools/spangate.py and tools/nonword.py), and the skeleton then drops the glide. That is what closes
ولئن against ولا ان: w-l-a-n against w-l-'-n is the same skeleton once the seat is folded.

Measured on part 39, every row-edition where the transcripts are held (152): 11 edge grades move, all
upward, none downward, and 0 verdicts move. 039019, 039022, 039024 and 039052 at both editions move
from containment to light-normaliser because اف من is the split of افمن; 039038 at both editions moves
from below every rung to skeleton; 039048 at both editions moves from edit-distance to skeleton on
يستهزيون against يستهزون. The form is a strict relaxation - every token-level match is still a run of
length one, and the seat fold is applied to both sides - so it can promote a rung and cannot demote one.

## Rule 152: a muqatta'at opening is read as the names of its letters - two conditions, and the version that failed
The wrong version, kept because the failure is the argument: check only that the head word's letters all
fall inside the muqatta'at letter set. That clears أَلَّا as well, because stripping it leaves الا and
every letter of it is a muqatta'at letter. S2 caught it in the Mansour tree the only way such a thing
can be caught - the pass count moved from 119 to 120 of 124 with no audio change, and a count that moves
without the audio moving is the tell.

The rule that holds needs both conditions: the head word, after stripping, must be one of the muqatta'at
forms (الم, المص, المر, الر, كهيعص, طه, طسم, طس, يس, ص, حم, عسق, ق, ن), and it must carry no fatha, damma,
kasra, shadda or tanwin, because a muqatta'at is written with madda, sukun or a dagger alef and never
with a vowel. Under both, 013001's الٓمٓرٓ clears and 011002's أَلَّا stays open. This lane is on the
two-condition form; 040001 in both editions still clears, on the form حم with the raw word حم and the
vowel test passed, and both are recorded in the row.
040001 is ayah 1 of surah 40: حم. The reciter reads it aloud as the letter names, حا ميم, and the
recogniser writes that as one token, حاميم. No rung of the ladder reaches that - حاميم does not start
with حم once the alef is in the way, and the skeletons حمم and حم differ - so the row read as below
every rung on both edges while being exactly the ayah. The rule: expand a reference word that is made
only of muqatta'at letters into its letter names and grade the heard run against that expansion at rung
1, named letter-names so a reader sees which rung carried it. 040001 clears on it in both editions.

## The tail window (the mirror of the head window, and it was needed on the first table)
040061 at 64k: the whole-file read transcribed the first half of the ayah and then emitted one junk
token, 10 of 20 words with the transcript ending at 32.0 s of a 31.06 s file. The audio is intact - mean
level -28.4 dB in the first ten seconds, -28.4 in the second, -30.7 in the last, both editions, and
31.055 s in both. A window read from 16.06 s to the end renders the ending and lands on the ayah's last
word يشكرون at the exact rung. So the row is cleared on a named tail-window measurement, not left
unexamined and not called a defect.

Settings: 15 s before the end first, 25 s only if the 15 s window does not carry the word, VAD off,
condition_on_previous_text=False. It is applied only to a row whose last edge is below every rung - a
window on a passing rung proves nothing the whole-file read did not already say. A tail miss with no
window stays unexamined (rule 149), and the note says so.

## Improvement is not agreement, and this lane can only measure the first
The regrade with rule 151 re-reads a table with a better instrument. It cannot measure agreement: best_run
always evaluates the single heard token as a run of length one, which is the token-by-token candidate
itself, and the seat fold is applied to both sides of every comparison, so it can create a match and
cannot destroy one. rank_new is therefore less than or equal to rank_old by construction, and "0 downward"
is a guard on the implementation rather than a finding about the data. That guard is live: with the run
form deliberately broken so it no longer tries a single token, the same loop over the same transcripts
reports 10 downward movements and names them (022018 first edge both editions exact to below-threshold,
022034 at 64k last edge edit-distance to below-threshold, 022065 at 64k first edge exact to
below-threshold, 043053 at 64k last edge containment to below-threshold).

So where the regrade differs, it claims improvement, not agreement. What that leaves unmeasured is
agreement itself, and where that measurement exists matters by tree. On the Mansour tree (S6's, surah
files) agree.py now exits 2 with "nothing compared - NOT a pass" when it compares nothing, and a
companion work/tools/agree_reads.py compares graders against the rows that tree actually stores, the
whole-file reads under work/<READSRC>/<ED>/ with expected words from the reference: its clean run is 9
read files and 18 edge comparisons with 0 mismatches, and --inject breaks one of the graders rather than
the heard word - the only form that proves anything - printing MISMATCH on 018001 and exiting 1. That is a
sample, not the fleet. On this tree (Minshawi parts) there is no cross-grader agreement measurement at
all. So the sentence this README can support is: improvement is measured here, agreement is measured on
18 comparisons in the Mansour tree, and neither tree may claim agreement where no second grader has been
compared.

## A count derived from prose is a count of prose
The cleared population of the seven other-lane tables is 153 row-editions: spans_022 52,
spans_043_part56 24, spans_044 16, spans_045 6, spans_045_part56 18, spans_046 25, spans_047 12. Every
one of them carries a note; 0 carry none. An earlier note-count of 6 "split" rows in this README
described what the notes happened to say, not the population, and it was wrong by a factor of nine. State
the population as the rows read, per table, and say how many carry no note.

## Rule 152 is kept out of the plain clean total
A row whose edge passes only on the letter names of a muqatta'at opening is marked passes_on in its
read_counts block, and its note says the pass rests on rule 152. spans_040 has two such row-editions
(040001 both editions), so its clean total is 129 on the ordinary ladder plus 2 on rule 152, not 131
flat.

## Which tree a row belongs to
Every row, table and count in this README is the Minshawi murattal (parts 39-47 here, cut from the part
files p45-p51). The Mansour tree's files are spans_NNN over surahs and are S6's and w13's. Two trees
number their files spans_NNN, so a number written without its tree is the same failure as a number
written without its instrument.

## The regrade is reproducible from the transcripts alone
spotagg.py recomputes both ladders from the stored transcript on every run, so every number in this
README about the regrade can be reproduced from the transcripts without depending on any stored grade
field. The per-row grade fields the first version of the reader wrote are stripped from the spot files
for exactly that reason: a field that its own transcript does not reproduce looks like evidence and is
not, and a field nobody should read is better absent than labelled.

## The rule-151 regrade of the seven other-lane tables, closed
All 153 cleared row-editions read from the delivered files, both ladders applied to the same transcript,
so the only difference between them is the form and never the read. Per table - rows read, edge grades
moved, pass-line crossings, verdict movements:

  spans_022            52   13   1   0
  spans_043_part56     24   10   3   2
  spans_044            16    6   2   2
  spans_045             6    0   0   0
  spans_045_part56     18    2   2   2
  spans_046            25    6   2   0
  spans_047            12    3   0   0
  total               153   40  10   6

Six verdict movements, three files, two classes and nothing new: 043087 in both editions on the split
with the hamza seat written as an alef (the 039038 case), and 044001 and 045001 in both editions on the
muqatta'at letter names of حم (rule 152 in its two-condition form). Zero downward, which as stated above
is a guard on the implementation and not a measurement.

Two cautions this regrade earned, both of which will recur. First, the vowel test has to read the raw
reference word before normalisation: our normaliser strips every mark, so a normalised word looks valid
and has silently destroyed the evidence. Any class that needs to know what marks a word carried hits
this, and hits it silently. Second, a decision made in two places will disagree: the rule-152 fix went
into the writer first and the aggregator kept its own copy, so the aggregate was wrong until both were
passed the rule. One rule, one implementation, and the aggregator calls it rather than re-deriving it.

The spot files hold the transcript and the table's own verdict, nothing else. Every number above comes
from spotagg.py recomputing both ladders from those transcripts on each run, so the regrade is
reproducible from the transcripts alone and depends on no stored grade field.

## Rule 152 has one implementation per tree, and this is where it lives here
The form set and the vowel list are in work/tools/muqattaat.py on this branch, and rederive.py imports
them rather than keeping its own copy. The choice, since w13 asked for one: the Mansour tree is not
mounted beside this one, so rederive.py cannot import edgeclass.muqattaat_form. The constants are
identical - 14 forms including عسق, which w13's first copy was missing because عسق opens 042002 and a
derivation from "the first word of the opening ayah" only ever sees حم - and if the two trees are ever
co-mounted, rederive.py should import edgeclass and this file should be deleted rather than kept in step.

The four cases check out on this tree's own text: المر passes, ألا returns None, عسق passes, and a heard
الا against an expected المر comes out below every rung, so the near miss stays open instead of being
explained away.
