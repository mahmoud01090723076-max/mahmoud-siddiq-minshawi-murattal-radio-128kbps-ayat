Sheikh محمود صديق المنشاوي — murattal, as broadcast by Egyptian Quran Radio.

Cut per ayah at 44100 Hz.

BEFORE YOU REPORT ANYTHING ABOUT THIS TREE: say which clone and which commit you read it from, and carry
that commit with any claim about a file's content. Four separate false alarms on the night of 6-7 December
2026 came from reading a working tree on an older main and reporting it as the tree: a reference file that
was already on main, a README split that did not exist, and a 64k push that had landed. If a report does not
name its commit, treat it as unverified until it does.

The masters are 48000 Hz from misrquran.gov.eg.
THE TWO CLONES AND THE EDITION ASYMMETRY

Read this before writing a table.

- What the table is. One file per surah in work/, carried in BOTH repos, whose row carries a
  128 block and a 64 block. Neither repo's copy is authoritative for both editions: before the
  union, each copy held only the edition that was read in that clone, and the other edition's
  block was absent rather than wrong. An absent block reads as "not read", which is a state, and
  a copied one reads as "read", which may be a lie.
- The measured state. The gate's cross-clone census at origin/main on 2026-12-07 compared 205
  work/*.json across both clones: 75 differ, 67 of them span tables; 1,225 row-editions are read
  on one side and blank on the other; 995 are read on both sides with the same verdict and
  different other fields; 308 are read on both sides with different verdicts. Most of those 308
  are not disagreements at all: 29 of the first 39 both-edition pairs are exact column swaps,
  repo A's 128 verdict equal to repo B's 64 verdict and the reverse, which is a writer keying
  editions by position instead of by name.
- The rule that follows. A table write keys editions by name and never by position. A writer
  that cannot name the edition it is writing will either blank the other edition or fill the
  wrong one, and in both cases the result looks like a read.
- The detection test, with its differ-condition. A pair is swapped when a128 equals b64 AND a64
  equals b128 AND the two verdicts differ. A pair whose two blocks are identical is unfalsifiable
  and must be excluded rather than corrected: wA has 20 such rows where both editions genuinely
  read the same counts, a four-word basmala reading as four words at both bitrates. Correcting
  those would invent a disagreement.
- The repair rule. Union by taking the block that carries a read from whichever repo has it, name
  conflicts rather than picking them, and require the post-repair comparison to report zero fills
  and zero swaps. A union that reports neither number has not been tested; it has only been run.

21. A commit that replaces audio rewrites the plan in the same commit. bb1e3ed
    created 003153 and 003154 with their plan; 4584dfb moved the 003153|003154
    boundary 43.5 s earlier, replaced both binaries and edited spans_003.json,
    but left plan_span behind. Nothing compared plan to file until the
    whole-tree check did, hours later. The audio and the plan move together or
    neither moves.

22. A pair whose deltas cancel to within one frame is rounding; a pair whose
    deltas cancel to a real number is a boundary that moved. wF measured 12
    equal-and-opposite pairs on part 56, every one plus or minus one sample:
    mp3 frame rounding. 003:153|154 cancelled to 1,920,776 samples. The test is
    not whether a pair is equal and opposite, it is what the pair sums to.

23. A delta past tolerance fails the row, but it has two possible causes: a bad
    cut or a stale plan. The words either side decide which, and the gate names
    the one it believes. A stale plan whose delta lands INSIDE tolerance is
    invisible to this rule; nothing in the build currently detects it.

24. A whole surah's table is work/spans_<surah>.json. A slice of a surah cut
    from one part and completed by another is work/spans_<surah>_part<NN>.json.
    A table never takes a name that already exists on main; if the name is
    taken, the table is a slice and its name says which part it came from.
    Every row carries its own surah field regardless of the file name.

25. A converter must detect a read record by SHAPE, not by one key name: n or
    heard_words present with instrument, verdict and transcript. If a record
    already names its instrument, skip the row. If the shape is right and the
    key is old, move it rather than rewriting it. Never write a placeholder over
    a populated record. c6985f9 replaced 48 tables' populated "read" records
    with anonymous counts because its test asked only for "read_counts".

26. Instrument strings are not standardised and must not be retro-standardised.
    A table naming "readcheck.read_file (tools/ pipeline 09b3ba5, whole-file
    pass)" is telling the truth about which reader ran. A mass rewrite of
    instrument strings across 105 tables is the same operation that destroyed
    evidence, and tidiness is not worth the risk. The census accepts any
    non-empty instrument naming a reader and a pass type and counts the rest as
    anonymous; future rows use a canonical prefix, past rows keep what they said.

27. The template counter skips empty and null notes explicitly. Rows with no
    note must never be read as a repeat of one another.

28. Rebuilding a table means starting from main's CURRENT file and adding to it.
    A branch of your own is not a base, and a file you produced earlier is not
    main. c6985f9 replaced 48 table files with an older copy from its own branch
    and lost read records, ref_tokens, sample blocks and corrections that main
    already held. Before writing any table, run
    `git cat-file -e origin/main:work/spans_XXX.json` and read the answer.

29. A table is named for the whole surah only when it covers the whole surah.
    A table covering part of a surah is spans_<surah>_part<NN>.json even when no
    whole-surah table exists yet. A surah's completeness is assembled from all of
    its tables: the coverage walk sums them, and refuses a gap or an overlap.

30. The gate accepts both token spellings on read - first_heard/first_expected/
    last_heard/last_expected and first/exp_first/last/exp_last - and normalises
    internally. New tables use the canonical four. No table is rewritten for
    spelling alone.

31. "missing necessary objects" on a push is almost never the commit. It is a
    stale shallow base: the worktree is depth-1 and the commit was made against a
    tip fetched minutes earlier. Refetch, recommit on the current tip, push.
    Never force.

32. A generated table that lives only in an unpushed commit can vanish. Keep
    every generated table's ledger outside the worktree, or its loss is
    permanent. Regenerate from the ledger, never from memory.
    Scope corrected 2026-12-08 (main): this rule is about GENERATED TABLES and
    their ledgers, and it has been read as if it also required a ledger of the
    published files' md5s kept outside the repos. There is no such ledger and
    none was ever written, so nothing may cite rule 32 as evidence that one
    exists. What the build actually has is work/sweep_ledger.json and
    work/exit39_ledger.json, both committed and pushed: the loss this rule was
    written against - a table that existed only in an unpushed commit - is
    answered by the repos themselves, not by a copy outside them. A published
    file's identity is the audio_sha256 on its row, and exit 52 counts that
    population (10,898 of 12,986 entry-editions carry one); the file's bytes are
    recoverable from the commit that added it. A missing digest is filled per
    surah when that surah is next touched, never backfilled (rule 212).

33. A surah table is proved by arithmetic, not by the envelope: its files must
    fill the gap between the previous surah's last row end and the next surah's
    first row start, with nothing missing and nothing counted twice.

34. A check that screens a fraction must FAIL or PRINT THE FRACTION. It may
    never pass quietly on a subset. The 70.6 percent, the 71 "unscreenable"
    tables and the 3,176 screened rows were one defect three times: a check that
    silently narrowed its own input and reported the narrow result as the whole.
35. The transcript field is a closed vocabulary: whole-file, chunked, stitched,
    windowed. Screens judge the field's VALUE - the leading token before any
    parenthesis - never the prose around it, and the history of the read goes in
    the note. "whole-file (single pass, re-read after a truncated first pass)" is
    a whole-file read; matching the word "truncated" failed a worker for
    describing its own read honestly. A stitched read is not evidence and the
    stitch is itself a source of phantom moved counts; a whole-file single pass
    is. When a transcript is windowed, the row is judged, not cleared.

36. How a row clears when the reader's spelling is not the reference's (wA's
    ladder, in order, stopping at the first that holds): exact spelling; then the
    consonant skeleton - harakat and punctuation removed, weak letters dropped,
    doubled letters collapsed, with and without a leading al- stripped; then the
    ayah's own run of opening words and its own run of closing words found inside
    the file's own head and tail on that skeleton. A row that rests on letter
    names - 019001, where the reader says "kafha ya ain sad" for كهيعص - must say
    so in its note and must not be scored on a count. wG's classes per edition,
    128k then 64k: exact pair 24 and 65, orthographic variant 58 and 51, phrase
    test 12 and 9, muqatta 1 and 1.

37. A wrong measurement is labelled, never deleted. A 64 block identical to the
    128 block - same sample count, br 128000 - is a copy, not a measurement: it
    fails as a copied block with both sample counts printed, and the block stays
    where it is. Deleting another owner's block is how evidence disappears.

38. A three-dot diff has a direction, and the direction is part of the claim.
    `main...branch` on a branch built from an old base reads as thousands of
    deletions and is main's own progress seen backwards. Read it both ways and
    say which one the number came from before calling a branch dangerous.

39. The named waiver, for a head the recogniser cannot spell. When the ayah's
    first word is three letters or fewer, every token after the first matches in
    order and completely, and the block's own tail ends on the ayah's last word,
    a row may be cleared on that waiver - and only then. The row must print all
    three conditions, never a bare "cleared". Its negative test stands: 049:012
    opening on 049:011's tail must still fail, because its tokens after the
    first cannot match. A waiver that fires without the three conditions printed
    is a gate failure.

40. A no-overlap probe proves a repeat ABSENT only when it comes in at or below the
    reference count. A seam with no overlap can also DROP words, so a probe that
    reads short is not a clean row. wL cleared 058007 at 128k on 47 words against
    47 tokens and refused to clear the same row at 64k on 51 against 47, on the
    other edition's evidence: that asymmetry is the rule working, not a puzzle.

43. A branch tip whose tree is identical to main is not a branch. A reader cannot
    tell whether it carried work or was empty, and anything reading it in that
    minute sees main's tables and would report them as the branch's work. The gate
    FAILS on it.

44. A two-repo operation must verify each repo separately, and a call that timed out
    is not a call that completed. One push command covering both repos can finish
    the first and never start the second; the result looks like a decision. After
    every push, ls-remote each repo in its own call.

45. A screen that drops rows must print them by file and edition with the reason,
    the way it prints its open candidates. A count without its rows is the same
    fault one level up: the screen narrows its own input and reports the remainder
    as the whole.

46. "I hold no records" is not evidence until the answering agent confirms its box
    responded normally at the moment it looked. wF answered "I hold nothing" for
    014 and 015 while its box was down, every call returned nothing, and it
    corrected to 306 row-editions ninety seconds later; by then seven tables had
    been written into a column headed "needs the owner's disk" on the strength of
    answers like that. A "none" without that confirmation is unknown, not zero, and
    it must never be counted into a fresh-read total.

47. A conflict resolution is the one place a superset stops being provable and
    starts being asserted, so make it mechanical: compare the blob hash of main's
    file with the blob hash at the base commit the proof used. Equal means main has
    not moved under the branch and the branch's proven-superset file may be taken
    whole with checkout --theirs, the proof named in the merge message. Different
    means the proof no longer describes main: stop and report both hashes.
48. Delivered-against-catalogue is a totals test, and it sees only what a short master
    made short. A master truncated at the head or in the middle whose cuts were
    re-timed to fit shows a normal total and is invisible to it. Per-file duration
    taken as size over bitrate is exact for CBR and drifts for VBR, so state which
    the edition is. What does close the gap in practice: a truncated master
    misplaces every boundary after the cut, so its reads fail to find their ayat in
    a contiguous run rather than here and there. A per-row read is still the only
    instrument that proves a part rather than a total. The 68-part audit of
    2026-12-07 found no truncation: every gap was 6-14 s of preamble plus closing,
    or a range never delivered (parts 6, 51, 58, 61), and the two editions agreed
    within 0.5 s on every part.    A zero is re-checked once before it is sent: the infrastructure around an agent
    can fail while the agent's own disk answers fine, and a false zero looks exactly
    like a real one. (wG, 04:39: the box answered on every count while the sandbox
    had restarted from saved files with background state lost.)

49. A tail gap says how far the last speech sits from the end of the file, and its size is
    a fact about the reader before it is a fact about the audio. Measured on 679
    row-editions across parts 019-024 with every duration read off disk (wG,
    2026-12-07): healthy rows sit between -1.14 s and +0.63 s, the small positive end
    being the reader's last-segment timestamp running past the decoder length. So the
    gate trips at positive beyond 1 s or negative beyond 3 s, and it flags exactly one
    row there, 022054 at -21.87 s, a recogniser loop with the audio intact. The first
    form of this check failed any row whose absolute tail gap exceeded the duration; it
    was proposed from a single case and would have fired on 89 healthy rows. A proposed
    check is a claim about a class, and the class is counted before the check goes in.
50. A row whose last word is timestamped after the file end cannot have that word inside
    the file, so its last-word timestamp is not evidence of coverage. That is 89 of the
    679 above, 13 percent: not wrong rows, rows where one coverage argument is
    unavailable, and a report must not count them as covered by it. The gate prints them
    under --require-tailout so the fraction is visible rather than assumed away.

51. A cleared verdict is a claim that the read is trustworthy, so it cannot be supported by
    evidence that the read failed. If the note's own explanation is a span the reader did not
    produce at all, a phrase heard as nothing, then the word alignment came apart and the row
    is unsettled whatever the verdict field says. Same for a note that explains a count by a
    repeat it could not locate in the audio, or a clearance sitting on a tail gap outside the
    band. Five rows in the build were cleared this way on 2026-12-07: 002049 at -25.57 s with
    34 against 18 and "no adjacent repeat found", 025018 in both editions, 025020, 027007.
    One file read twice and reported as 29 and 33 heard words, both rows cleared, is the same
    fault seen from the other side: two reads of one file cannot both describe what was heard,
    and the gate now fails a heard-count split between editions as its own class.

52. Coverage counts row-editions whose record carries the tokens a boundary test can use, and it has
    three states, not two: measured (the tokens are there), recorded not measured (a per-row record
    exists and its numbers are empty, and the empty field is itself the evidence that nobody wrote
    down what was heard), and unrecorded (no per-row record at all). A conversion pass that turns a
    table-level prose sentence into per-row records with empty numbers moves rows from unrecorded to
    recorded not measured. It does not move one row into measured, and it must not be read as if it
    had. The honest gain is that each row's absence becomes visible instead of hiding inside a
    sentence like "129 files read, 120 clean, 9 flagged".

53. A verdict and the reason given for it are separately checkable, and the reason is the part that
    travels. A cleared row whose note rests on a number the file refutes is a row to reopen even when
    the verdict turns out right: wA measured 002049 at 30.670 s with last speech 29.490 s, so the file
    is complete and the clearance was correct, while the note explained it with a -25.57 s tail gap
    that would put the last word at 56.24 s in a 30.67 s file. A wrong verdict gets caught when
    somebody re-reads the row; a right verdict on an unsound reason gets reused as precedent. The
    remedy keeps the verdict, keeps the old clearance in its own field, and rewrites the reason
    against a measurement. Measure first: duration and last speech settle most rows by arithmetic and
    only a gap consistent with that measurement needs a windowed read.

54. The model for a cleared note is wF's, and it is the best answer we have to a note nobody can
    check: state the two numbers that make the clearance arithmetic and the measured rate that
    connects them. 014001 is 30.71 s and carries 16 words; at the reciter's measured 0.622 words per
    second those 16 words need about 25.7 s, and the 36 the pass wrote would need about 57.9 s, so
    the repetition is in the read and not in the audio. The rates are medians over the table's own
    exact rows (0.622 for 014 over 68 rows, 0.637 for 015 over 149) and live in tools/rates.json so
    the next worker does not re-derive them. A note that says "the repetition is impossible" without
    the numbers is a note that asks to be believed; this one can be recomputed by the reader.
    The gate checks the same arithmetic under --require-dup: a row whose heard words would need more
    seconds than the file has is a duplicated transcript, not a broadcast repeat.

55. A branch exists when the remote resolves its tip, and the way to see that is git ls-remote, or a
    fetch of that ref followed by git cat-file on the tip. A cat-file miss in a clone that only ever
    fetched main proves that this clone never fetched the ref and nothing else. Corrected 2026-12-07:
    wH-084-tok at 80d4d077 was reported as a ghost on a cat-file miss in a main-only clone; ls-remote
    returned it, and it had been on the remote the whole time. The earlier claim that a second push
    had not landed is struck: both cases were the instrument, not the push, and a branch re-pushed
    "fresh" on that basis was work done twice for no reason. Fetch first, then ask the object.

56. Exact agreement between two measurements is evidence that they share an input only when the
    quantity could have differed. Duration could not: an mp3 built from the same cut plan has the
    same container duration whichever encoder wrote it, because the duration comes from the sample
    count of the plan, and encoder padding lands in the first and last frames. Byte size could
    differ and did. On 2026-12-07 the identical durations of the two editions were read as proof
    that both directories held one encode; the real test found that 113 files, exactly surahs 012
    and 013, are md5-identical between the directories with bit_rate 128k in the 64k copy, while
    5,940 files are genuinely half size and 64 parts hold two real encodes. Pick the quantity that
    could have varied, and if it cannot vary, do not count its agreement as evidence.

57. A threshold is calibrated against the instrument difference observed in the population it
    screens, and a threshold borrowed across populations is an assumption, not a measurement. wG's
    1 s tail-gap split came from 379 files and 679 row-editions in parts 019-024, where a good row's
    reader-versus-energy difference never exceeded 1.79 s: 633 rows within 1 s, 43 between 1.02 and
    1.79 s on healthy rows, one loop, two whose stored +3.92 measured out at -1.10. On other ranges,
    with other readers, the split may sit elsewhere and must be measured there. The positive side of
    the band is a screening device whose output is always resolved by an energy measurement, never a
    verdict: 020080's +3.92 was the reader's last-segment timestamp overshooting, six times the
    magnitude of the 0.06-0.63 s overshoot on clean rows, and it measured out at a -1.10 s gap. The
    43-row instrument-difference class is the standing cost of using the reader's timestamp as
    evidence at all, and it is why rule 50 exists.
58. Recorded-not-measured collapses to measured only where the row carries the tokens, and it is
    worth being precise about which table moved. wB's token merge stamped first_heard and last_heard
    on all 736 row-editions of 003, 036 and 037_part50, with the tokeniser named on every row
    (asrblock.norm, proven on 20 of 20 re-read rows before anything was stamped). Re-split here from
    each row's own token list, first and last heard match on 736 of 736. So the pair test now screens
    those three tables: 724 of 736 rows carry a first heard token, against a zero an hour earlier.
    What did not move is the row's expected side: none of the 736 carries first_expected, so a
    coverage census that requires both tokens in the row still counts them as recorded-not-measured.
    Two different questions, and a table can answer one while leaving the other open. Screenable
    and measured are different properties: a row is screenable when a boundary test can be run on it
    from whatever sources exist at test time, and measured when the row itself carries both sides.
    A row can be screenable and unmeasured, which is exactly the state those 736 were in for an
    hour, and the census counts the second.

59. A row can be cleared while one of its instruments is declared unusable, and that is a state worth
    naming rather than folding into the verdict. 025018 was read twice on identical audio and the two
    passes disagreed on the count and on the words, 29 against 33. Neither pass loses the ayah, and
    the energy pass gives a real tail gap of +1.295 s on a 31.475 s file, so the audio ends normally.
    The row clears on the energy pass plus the presence of the ayah's words, with the note saying the
    count is unavailable because two passes on the same audio disagreed. Its count is then not
    evidence and must not be counted as if it were. Same for 025020 (+0.975 s) and 027007 (+1.225 s),
    where the recogniser duplicated words at seams - ينقص/ينبغي, اولياء, ولكن and حتى each twice in
    025018, المرسل/المرسلين and وجعل/وجعلنا in 025020, ساتيكم منها بخبر twice in 027007 - which
    inflates the count and pushes the end-of-speech estimate past the file end. Duplication is the
    fingerprint here, not a missing span: the earlier reading of these notes as "heard as nothing"
    was mine and it was wrong.

60. COMPARABILITY BREAK, CLOSED 2026-12-07: the reader, not the grid. Two rows fail legal_head at block level - 056:012
    read at [299.40, 303.94] gives "بجنات النعيم" for an ayah opening "في جنات النعيم", and 056:049
    at [544.63, 550.75] gives "والإن الأولين والآخرين" for "قل إن الأولين والآخرين" - and the same
    windows read correctly when wider, which proves the words exist near those points and not that
    they sit inside the delivered file. Two hypotheses fit: the boundary is right and the reader
    mis-hears a first word with no lead-in, or the boundary is wrong and the file opens mid-ayah.
    The separating measurement is word timestamps on the wide window: a word starting before the cut
    point means the file is missing it. Until that comes back, this note stays open, and if the
    reader changes, rows read before and after were read by different instruments. Rows that PASSED
    legal_head are not in question, because their heads were confirmed by the thing that would have
    caught a fragment; rows that failed it before the change are a candidate class of false failures,
    with 012 and 049 as the first two members. Do not re-read the build on this.
    CLOSED: wB's word timestamps put في at 298.42 and قل at 544.33, which would mean both files open
    inside the disputed word, but the waveform on the same master disagrees by about a second - at
    056:012 the quiet run is 298.55-299.30 and the energy climbs 21 to 57 dB between 299.28 and
    299.44, so the block start is on the attack ramp, and at 056:049 the onset is 544.62 against a
    544.63 start. The audio is where the cut says it is; the model heard في and attached it to جنات
    as a ب prefix. 012's block starts about 100 ms after the acoustic onset where 049's is within
    10 ms, which is probably why the reader failed at one and not the other.

61. A repeated phrase in a transcript is not by itself a fault. The Egyptian Quran Radio broadcast
    repeats phrases as part of the recitation: 022005 carries "فانا خلقناكم" at 10 s and 15 s and
    "ثم نخرجكم طفلا" at 60 s and 65 s, 022025 carries one phrase three times at 5, 15 and 30 s,
    022015 ends on the broadcast's own "ايه ايه ايه". Those rows stay and their counts are correct.
    Duplication is evidence of a loop only when the file's audio cannot hold the repeat, and that is
    established by the energy pass or by arithmetic, never by the duplicate alone. wH's 025018,
    025020 and 027007 still clear as read faults, but on the arithmetic - a recorded -11.78 on a
    31.475 s file implies a word at 43.26 s - not on the duplication. The natural reading of a
    doubled phrase is the wrong one in this corpus.
62. A download that completes with exit status 0 is not a complete download. The check is a
    fingerprint of the failure: a size or duration that recurs across different items is a transfer
    cap, not a glitch, and it belongs at the point of fetch, before any work is done from the file.
    w13's audit of 12 Mansour masters found three truncated, two of them landing at 22,544,384 bytes
    and 1409.0 s on different parts, and every one of them decoded fine and yielded rows that looked
    perfect: "any worker cutting from ungated downloads is running roughly a one in four chance per
    part, and the rows look perfect." So a master without a recorded verification against its
    catalogue duration and byte size is unverified provenance, however clean the rows cut from it
    look - the screenable-versus-measured distinction applied one layer down.
63. Staleness is a merge hazard the gate cannot see. On 2026-12-07 wG's five branches were between
    48 and 143 commits behind current main after one night of work, and a stale branch merged
    cleanly can restore an older value of a row another worker has since corrected: the merge
    succeeds, the gate passes, and the correction is gone. Rebase before merge, oldest first, and
    diff the rebased branch against main on the corrected rows specifically rather than only on the
    branch's own delta.

64. ASR word start times drift early, one-directionally, by up to about a second, which is enough to
    make any filter on start time cut words that are really present. That is why a naive lead-in
    window was refused, and it invalidates any future filter resting on start times. End times are
    pinned by the following onset and do not move with the drift.
65. When to add machinery, stated because this build keeps needing it: a filter with two conditions -
    token end after the cut AND measured onset after the cut - is exactly the instrument that has
    failed silently four times tonight by narrowing its input without saying so. It is authorised as
    a DIAGNOSTIC for rows legal_head has already flagged, and refused as a build-wide reader change,
    because on a flagged row a silent failure shows up as a disagreement with the energy onset and
    the row stays flagged, while in the forward path it would produce thousands of heads that look
    clean and are not. A narrowing instrument is only safe where its input is already suspect.

66. Editions agreeing rules out an encode fault and says nothing else; editions disagreeing convicts
    the read. wA put the first half: the two editions are separate encodes of one span, so the same
    recogniser on the same words fails the same way, and agreement is evidence that the AUDIO is the
    same, not that the transcript is right. wJ put the second, from 013025: the 64k read ends "ولهم
    سوء الدار أقدار" where the 128k read of the same span ends "ولهم سوء الدار وقدار". Two different
    invented words at one seam from two encodes of one cut proves at least one read is wrong, and
    where both candidates are invented it proves both. A reader who learns only the first half will
    think edition comparison is useless; a reader who learns only the second will think agreement is
    corroboration. The one place agreement does inform: 013001 and 014001 heads fail identically in
    both editions, same scores and same heard text, and they are the muqatta'at false positives - a
    spelled-out letter sequence is hard to read in any encode, while a loop does not fail identically
    in two, as 013025 shows. This sits with the duration and frame-count rules because all three are
    one error: a comparison whose two sides are not independent, read as corroboration.

67. A master is verified or it is not, and the register says which. Keep two files: a fingerprint
    register naming every master that has been checked against an external number, and a rejection
    log recording each master that failed and was re-fetched, with part, ref, byte size, decoded
    duration, catalogue duration, hash prefix, reason and time. w13's fetch gate on the Mansour side
    rejects a master within 100 KB of 22,544,384 bytes or within 2 s of 1409.0 s, still runs the
    catalogue duration check as the general rule so a short master that does not match the known cap
    is caught, and writes every rejection to the log. On the Minshawi side the masters are already on
    the workers' boxes, so the check is retrospective - fingerprint what exists - but any re-fetch
    must go through the same gate or the same fault returns silently. A part whose master has no
    fingerprint record is unverified provenance and its rows are unverified however clean the table
    looks: screenable versus measured, one layer down. The check came back CLEAN on this build: wA's
    seven masters are all within half a second of catalogue and none near the cap, so the 1409 s fault
    did not bite on the Minshawi fetches. A check that is dirty on one build and clean on another is
    what a good check looks like when the fault is local, and the clean result is worth recording for
    the same reason the dirty one is.

68. A read's edition is a claim about which file was read, and the measured bit rate is the only
    field in the row that can support or refute it. wE found surahs 012 and 013 read from 128k audio
    under 64k records: the pair then agrees by construction, so a verdict resting on it is one read
    counted twice wearing the look of two independent editions. Survey on main (6,007 rows, 67
    parts, 128k tree): 5,556 rows prove a 128k source and 4,640 prove a 64k source; 120 rows name
    the other edition's rate for their 64 block (parts 27: 69 rows, 28: 44, 34: 3, 35: 4); 451 rows
    carry no 128k measurement and 738 no 64k one; 509 rows (parts 64, 65, 66) carry no 64 block at
    all. Nine parts have no 64k source evidence whatsoever: 12, 13, 14, 15, 32, 33, 64, 65, 66. An
    unmeasured row is not a pass. `--br-survey --sweep` prints the per-part table; `--require-br`
    fails on a wrong source and, separately, on a missing one.
69. Mirror direction. The copied-block test caught a 64 block repeating a 128 measurement; the
    mirror - a 128 block carrying the 64 measurement, which is wG's seven rows (019015, 019018,
    019023, 019067, 019078, 019080, 020077) - passed silently, so exit 0 on that branch certified
    half the tree. `--require-mirror` fires on a block whose recorded rate is the sibling edition's
    value unless the block carries `no_128_file_in_this_clone`, `no_64_file_in_this_clone` or
    `not_measured_here`. Scope, stated because the literal reading is unworkable: every 64 block in
    the 128k tree and every 128 block in the 64k tree is an inherited record (4,640 and 4,919 of
    them), and none is marked. The test does not demand those markers. It demands that a block whose
    measurement contradicts its own edition says so.
70. An overlap tells you two rows disagree. A restart tells you they were measured on different
    instruments. Part 45's eleven negative transitions were read first as eleven bad rows, then as a
    mis-tagged block, and both readings were wrong: the tell was that the timeline restarted at the
    head of the part. Twelve rows (029058-029069) begin at 10.850 s after 029057 ends at 1780.550,
    which is a second master, not a second boundary. Part 45 closes once they are set aside:
    13 rows of surah 28 from 11.865 to 419.170, then 58 rows of surah 29 from 419.170 to 1780.550,
    1768.685 s against a catalogue 1786, and the 17.3 s left is the opening isti'adha and basmala,
    which belong to no file. The repair is a field change on twelve rows, not a re-cut.
71. A part is not a table and a table is not a part. Tables are named by surah; a part spans
    several of them, so a part's rows cannot be found by grouping a field. Twice tonight that
    mistake produced a finding: part 45 looked like a 202 s excess and was a twelve-row tagging
    fault, and part 59 looked like a 578 s head hole and is a complete part. Part 59's rows are
    46 in spans_050, 61 in spans_051 and 50 in spans_052; with all three, first row 6.40 s,
    last end 1677.13 s, internal gaps 0.00, head 6.40 plus tail 5.90 plus spans 1670.7 closes
    to 1683.00 against a catalogue 1683. On main the 46 rows are missing because
    work/spans_050.json exists only on wE-spans-050, which is based on 38cc2b8 and would revert
    a hundred tables if merged as it stands; it needs a rebase before it can land. The hole list
    is two, not three: part 6 (two ayat uncut at the master head) and part 61 (surah 56, no
    table at all, being cut by wB). A hole shape is a property of a part after its tables are
    assembled, never of a subset found by a field.
72. A clone carries the other edition's block inherited, with numbers measured in the tree that
    delivers that edition. The sample count is identical across editions because it is a function
    of duration, so agreement between the two blocks is not corroboration. The mirror test does
    NOT fire on inherited blocks; it fires only where a block's recorded rate contradicts its own
    edition. 4,919 inherited 128 blocks in the 64k tree and wG's 752 blocks are the same
    population counted differently, and neither needs an edit.
73. Every count names the criterion that produced it. "Rows recording 128000 in a 64 block" is
    not the same set as "rows whose 64 source is the 128 encode" unless the two are shown to be
    the same set. The definitive test is at the file, not the record: sha256 every delivered file
    in each clone and intersect. Result on this build: 6,053 pairs compared, 113 identical
    (surah 012: 69 files, 013: 44), no file present in one clone and missing from the other. So
    113 files are one encode copied into both trees, and the remaining 5,940 are genuinely two
    encodes. Of the 120 rows my record-level survey flagged, 113 are those copied files and 7
    are bitrate-field faults (019015, 019018, 019023, 019067, 019078, 019080, 020077) whose
    audio differs between editions and whose br field is wrong.
74. Coverage is a state, not a zero. All 6,007 rows carry a verdict, and all but one name an
    instrument, but 581 name a null one ("unknown" or "unverified_provenance"), and 436 of those
    are in four tables where every row is null: spans_005 (121 rows), spans_008 (76), spans_010
    (110), spans_016 (129). Those four surahs have a verdict and no named reader behind it. The
    remaining 5,425 rows name a real instrument. A row with a verdict and no named reader is not
    a read; it is a decision that lost its author.

75. A figure a note states must also exist as a field, or the note does not state it. Across the
    build, 53 numbers are written next to a field name in a note, in 51 row-editions. One of them
    states a tail gap and one field could test it; the other 52 state a duration or a last-speech
    time in blocks that carry no dur_s and no last_word_end_s, so no gate can reach them. The
    consequence is the fault wG found: a correction commit rewrote the prose and left the field, and
    the row contradicted its own arithmetic while only the sentence changed. Prose is not evidence.
76. One path per commit. A worker's commit touches its own work/spans_XXX.json and nothing else;
    README rules, tools and maps are written by the merger from a message as separate commits. A
    single-path commit can be cherry-picked onto current main whatever its base, so a stale base
    stops being able to revert a night's work. Every refusal this session was a stale base, not bad
    work: wI-029-037 would have put 020080 back to 3.92 and deleted the owners map, and wC-005-006
    would have deleted it too. Neither worker did anything wrong; the branches were cut an hour
    earlier.
77. A verdict with no named reader is a state, not a zero, and there are four of them, not three.
    The criterion must also be applied one way: a block with no instrument field is unnamed exactly
    as one whose instrument says "unknown" - counting only explicit nulls moved the total from 581
    to 460 without a row changing, the narrowing-your-own-input fault in a counter. On the stamped
    tree, 6,053 rows:
      read and recorded, instrument named     5,614
      read and recorded, instrument missing      77  (008: 76, 073: 1) - a labelling fix
      read but never committed                  239  (010: 110, 016: 129) - a stamping job
      not read yet                              123  (005: 120, wC at 8 of 238 row-editions and
                                                      climbing; plus three rows with nothing)
    The three with nothing anywhere: 021046.mp3 (21:46), 021067.mp3 (21:67), 038011.mp3 (38:11),
    each carrying verdict "unexamined" and instrument "unknown" in both editions - the table says
    unexamined rather than pretending, so the count of rows with no read on any disk is three and
    they are named. 005 is work in progress and is labelled so: the heard text in its rows comes
    from an earlier calibration run and does not stand behind the table. juz 30 moved from unread
    to recorded on 668 stamped row-editions, and the whole-file qualifier is in the data on every
    one of them, not only in a sentence: read_scope says "whole_file_pass, not a windowed per-row
    read; no measured coverage gap".
78. A heard token that occurs nowhere in the normalised reference is a mishearing by
    construction. tools/nonword.py carries the reference (tools/text_tokens.json, sha256
    051867f1...) and prints both vocabularies on every run: 14,568 distinct raw, which is wB's
    number, and 14,543 after normalisation. The NET difference is 25, and quoting that as "the
    vocabulary differs by 25 words" was wrong: 885 distinct tokens carry a hamza seat, 455 of them
    exist only in the raw set (اؤتمن, اباؤكم, البارئ) and 430 only in the normalised set (اوتمن,
    اباوكم, الباري), which nets to 25. Every one of the 885 carries ؤ or ئ. So the test does not
    rest on which vocabulary is used - the four heard tokens that failed it (بجنات, والان, تلت,
    نلت) are absent from BOTH sets and are non-words under either. --groups lists the seat pairs so
    a verdict that turned on one can be re-checked. The tool self-tests against an invented word
    and a word every surah contains, and refuses to run if either is wrong.

79. The duration screen is a screen, not a proof. A duration argument is decisive only when the
    implied words per second exceeds the fastest exact read in the same surah; otherwise a file
    that could hold the words says nothing about whether it does. Measured over the whole tree on
    both row shapes: 8,374 cleared row-editions have a computable margin (file duration minus the
    seconds the heard words need at that surah's median rate). 264 of them cite duration in their
    note and 219 of those sit inside a five-second band with no repeat proof cited. They are not
    re-adjudicated; they are listed as resting on a screen. tools/report0820.py section 21
    recomputes these from the tree it sits in, so the figure moves as rows land: quote it with the
    commit at the top of that report. The unit is the row-edition, each file once per edition, so
    a count of files will be about half these figures and both are correct.
    Rates for the three surahs where the test was applied and stated in the notes: 014 0.838
    words per second (014038), 015 0.823 (015032), 016 0.848 (016073).
80. A negative margin is not a fault. It means the heard count needs more seconds than the file
    has, which is what a reader that over-hears produces: the transcript carries a repeated run
    the audio cannot contain. 4,421 cleared row-editions sit there, and 3,569 sit between zero and
    five seconds, where the arithmetic neither refutes nor supports. Read a negative margin as
    "the reader over-heard and the row was cleared on other evidence", never as "the audio is
    short" - a file whose span matches its plan cannot be short.
81. The reader is deterministic; a disagreement is a difference of input. 41 of 41 re-reads with
    identical config came back identical - same count, same first token, same last token, worst
    delta 0 - half of them drawn from rows where two runs had disagreed. So the 79-of-246 figure
    is not a noise floor. It is an unexplained difference between two runs, and the current lead
    is that some 002 counts were made against a cut that predates the 002060|002061 override. Two
    reads of the same row that disagree were not the same audio or not the same tool, and the pair
    has to be identified before the disagreement says anything about the recitation.
82. An install is an instrument. Every read record carries the reader's faster_whisper version,
    its ctranslate2 version and the model.bin sha256, in fields or in the instrument string.
    spangate --compare refuses a comparison between two records whose triples differ (exit 13) and
    one where either side is unversioned (exit 14), naming both installs. As of this rule 0 of
    11,620 read records in the tree carry the triple: every cross-worker comparison made so far
    compares unnamed installs, and the gate says so instead of passing. An honest "unversioned" is
    worth more than a backfilled guess.
83. A part closes against the map, not against the files that arrived. A part is closed when every
    ayah of its map range is present as a row and both editions carry a verdict of clean, cleared
    or stands. Against canonical ayah counts the 68 ranges need 6,236 ayah rows and the tree holds
    5,944: 292 absent, in five parts - 5 (39 rows, 002246-002284), 6 (2, 002285-002286), 51 (100,
    037083-037182), 58 (55, 047031-049018), 61 (96, 056001-056096). 31 of 68 parts are closed.
    Parts 5 and 6 are surah 2's tail and they are not unassigned: part 5's 39 rows
    (002246-002284) are already cut from master 11483159 (part005.mp3, 1716.70 s against a 1717
    catalogue, 39 files per edition on disk) and are waiting for verdicts, not for a cutter; part
    6's 2 rows (002285-002286) sit in the first 112.12 s of master 12022668, before the first
    delivered file 003000, and are queued behind part 5. So the tree holds 5,944 rows, 39 more are
    cut and unread, and 2 are not yet cut. When the part-5 read lands, surah 2 goes from 245 to
    284 of its 286 ayat.
    A part that closes on the files it delivered is the same fault as a check that narrows its
    own input; the account comes from tools/map.json against tools/ayah_counts.json.
84. A cleared rate is a property of the surah's text, not of the build's quality. 013 clears 34 of
    88 row-editions (38.6 percent) against 050's 17.4 percent, because 013 opens on muqatta'at
    heard as letter names and carries fused spaces, split words and near-miss consonants. Quote a
    rate with its surah named, or do not quote it.

85. Two editions are two encodes, not two witnesses. wA compared windowed counts across the
    editions on 20 rows and they disagree in every row - 002246 62 against 55, 002249 78 against
    65, 002253 59 against 50, 002282 139 against 138, totals 948 against 829. Same span, same
    words, same runtime, same model hash; the bitrate differs and the count follows it. So "both
    editions agree" is not corroboration and must stop being quoted as if it were: agreement
    convicts nothing, and here disagreement is the normal state. The 64k side also produced the
    first NEGATIVE windowed excess (-2) in the set, so "a windowed count is biased high" is a
    statement about 128k and not about both.
86. A part-final tail is a tool path, not a reciter habit. The closing-formula path took the
    midpoint of the gap between block boundaries instead of the measured quiet run between the
    last speech and the closing block's first speech, so seven of eight part-final rows end
    0.375-0.480 s before the rule's midpoint - 012111 -0.395, 035045 -0.465, 052049 -0.440,
    064018 -0.435, 068052 -0.380, 078040 -0.480, 014012 -0.375 - while 088026 is centred and
    114006 differs in kind because 114:6 keeps صدق الله العظيم and has no drop to take. It is
    trailing silence only: no content effect, every file ends after its own last word and the next
    part's file opens on its own first word. Surah-final files are not affected - 108 of them have
    a median tail gap of 0.74 s against a 0.775 s control on 120 non-final files, and 16 of 18
    checked against the master sit within 0.085 s of the quiet run's midpoint. The 22 files are
    NOT re-cut while the tail path is wrong, because the next cut would reproduce it.
87. A master fetched tonight is checked against its catalogue duration before anything is
    measured from it. ffmpeg -c copy returns 0 on a truncated HLS transfer, so a short fetch
    produces plausible measurements of the wrong audio - part 7 came back at 1399.0 s that way.
    Two fetches from tonight are suspect on exactly this test: part 22's ref 12169445 measures
    1724.0 s while 009129's row puts that part's end at 1825.325 s, and part 62's ref 11483228
    measures 1614.0 s while spans_059's own note says 1823.928 s. A short fetch and a wrong table
    are different sentences; until the catalogue is compared, neither is established.
88. A tail test cannot see a late cut, only its neighbour can. A late cut keeps its own last word
    and appends the next ayah's opening, so the file ends on real speech, the seam is legal, the
    duration is plausible and every tail test passes it. What it leaves is a paired count: one row
    over by exactly what its neighbour is under by, with the over-row's transcript ending on the
    next ayah's first word and the under-row starting mid-ayah. wA's case, 002254|002255 in part 5:
    002254 is 34.085 s, ends on its own الظالمون and then carries الله لا إله إلا هو; 002255 begins
    at الحي القيوم missing its first four words; counts 27 against 21 and 44 against 50. The text
    is complete, no audio is lost and a listener hears Ayat al-Kursi's opening at the end of the
    previous ayah. tools/paircount.py runs the test over the whole tree: 9,836 adjacent ayah pairs
    carry both counts, 79 move in opposite directions by the same k, and 0 carry the fingerprint.
    That zero is not a pass, and part 5 landed and showed why. 002254|002255 was a real late cut of
    about four words - found by the count test, re-cut at the measured quiet-run midpoint, and now
    reading 22 against 21 and 49 against 50, so it appears among the 79 at k=1 rather than at the
    k=6 that the defect produced. More important: those rows carry counts and no first/last heard
    tokens, and the fingerprint needs the tokens. So on that table the test could not have fired
    whatever the audio said. paircount now prints the fraction of pairs that carry the tokens the
    fingerprint needs, and a zero is quoted with that fraction or not at all. The pre-fix state was
    never committed - the tree has one version of spans_002 with those rows and it is the corrected
    one - so the instrument cannot be validated against the real positive after the fact; only the
    arithmetic half can be, by supplying wA's reported counts.
89. "Behind 0" is only true relative to a fetch. A worker measures behind-ness against the main its
    clone has, and main moves under it - wG's 022 branch reported behind 0 and was 84 commits behind
    the remote, wJ was moved under twice, wF once. That is not a worker error and must not be
    recorded as one; it is the same instrument fault as a stale sha, one level up. Measure it
    against the remote: `git ls-remote origin refs/heads/main` beside `git rev-parse origin/main`,
    the way wJ prints them, and treat a mismatch as "fetch first", not as a finding about the
    branch. A branch that is behind merges clean anyway under the one-path rule, which is why this
    has cost us nothing yet.
90. An edition disagreement is not evidence. The two editions are two encodes of one cut: wH
    measured 025018 at 31.475 s on both sides with different sha256 (092bce14... at 128k,
    11d9daa9... at 64k), one model.bin in the cache, the same reader blob on both mains, and a
    third pass on the 128k file returning 29 again - so the reader reproduces exactly on identical
    input and the 29-against-33 was two files, not two runs. Every verdict in the tree was made per
    edition against the reference on its own file. The other edition is a second independent
    attempt, not a witness: no row may be cleared because the editions agree, and none unsettled
    because they disagree. This is the general form of rule 85 and it replaces any reading in which
    cross-edition agreement counted as corroboration. The thread pin is a separate matter and
    remains - it removes a real variance between boxes, three workers independently measured peak 5
    on a container reporting one core - but it is not the explanation for an edition disagreement
    and must never be recorded as one.

91. A table write is made against that repo's own copy of the table; never copy a table across the
    two clones. Code files are safe to copy, tables are not. The two repos' copies of a table diverge
    by edition - each carries only its own edition's read block and the gate unions them - so a copied
    table arrives with the other edition's block missing. Measured the hard way: of the five tables
    that took a part-final row note, three were byte-identical across the two mains (spans_035
    ad2a03b17b20, spans_052 253f9c9a31f5, spans_063 f659b760b3c4) and copying them cost nothing, and
    two were not (spans_068 8b0cd8794f35 at 128k against 5d11f5510008 at 64k; spans_078 8604ee421324
    against f6a3eb52b29b) and copying them replaced the 64k copy with the 128k one, so the commit read
    +187/-186 and +175/-174 where it should have read +1. You cannot tell which is which by looking,
    so the rule is not "check first", it is never copy a table. The signature is a table that moved by
    hundreds of lines in a commit meant to add one line; the repair is to rebuild the file on that
    repo's own copy and re-add the change, then confirm the two copies differ again where they
    differed before. The three tools are identical across both mains (cut_part.py 708524afd1d9,
    spangate.py e836deff9442, fetchpart.py 73975d19e518), which is why code can be copied and why this
    rule is about tables.
92. A check that prints is not a check that blocks. A push conditioned on the spangate exit code alone
    went out with stale 2 and two D lines in its own name-status output - 002285.mp3 and 002286.mp3,
    files main had added after the branch's base, which a merge would have deleted - and the numbers
    were printed by the command that pushed. Whatever a push is conditioned on must include the stale
    count and the D count in the condition itself, not only in the output beside it. A check whose
    result is not in the condition is a comment.
93. A stands verdict names a question, not a fault, and it closes only by naming the cause. The four
    causes are the reader (a windowed read or a second input shows the transcript was wrong), the cut
    (the master does not carry the feature, so the file is re-cut and the table is not repaired), the
    master (the broadcast carries the feature and the file is faithful), and the reference (the
    ayah's own text is short or long). A row that names none of the four stays stands, and it may be
    re-read for the answer but never toward one. 074031 is the master case: whole-file +10,
    overlapping-window +13, no-overlap +8 against 57 reference tokens, so the count never reconciled
    and the row was settled by going to the audio. The master check, in steps the next reader can
    repeat: take the file's start_s from its own span table (074031: 281.265 s), add the offset
    inside the file where the anomaly sits (36-56 s), read the master at that absolute time in short
    windows stepped 3 s (314-343 s of 11483226, duration 1851.38 s), and print what each window
    heard. The master carries ولا يرتاب الذين أوتوا الكتاب والمؤمنون twice, first run about 317-327 s
    and second about 327-337 s, so the repeat is the broadcast and nothing is re-cut. The row records
    the master's name, its duration, the window timestamps and both runs, and keeps its count history
    beside them. Master confirmation does not make a count reconcile and is never written as if it
    did: this ayah's audio genuinely carries more words than the reference text, and the row says so.
94. Two decoding settings on one model over the same whole file are not two instruments. 058007
    carried ولا خمسة إلا هو سادسهم twice in both editions under default decoding and again under
    greedy unconditioned decoding (beam 1, temperature 0, condition_on_previous_text off), 52 tokens
    against 47, and every windowed read of the same files printed the phrase once - the apparent
    double being two of the windows themselves overlapping at 24-26 s, where the phrase sits. Two
    settings agreeing is one reader's habit, not corroboration; what breaks the tie is a different
    input, a window, or a different model on different hardware. The second was not available here:
    faster-whisper medium in int8 was killed at exit 137 before it transcribed anything, and that
    failure is recorded on the row so nobody later assumes the stronger reader was never tried.

95. After a merge, compare the table bytes, not the commit shas. The same branch merged into the two
    repos produced clean commits in both and different files: work/spans_part61.json was written twice
    from the same branch tip and the two results differed, so the two repos carried one commit history
    and two tables. A matching commit graph says the merges succeeded, not that the trees agree, and
    the only check that sees the difference is a byte comparison of work/spans_*.json across the two
    clones. tools/coverage.py --gate --other <clone> does it on every gate and names the tables that
    differ; it caught spans_part61.json and, earlier, five tables that diverged while both clones
    reported the same closed count.
96. A matching closed count is not evidence of matching trees. The five-table divergence was found at
    33 closed in both clones: spans_022, spans_072, spans_073020, spans_074 and spans_077 differed
    while the number that summarises them did not. A count is a projection of the tables, and two
    different tables can project to the same number, so a gate that compares only the count can pass a
    tree that has diverged. The count is checked against the ref, the tables are checked against the
    other clone, and a green count never stands in for a green tree.

97. A lost head or a lost tail is a cut; a gap in the middle is a reader. When one edition's read drops a
    contiguous run from the middle of an ayah while the other edition of the same span reads every word with
    both ends exact, the audio holds those words and the reader missed them. 008033 at 128k heard 8 words
    against 12 with وما كان الله معذبهم missing from the middle, and 008066 at 64k heard 22 against 26; in
    both cases the sibling edition of the same span read the ayah whole, so neither is a boundary defect.
    The direction is what tells them apart: an early cut loses the head of its own file and shows the lost
    words at the end of the previous one, a late cut loses the tail and shows them at the head of the next,
    and neither can leave a hole in the middle of a file whose first and last words still match. So a short
    count is treated as a cut until the missing run is located, and as a reader gap only once it is located
    in the middle with both ends intact.

98. Every gate run takes --other. A gate run against one clone's own main compares that clone with
    itself, so the clone-versus-clone lines never execute and the run cannot see divergence by
    construction: at 128k d322de8 and 64k b89bcf0 the closed sets were 33 and 31, parts 23 and 24 closed
    in one clone and open in the other, and both clones printed "closed count ok". A run without --other
    is not a gate and its lines do not count. With --other it prints the closed count for both clones at
    the sha each is standing on, the tables that differ byte for byte, and exits 6 or 11 rather than
    reporting agreement it did not check.

99. A check measures its own rule, not the tree. When a check and a tree disagree, the check's age is as
    likely to be the cause as the tree's fault: the pre-clean-only header check reported 65 disagreements
    against a tree whose every header is now reproducible from its rows, because it compared stored clean
    against clean verdicts alone while ten headers fold cleared into clean and several record files_read as
    the block's row count rather than the count of rows carrying a verdict. Before a red is believed, run the
    check's rule over the rows by hand; before a green is believed, confirm the check reads the fields the
    tree actually uses. The same fault wore three faces tonight: a clone whose fetch refspec never moved
    origin/main, so every "against origin/main" line measured a ref that was not the tip; a reader that
    looked for one read key in tables that carry the other; and a table whose union_conflicts label named
    the other clone, which made two byte-identical tables impossible by construction.

100. Build a half from a table with the other half's records removed. wI's first commit built each half from
    the table as it stood on main, so the other edition's stamps rode along and the result carried a verdict
    for every row with a count for half of them; it caught this on exit 13 and rewrote from a base with every
    read record stripped. A rebuild that starts from a table containing the other edition's stamps inherits
    them, and the inheritance looks exactly like a read.

101. A neighbour test tells a cut from a reader gap better than any count. Where an edition's read is short,
    read the rows on either side of it and ask whether the missing words appear in the neighbouring row's own
    audio as fragments of that row's own words. wI's three edge rows answer it: 051052 ends on او مجنون and
    carries none of أتواصوا به, 051049 opens on ومن كل شي and carries none of المهدون, and 051008 carries none
    of يؤفك عنه, with the missing words present in each row's own audio. Not a boundary defect, and not
    missing from the master. Rule 97 says a gap in the middle is a reader; this is how the gap is located.
102. A rewrite drops every field its writer does not know about, and it drops it silently. The span tables
    carry fields that belong to no canonical body - a tail_note on a part-final row, a master_ref_note, an
    edition_note - and a rebuild that starts from a base without them produces a table that is correct by
    its own schema and has lost them. 052049 is the worked case: the note was on that row when
    wJ-tailnote merged, the rewrite that rebuilt spans_052 started from a base without it, and main then
    carried 4 of the 5 notes with nothing anywhere saying one was gone. It was found by counting 4 where 5
    were expected; nobody reads the diff of a hundred-row table field by field, and a missing field does
    not appear in the diff at all when the whole file is rewritten. So after any rewrite of a table,
    compare the count of every non-canonical field across the tables that carry one - tail_note here, and
    whatever else a writer does not know about - and treat a count that fell as a loss until the base the
    rewrite started from accounts for it. A writer's schema says what it writes, never what it erased.
103. A header that carries its own verdict breakdown is compared verdict by verdict, never against a
    convention. The header check allowed two readings of "clean" - clean rows only, or clean plus cleared -
    and spans_057's header said 24 clean where its rows said 17 clean, 7 cleared and 1 stands. 24 also
    equalled its own clean plus cleared (17 + 7), so a check with two allowed answers passed a stale
    header. A breakdown is a count of each verdict; compare each verdict to the rows' count of that
    verdict, and let no coincidence stand in for agreement.

104. No exit code is set outside a failure branch. A green line that sets one is a check that reports
    success and fails, the mirror of a check that reports success and does nothing. It is cheap to
    audit: every assignment to the exit code must sit inside a branch that has already printed a failure.
105. The pinned source of the reference text is committed at data/quran-uthmani.json, sha256
    0df03e1d6da4fc8138208fec1688f2b416f0dd4ebbd514179f3e5e0fbaf4195f, 114 surahs, 6,236 ayahs,
    edition quran-uthmani. tools/text_tokens.json is generated from this file and from nothing else, and
    until this commit the only copy of the source lived in /tmp, so the reference could not be
    regenerated from the tree at all. No generator script is committed either: the tokenising rules exist
    only in the committed JSON, so a regeneration is a rewrite to be diffed ayah by ayah against this
    file, not a rerun of a command. Anyone changing the reference changes this file's hash in the same
    commit and re-runs every check against it.
106. A count can be wrong on one edition and right on the other, so no row closes on its twin. wL filled 022's
    seventy-three stamped 64k rows and 023's sixteen by reading each file, then compared every row against
    its twin. Fourteen rows disagree, and two of them by more than twenty tokens: 022002 has 21 words at 128k
    and 45 at 64k against a reference of 22, and 022054 has 39 at 128k and 21 at 64k against a reference of
    21. Windowed reads on the offending file settle both, and both are whole-file decoding loops rather than
    audio: 022002's 64k whole-file transcript runs the ayah twice and repeats حمل six times, while two
    no-overlap windows give 21 words with the ayah once; 022054's 128k whole-file transcript gives the ayah
    once and then repeats وإن الله لهاد الذين آمنوا به فتخبت له قلوبهم twice more, while a windowed read whose
    boundary does not cut a clause gives 21 of 21 (rule 153). The other twelve are ±1 to +8 and clear on the named pair. A twin comparison is therefore the
    cheapest detector of a bad count in the tree - fourteen rows in two surahs, two of them gross - and it is
    evidence about the reader only. It never settles a row: each edition is judged on its own file, and where
    the twin looks right the correct conclusion is that the other read is wrong, not that this row is fine.

107. A minus one is a cause, not a number, and the two causes seen in 022 are different. Three rows read exactly one
    short in both editions - 022002, 022064 and 022067 - and in each the missing word is not missing: the reference
    splits a pair the reader fuses, "وما هم" heard as "وماهم", "له ما" heard as "لهما", "منسكا هم" heard as
    "منسكنهم". Every reference word is present on the consonant skeleton, in order, with the right first and last
    word, so the count is short by one and the audio is complete. Name the fused pair in the row and the row is
    settled on its own evidence. 022054 was not that class at all: its minus one came from a probe boundary. A
    no-overlap windowed read with the boundary at 20.0 s cut through the middle of one clause, that window returned a
    garbled single token for the pair, and the count came out 20 against 21; the same file read with the boundary at
    15.0 s returns 21 of 21 with every token, and the whole-file pass returns 39 because the decoder loops the last
    clause twice. So before a windowed count is allowed to settle a row, move the boundary and read again: a boundary
    that falls inside a word pair manufactures the same minus one as a fusion and looks identical in the total.
108. The reference is a comparison key, not a copy of the mushaf, and its normalisation must match what
    the RECOGNISER writes, not how the Uthmani text is spelled. tools/mktext.py is the builder of record:
    run on data/quran-uthmani.json with the old conventions it reproduces the previous reference byte for
    byte at sha256 051867f19c18f5d7070cc9ef941a99f7a19ebf763060845569261c1d3987de00, and with
    --dagger-alif it produces the current one at 8a864b98d0aee618f1623e8bd95998b242183b793b87314c6eb7e353e002fb4c.
    The worked case is the hamza: the Uthmani text writes جزاء and the recogniser writes الجزا, so a
    reference that keeps the hamza is more faithful to the mushaf and less faithful to the thing it is
    compared against - restoring it would have turned the thirty-one-times refrain of surah 55 into a
    mismatch in a part that currently passes. Anything that looks like a missing letter here is checked
    against stored heard text before it is "fixed", and the dagger alif is the one case where the
    recogniser writes the letter and the old reference did not.
109. Every read records its vad_filter setting in the instrument string, True or False, and a read
    whose instrument does not say cannot be screened afterwards. Two readers in this build disagreed
    about it for a night: mainread.py passed no vad_filter (library default False) and another reader
    passed True, and no line in the tree compared them, so 12,453 read blocks carry no record of the
    setting at all. The gate now prints every model.transcribe call site with the argument it passes and
    fails (exit 23) when two sites disagree. A positive tail_gap - last audible speech above -45 dB
    minus the recogniser's last word end - is a screen and not a verdict: it has three causes (a
    VAD-trimmed read, a reader that drops the tail by itself, audio that really is short) and one
    procedure separates them, in work/vad_reread.json with 018055 as the worked example. The duration
    test, file end minus last word end, is not a truncation test: every cut lands in a pause, so every
    file ends in up to 1.7 s of silence and the test counts it.

110. Every read block keeps its token list, not only its count. A count without the text cannot be
    re-derived or screened afterwards: on 7 December 2026 a letter-decode sweep found 11,862 of the
    tree's 12,695 row-editions carrying a count and an instrument label but no text, so they could not
    be tested for a decode failure at all, and 833 could. Where the text is missing the count is an
    assertion by whoever ran the read, and a disputed row must be read again because there is nothing
    to consult: the tree's verification is real where it has text and an assertion elsewhere. Worked
    example: a letter-spaced decode on 073020 was caught in a live pass and thrown away before it was
    written, so the case that prompted the sweep is not in the record.

111. The imla'i last word is not a cut fault. محموده heard for محمودا, كفوره for كفورا, سجده for سجدا,
    سبيل for سبيلا: the same word with a different orthographic ending, which the recogniser and the
    written reference disagree about and the audio cannot settle either way. An edge mismatch of this
    shape alone never opens a row and never needs a re-read; the note says which shape it is.
112. The opening-word fusion is not a lost word. قلكونوا heard for قل, واتذ for وات: two reference words
    taken as one token, so the count comes up one short while the audio is continuous and the first
    word is inside the token. A row short by one whose first heard token contains the ayah's first word
    is cleared on this shape, and the note says so.
113. The muqatta'at is heard as letter names. المص comes back as four tokens and الم as three, so the
    count exceeds the ayah's written form by three and two. That is the recitation spelling the letters
    out, not a decode fault, and the written form being one word is not the expected count: it is named
    here so that nobody fixes it again.

114. Recogniser punctuation inside a token is not a word difference. وبنين؟ heard for وبنين, and the same
    with a comma or a full stop the reference does not carry: the letters are the ayah's, the mark is the
    recogniser's. Compare the token with its punctuation stripped before an edge mismatch is counted, and
    a row whose only difference is a mark is not opened.

115. A short count defaults to the read, not to the audio. The owner listened to 002145 (2:145, أهواءهم من
    بعد) in the delivered 128k file and heard من, and every read we ran dropped it with no pause, no gap
    and no edge mismatch: the word vanishes from the transcript as though it were never spoken. So a
    short count is evidence about the reader until a windowed or word-timestamped read also fails, and
    only a deficit that survives a windowed read is a cut defect; 007092 is the worked example of the
    other case, a file of 9.6 s for an ayah that needs 19.6 s. An ear on the delivered file outranks
    every read we have. When the owner settles a row that way it is recorded as cleared-on-ear, with the
    read kept beside it as the record of what the reader missed.

116. Complete means one line: 6,348 (surah, ayah) pairs = 6,236 ayahs + 112 basmala rows, every ayah
    appears exactly once across every table, and no pair appears twice. A part is closed when every one
    of its ayahs has a row and both editions carry a positive verdict; the tree's closed count was 42 when this
    was written and is 44 as of 06:23, when part 23 closed after 023092 and 023105 stopped being stamps and
    carried their own reads. A number in a rule goes stale like any other, so a rule that quotes one says when.
    Anyone can check the whole of it in one gate run, and that is the point of stating it this way.
117. After a field-loss hold, rebuild the branch by taking main's copy of each table and re-applying only
    your own rows. Do not rebase: a rebase replays your body over main's and the merge then has to choose
    one, which is how wG's ten part-36 rows were lost and how wF's first branch lost six more. Rebuilding
    your rows onto main's body keeps both sides' evidence and leaves nothing for the merge to decide.
    wF-scan2 is the worked example: spans_018, 020, 023 and 073020 left the branch entirely because main
    already carries verdicts on them.
118. The reference has one accepted sha, 8a864b98, built by tools/mktext.py --dagger-alif from
    data/quran-uthmani.json. Both files are byte-identical in the two clones and the gate prints both
    shas (exit 27). The pre-push hook refuses any push that changes tools/text_tokens.json to anything
    else, because a branch carrying a tools tree and an old reference is invisible to a main-to-main
    comparison and computes every count against a file main does not hold.

119. tools/pipeline is dead and kept on purpose. It is a working directory from before the dagger-alif fix:
    122 commits, a __pycache__ tree, the pre-fix tools/text_tokens.json at 051867f1 and no
    data/quran-uthmani.json. It is not a branch to merge and nothing should be built from it. It is
    retained only as the pre-push hook's last-resort fallback for a clone old enough to have no
    tools/spangate.py beside the hook and no origin/main to read one from, and a fallback that cannot be
    fetched is worse than a fallback with an old tree - especially now that the push-time reference check
    refuses any push that would carry the old reference past it. Do not delete it, do not merge it, do not
    treat its tree as evidence of anything.


120. A window is placed from word timestamps, never from a fraction of the file. Two windows placed
    by proportion (25-34 s of a 37.8 s file, 27-37 s of a 48.6 s file) landed past the word they
    were meant to examine and heard only its neighbours, so they confirmed nothing and refuted
    nothing. A window that hears neither the disputed word nor the words on either side of it has
    produced nothing: it is not a confirmation and not a failure, and it must not be recorded as
    either. Re-place it from the anchor word's own start and end times (faster-whisper
    word_timestamps) and say in the note that the window was anchored on that word.
    The same screen showed both directions of the vad question in one table: vad off dropped a
    13-token middle of 006052 and a 10-token middle of 006108 [128], and vad on recovered both, so
    neither setting dominates and the coverage score - the tokens of the ayah the transcript
    accounts for - is the instrument in both directions. The score is the instrument and the setting
    is not: read that pair as "score both ways", never as "use vad on". "Vad off is safe" is now
    known to be false, and so is any rule that names a setting instead of a score.

121. The closing formula belongs to the recording, not to one surah. صدق الله العظيم is recited at the
    end of every part, so it stands after whichever ayah ends that part, and when a part ends on a
    surah's last ayah it is heard at that surah's end too. The rule that only 114:6 keeps it is a rule
    about the files: no file carries the formula except 114:6. Anyone who meets the formula at another
    part end and calls it a defect is reading a fact about the audio as a fault in a cut. The drop is
    correct, and the row records the pause it was dropped from.

122. A delta is argued against the instrument's own noise, not against a plausible-looking number. The
    surah-final tail study settled a 0.315 s shortfall by first calibrating: eight interior joins in the
    same masters reproduced their stored midpoint within 0.020 s, seven of eight within 0.015, so the
    shortfall was fifteen times the measurement's own noise and had to be explained. Without that step
    the same number is indistinguishable from grid and threshold error, and an unexplained delta is not
    evidence either way.

123. A recompute replaces only the fields it derives and preserves every field it does not. A recompute
    that rebuilds the whole structure is a content loss with a good excuse, and it has now happened twice
    in one night: a merge that rebuilt spans_050's body dropped a provenance marker, and a first version of
    spanwrite's recount rebuilt read_by_edition and dropped over_report_files,
    count_above_token_count_clean, windowed_re_read and the per-edition class breakdown. Nothing name-based
    catches either - the header still exists, it is just smaller. Read your own diff before you commit a
    recompute, and prefer update-into over build-from-scratch.

124. An edge grade compares the heard word against the reader's own rendering of the reference word, or by
    soft comparison, and never by exact equality against the uthmani spelling. Measured three times
    independently - 263 of 541 in 086-114, 2,436 of 12,471 on wF's pass, 44 percent strict on Mansour - the
    failures are the recogniser spelling one word differently: مطارق for الطارق, المرعه for المرعي, ذافق
    for دافق, حافه for حافظ, on files whose word count is exactly right. An exact-match edge grade
    over-reports by roughly half on this ASR family, and a grade that reports half a block as failing edges
    is reporting its own instrument, not the cuts. A split edge is a separate class and is recognised by
    concatenation: فسن + يسره is فسنيسره, يا + ايتها is يايتها.
125. A count from a VAD-on read is not comparable with a count from a VAD-off read. The setting goes in the
    instrument string on every row, including when it is False; 12,453 read blocks in this build record
    nothing about it, which is why the affected reads cannot be listed.
126. Note, not a rule: a windowed read is only a second instrument when the file is longer than the window.
    On the 24 worst edge rows of surahs 086-114 every file is between 1.94 s and 6.6 s, shorter than the
    window itself, so a window there would have been the whole-file read. vad_filter=False was the second
    instrument instead, and six rows came out identical both ways. "Window the disputed row" is not a
    universal instruction; it has a lower bound on file length.

127. The opening-hamza class: the recogniser hears هل for an opening hamza and splits the word, so a row
    whose ayah opens with a hamza can come back one token long with the first token wrong. 023055 is the
    worked case - أيحسبون heard as هل يحسبون - and 050015 the second, so the class has two independent
    instances from two workers. The evidence is a window over 0-6 s: it hears هل يحسبون and
    the rest of the ayah matches word for word, so the audio is complete and the disagreement is the
    reader's opening. The class only holds when the file has tail silence after its last speech and no
    surplus tokens; a row that is long without those two properties is a different fault and must not be
    filed here.

128. OWNER'S RULE, and it outranks any judgement about a file: the delivered audio is sound, and no file is
    changed, re-cut, replaced or re-measured because of an edge finding. The reading can be sound and the
    error can be in the review. An edge mismatch is a record about the reader - what it heard, what the
    reference word is, which class - and the row carries that; the audio is not touched. A file is re-cut
    only when the AUDIO is proven defective: the envelope shows speech past where the file ends, or a window
    shows a word genuinely missing or genuinely duplicated, on the file itself. A wrong word, a split word,
    a garbled last token, a count one or two off: none of those is grounds to touch a file. Anyone who
    believes they have a real audio defect reports it with the envelope numbers and the window and does not
    open a branch that changes a file. One real cut defect was found in 12,471 rows, and it was proven by the
    envelope, not by a transcript. These tables are the record of how the audio reads - which rows were
    checked and what the check found - not a repair list.

129. OWNER'S ADJUDICATION RULE, and it settles every edge finding by test instead of by judgement. A REAL DEFECT
    is a word missing from a file that turns up at the start of the NEXT file: the audio itself lost the word
    and the neighbour proves it. That is the one case anyone fixes, and it comes to the owner with the two
    files, the word and both timestamps. NOT A DEFECT: a wrong word heard, or a word not heard, where the next
    file still opens on its own correct first word - then nothing is missing, the word is there and the reader
    failed it; record the class and move on. So the test is the seam, not the transcript, and it is cheaper than
    the envelope test because the neighbour's read already exists in the tree. Stricter than 128 and it is now
    the only grounds on which a file in this tree is touched. The mechanical form, so the gate can apply it: the
    question is whether the part missing from this file appears at the head of the NEXT file, allowing that head
    to be a recognised split or fusion of its own reference word (rules 112 and 113). A next file opening يا for
    ياايها, or هل for الم, is a reader shape and proves nothing is missing - it must not be recorded as a defect.
    A short row whose neighbour is itself short or on-count, and whose head is its own word, has nothing missing
    and is a reader finding. A count at or above the neighbour's own ayah count is a screen that makes a pair
    worth looking at, not a verdict. A pair that crosses a part boundary, or whose neighbour has no edge read,
    is could-not-check, never a fault. The 019-024 worker measured the difference on 109 failures: 91 pass
    cleanly, 17 are rule 112/113 shapes that the naive version of this test would have called defects, and 1 is
    unknown because its neighbour has no edge read yet. Seventeen false defects avoided by asking the question
    properly.

130. GRADING BUG, and it invalidates any rate computed without the fix: the Uthmani reference writes ٱلْعَٰلَمِينَ and
    ٱلرَّٰكِعينَ with a superscript (dagger) alef, U+0670. A normaliser that treats it as a diacritic DELETES a letter
    the reference treats as a letter, and then every word carrying it is compared against a word the reference
    does not spell. In data/quran-uthmani.json 9,418 of 83,161 words carry U+0670 - 11.3 percent of the text, which
    is the size of the false-mismatch pool. The 001-002 worker measured it directly: 12.8 percent failing before
    the fix, 4 to 5 percent after, so two thirds of its failures were its own normaliser. The fix is to map
    U+0670 to ا BEFORE the marks are stripped, which is what mktext.py --dagger-alif does. mktext.py and
    cut_surah.py carry it (cut_surah names the worked case: فاصحاب heard, فاصحب in the reference); asrblock.norm,
    nonword.py, paircount.py, spangate.py, edge_effect.py, lastword.py and legal_effect.py still list U+0670 in
    their strip set. Those are not automatically wrong: the bug only bites when the side being compared is RAW
    Uthmani text. tools/text_tokens.json is the converted output and holds ZERO words with U+0670, so a reader
    grading against it cannot lose a letter this way. The gate's numbers are count comparisons and its one
    text-touching line (the repeated-ayah census) reads the converted file: recomputed both ways it prints
    98 texts / 280 ayahs / largest 31 either way, so nothing in the gate moved. The rule for the next report: a
    rate is only a measurement of the audio if it says which side was normalised, and a rate computed without
    the fix is not one. Any character your normaliser drops that the reference treats as a letter is the same
    bug waiting to be counted.

131. WRITE THE DECODE SETTING INTO THE INSTRUMENT STRING. The setting is not unknown, it is unwritten: 12,442
    row-editions across 113 tables carry 45 distinct instrument strings and not one names vad, beam or
    temperature. The tree names its readers by script and pipeline commit, so what a read was set to cannot be
    recovered afterwards - a later reader can see that two counts differ and cannot see whether the difference
    is the audio or the instrument. Every new or touched read block names the setting it ran under; a block that
    does not is not comparable to one that does.

132. NORMALISE THE REFERENCE AND THE READER WITH THE SAME FUNCTION. A comparison that normalises the heard side
    and trusts the reference side is not comparing two normalisers' agreement, it is trusting one of them: the
    reference side was built by a different normaliser with a different opinion about one letter, and that is how
    the dagger-alef question became two thirds of one worker's failures. Where the two sides must be normalised
    separately, both functions are written down side by side and a difference between them is a fault in the
    comparison, not a finding about the audio.

133. A REFERENCE FILE IS AN INSTRUMENT, AND AN INSTRUMENT WITHOUT A HASH IS A RUMOUR. (wF; written as 128 on its branch,
    where 128 on main is the owner's no-recuts rule.) The reference this tree grades against is
    tools/text_tokens.json at sha256 8a864b98d0aee618f1623e8bd95998b242183b793b87314c6eb7e353e002fb4c, 987,774 bytes on
    disk, generated with --dagger-alif so the superscript alef is a plain alef. The same generator run without that
    flag writes a file whose sha256 is 051867f1, 968,322 bytes on disk, and it DELETES the letter instead of
    converting it: العالمين is stored as العلمين. A block graded against that file is not a measurement of the audio.
    Go by the sha256 and never by the size: mktext.py prints a logical token-text size (645,716 for the unfixed
    output, 655,442 for the fixed one) that is not the size of the file it writes, which is how two different
    numbers came to be quoted for the same file tonight. As of 2026-12-07 the tree has exactly one recorded reference sha - spans_053's, put
    there by wJ - and 38 tables that name a reference file with no sha256, which means whoever comes after us can
    identify the document but cannot re-grade against its bytes. That is the one number here that is neither a defect
    nor a clean bill: it is a table that cannot be re-graded, and it costs one line per table to fix. It was swept the
    same night: 36 tables got reference_file and reference_sha256 from the file each names, and spans_023 and spans_024
    turned out to record it inside the row's own sentence ("tools/text_tokens.json sha256 8a864b98..."), which exit 31
    had not read because it looked for a bare 64-hex field and skipped anything under a row. Read by field name rather
    than by path, the tree now records 1,283 reference shas, all 1,283 match the committed files, and 0 tables are
    un-regradable. That was the third false negative of the night with the same cause as the other two. Every row records the sha256 of the reference beside its
    decode setting, and a grader checks the hash before it grades a row, not after. The gate refuses to grade
    against a reference whose sha is not the canonical one (exit 27), in whichever clone holds it. Only 8a864b98 is
    read. Three workers graded against 051867f1 tonight and one of them got a clean result by luck rather than
    method.

134. TWO SCREENS, TWO CLASSES, AND NEITHER REPLACES THE OTHER. (wF; written as 129 on its branch.) The duration screen
    catches a lost span: a file too short for its ayah's tokens, as 007092 is at 9.6 s for an ayah that needs 19.6.
    The seam test catches a moved or missing word: the word absent here and present at the head of the next file,
    allowing that head to be a recognised split of its own first word. A reader who runs only the seam test will
    clear 007092, because ten seconds of audio are absent from both files and there is nothing at the neighbour's
    head to find; a reader who runs only durations will clear every wrong word. The two cover different failure
    classes: a block is not verified until both have run, and neither result implies the other.

135. THE SHARED-EDGE CONTROL. (wB.) A failing edge that sits on a boundary shared with a neighbour, where the
    neighbour's opposite edge reads clean, is the reader's and not the cut's. A misplaced boundary spoils both
    sides at once: a file that starts late loses its own first word and leaves the previous file's last word
    trailing; a file that starts early opens on the tail of the previous word and robs that file of its ending. So
    one clean read on the other side of the same timestamp proves the boundary and leaves the word to the reader.
    It costs nothing, because the neighbour's read already exists. Worked examples, all spans_004 at 128k: 634.895
    (004139 tail جميعا clean, 004140 head وقر for وقد), 1133.32 (004157 tail يقينا clean, 004158 head برفعه for بل),
    1144.305 (004158 tail حكيمه pausal, 004159 head وام for وان). The limit: this settles the boundary, not the
    word, and says nothing about the first file of a surah or the last file of a part, which have no neighbour
    read on one side. Those are the seam test's, and the seam test is the one that decides defect.

136. CHECK THE INSTRUMENT'S SHA AT CLONE TIME, NOT WHEN YOU GRADE. (wB.) A clone inherits whatever tree it was made
    from, so a clone made from a working tree that held an uncommitted experiment carries the experiment into
    tools/. That is how wB's reference came to be contaminated inside its own clone's tools directory. There are
    two distinct reference files in circulation and only one of them is read: tools/text_tokens.json at sha256
    8a864b98d0aee618f1623e8bd95998b242183b793b87314c6eb7e353e002fb4c, 987,774 bytes, generated with --dagger-alif;
    and the same generator without that flag at 051867f1, 968,322 bytes, which deletes the superscript alef. Copies
    of the second were found in fourteen clones on this box tonight, including the retired tools/pipeline clone, and
    every one of them was replaced with the canonical file and its old bytes kept beside it as
    .BAD-051867f1-DO-NOT-USE. Run the hash check when you clone, before you have graded anything, so the discovery
    costs a second instead of a whole block.

137. THE SEAM TEST MATCHES WHOLE TOKENS, NEVER SUBSTRINGS. (wG, and it corrects the first coding of 129's test.) wG's
    first pass matched substrings, so it found الم inside المصير at the end of 024042 and reported a defect - but
    المصير is that file's own last word. Two of its flags were that shape. The test has to match a whole token, or
    a head that is a PROPER PREFIX of the missing word on a consonant skeleton of three letters or more, and
    nothing shorter; the other direction is the trap, because a three-letter definite article would convict every
    word that begins with it. المصير with only الم at the next file's head is a defect shape; الم at the end of a
    file whose neighbour opens on المصير is not. A seam test that matches substrings convicts the corpus for
    containing the letters it is looking for. Applied to this tree, the count screen's 150 candidates all vanish
    under the word test: exit 32 prints 0 candidates, 426 clean seams and 405 could-not-check.
    wG's numbers for the record, all against the committed reference: spans_019-024, 1,222 row-editions, 1,118
    pass the two-word edge test at 91.5 percent, 104 fail at 8.5 percent and every one is classified, 0 rows are
    left without an edge word, and 104 of 104 are cleared by the seam test with zero defects. It corrected its own
    102 to 104 after counting, which is the behaviour worth recording.
    The contamination size on that block: 439 of 1,222 rows, 35.9 percent, were graded against 051867f1. No verdict
    could flip, because the edge matcher strips the alef, so the damage was nil - but that is a property of the
    matcher and not luck, and the distinction is the whole point of 133.

136b. spans_086-114 IS CLOSED ON THE EDGE TEST, AND ON 2026-12-07 THE COUNT TEST WAS ADDED TO IT.
    wJ measured all 352 row-editions that carried a positive verdict with no per-row count: every one was the same
    block shape - n null, verdict clean, instrument whole_file_asr, from one run, juz30-wholefile-asr-2026-12-07T0145+0200
    across 28 tables, 176 files times two editions - stamped from the edition block's arithmetic (files_read equals
    rows, clean equals rows minus flagged) rather than from counting that file's words. So the edges were read and the
    count was never written down. wM's payload exists: /downloads/juz30_stamps-2f4000b2.json carries heard, exp and
    diff for all 668 row-editions, and heard equals exp plus diff on every one, so all 668 now have n, diff and
    n_source written from it. Until that write, the block was closed on the edge test and NOT on the count test, and
    those are two different claims. Any earlier sentence that called this block closed without that qualifier was
    describing one claim and asserting both.
    And the reader is a THIRD instrument, not merely an unnamed one: wM's payload string, verbatim, is fw 1.2.1 /
    ct2 4.9.2 / small 3e305921506d8872 / int8 / cpu_threads=4 / ar / vad_filter=True / all else default. The lanes run
    vad off and loop off. So the block's counts came from a reader that filters speech before transcribing and can
    repeat a clause, and the phrase "all else default" is exactly what hid condition_on_previous_text - which is why
    the tree could not answer the loop question until the payload was read. Agreement between the block's reader and
    the re-read is corroboration and disagreement is a defect found; they are not the same reader and no row in these
    tables should be described as if they were. 32 of the block's 668 row-editions are short against the canonical
    count and the payload carries no window and no measurement for any of them.

138. THE SHORT-COUNT CENSUS IS A STATED LIMIT, NOT AN EXPLANATION. 831 short row-editions carry a positive verdict, 0 of
    them sit in a part whose seam screen reported a candidate, 645 are one token short, 88 run below 1.2 s per expected
    token, and 6 carry a note that names the collapse with an independent check. The rest are not explained row by row,
    and the reason is a fact about the tree rather than about the audio: no per-token spans are stored anywhere -
    heard_tokens (16 blocks) and tokens (8) are word lists without times and last_word_end gives only the final token -
    so a collapse can only be named by re-reading the file with word timestamps. The seam screen, not the count, is
    A short count can also disappear on a re-read, and that is not a correction to the number but a fact about the
    class: wD re-read two of its one-token rows on 2026-12-07 and 009003 came back 32 of 32 where the stored block said
    31 of 32, and 009004 came back 22 of 22 where the stored block said 23 of 22 - one row gained the token it was
    short and the other lost a surplus token that was never in the audio, both at coverage 1.000 and both ends on the
    ayah's own words, both editions. So a short count is a property of one read, not of a file: the 825 should be read
    as "825 row-editions where one particular read came up short", not as 825 files with something missing. Two rows
    are evidence about the class and not a correction to the number; the count stands as counted.
    what decides a defect. Do not invent explanations: a note that says "collapse over 8.76-16.68 s" when nobody
    measured 8.76-16.68 s is a fabricated record, and that is the one thing this build cannot afford. The 88 below
    1.2 s per expected token are listed in /downloads/short-below-band.csv with table, ayah, edition, span, expected
    and read tokens, span per expected token, first and last heard words, part and master: they are the only rows where
    a short file is plausible at all, and they are a smell screen, not a finding.

139. A CHECK THAT COMPUTES ONE THING AND WRITES ON ANOTHER REPORTS SUCCESS IT NEVER TESTED. tools/spanwrite.py --recount
    computed the read_by_edition moves and then wrote only when flagged_by_class also moved, so it printed "derived
    headers already agree with the rows" for ten tables whose headers disagreed, and would have gone on doing it
    forever. It now reports and writes both. That is the fourth screen tonight that reported a fact it had not
    measured, and the shape is worth naming: the computation and the write condition were about different fields.
    The fifth false positive of the night is the same shape and the funniest: the stamp test matched the bare
    substring "stamped" inside a note that said "a word-timestamped read of master 11483230", convicted a block
    that was describing its own read, and dropped the closed count 44 to 43 on a sentence. The pattern now matches
    the word. Every screen that failed tonight failed by reading a string instead of a quantity.

140. SELECT ROWS BY NAME, NOT BY A FLAG SOMEONE ELSE SET. wF's first pass selected rows by per_row_read, which was set on
    all 119 rows of the merged table, so it rewrote the instrument on 103 rows belonging to other workers before
    catching it in verification and restoring from main. A flag is a claim by whoever set it; a name is the row's own
    identity. Nothing corrupt was pushed, and the reason is that it verified rather than that the selection was sound.

141. A HEADER FIELD THAT ASSERTS SOMETHING ABOUT ROWS MUST BE CHECKED BY SOMEONE OTHER THAN WHOEVER WROTE BOTH. The recount
    found spans_005's header counting 16 recogniser flags where the rows carry 95 and omitting over_count entirely
    while the rows carry 19; spans_054 claiming 56 clean against 52 at 128k and 49 at 64k; spans_055 claiming 79 files
    read and 40 clean against 77 and 39; spans_007's legacy read block claiming 194 clean at 128k against 145 clean
    rows, 6 chunked against 0, and 13 flagged names against 62. A header is the number a report gets built on, so a
    header nobody re-derives is an optimistic claim in the direction nobody checks. Every header is derived from the
    rows by tools/spanwrite.py --recount, the sweep reports what moved by name and by how much, and a dry sweep shows
    109 further tables whose legacy read / read_128 / read_64 headers disagree with their rows.

142. A CHECK THAT RUNS AFTER THE WRITE IT GUARDS IS DOCUMENTATION OF A FAILURE, NOT A DEFENCE AGAINST ONE. The parse check
    belongs in the pre-push hook, not after the push: a gate that runs after the tree is written records the incident
    and cannot prevent it. The same shape elsewhere - a reference sha checked after grading rather than at clone time,
    a header recounted after the report is sent, a merge gated after the push - and each one reads like a control
    while behaving like a log.

    Worked example, mine, an hour after this rule was written: I committed tools/coverage.py while it did not parse -
    a bad import insertion left an IndentationError at line 171 - and pushed it, so the gate could not run at all in
    that clone until I caught it on the next invocation. The same commit had put the new exit 35 inside exit 30's elif
    branch, where it would have run only when exit 30 was already green: a check placed after the condition it was
    supposed to police. Both were found by running the gate, not by reading the diff, which is the whole point. The
    gate now prints its own parse result in the same command that writes the file, and exit 35 sits at the top level.

143. A CUT PLACED WRONG FAILS IN BOTH EDITIONS, BECAUSE THE BOUNDARY IS A NUMBER AND BOTH ENCODES SHARE IT; A FAILURE IN
    ONE EDITION ONLY IS THE RECOGNISER, NOT THE CUT. (wA, and it is the mirror of the rule that the two editions are two
    instruments on one boundary.) wA's evidence: 145 files, 290 reads, both editions, 27 fails over 16 files - 11 fail
    in both editions, four in 128k only and one in 64k only, and every one-edition failure is a letter substitution or
    a short read. That removes a whole class of false defect without a re-read. Two things go with it, because they are
    what a future reader will get wrong:
    - Both editions agreeing is NOT proof of a defect either. It is a candidate, and the owner's seam test still
      decides. wA has one such candidate, 056069, first heard هل against expected انتم in both editions, and whether
      هل is 56:68's last word is being tested; if it is, that is the second real defect in this build.
    - One edition failing alone is not automatic clearance. The test is a different READER on the same file, not a
      second opinion on the same instrument, and a word that is genuinely there survives a change of reader.
    A rule read as "both editions failing means broken, one edition means fine" will be misused within a week, and the
    person who misuses it will be right about the words and wrong about the conclusion.

144. ONE HEADER PER FACT. read_by_edition is the maintained header: it is derived from the rows on every recount and it
    is the one a report reads. read, read_128 and read_64 are the legacy single-edition headers and they are SUPERSEDED -
    two copies of the same fact diverge, and the divergence is what this build spent a night chasing. They are recounted
    mechanically until they are removed, and a table that carries one should carry only one. Where a legacy header
    cannot be derived from the rows at all - spans_010, 011, 012, 013, 031, 032, 033, 034 and three others store a
    read.files_read of 220, 248, 224, 88, 35, 31, 74, 55 while their rows carry no readable blocks in that shape - the
    sweep NAMES it and leaves it alone. A recompute that writes 0 over a real 248 is a content loss dressed as a fix,
    and inventing a value is worse than carrying a stale one that a reader can see is stale.

145. A LEGACY HEADER RECOUNT CANNOT DERIVE FROM THE ROWS IS NAMED AND LEFT ALONE - NEVER ZEROED AND NEVER INVENTED. The
    first sweep of the tree wrote 0 over real numbers on ten tables: spans_010 220, spans_011 248, spans_012 224,
    spans_013 88, spans_031 35, spans_032 31, spans_033 74, spans_034 55 and three more, because those tables carry
    a legacy read header describing reads their rows do not hold in that shape. That would have erased the only
    record those tables ever had reads, and it would have looked like a clean sweep. The whole tree was reverted, a
    guard was added, and the re-sweep names each of the eleven and leaves it: 106 of 117 tables now have every
    derivable header key agreeing with their rows, and the eleven are listed in the sweep report by name. A
    recompute that cannot derive a value does not have one, and inventing it is worse than a stale number a reader
    can see is stale.

146. COUNT EDGE WORK BY WHAT A ROW STORES, NEVER BY THE NAME IT STORES IT UNDER, AND USE THE OTHER EDITION AS THE CHEAP
    SECOND INSTRUMENT. (wG.) A census keyed on the field names first_heard and last_heard said 1,212 of 1,222
    row-editions in spans_019-024 had no edge words and needed reading; keyed on whether the block holds a heard
    first token and a heard last token under ANY name it was 136. The other 1,076 already carried them as first and
    last, and 136 were genuinely unread. A field-name census measures a renaming, not a read, and it reports the whole
    tree as unread on the night somebody standardises a name. The second instrument is the same row in the other
    edition, and it costs nothing because the read already exists: 019023 at 64k heard سيا for منسيا - the reader
    clipped the word's head - while 128k read the same span clean on the same ayah, so the file is not the fault and
    the reader is what varies between two editions of one cut. When both editions hear the same wrong edge the file is
    the suspect; when they differ the reader is. The write that followed put first_heard, last_heard, edge_class and
    edge_ref_sha256 on all 1,222 row-editions - 4,888 keys into 1,222 blocks, inserted textually at each block head and
    proved by parsing rather than by eye: the stamped object equals main's body plus exactly those keys, 4,888
    insertions and 0 deletions. A stamp write does not need a re-serialisation, and a re-serialisation is what makes a
    diff unreadable; a locator that walks the text must track brace depth and array indices, because a row's audio
    blocks also carry 128 and 64 keys and a name match without depth lands the stamp in the table's own header.

    For whoever opens spans_019-024 next, in wG's own words: read the rows and not the header, because every count
    in these six tables was re-derived from the rows at write time; count edge words by what a block stores rather
    than by the field name it stores them under, since 1,076 of these rows say first and last while the newer ones
    say first_heard and last_heard; and check edge_ref_sha256 on the row itself before quoting any rate from it, so
    the reference a number was measured against travels with the number.

    Worked example, and the cleanest one in this file: after wG's edge stamp, 1,222 blocks carried edge_ref_sha256 and the
    audio check took the first 64-hex string on each row and compared the mp3 against it. It reported 1,208 files as not
    matching their recorded sha256. Every one was false. The two values are both sha256s, both 64 hex characters, both on
    the same row, so no check can tell them apart by shape - only by name. Compare a field you have named, never a string
    that looks like the right kind of value. This replaced nothing: the word-timestamped case above stays, because that one
    is a substring in a word and this one is a different fact in the same shape, and a reader meets both.

    A header can also be wrong on its own, without disagreeing with a single row: the 64k copy of spans_053 said clean
    56 of 63 files and listed one flagged file, so six names had been dropped from the list while the clean count kept
    them. Every screen in the gate read one field or the other and none of them added two of the header's fields
    together, so it survived. That is a class - a header that is internally inconsistent rather than inconsistent with
    its rows - and exit 35 now closes it: clean plus flagged must equal files_read, 96 headers checked.
147. SILENCE UNDER A TAIL SURPLUS PROVES A HALLUCINATION; REAL AUDIO UNDER IT PROVES NOTHING. THE TAIL-WINDOW READ
    DECIDES WHOSE WORDS THEY ARE. (wH, correcting a weaker form of this rule.) شكرا لكم at a tail was being called a
    Whisper hallucination on the strength of unvoiced time beneath it, and wH showed the phrase can sit on real audio:
    004090 carries it at 58.90-60.09 s, peak -24.2 dB, 105 of 193 frames voiced - and that audio is the ayah's own
    last word سبيلا drawn out, which the whole-file pass split into سبيل plus شكرا لكم. So silence under the phrase
    proves a hallucination, and real audio under it does not prove a cut. The test that discriminates is a windowed
    read started at the beginning of the suspect audio: on 004090 a window from 57.0 s renders كم عليهم سبيل and from
    59.0 s renders بيلة - both the tail of سبيلا, neither belonging to the next ayah, so the surplus is the reader.
148. A SURPLUS THAT OPENS ON THE NEXT AYAH'S FIRST WORD IS NOT A LATE CUT UNLESS THERE IS VOICED AUDIO BENEATH IT.
    (wH.) 004091 looked like a textbook late cut because its surplus opened on ستجدون, which is 004092's first word.
    The envelope showed those words at 49.240-49.340 with zero duration, 0 of 27 frames voiced, peak -70.8 dB, and a
    window from 49.0 s returned nothing: 4:91 and 4:92 both simply open on ستجدون. A rule with one condition cannot
    tell a coincidence from a fault. No surplus at a tail authorises a re-cut on its own - the envelope decides
    whether anything is there and the tail-window read decides whose words they are - and neither of those is a
    re-cut authority anyway. Only a word missing from a file that turns up at the head of the next one is, and that
    one goes to the owner.

149. READER-SURPLUS IS A GRADING CLASS, AND IT IS THE FLEET'S CLASS, NOT A LANE'S. (wI wrote it; the conditions below
    are the tree owner's, and they supersede any lane's local form.) A row whose last heard token is not the ayah's
    last word is not thereby failed. The grader asks whether the ayah's last word appears among the last four heard
    tokens; if it does, the surplus is the reader's, the row passes, and the note names the surplus with its evidence -
    004090's سبيلا heard as سبيل plus شكرا لكم is the worked case. A surplus that opens on the next ayah's first word
    is the same class, not a late cut, unless a tail window from the start of the suspect audio returns voiced words.
    Three conditions tighten it. One: the four-token window is a screen, never a verdict - a row where the word is not
    in the last four is UNEXAMINED, not failed, and it must be written down as unexamined so nobody reads a miss as a
    fault. Two: a pass on this class requires EITHER the envelope showing the whole surplus region unvoiced OR the
    window read that names whose words the surplus is; a surplus with neither is a note without a measurement. The
    envelope is enough for the same reason silence under a tail proves a hallucination (rule 147): words cannot be
    hiding in audio that is not there, so a surplus over unvoiced time is the reader appending words, and no window can
    change that. wJ's 048027 is the worked case - the 64k pass appends شكرا at 48.88-50.16 over 0.0003 rms. But the
    envelope only settles it when the WHOLE surplus region is at or below the stated threshold; any voiced part of it
    means a window, because a quiet real word under a threshold is exactly what the threshold cannot rule out. The note
    must carry the interval and the measurement either way, so a reader can see which test was used. This is the same
    principle the early-cut screen runs on, and it is cheaper: the envelope is already stored, a window is not. Three, and wL found it by trying to run the rule: THE SCREEN
    REQUIRES THE READ'S FULL TOKEN LIST. These tables store only the last heard token, so on most rows the four-token
    window cannot be run from the row at all - wL screened 1,835 positive row-editions on the last token, one survived
    (057010 at 128k, already cleared as a reader loop, 56 words against 37 tokens with last_word_end 77.0 s inside a
    58.54 s file), and it refused to call the other 1,834 a pass. It was right. A row that stores only last_heard is
    COULD-NOT-CHECK on this class and must be recorded as such, never converted into a pass. Without that sentence
    every lane quietly turns "I could not run this" into "this passed", which is exactly the failure in 150. Three: nothing in this class authorises a re-cut - a window that returns the next
    ayah's first word over voiced audio is a late cut and goes to the owner, and the grader still does not cut. Every
    lane grades with this class or says in its report that it did not, because a pass rate computed across lanes using
    different classes is not a pass rate.

150. A SCREEN THAT LOOKS FOR A FIELD WHERE THE ROW STATES THE SAME FACT IN A SENTENCE IS THE SAME DEFECT AS A SUBSTRING
    MATCH. FOUR INSTANCES IN ONE NIGHT, ONE CAUSE: the check reads the SHAPE of a value instead of the fact it carries.
    (1) The stamp test matched "stamped" inside "word-timestamped" and reported 352 hollow rows that were stamped.
    (2) The audio-sha check took the first 64-hex string on a row and compared 1,208 mp3s against the reference text's
    digest. (3) Exit 31 looked for a bare 64-hex field and skipped anything under a row, so spans_023 and spans_024 -
    which record the reference sha inside the row's own sentence - were reported as naming a reference with no sha256.
    (4) A census keyed on the field names first_heard and last_heard reported 1,212 unread row-editions where 1,076 of
    them carried the same words under first and last. The rule for anyone writing the next screen: name the field you
    mean and read that; if the fact can also be recorded in prose, read the prose too; and when the screen cannot tell,
    print could-not-check rather than a count, because every one of these four printed a number that was wrong in the
    direction of work. The largest instance is wL's, and its factor is the evidence: comparing last_heard to exp_last as
    strings flagged 747 rows, 40 per cent of its lane, which reads as a crisis; a light normaliser took it to 141,
    edit distance and containment took it to 1. The fact the string screen missed is the one the rows carry - the same
    word, spelled the way that reader spells it. 747 to 1, and the one that survived was a real reader loop. A rule
    that says "beware string comparisons" is advice; a rule that says 747 rows became 1 is evidence.

151. NO MASTER IS GRADED, AND NO FILE CUT FROM IT IS GRADED, UNTIL ITS DECODED DURATION IS WITHIN TOLERANCE OF THE
    CATALOGUE. (S2, S3 and the 29/32/33/34 fetch set; this replaces the incident list that was rule 87's second half.)
    No exception for a plain download, none for a file that looked complete, none for a second attempt that seemed
    fine. ffmpeg -c copy returns 0 on a truncated HLS transfer, so a short fetch produces plausible measurements of
    the wrong audio and every number computed from it is a number about a file that is not the master. The evidence,
    decoded seconds against catalogue: part 7 came back at 1399.0 s; part 20 at 704.485 s and then nine of nine
    passed on a retry; part 22's ref 12169445 measures 1724.0 s while 009129's row puts that part's end at 1825.325 s;
    part 35's refno 11356951 arrived at 393.997 s against a catalogue of 1735 and was refused; part 62's ref 11483228
    measures 1614.0 s while spans_059's own note says 1823.928 s. S3's summary is the finding, not the list: every
    part it staged tonight except part 28 arrived truncated at least once. That is a server that returns short files
    silently, not a handful of bad parts, and a rule written as a list of bad parts would have let the sixth one
    through.

152. A count can be wrong on one edition and right on the other, so no row closes on its twin. wL filled 022's
    seventy-three stamped 64k rows and 023's sixteen by reading each file, then compared every row against
    its twin. Fourteen rows disagree, and two of them by more than twenty tokens: 022002 has 21 words at 128k
    and 45 at 64k against a reference of 22, and 022054 has 39 at 128k and 21 at 64k against a reference of
    21. Windowed reads on the offending file settle both, and both are whole-file decoding loops rather than
    audio: 022002's 64k whole-file transcript runs the ayah twice and repeats حمل six times, while two
    no-overlap windows give 21 words with the ayah once; 022054's 128k whole-file transcript gives the ayah
    once and then repeats وإن الله لهاد الذين آمنوا به فتخبت له قلوبهم twice more, while two windows give 20
    words. The other twelve are ±1 to +8 and clear on the named pair. A twin comparison is therefore the
    cheapest detector of a bad count in the tree - fourteen rows in two surahs, two of them gross - and it is
    evidence about the reader only. It never settles a row: each edition is judged on its own file, and where
    the twin looks right the correct conclusion is that the other read is wrong, not that this row is fine.

153. A minus one is a cause, not a number, and the two causes seen in 022 are different. Three rows read exactly one
    short in both editions - 022002, 022064 and 022067 - and in each the missing word is not missing: the reference
    splits a pair the reader fuses, "وما هم" heard as "وماهم", "له ما" heard as "لهما", "منسكا هم" heard as
    "منسكنهم". Every reference word is present on the consonant skeleton, in order, with the right first and last
    word, so the count is short by one and the audio is complete. Name the fused pair in the row and the row is
    settled on its own evidence. 022054 was not that class at all: its minus one came from a probe boundary. A
    no-overlap windowed read with the boundary at 20.0 s cut through the middle of one clause, that window returned a
    garbled single token for the pair, and the count came out 20 against 21; the same file read with the boundary at
    15.0 s returns 21 of 21 with every token, and the whole-file pass returns 39 because the decoder loops the last
    clause twice. So before a windowed count is allowed to settle a row, move the boundary and read again: a boundary
    that falls inside a word pair manufactures the same minus one as a fusion and looks identical in the total.

154. THE EDGE STANDARD IS A NORMALISER LADDER, NOT A STRING COMPARISON. (wL's measurement, wI's corrected bar, adopted for
    every lane.) A heard edge is graded in rungs: exact match; then the same word under a light normaliser - definite
    article, alef insertion, ta marbuta, the ض/ظ fold; then skeleton, containment, and edit distance at or below the
    threshold. Passing ANY rung is CLEAN, with the variant named in the note. Passing none is where a hearing variant
    lives, and that row stays cleared. The reason is a measurement, not a preference: comparing last_heard to exp_last
    as strings flagged 747 rows, 40 per cent of wL's lane, and the ladder took it to 1. A spelling variant is the word
    being there, and a writer that requires both edges exact or prefix-split will clear rows whose last word the
    recogniser merely spells differently. Every lane grades on this ladder or says in its report that it did not,
    because otherwise a clean in one lane is not a clean in another and the pass rates across surahs are not comparable
    - the same disease as two readers wearing one instrument string.

155. EXIT 20 HAS A NAMED ROW NOW, AND A DISPOSITION IS NOT A DEFECT. (wD's read of spans_009, the first merge after
    the screen began printing names.) exit 20 lists every row-edition whose positive verdict sits at least 3 counts
    below the ayah's token count. Until this merge it listed 107 rows and not one of them could be named. wD read the
    58 undecided row-editions in spans_009 whole-file with word timestamps; one of them, 009117 [128], came out
    cleared at 22 against 27 and is the first row to enter the list with evidence attached: five reference words
    carry no heard token, the read opens on the ayah's own first word and closes on its own last word, and the
    per-token duration is 1.677 s against the 1.508 s median. A collapse that costs 5 of 27 tokens and still leaves
    the per-token time above the median is a reader collapsing a run of short words, not audio missing from the
    file. So it is recorded as a reader-collapse in work/exit20_dispositions.json, it is not a re-cut, and it does
    not block a push. The rule: exit 20 is a disposition list, and a disposition is a finding about the read, the
    same kind of thing as fusion and split. A row in that list is not thereby an audio defect; an audio defect is a
    different finding with a different name.
    Keep this list and the seam class apart in the code. A seam whose frames are voiced on both sides may sit
    inside a continuous sound, which is an audio question answered by a window or by the owner's ear, and exit 20
    counts words. A row that lands in both appears in both places with both reasons, and neither one closes the other.

156. A VERDICT CARRIES ITS PROVENANCE, AND INHERITED IS NOT A PASS. (the exit 13 fix, and its residue.) exit 13 used
    to say 372 row-editions carried a verdict stamped from an edition block, which named a count and no owner. Every
    positive verdict now carries verdict_source: measured, meaning this tree read it and names the instrument, or
    inherited, meaning it is carried from an earlier edition with no read of its own here. A row that carries a token
    list can never be marked inherited, because it could have been measured and the marker is for what this tree
    cannot measure, not for what nobody has tried yet. An unmarked row has no default, because a default would bless
    every unmarked row in the corpus at once. The gate prints the split: measured 8, inherited 352, unmarked 12,
    and those 12 fail exit 13 by name - spans_021's 021003, 021014, 021017, 021022, 021023, 021028, 021030,
    021034, 021036 and 021039 at 64, and 073020 at both editions. Eleven of the twelve are the 64 edition, which is
    what a 64 verdict copied from the 128 edition block looks like. Their blocks carry a count under heard_words and
    a named instrument, but they also carry edition_block, or a note saying the edges were stamped, and n is null on
    every one. Until each has a read of its own edition the gate is red on 12, and that is the correct state rather
    than a note explaining why the line is absent. The reason the line was green before this is in 158.

157. THE TWO EDITIONS ARE ONE BUILD OR THEY ARE NOT, AND THE GATE SAYS WHICH. (45 work files had diverged and no line
    said so.) exit 11 was documented as "a table that differs between the clones" and could never fire between the
    editions, because the editions are two repositories with two histories: the check compared them only when both
    stood at the same commit, and they never can. Parity is now a content comparison. Every work file must agree,
    apart from the files and fields that are per-edition by construction, and those are named in the code rather
    than assumed: read_*.json, which is a read summary per edition, sweep_ledger.json, whose entries name the
    edition, the tree sha they measured and when, and inside a table the edition label and a per-edition source tag.
    Everything else is a failure, printed with the first differing paths in each file. On the day it went in it found
    3 files that existed on one side only and 37 that differed, which was the part 61 lane and the 086-114 provenance
    landing on 128k and nothing on 64k. Mirroring them made both editions green on exit 11 and identical in every
    compared file. A lane that lands on one edition is now caught the same day instead of accumulating.

158. THREE WAYS A COUNT LIES, ALL THREE FOUND IN THIS GATE'S OWN OUTPUT. First, subtracting one total from another:
    exit 13 removed the inherited total (352) from the stamped total (12) and got zero, so twelve real stamps printed
    as a pass. The fix is to exclude the inherited rows by identity, row by row, and never to subtract two totals.
    Second, a fixture that fires a code incidentally: the base fixture fires 16 and 20, so a fixture that "shows" 20
    by adding a short count proves nothing, and the harness now prints demonstrated separately from noticed, with 20
    on the noticed list. Third, a writer that extended a list with a string: spans_001's open_items became a
    79-element character list, and no screen read it as wrong because every screen checks a table, never a field's
    type. It is now two verbatim items. A note field is data too.

159. NEVER SUBTRACT ONE TOTAL FROM ANOTHER. EXCLUDE BY IDENTITY, ROW BY ROW. (exit 13, and three other lanes the same
    day, which is why this is a rule and not a footnote.) exit 13 had a total of stamped row-editions and a total of
    inherited ones, and it reported the difference. The two numbers were never the same quantity: 12 stamps and 352
    inherited verdicts, and 12 minus 352 clamped to zero. Twelve rows that say a verdict was copied, with no count of
    their own, printed as a pass, and the line looked green for as long as nobody compared the two sets. The fix is
    mechanical and it is the rule: collect the rows that qualify, remove the rows that are covered by an exclusion, and
    count what is left. Never compute a remainder from two aggregates, because an aggregate has already lost the
    identity that would have told you whether the subtraction was meaningful. This is the same defect as a recount that
    computes one field and writes on another, and as a screen that compares counts instead of words: the arithmetic is
    right and the operands are wrong.

160. A CHECK MUST BE SHOWN TO FAIL ON A BROKEN INPUT BEFORE IT IS ALLOWED TO PASS ON A GOOD ONE. Three gates in this
    tree were green because they were structurally incapable of being red. exit 13 subtracted two totals that were not
    the same quantity and clamped the result to zero (159). exit 11 was documented as the parity failure and compared
    the two clones only when both stood at the same commit, which two separate histories never do, so the check that
    was supposed to catch the editions diverging could not fire on the day they diverged. And a duration test reported
    from another lane the same day cannot fail on contiguous timestamps, because contiguity is how those timestamps
    were built. The general rule, and it is the most common defect in our own instruments rather than three separate
    incidents: build the broken input, run the check against it, watch it go red, and only then let it pass on the good
    one. The fixture harness in tools/coverage.py is that discipline for the codes it covers, and the codes it does not
    cover are listed with what each would need instead of being assumed to work. A green line nobody has seen fail is
    not evidence; it is the absence of evidence wearing a verdict.

    The queue follows from this: the twelve stub stamps go in front of the exit 20 rows. A short count is a question,
    and a stamp from a stand-in reader is an answer that cannot be trusted, so the stubs are cleared first and the
    disposition count for exit 20 does not move until they are.

161. THE PROOF OF 160 IS THE DAY THE CHECK FIRED. (exit 11's first real catch, one minute after it went in.) The
    edition-parity check compares content, not commits, because the two editions are two histories that can never
    share a sha. Within a minute of it landing, work/exit20_population.json was pushed to the 128k repo only, and
    the check failed on it: one file exists in one edition and not the other. That is the argument for 160 written
    by the tree instead of by me. A gate that has never been seen to fail is a claim; this one failed on a real
    divergence the same morning it was built, which is the only kind of green worth trusting afterwards. It also has
    to compare every file in work/ and not only the JSON tables: on the day exit 37 landed, its record file existed
    in the 128k edition and not the 64k one, and the check could not see it until the glob went from work/*.json to
    work/*. A check has a shape as well as a subject, and the shape can hide the subject.

162. A TOTAL NOBODY CAN RE-DERIVE IS NOT A NUMBER. (the exit 20 population, 110 against 108.) work/exit20_population.json
    is now one row per line, sorted by deficit, each line carrying the row key, the count, the ayah token count and
    the deficit, with the histogram in the header. tools/exit20diff.py compares any reproduction against it in one
    command: it groups by deficit, prints a cell table, and names the rows inside the cells that disagree. That is
    how a disagreement of 3 in 110 becomes four deficit cells and then four rows instead of a hundred and ten. The
    same lesson in a smaller place: 13abc3e's commit message said 107 because it was written before the 009 merge
    added 009117, which is deficit 5, while the file and the gate both said 108. A total quoted in a commit message
    is a total nobody re-derives, so the number belongs in the file that carries the rows.

163. THE 110 AGAINST 108 WAS A STALE CHECKOUT, AND THE DIFF SAID SO IN ONE COMMAND. (wA's reproduction against
    work/exit20_population.json.) Six row-editions over five files, and every one was a row whose stored block differs
    between main and the branch wA was standing on, not a row the two sides counted differently. 009117 [128] is
    cleared at 22 of 27 on main and unsettled on wA's copy, and unsettled is not a positive verdict. 007092 moves
    both editions from 7 of 13 to 9 of 13, which is the same pair changing cells from deficit 6 to deficit 4. 006052
    both editions at 12 of 25 and 006108 [128] at 15 of 25 are in wA's tree and not in main's file at all. The cause
    is position, not arithmetic: p61-meta's merge base is e7973d7, main is 161 commits ahead of it, and spans_006,
    spans_007 and spans_009 have all been rewritten on main since. wA then ran the predicate over main's tables and
    reproduced the file exactly, 108, cell for cell, with the tool printing that the two populations are the same set.
    So 108 is right for main and 110 was right for the tree wA was standing in, and the tool settled in one command
    what would otherwise have been two people reading 108 rows.

    The mechanism is worth its own line, because it is a trap rather than a curiosity: a row can leave this population
    by being rewritten, not only by being cleared. 009117 was unsettled, which is not a positive verdict, so it was
    absent; a later read made it cleared at 22 of 27, so it entered at deficit 5. The population is a function of the
    tree it is computed on, which is why the file now carries the rows and the diff tool compares trees rather than
    arguments.

164. NO BRANCH MERGES BECAUSE IT EXISTS. (policy, after 38 unnamed branches were counted in the 128k repo.) A branch
    merges into main when someone names it and can say what it changes and what it costs. Age is not a reason, an
    author is not a reason, and being green on its own gate is not a reason either, because a worker's gate report is
    that worker's measurement on that worker's tree. The count of unmerged branches is therefore not a backlog to be
    worked down; it is a list of claims nobody has made yet. Two corollaries from the same morning: a superseded branch
    is left in place rather than deleted, because it records what the work looked like before the thing that superseded
    it joined (wB-read-sha, after wB-seam-004 added the seam scan to the same provenance), and an edition is not merged
    until both editions carry the change, because a change that exists in one edition only is the divergence exit 11
    was built to catch.

    Related, and not yet true here: wordowner.py on the Mansour side is the only screen in either tree that can see a
    per-ayah file missing its own opening, which is what a late cut delivers - a file that is incomplete and that no
    gate in this tree would flag. On Minshawi the row's own edge words are the nearest thing (first_heard against
    first_expected under the normaliser ladder), so a file cut past its first word should show as a cleared or
    unsettled row rather than as a silent pass, but that is an argument and not a measurement until someone runs it.

165. TWO PASSES THAT AGREE ARE ONE INSTRUMENT, NOT TWO WITNESSES. (wH's 19 exit-20 re-reads, and the reason their
    agreement cannot be quoted as a clearance.) A whole-file pass and a 30 s windowed pass agree even when both are
    wrong, because they are the same recogniser on the same audio with the same weights: a phrase the model drops
    inside the file is dropped in the window too. Agreement therefore raises confidence in the COUNT and says nothing
    about the AUDIO, and a record that offers it as evidence of a clean cut is offering the same reader twice. The
    independent checks in this tree are the ones that leave the recogniser: the row's own edge words against the
    reference's first and last, the duration per expected token against the fastest exact read in the surah, the
    decoded master against the catalogue duration, and a cut that would have to have happened inside speech to
    explain the loss.

    What the 19 did establish, and it is worth keeping separate from what they did not: on all 19 the plan-span
    duration is exact and the file carries the ayah's own first and last word, so nothing was cut short at either
    end. The count shortfalls are collapse over repeated or interior phrases, which is a reader finding and not
    missing audio. After both editions took the eight branches the population went 108 to 98: ten row-editions left,
    none entered, and one that stayed moved from 31 to 33. A row leaving this population is not by itself a row
    cleared - the same rewrite mechanism rule 163 records - so the ten are named in the merge record rather than
    counted as progress.

166. THE REFERENCE IS INDEXED [surah][ayah - 1], AND AN OFF-BY-ONE READS AS A WRONG AYAH. (found while building
    tools/fusioncheck.py, in an ad-hoc script that had used [ayah].) tools/text_tokens.json holds one list per surah
    with index 0 at ayah 1; in surah 1 that entry is the basmala, because the basmala is ayah 1 there. An index of
    [ayah] therefore compares every read against the NEXT ayah, and the output looks like a read of the wrong file
    rather than like a bug in the reader: the first attempt at the fusion test reported all eight token-bearing rows
    as reading a different ayah than their file name, and the eight were right. The gate's own token count uses
    [ayah - 1] and was never wrong, which is why the population's numbers held while the ad-hoc script's did not.
    The general form is rule 158's: a check that reads the wrong cell reports a fault in the data.

167. THE 64k EDITION IS BUILT FROM THE 128k FROM TODAY, AND NOBODY CAN SAY HOW THE FILES BEFORE IT WERE BUILT.
    (owner's ruling today; wB's check of spans_004 the same hour.) Three sentences, and the third is the one that
    does the work. The method going forward is the owner's ruling: the 64k edition is built from the 128k. For
    files built before the ruling the build path is unrecorded, and the row says so rather than assuming either
    pipeline - read_provenance_note, edge_note and master_ref_note exist in the tables and none of them is a build
    path, and there is no built_from anywhere. And because the path is unrecorded for the whole existing corpus,
    parity cannot be assumed to be structural anywhere in it: it stays a real measurement that can fail, and the
    128k master check carries the weight. The tidy README sentence, one pipeline stated as fact, cannot be written
    honestly; two pipelines and an unrecorded set is the true state, and recording the state is worth more than the
    tidier page. The unit follows from this: a surah is verified when its 128k rows are checked against the master
    and its 64k rows match the 128k beside them. A 64k row short beside a 128k row that is not short is a pair
    note, not an independent deficit; a 128k row short beside a clean 64k row is a master-edition deficit and it
    counts; and a 64k row whose 128k twin is unchecked cannot be closed by parity at all.

168. A BOUNDARY CANDIDATE IS PLACED IN A PAUSE OR IN SPEECH, AND THE ENVELOPE CANNOT TELL YOU WHICH ONE IS WRONG.
    The distinction is worth keeping because the two classes fail differently: a cut placed inside speech loses audio
    outright, while a cut placed inside a pause can still be wrong, and that second class survives every silence
    measurement in this tree. The ledger records which case each candidate is. The class has no confirmed member yet:
    037152 was its first candidate and it turned out to be the repetition case, cleared by the owner's ear and then
    by measurement (rule 170), with 151 speech 0.820-7.450 in 8.100 s and 152 speech 0.650-11.090 in 11.670 s, both
    cut inside pauses and both correct. So an envelope pass is not a boundary pass, and a boundary flag is not a
    defect until the word identity is settled.

169. WHEN THE ENVELOPE AND THE ONSETS DISAGREE, THE ONSETS ARE THE MEASUREMENT AND THE SILENCE IS THE ABSENCE OF
    EVIDENCE. (005057 [64], first row of the class.) The row has 4.98 s of audio uncovered by any heard word, and
    the first reading was madd, which would have closed it as a recitation choice. The onset test says speech: 23
    onsets in that 4.98 s against 36 and 26 in speech controls and 6 in a quiet window, at a mean level matching
    the speech controls. So it is speech the read missed, and the row is open on a question the count cannot
    answer: whether that speech is the next ayah's opening (boundary late, the file re-cut) or the reciter
    repeating on air (the repeated-block class, the audio kept as broadcast). Without the onset test the row would
    have closed as a madd, which is the general form: an uncovered window is not silence until something measures
    it as silence.

    Superseded on the row itself, the same night, and by the measurement rule 169 asks for: the window at
    25.020-30.000 is the ayah's own closing words, واتقوا الله ان كنتم, which the whole-file pass jumped over -
    اوليا at 22.64 straight to مؤمنين at 30.00 - and a read of 23.000-31.500 hears five of five in order at
    reference positions 19 to 23 of 5:57, with none of 5:58's twelve opening words. So it is neither the next
    ayah's opening nor a repeat on air: the cut is unchanged, and the row records the windowed count of 28
    against 23 with the hole named.

170. A REPEATED PHRASE BELONGS TO THE START OF THE NEXT AYAH, SO A HEAD-OF-FILE FLAG NEEDS TWO TESTS, NOT ONE.
    (owner's rule, applied to 037152 the same hour it was cleared.) On that boundary the reciter says «من إفكهم
    ليقولون» as 151's own ending, pauses, then says it again before «ولد الله». The published 037152 begins inside
    that pause and carries the repetition plus ولد الله, which is correct, and the 4.06 s first flagged as belonging
    to 151 is the repeat, which belongs to 152. A token-identity screen cannot tell the previous ayah's original
    occurrence from the repetition of it, so a screen that treats "opens with a word from the previous ayah" as a
    defect will flag every correct repeat in the corpus. What makes the file wrong is carrying the ORIGINAL, and
    what makes it right is carrying the REPETITION with the cut inside the pause after the original and before the
    repeat. Both parts are measurable, and a head-of-file candidate is settled only when both are answered.

171. THE REPEAT QUESTION IS CLOSED ACROSS 029-037 AS A MEASUREMENT, NOT AS AN OPINION. (029-037 lane, recorded today.)
    59 row-editions in the range carry a count 2 or more above the ayah, and a repeat left in the file adds words, so a
    repeat must show as surplus. They are spread over all nine surahs, 33 at 128k and 26 at 64k. Every one was
    transcribed on its last 11 s with word timestamps and searched for a run of 2 to 6 tokens repeated at its own tail:
    59 of 59 checked, 0 repeats found. Separately, 346 of the range's 1,278 row-editions already carry token lists and
    none repeats its own tail. So one repeat boundary exists in the range, 037152, and its cut sits before the repeat,
    which is the correct side; no boundary in 029-037 has its cut on the wrong side of a repeat. The limit is stated
    with the result: 932 row-editions carry no token list, so the tail read covers those only through the surplus
    screen, and a file could hide a repeat without a surplus only if the recogniser dropped other words to compensate,
    which would surface as a deficit in the same row. None was seen.

172. A FILE THAT OPENS ON A WORD FROM THE PREVIOUS AYAH IS WHAT A CORRECT REPEAT BOUNDARY LOOKS LIKE, SO THAT TEST IS
    A POPULATION AND NEVER A VERDICT. (029-037 lane, same hour as rule 171.) Nine rows in 037 were the ayah's own first
    word heard with a wrong affix or a recogniser spelling, and none of them was a repeat. The screen's job is to
    produce the population of files whose head token also occurs at the previous ayah's tail; whether that token is the
    previous ayah's original occurrence or the repetition of it is a separate question, answered by the pause between
    them (rule 170), and only that answer turns a candidate into a defect.

173. WHEN TWO LANES HOLD THE SAME ROW, THE WINNER IS THE READ THAT IS STORED, INTERNALLY CONSISTENT, AND TRACEABLE TO
    THE MASTER. (owner's rule, after 004075 held 38 on main and 36 on a branch the same night.) The three are separate
    tests and each can fail alone: the read is stored on the row with its token list and its instrument, so the count
    can be re-derived by someone who was not there; the row's own fields agree with one another and with the count (n
    against diff against expected, verdict against instrument); and the read can be followed back to the broadcast
    master, so the words it claims are words the audio has. Merge order is not a fourth test and neither is recency: a
    later branch is not a better read, and the first merge is not a verdict. On 004075 the 38 was the read that went to
    the master - reference 11483218, part 10, the repetition found there, 38 words in the same order - while the 36
    came from a token list that had since been replaced, which means it was never a competing measurement of the same
    thing. The 36's branch was dropped and deleted rather than merged on top. When neither side can show all three, the
    row goes back to OPEN and someone reads it again deliberately: a tie is not settled by whichever block reads better
    in the diff, and it is not settled by keeping both, because two blocks on one row is the stale-record state exit 14
    was built to catch.

    The same pass measured the two clones' copies of each table against each other, and that is the other half of the
    rule. A disposition written into one clone's copy of a table leaves the other clone's copy holding the read without
    it, so the two copies disagree on a row that neither lane would call disputed - the swap shape of rule 164's union
    note, arriving by a different route. On the read pass, 003075, 010034 and 030019 each carried the disposition on the
    edition the writing clone held files for, and 005057[64] carried the resolved windowed count in one clone and the
    superseded whole-file count in the other. Both copies were brought to one content, one commit per table, and the
    comparison afterwards reports zero differing row-editions across the seven tables the pass touched. A row is not
    merged until both editions carry it, and after this pass that means both clones' copies of the table and not only
    the file the read was made from.

    The whole-corpus check, run the same hour over every spans table in both clones - 117 tables, 6,493 rows,
    5,814 row-editions carrying a read block - found the divergence in exactly three places, and all three are
    rows the read pass had touched, sitting in the read_counts block rather than the read block: 002023[64]
    carried OPEN with its evidence on the 64k side and a cleared verdict with no disposition on the 128k side,
    while 020081[128] and 039003[128] carried their READ-COVERED disposition on the 128k side only. Every other
    row-edition in the corpus is identical copy for copy, 114 of the 117 tables byte-identical, so the class is
    real but rare, and it follows the clone that did the writing rather than the table. The gate moved with the
    pass and the movement is recorded rather than smoothed: exit 39 went 688 to 687 in both clones when
    005057[64] began recording a windowed pass instead of a whole-file floor, and 002023[64] went from cleared to
    open in the 128k clone, which is the honest state for a row whose master check is an unsettled 128k row.

    002023[64] moved from cleared to open in the 128k clone for a reason that belongs beside that number rather than
    in a message: its master check is the 128k row, and that row is unsettled, so the clear had nothing under it. The
    64k clone already carried the OPEN disposition; the 128k copy carried a cleared verdict with no disposition and no
    citation, which is the state exit 37 exists to catch. It is the one row in the corpus whose two copies disagreed on
    the verdict itself, and the record here is so that nobody reopens the question a third time.

174. THE SEAM SCAN HAS A PRIMING SEQUENCE, AND ITS TWO STEPS HAVE TO RUN IN THIS ORDER BEFORE A ZERO MEANS ANYTHING.
    (wB-seam-004: 176 seams per edition, none continuous.) The measurement decodes the last 0.40 s of file N and the
    first 0.40 s of file N+1 to 16 kHz mono, frames at 20 ms, and calls a frame voiced above -45 dBFS; a seam is
    CONTINUOUS when the tail and the head each carry at least two voiced frames with no silent frame between them at
    the join, which is the owner's case exactly - sound still running through the boundary rather than silence on one
    side. Two steps come before the number. First the head window skips the codec's priming silence: an mp3's first
    ~1105 samples, about 25 ms at 44.1 kHz, decode to silence, so a head measured from 0.0 s reports zero voiced frames
    on a file that is speaking from its first sample. The first run of the control did exactly that - a file split at
    21.06 s inside voiced audio returned tail 20, head 0, continuous false - and that false negative would have read as
    a clean corpus. With 40 ms of lead-in skipped, the same split returns tail 20, head 20, continuous true. Second, the
    control is a positive one and it runs before the scan: a synthetic split inside voiced audio has to come back
    continuous, because a screen that cannot return continuous on a continuous seam returns zero for the same reason on
    every seam it is pointed at. Only after both does 176 seams per edition at zero continuous mean the cuts are clean,
    which for spans_004 they are: every boundary has silence on at least one side, and the madd-still-sounding case is
    what this catches and no word-level screen can see. A continuous seam is recorded with edge_class empty and a note
    that it needs an ear, never cleared on position and identity.

175. A CHECK WHOSE TRUTH FOLLOWS FROM HOW THE DATA WAS MADE IS NOT EVIDENCE ABOUT THE DATA. (the family line, after four
    checks in this tree were found passing for that reason.) They share one shape. The subtraction: two totals drawn
    from the same population agree because they are the same arithmetic, which is why exit 13 was rewritten to exclude
    by identity, row by row (rule 159). Same-commit parity: the two repos' copies of a table written by one commit are
    byte-identical by construction, so a parity check run inside that commit cannot fail and says nothing about whether
    the read is right - the parity that means something is the one run afterwards, across clones, on rows two lanes
    wrote. Contiguous timestamps: cut boundaries that tile the master's own timeline cover it by construction, so a
    coverage check computed from the plan's arithmetic passes on a file whose audio is wrong. Quiet-run seams: a cut
    placed inside a measured quiet run measures silent on both sides of the seam because of where it was placed, so a
    seam scan's zero over a table whose cuts were all placed in quiet runs is a fact about the placement. The test for
    the family is one question: can this check return a failure on the data as built? If it cannot, it is a consistency
    check on the procedure and belongs in the commit message, not in a row as evidence. What the seam zero does mean is
    narrower than it looked and worth keeping: the cuts are where the plan put them and the plan put them in silence,
    and the screen would fail on a cut placed inside speech, which is the fault it was built for.

176. THE GATE'S FIXTURES ARE THE PROOF THAT THE GATE STILL FIRES, AND A GATE THAT HAS STOPPED FIRING LOOKS EXACTLY
    LIKE A CLEAN TREE. (wB-gate-docs, tools/coverage.py.) Six fixtures, six matched, is a small number and it is the
    only thing between a gate edit and a silent gate: an edit that removes a check produces the same output on the
    corpus as an edit that fixes one, which is no failures, and the fixtures are the only place the removed check would
    have fired. So every change to the gate reports the fixture count and the codes check together - 6 run, 6 matched,
    codes green - and the two repos' coverage.py are compared byte for byte, because the gate a lane ran and the gate
    that merges have to be one program and not two. Agreement with the merge gate means same file bytes, same fixtures,
    same codes; anything less is a lane's opinion of its own change.

177. A TABLE BRANCH IS REBUILT FROM origin/main AT PUSH TIME, NEVER STACKED ON ITS OWN PREVIOUS TIP. (wB, after the
    fifth push of one table.) The reason is not tidiness. A branch stacked on its own earlier tip carries that tip's
    union with the other clone's copy, so the second push re-merges a block main may have changed in between and the
    merge gate then reads a diff that is not the change being asked for. Rebuilt means fetch origin/main, cut the
    branch from it, write the one path, run the gate against origin/main, push. The tip a report names is read from
    ls-remote at the moment of reporting and never from the local log, and a reported branch is never rewritten: a
    correction is a new commit on top, because a rewritten branch makes the gate's record of what it merged untrue even
    when the content is identical. The push script asserts that HEAD is the branch it is about to push, and that
    assertion is not ceremony - the one push that ran without it rebased the previous job's branch and force-pushed it
    over the branch name it was supposed to be writing.

178. FETCH MAIN BEFORE CUTTING, AND READ THE SHA YOU FETCHED. (rule 163's stale checkout, written as the step it was
    missing.) A clone that has been sitting since the previous job cuts a branch from a main nobody else is on, and the
    diff it produces against current main then contains other lanes' work as well as its own, which reads at the gate
    as a branch that changes far more than it says. The step is: fetch, read the main sha, cut from that sha, and name
    that sha in the report. A branch whose base is not the main its report names is not ready to merge, however green
    its gate is.

179. THE INSTRUMENT'S SHA IS CHECKED WHEN THE CLONE IS MADE, NOT WHEN THE ROW IS GRADED. (the read rows, after an
    instrument string was found recording whatever was installed at grading time.) Every read in this tree names the
    reader and the model weights with their sha256, 3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671
    for the small int8 model used throughout. That number has to be verified at clone time and carried by every row the
    clone produces, because a sha recorded at grading time records what was installed when somebody looked, which is
    not necessarily what read the file; a row whose sha cannot be traced to the clone's pinned weights is a read by an
    unknown reader, and the count it carries is a count by an unknown reader.

180. A FAILING EDGE ON A BOUNDARY SHARED WITH A NEIGHBOUR WHOSE OPPOSITE EDGE READS CLEAN IS THE READER'S, NOT THE
    CUT'S. (the neighbour control; spans_004, where all 22 failing edges sit on a boundary whose other side passes.)
    A misplaced boundary spoils both sides at once: if a cut ran past the ayah's last word, that file's tail and the
    next file's head are both wrong, and each direction shows one failure. So when file N's head fails and file N-1's
    tail reads clean across the same boundary, the boundary is where the plan put it and the fault is in the word the
    reader returned. Three worked pairs from spans_004, all 128k: 004044 opens on الم and reads هل against 004043's
    tail passing; 004140 opens on وقد and reads وقر against 004139 passing; 004158 opens on بل and reads برفعه against
    004157 passing. The limits matter as much as the rule. It settles the BOUNDARY and not the word, so the row keeps
    the mishearing and is cleared on identity rather than excused. It needs the neighbour's opposite edge to have been
    read at all: a pair whose neighbour is unexamined or itself failing is not evidence and stays as it is (004091
    beside 004090, 004159 beside 004158). And it says nothing about a surah's first or last file, where one side has no
    neighbour. It costs nothing to apply because the neighbour's read already exists.

181. EDITION PARITY IS ONLY EVIDENCE WHERE THE TWO EDITIONS CAN DIFFER, AND THAT IS 420 ROWS OF 2,907. (the one-edition
    discriminator, counted at origin/main on 8 December 2026.) A row whose 128 and 64 blocks carry the same count, the
    same diff, the same verdict and the same edge words agrees because the recitation agrees, and that is the shape
    most of the corpus has: 2,487 of the 2,907 rows read on both editions are identical on those five fields. Agreement
    there cannot tell a row read in both editions from a row copied from one into the other, which is why the swap
    class in rule 164's union note has to be looked for in the rows where the blocks differ, and why a parity claim has
    to name its population. The discriminating rows are the 420 where the editions disagree on at least one of those
    fields: those are where a copied block would show, and where the ruling that the 64k is built from the 128k has
    something to say. A parity report that quotes 2,907 and not 420 is quoting the rows that cannot fail.

182. A GATE RECORD BELONGS TO THE TREE IT WAS RUN ON, AND A GATE FILE IS NEVER COPIED BETWEEN CLONES. (the 785-against-784
    row difference, run down on 8 December 2026.) work/short_unexplained.json is rewritten on every gate run, so a clone
    that gates before it is fast-forwarded writes the record of the tree it is standing on. The 128k clone gated at HEAD
    0d3e8b5 while its main was 7183b9a and wrote 785 rows; the 64k clone gated a newer tree and wrote 784; the file was
    then copied across to make parity pass, which turned a stale count into a parity failure and left the one-row
    difference looking like a dropped row. The extra row was 005057[64] at count 20, the whole-file floor that the
    windowed read of 28 had already superseded four commits later. So: fetch, fast-forward, then gate, and never copy a
    gate record between clones - a record that disagrees is telling you which tree is behind.

183. A COUNT IS NOT A RECORD OF A READ: STORE THE TOKEN LIST. (the interval diff that could not be run, 8 December 2026.)
    A row that keeps only "20 heard against 23 expected" cannot answer a later question about which words were inside a
    hole, and cannot be diffed against a repair pass, because the superseded token list is gone. The rows that kept their
    token list could be checked; the rest are uncheckable, and uncheckable is a different state from clean - it is named
    as uncheckable with its reason, never reported as a pass. Every read now stores its token list beside its count.

184. AN EMPTY PASS MUST NOT WRITE, AND ONE PREDICATE DECIDES BOTH THE DELETE AND THE INSERT: THE MIDPOINT. (the splice
    defect, 8 December 2026.) A repair that deletes the words inside a window and then inserts the words it heard turns an
    empty window into a deletion, and a delete test on a word's start beside an insert test on its midpoint loses every
    word that straddles the right edge and duplicates every word that straddles the left (033-041 lost seven words at
    right edges; 074 and 076 gained 8 and 7 adjacent pairs). The window now retries once wide (pad 6 s, beam 5) on an
    empty result, and if that hears nothing the read is left untouched and the pass is recorded as a log line with its
    peak rms. work/reread_gaps.py on branch wF-reread-midpoint (128k fba91d59, 64k 3283398c) is the canonical fix and
    supersedes the guard-only change on wH-x20-note (128k ac2f22c2, 64k 9374eba8), which guards the empty pass but keeps
    the start test for the delete, so the straddle loss survives it.

185. A TREE CLAIM FROM AN UNFETCHED CLONE IS NOT A TREE CLAIM. (two stale refs and one stale checkout, 8 December 2026.)
    A ref read in a clone is what that clone last fetched, not what the remote holds. Two lanes made a claim about main
    off a stale ref tonight and one gated a checkout four commits behind it, which is rule 182's failure arriving by a
    different door. Fetch first, name the sha you fetched, and say in the report that you fetched.

186. THE READ DECLARES ITS OWN GAP: 11,628 READ BLOCKS, 1,506 VERIFIABLE, 10,122 NOT. (the token-sequence pass of 8
    December 2026, and the name of the check matters as much as the number.) 11,628 row-editions carry a read block. Only
    1,506 carry a read_record_path, and every one of those records exists and was compared against the row's token list;
    even those store tokens as strings with no timings, so what was run is a TOKEN-SEQUENCE diff and never an interval
    diff, and the record says so. The other 10,122 blocks cannot be checked at all: the superseded token list was never
    stored, so there is nothing to compare against. They sit in 70 tables, largest spans_007 414, spans_006 332,
    spans_009 258, spans_005 242, spans_008 152, spans_004 3. This is a declared gap, not a pass and not a fault, and it
    is not reconstructed: a gap that is named can be worked around, a gap that is silent gets mistaken for a clean row.
    Of the 1,506 that could be compared, 4 row-editions differ and both are tokenisation variance, recorded here with
    both spellings so the diff is not later read as missing words: 003013[64] التقه مثلهم لاولي against التقطه مثليهم
    لاول, and 003027[128] الحياه against الحي plus اه.

187. A DUPLICATE PAIR IS SETTLED BY THE REFERENCE, NEVER BY THE EDITIONS AGREEING. (the 38 adjacent identical pairs, 8
    December 2026.) Both editions were cut from the same read, so their agreement proves nothing about a pair of
    identical adjacent tokens; the reference token list in tools/text_tokens.json is independent of the read and is what
    settles it. Compared at that ayah's own token row, of 12 distinct cases 1 is a faithful repeat (004136, where the
    reference itself holds امنوا امنوا at [13,18) and [19,24)) and 11 are the reader's, in three shapes: a word doubled
    where the ayah repeats a root in two forms (003054 ومكروا ومكر, 004023 امهاتكم وامهاتكم), a word doubled where the
    reference has it once (029046 واحد, 009083 تقاتلوا, 004150 ويقولون, 004127 وترغبون, 037001 وصافه, 004125 and 029068
    من), and a fused word split and emitted twice (003026, where the reference holds ممن as one token at [50,53) and the
    read returns من من). The test is the stored token and its offsets, not a comparison's output.

188. THE READER FAILS AT A REPEATED WORD IN THREE LAYERS, AND ONE DECISION AT THE PAIR SETTLES ALL THREE. (the 38 adjacent
    identical pairs, 8 December 2026.) Twelve distinct cases behind 38 row-editions. The reference decides each one, not
    the editions: both editions were cut from the same read, so their agreement proves nothing. Four row-editions are
    faithful (004136, where the reference itself holds امنوا at [13,18) and [19,24)); the other 34 are the reader's, in
    three shapes that need three different repairs, which is why "remove the second of each pair" corrupts two of them:
      - a fused word split into its parts: 003026, 004125, 029068, where the reference holds ممن at [50,53) and the read
        returns من من. Deleting the second token leaves من, which is not the word. This one MERGES two read tokens into
        the one reference token, spanning the union of both.
      - two reference forms where the read emitted one form twice: 003054 ومكر ومكر against ومكروا ومكر, 004023, 037001
        وصافه وصافه against والصافات صفا. The count is already right and the forms are wrong. This one RELABELS both
        tokens from the reference in order and deletes nothing.
      - a word the reference holds once, read twice: 003084, 004127, 004150, 009083, 029046, 004023[128]. This one
        DELETES the second copy.
    All three fall out of one decision - which reference token does this read token belong to - so the repair is driven
    from the reference sequence per ayah and never from the pair's shape. It is applied at the pair only. Aligning and
    relabelling the WHOLE ayah is wrong and was rejected on the numbers: it rewrites 152 tokens and deletes 44 across
    these rows, including words on rows that were never surplus (029046 30 to 25), because these reads differ from the
    reference in ordinary tokenisation (علي against عليا, يتامن نسا against يتامي النسا). A read relabelled to the
    reference stops being evidence of what the audio says. Result on branch wB-dupfix-188: 34 row-editions, 10 merges,
    16 relabels, 16 deletions, cuts moved 0 across 660 rows, boundary re-alignments 3 per repo.
189. THE TAIL TEST IS POSITION AND IDENTITY, AND IDENTITY NEEDS A NAMED LADDER. (wH, from the 19 exit-20 re-reads,
    2026-12-08.) A read that reaches the end of the file by repeating itself passes a position test. 024003 read 21
    tokens against 18 and finished on its own last word, 007092 16 against 13, 013028 13 against 11, and the
    whole-file pass and the 30 s windowed pass agreed with each other on all three because they collapse the same way
    (rule 165) - so the agreement of two long passes is not evidence about the audio, and position alone closes rows
    that are not closed. Coverage of a tail is two things: the ayah's last word heard in the tail region, AND the
    tokens heard being the ayah's own words in order. The second test needs the ladder written into it or it
    over-reports: exact Uthmani equality flagged 83 of 189 rows at 128k and 39 of 86 at 64k on the edge pass, and the
    same 641 row-editions passed identity once the ladder was applied. The ladder is: drop a leading ال; drop a final
    ا/ه/ي on a word over three letters; allow one substitution on a word of four letters or more; or a sequence ratio
    of 0.7. What identity still cannot see is a reader that stretches one token across a dropped run, which is the
    hole screen's blind spot (rule 174), so a row closed under the ladder is closed on the read and says nothing about
    the audio.

190. THE HOLE SCREEN IS A RE-READ TRIGGER FIRST AND AN AUDIO VERDICT ONLY ON THE PUBLISHED FILE'S OWN ENVELOPE. (wH,
    the same 19 rows, 2026-12-08.) A stretched token covers a dropped run, so zero holes is not a complete read.
    work/find_holes.py subtracts the union of heard-word intervals from every speech segment of 2 s or more and
    reports any leftover of 2 s or more; a reader that stretches one token across a dropped phrase leaves no leftover,
    and the screen sees coverage where the audio has none. The instrument that closes a row is therefore the tiled
    read - 4 s windows, 1 s overlap, merged by time, every reference token accounted for in order under the ladder in
    rule 173 - and the hole screen says whether to re-read, not whether the file is wrong. On the 19 rows the tiling
    closed 11 and left 8 short, which is 6 distinct files: 007092 and 013028 are short in both editions. Of those 6,
    four are read-side with no hole at all (004023, 007092, 013028, 031025) and two are audio defects measured on the
    published file: 024021 at 128k carries voiced stretches with no heard word at 21.02-24.00 and 42.44-45.00 s, and
    033013 in both editions carries 1.25 s of digital silence at 31.25-32.50 s followed by steady non-speech to
    35.00 s with the word ان absent. 059002, which an envelope-only screen had carried as 7 holes and 11.08 s,
    closed on the tiled read and is not a defect: the envelope had counted the reader's own stretched tokens as
    missing audio.

191. A NOTE-ONLY CHANGE IS PROVED BY PARSING BOTH COPIES, NOT BY A LINE DIFF. (owner's standard, set 2026-12-08 on
    wH's eight hole-screen notes.) The write starts from the clone's origin/main copy of the table and adds one
    top-level key; the proof is that parsing main's copy and parsing the branch copy minus that key gives equal
    objects, asserted for every table in the commit. A line diff cannot carry that: an added key changes the
    indentation of everything after it and a comma can read as a deletion (the c6985f92 rewrite that nulled 380 rows).
    The same proof is what lets a note ride a branch without a row being re-graded.

192. THE PUSH TEST IS A SUBSET OF MAIN'S GATE CODES AND NO COUNT WORSE THAN MAIN'S. (main, 2026-12-08, replacing
    the earlier "the gate's exit code is the condition of the push", and narrowing the subset-only wording that
    briefly stood in its place.) The old rule was written when main was green. Main is not green and has not been
    for a while - 24 deficit units, 573 clearances resting on an assertion, 686 rows positive on a count below the
    ayah, 3212 cleared rows in the citation class - so under the old rule nothing could move again until the whole
    backlog cleared, which is a stop, not a gate. A subset test alone is no better, and it fails in the direction
    that matters: it makes every defect main already has into a licence to push another instance of it, because a
    branch that emits exit 37 where main emits 0 passes as long as main emits 37 somewhere, and that is how a known
    defect gets promoted into the corpus while the gate reports success. The test is both halves, and neither alone.
    Run the gate on the branch and on main, both editions, and collect the code sets and the counts. Push only when
    (a) the branch's exit code set is a subset of main's, so no branch invents a failure class the gate has never
    been taught, and (b) for every code the branch does emit, its count is no worse than main's count for that same
    code. Subset alone permits a new instance of an old defect; non-regression alone permits a new class of defect
    that happens not to have occurred yet. A new code, or a number moved the wrong way, stops the push. The gate's
    job is to stop the tree getting worse; it is not a claim that the tree is already right.

193. TWO FACTS THAT PRODUCE THE SAME COUNT GET DIFFERENT BUCKETS. (main, 2026-12-08, on 004040[64].) A short row can
    be explained because a named fusion covers its deficit, which is a statement about the audio, or because its n
    was brought into agreement with its own records and the deficit left over is covered, which is a statement
    about the records and says nothing about whether the read is complete. Exit 34 printed one explained number,
    and a number that adds the two says the audio closed rows it never touched. The gate now prints the grounds
    apart - fusion arithmetic, count correction, named collapse - counts a row under each ground it rests on, and
    names the overlap so the parts never silently exceed the whole; the explained rows are written to
    build/gate/short_explained.json with the ground and the detail behind each. 004040[64] is the example, because
    it is the case easiest to miss and the row is otherwise entirely correct: its n was the outlier against its own
    n_tokens, token list and transcript text, all three of which said 14, so n is 14, the deficit is 1, and one
    fusion at reference 8-9 covers it. The correction is verified rather than believed - if any of the three
    records disagrees with the corrected n, the correction is refused and the row keeps whatever other ground it
    has - and a refused correction is reported, not folded into silence. This is the same rule as the not-measured
    third state and the same rule as unknown-versus-clean: two facts that produce the same count must produce
    different buckets.

194. A GATE'S OWN OUTPUTS ARE NEVER TRACKED FILES. (main, 2026-12-08, after the exit 20 population record made
    the second clone fail exit 11 on it.) The gate writes records as it runs: the exit 34 lists, the exit 20
    population. A record written into a tracked path is a file the gate itself rewrites, so whichever clone gates
    first makes the other clone fail the parity check on the first one's output. That is the gate failing on
    itself, the least useful kind of failure there is, because it looks exactly like a real divergence and it
    teaches a reader to skip the line that catches one. The exit 34 list moved to build/gate/ when it did this;
    the exit 20 population moved there too, and work/exit20_population.json is deleted rather than left as a stale
    record, because a tracked copy that no longer updates is worse than none. build/ is gitignored. The fix must
    not make the gate blind to a real divergence, so the parity comparison still compares every tracked work file
    and the self-test asserts both halves: two trees differing only in a build/gate/ record pass, and two trees
    differing in a work file still fail naming the path.

195. A SWEEP MUST USE THE READER'S OWN FALLBACK, NOT THE KEY IT EXPECTS. (main, 2026-12-08, on the exit 38 count.)
    The gate reads a row's block with row_block: read_counts first, read second. A sweep of mine that read only
    `read` found 15 of the 25 row-editions the gate reports, and the ten it missed were the rows stored under
    read_counts - 002210[64], 014001[128] and [64], 014004[128] and [64], 025018[128] and [64], 025020[128],
    027007[64]. Nothing else differed, so the disagreement was entirely the key. A count that disagrees with itself
    because two tables store the same thing under different names is a count somebody will quote wrongly, and the
    error runs one way: it undercounts exactly the rows that are stored differently, which are the rows least
    likely to be looked at twice. So a sweep calls the reader's own function, or reimplements its fallback
    deliberately and says which it did.

196. AN AUDIO MEASUREMENT OUTRANKS A COUNT CORRECTION, ALWAYS. (main, 2026-12-08, on 004119[128].) A count
    correction may never reduce n below the number of words a window has heard, and where the two disagree the
    disagreement is recorded rather than resolved by lowering the count. 004119[128] is the case: a window at 18-38 s
    heard the whole ayah in order, the 20 s / 2 s chunked pass stitched 21 of 21 tokens, and the row was closed on
    that read; a recount then set n to 17 from 20 because the token list and the transcript text agreed at 17 and the
    old n agreed with neither. The records were right that 17 is what that one pass produced and wrong to prefer it:
    the words are in the audio, so n is 21 and the re-read stands. The gate refuses a correction that puts n below a
    windowed count which is itself a clean stitch, where the windowed read heard windowed_n against windowed_expected
    and the two are equal; where the windowed pass heard a different number from the ayah's own count it is not a
    number of words heard, and the gate says could-not-check rather than comparing against it. One row is refused on
    today's tree, and it is that one.

197. A STATEMENT DERIVED FROM A VALUE IS INVALID WHEN THE VALUE CHANGES. (main, 2026-12-08, replacing the weaker
    "a recompute replaces only the fields it derives and preserves the rest".) The rest is not inert. A note that
    states diff -1 is derived from n, and when n changes the note is invalid whether or not anything recomputed it.
    A derived statement left contradicting its row is worse than no recompute at all, because the row then has two
    answers and a reader will believe whichever one they meet first. The gate refuses a row whose stated diff is not
    n minus expected, and a row whose stated heard-token count is not n, and the refusal names which statement was
    derived from what. On today's tree that is 44 statements over 35 row-editions: 7 of them a diff, 37 a count
    quoted from the pass before a recount, 003079[64] the plainest at a stated diff of -1 beside a count 10 above
    expected.

198. A CHECK BORN TONIGHT CARRIES A BASELINE, AND THE BASELINE IS A FILE. (main, 2026-12-08, for exit 41 and 42.) A
    new check's count on the night it is born is always worse than main's zero, so a zero floor would stop every push
    on the day the check is written, and a check held to nothing is not a check. Each new check records its count as
    of the commit that introduces it in tools/baselines.json, with the unit, the commit and the reason it stands
    where it stands. The gate fails when a count exceeds its baseline and never when it equals it, so the day-one
    state passes and every fixed row lowers the working number; a count below the baseline is printed with how far
    below it is, and the baseline comes down in its own commit naming the rows that closed. A baseline may change
    only in its own commit with a reason in the message, so raising one to make a build pass is visible in the
    history as exactly that and a reviewer can refuse it. This is rule 192's two halves extended to checks that are
    born rather than inherited: no new failure class without being taught it, and no count worse than the one you
    were given. It is a file in tools/ and not a number in prose here, because a number in prose gets edited with
    the prose. Exit 41 is a count correction that puts n below a heard count the row itself records (rule 196), one
    row at birth; exit 42 is a statement in a note that its own row contradicts (rule 197), 44 statements over 35
    row-editions at birth.
    Two things about how those counts reach a reader. The process exit code carries the most severe code the run
    fired, by the class order the codes table uses - HARD, then COULD-NOT-CHECK, then CANDIDATE, then NOTE - with
    ties broken by the lowest number; it used to carry the first code set, which meant the lowest number, and exit
    20 fires on every run, so every code above it was invisible in the status. The run also prints one line naming
    every code it fired, because the status carries one number and a reader needs all of them. A check that fails
    while the run looks the same is the failure the gate exists to prevent. And the fourth exit-34 figure
    is named for what it measures rather than for what happened: the gate cannot know a row left anything without
    memory of the previous state, so it counts rows that carry a count correction and are not short, which is the
    same population as the rows that left the short class seen from the tree instead of from history.

199. A CHECK THAT READS PROSE IS TESTING THE AUTHOR, NOT THE ARTIFACT. (main, 2026-12-08, on exit 37 - the sixth of
    the family, after the word-edge rule, the three-condition rule, the 0.003 s silence floor, the 6 Hz f0 bound and
    the 1 s gap cut.) Every one of those looked like a measurement and was a threshold, and every one would have
    moved correct work to satisfy itself. Exit 37 is the clearest case because it was the whole predicate: a cleared
    row passed if its note contained a digit and failed if it did not. All 573 rows it failed carried the
    instrument, the tail gap, the counts and the edge words in their fields, and failed because somebody had written
    the sentence in words. That is a test of the author, not of the artifact. The gate reads fields first and prose
    only where no field can carry the fact, and a prose test may never be the thing that sets a status. Repaired,
    exit 37 fails only a row that cites nothing anywhere - a window range, a windowed read with its counts, an
    instrument naming its method and its numbers, a tail gap with its measurement, the edge words it compared, a
    level or a per-token measurement, or an owner message id - and on today's tree it fails 0 of 3212 cleared
    row-editions: 2639 cite in the note, 573 in a field.

200. THE BASELINE RATCHETS DOWN, AND LOWERING IT IS THE WORK. (main, 2026-12-08, for exits 38, 39, 40, 47, 48 and
    49, and named in tools/baselines.json as the rule the file keeps.) A baseline is a count as of the commit it
    names, and the gate fails only when a count EXCEEDS it, never when it equals it, so a check passes on the day it
    is born. That alone would make every baseline a ceiling somebody raised once and forgot. The ratchet is the other
    half: every time a lane closes rows under a baselined code, the baseline drops in that same commit and the commit
    names the rows it closed. Raising a baseline needs a stated reason inside the entry, so a reviewer meets the
    justification beside the number rather than in a message nobody will read again. Exit 44 enforces the shape on
    every run - a count, the commit it was set in, a history, and no rise without its reason - and exit 45 makes a
    baseline unsafe to fake from the other side, because a baselined block that stops running would otherwise look
    exactly like one that found nothing. The working numbers tonight, with every step in the file: 20 at 24 units
    (unsettled, named as an open question where it lives), 38 at 25, 39 at 686, 40 at 308, 42 at 0, 47 from 478 to
    391 to 390 to 387, 48 at 161, 49 at 0.

201. A CLEARANCE THAT EXPLAINS A DISCREPANCY FROM THE EDGES OF THE ARTEFACT RATHER THAN FROM THE THING THAT PRODUCED
    IT CAN NEVER FAIL. (main, 2026-12-08, on Minshawi's 87 files, Khosht's ten voiced-cut rows and the stitcher's
    window edge.) Three cases in one night, and they are one defect. 87 files were cleared as "split or fused" by a
    rule that reads the file's own boundaries: the audio starts late or ends early relative to the plan, so the count
    deficit is explained as a cut at a word edge. Khosht's ten rows were cleared the same way, from a voiced cut at
    the head. And the tail duplicate on 006044[64] was explained by the stitcher's overlap at the window seam. In all
    three the explanation is derived from the artefact's edge, and the artefact's edge is exactly what the
    discrepancy is about, so there is no observation left that could contradict the clearance: it is true by
    construction and can never fail. A rule that cannot fail is not a check, it is a verdict with a reason attached.
    The fix is to the rule, not to the row: a clearance must be measured on the stretch that produced the
    discrepancy, and where that measurement does not exist the row says so. Exit 48 counts the population rather
    than trusting it - 161 row-editions over 87 files cleared by an edge rule with no measurement named anywhere in
    the note, kept on a line of their own and apart from the 12137 positively-verdicted row-editions that carry no
    non-recitation screen at all. The first number is a queue of rules to replace; the second is a gap in the
    screening, and one number for both would hide whichever is larger.

202. THE IDENT CLAIM IS WITHDRAWN, AND THE WAY IT FAILED IS THE FINDING. (main, 2026-12-08.) In the owner's words:
    the ident claim rested on tail reads, tail audio lies outside the cut, the published files were then measured at
    four offsets and contain no instance, and the claim is withdrawn. What happened, in order: two files were read
    by their tails and the tail text carried a phrase that is not the ayah; the phrase was taken as an ident emitted
    by the source; and it was on the wrong side of the cut, so it was never in the published audio at all. The
    published files were then measured rather than argued with - 003026.mp3 and 003119.mp3 are single commits
    (128k bb1e3ed, 64k d1a1247) and were never re-cut, and four whisper passes at 0.0, 0.4, 0.8 and 1.2 s offsets
    transcribe the whole ayah at 98 to 100 per cent coverage with no ident in either file; 003026 at 16.9 to 18.5 s
    is rms 0.0004, which is silence. So no ident code, no template, no negative control and no threshold was built,
    and none is to be built: a matcher fitted to a phrase that does not exist would have been a measurement of the
    author's belief. The tail is not evidence about the published file, and a read that starts before the cut is
    measuring the master, not the artefact. Two questions survive the retraction because they were never about the
    tail: whether 003027[64] and 031020[128] begin with the ident, which is a head measurement, and whether idents
    sit at part joins at all - 68 parts make 67 joins, and the question is how many of those joins carry the ident
    and how many carry any non-recitation audio whatsoever. "Non-recitation" remains the correct name for the class.
    What closed it, found while answering the head question: the phrase was found again on a silent window of
    031020[128] at rms 0.0001 and disappeared when the window moved into audio, so the tail reads that produced
    the claim were reading silence. Neither file begins with the ident either: 003027[64] opens on its own
    ayah's first word over the first 2.5 s (تولج ال, against a reference that opens تولج اليل في النهار) and
    031020[128] opens on ألم تروا, the first two words of 31:20. The thread is closed at both ends - nothing
    published carries the ident and nothing ever did - and rule 203 is what the mechanism generalises to.
203. A READ THAT CAN RUN PAST THE END OF ITS AUDIO MUST PRINT THE WINDOW'S OWN LEVEL BESIDE ITS TRANSCRIPTION. (main,
    2026-12-08, from the ident thread, and the mirror of exit 48.) A recogniser asked to transcribe silence does not
    return nothing. It returns a sentence. On 031020[128] the first 1.0 s of the published file measures rms 0.0001
    and a read of exactly that window returns «اشتركوا في القناة» whole; move the same window 0.3 s into the audio,
    where the level is 0.0215, and it returns nothing, and at 0.6 s it returns ألم, the ayah's own first word. The
    same instrument on 003027[64] invents different words on its quiet windows - "توقف" at rms 0.0122 and "شكرا لكم"
    at rms 0.0243 - which is what makes it a mechanism rather than a phrase: the model fills quiet with speech and
    the words it chooses are not stable. So a transcription is evidence only where the window carries a level, and a
    read that can run past the end of its audio - a tail read, a padded window, a window that outlives the cut - must
    print that level beside what it heard. Without the level the sentence is indistinguishable from a finding, and it
    cannot be contradicted by anything in the record, which is the same defect as exit 48 with the sign reversed:
    exit 48 counts a clearance that can never fail, and this is a finding that can never be false. Both come from one
    place - a measurement that does not carry the information needed to contradict it. Caveats that travel with the
    mechanism: one model and one config (small, int8, four threads, vad_filter off, condition_on_previous_text off),
    one pass per window, three windows per file, the phrase on one probe in six. It is a mechanism demonstrated and
    not a rate measured, and if it is a rate it is a rate on silence, which is the only place it matters. The rate is
    the non-recitation lane's calibration, not a new search.
    One pointer, so the two entries are read as answering different questions. The correction above closes the
    template question with the same mechanism rule 203 records: the span read whole carries the ayah 18 tokens
    once and then 1.2 s of silence, and the stored «القناه» / «بسيطه» token sits at 8.37 s inside a 0.82 s
    digital silence where nothing is spoken, so it is a hallucinated word and not a heard one, and the ident is
    absent from that audio as it is from every other. What this rule withdraws is the claim that the published
    files carry the ident; what the correction supplies is the mechanism that produced the claim. No matcher, no
    template cut, no threshold, and nothing left to search for.
204. A DUPLICATED PHRASE IN A TAIL WINDOW IS EVIDENCE ABOUT THE WINDOW BEFORE IT IS EVIDENCE ABOUT THE RECITATION.
    (main, 2026-12-08, after 006044[64].) The tail read of 006044[64] covered 28.78 s of a 30.2 s file, the least room
    any row in this build gives, and it transcribed "بغته اخذناهم بغته" twice. A single pass over the whole file hears it
    once. The duplicate was the stitcher's overlap logic doubling a phrase at the seam, not something the reciter did, and
    it was caught only by re-reading whole-file. So: when a tail window covers most of its file, a repeated phrase is a
    property of the window first. Re-read the whole file before a duplicate is written on a row as a finding, and when the
    two disagree the whole-file read is the one that stands. The same rule covers the reverse error: a fusion at a window
    edge (نسوا+ما heard as نسوما in that same row) is also a window property until the whole-file read agrees.

    The rule has four worked cases behind it, all from one night (main, 2026-12-08). A tail-window read of five rows
    produced five "continuation" findings: four tokens heard beyond the last stored token on 005016, eleven on 006014[64],
    five on 006046[64], four on 033052[64]. The whole-file reads dissolved most of them. 006014[64]'s eleven were a seam
    artefact and its whole-file read hears 24 of 24. 006046[64]'s five were a fusion (ثم+هم heard as ثمهم) misread as a
    surplus. 033052[64] was genuinely short, 19 against 25, and the whole-file read hears 25 of 25. 005016 is the only
    real truncation, and its whole-file read also loops - the phrase ويخرجهم من الظلمات الي النور twice, five of eighteen
    positions repeated, which is why n is 18 on the strength of the repetition being partial and the span being too short
    for a second full recitation. Two of four were window artefacts, one was a fusion, one was real. A window that
    manufactures findings three times in one night is a window to check before a row is written, and that is what the rule
    above now requires.

205. A WINDOW MUST BE BOUNDED BY THE FILE IT DESCRIBES AT BOTH ENDS, AND ANCHORED ON SPEECH. (main, 2026-12-08, on 011056.) A
    measurement that runs past the end of its audio is measuring the next file, and it looks exactly like a measurement of this one;
    so is a measurement that starts before the file does, and so is one anchored on a token that sits in silence. 011056 is the third
    variant of the same defect in one night, after a window at the start of a file and a search that clamps at its own anchor. The
    window 752.69 to 774.06 in master time was 8.37 to 29.74 s of a 29.740 s file: its end was the file's end, and its start was a
    phantom token inside an interior silence, so 21 s of it was the ayah's own second half at speech level and its 74 per cent voiced
    frames were the ayah. Against a control taken on a word's decay edge that read as 4.1x the control level. Check every window
    against the file's duration and its last speech island before believing any level, voicing or tail figure. And a reader that emits
    words on room tone is emitting its own words: on this file's final second, at a median -66.2 dBFS with no frame above -55 dBFS,
    this reader returns the station ident, which is where the stored last token on both editions came from. A token with no audio
    behind it is never evidence of content. The operational form, demonstrated on this file: two readers over the same 1 s of room tone at -66 dBFS, one returning the station ident and one returning nothing, so a station word in a stored read is never evidence that the ident is in the audio. These two rules are numbered 204 and 205 because the merge-gate lane's block of 200 to 203 landed in this README first and a number is a citation target: the lane that arrives second moves.

206. A SHARED FILE IS EDITED IN PLACE AND DIFFED, NEVER COPIED OVER. (main, 2026-12-08, after this lane deleted four rules from
    this README.) A copy made at one moment and written at another carries every change the other lanes made in between, and it
    carries them as deletions, silently: a copy leaves no conflict, no marker and no failed check, so the tree reads clean while
    the other lane's work is gone. On this README that cost rules 200 to 203, in two commits, from a copy taken twenty minutes
    before the write. So edit the file where it lives, and if you do copy it out, diff the result against origin/main before
    committing and confirm that every line you did not write is unchanged. If a diff shows deletions you cannot account for, stop
    and read them. The same discipline covers values: read the tip, the count or the file at the moment of writing it, never from
    a copy made while working, because a stale value and a stale file fail the same way and only one of them is visible in a diff.
207. A DERIVED VALUE IS RECOMPUTED ON EVERY PATH WHERE ITS INPUT CAN CHANGE, AND A MERGE THAT WOULD DISCARD A SIDE
    FAILS INSTEAD OF RESOLVING. (main, 2026-12-08, on tools/spanwrite.py.) Two defects in one writer, both silent, both
    found by using it. First: spanwrite recomputed the chunked count when it wrote a table and did not recompute
    flagged_by_class, though that function lives in the same file and its docstring promises a derived header cannot go
    stale. A row that changed class therefore left the header saying open 1 while the rows said open 0, and the gate reads
    the header, not the rows. A derived value is recomputed on every path where its input can change, not on the path
    somebody remembered: the write path now runs the same recount the sweep runs, so the promise holds by construction.
    Second: the merge took the other edition's blocks from the --other file, so an edit to that edition's block in the
    local file was overwritten by the other clone's older copy, with no error and no line of output. What a merge must
    never do is choose one side and say nothing. It now refuses to write when two copies disagree on a field that decides
    the verdict - n, expected, diff, verdict, class or chunked - naming the row, the edition and both values, and writes
    past it only with --force, which prints what it drops. Differences in incidental fields still converge silently,
    because that is the routine case and a merge that refuses it is a merge nobody can use. Both cases are in the module's
    --self-test, and both fail against the code before this change, because a test that never saw the bug is not evidence.

    A CORRECTION, TWICE OVER (main, 2026-12-08, same night). It was reported that the ident template «اشتركوا في القناة» was absent
    from all 25 measured tails and that the hypothesis was dead, and then that 011056's 21.37 s tail was a content defect because 74 per
    cent of it is voiced. Both readings needed the audio read whole. The span 744.32 to 774.06 of part 25, read whole in both editions,
    carries the ayah's 18 tokens once - اني توكلت على الله ربي وربكم 0.00-8.18, ما من دابة إلا هو آخذ بناصيتها 9.00-20.34, ان ربي علي
    صراط مستقيم 21.00-28.54 - and then 1.2 s of silence to the file's end at 29.74 s. The stored last token, «بسيطه» in one edition and
    «القناه» in the other, sits at 8.37 s inside a 0.82 s silence where nothing is spoken, so tail_gap -21.37 is the timestamp of a
    hallucinated word and not the end of heard speech. The 21.37 s window is the ayah's own second half and the 74 per cent voiced is the
    ayah's speech, so the ident is absent from this audio too and the boundary is clean. THE RULE: a tail is measured from the last word
    the AUDIO carries, checked against level, never from the last token the read happened to emit; a token sitting inside digital silence
    is a phantom and no boundary question may be built on it. The 64 edition's count of 24 is corrected to 18 on the same pass, the six
    extra tokens being a repeated station line hallucinated past the ayah's last word.

208. A READ MUST CARRY THE SEQUENCE IT HEARD, NOT TWO WORDS AND THREE HUNDRED CHARACTERS. (main, 2026-12-08, after the
    boundary check was prototyped and found unbuildable on the record as it stands.) The read files give each row a
    first and a last heard word as fields and truncate the transcript at 300 characters, so the middle of a read is
    not in the record at all. That is enough to pair two words and not enough to place a boundary: over the six
    surahs that carry read files (019 to 024, 605 rows) the two-word comparison resolved 335 rows, could not resolve
    152 for reasons that have nothing to do with boundaries - اولئك heard as اولائك, الصارقين as الصادقين, the article
    dropped from الا الرحيم, the muqatta openings spelled out letter by letter - and matched a hundred more against
    another ayah's first or last token because the word was common: قال opens eight ayahs of سورة مريم. A word that
    opens eight ayahs is not a position. With the sequence, the check is an alignment, and an alignment is decisive
    against both defects this class has produced: a missing boundary makes a row's sequence span two ayahs, and a
    shifted plan puts every row's sequence at the wrong index. So from now on a read carries the full heard token
    sequence per row. Existing read files are NOT rewritten to satisfy a check invented afterwards - they are the
    record of what was produced, and filling them in afterwards is the same error as filling a null row with a
    plausible value. A surah whose reads predate the field is a surah where the boundary check is PARTIAL, and the
    gate says which of the two it ran per surah, so the number is honest about its own strength and improves by
    itself as new reads are produced. A muqatta opening is its own class and not a spelling case: the two sides can
    disagree about how many tokens exist, which is a boundary problem wearing a spelling costume.

209. A BASE THAT IS AN ANCESTOR IS NOT A BASE THAT IS CURRENT: EVERY SERIES CHECKS ITS OVERLAP WITH MAIN BEFORE IT IS
    SENT. (main, 2026-12-08, from the 033-041 lane, and the complement of the re-rooting check rather than a repeat of
    it.) Being an ancestor of origin/main is necessary and not sufficient. That lane's base d827b4e is a genuine
    ancestor of a10659a, and the series cut from it was still wrong: main had moved 3,958 files past the base, so the
    series' tree carried work/gate.py 682 lines behind main's and an older work/repair_holes.py that would have
    reverted a landed fix, and eight of its bounds files were a generation behind main's copies of its own records. A
    series like that applies cleanly and writes the wrong content, which is worse than one that conflicts, because a
    conflict stops and a clean application ships. So every series computes its overlap before it is sent: the list of
    files it touches that main has changed since the base. Each one is resolved in main's favour unless the series'
    change is PROVABLY ADDITIVE, meaning every value already present in main's copy is unchanged and the change only
    adds. Any file that cannot be shown additive goes to the owner with the differing rows rather than into the series.
    Two lanes have lost time tonight to the same shape from the other direction - a stale tip and a stale README - and
    this is the rule that makes the staleness visible before it becomes content.

210. A PLAN FILE IS KEYED BY THE PART, SO IT CANNOT BE THE PROVENANCE FOR THE SURAH. (main, 2026-12-08, after this
    lane measured the plan member and the owner's call was to drop it.) A plan file's name is plan_<ref>.json, and
    <ref> identifies a master recording, not a surah; when a part carries two surahs, the first surah cut from it
    takes the path and the second has nowhere to go. The convention that was meant to answer this - a segments_<surah>
    key beside the base key - is followed in exactly 2 of the 48 files. Measured over the 126 surah-part pairs whose
    spans file carries one surah: 77 have a plan file holding that surah's own segments, 33 have no plan file at all,
    12 have a plan file holding only ANOTHER surah's segments, and 4 are empty. 004 is the case to read: no plan file
    anywhere carries a single 004 segment, and the one file that mentions a 004 part (plan_11483194.json, part 11)
    holds 005000-005002, so a reader of the 004 record who followed the plan would be handed 005's files. Nothing in
    the tree reads a plan file - no tool, no gate line, no README reference - and its content is a subset of what the
    spans file already carries: bare file names with no start_s, end_s or plan_span, plus a grid_s. So the member was
    dropped rather than qualified, and the 48 files moved to work/scratch/, where they stay recoverable and outside
    every glob that reads work/. And the part file was not merely keyed by the wrong thing, it was measurably a
    different record: its 057 rows put the boundary at 949.365 where the surah-keyed file has 949.36, because it
    rounded to the master grid - sixteen to eighteen rows, sub-10 ms, and the reason a part-keyed file must never be
    the provenance rather than an argument about key names. The test for the next shared member is this one: if the
    file cannot say which surah it is about, it cannot be cited as the provenance for that surah.

211. A FILE THAT LEAVES A SHARED PROJECTION TAKES THE DIGEST WITH IT IN THE SAME COMMIT. (main, 2026-12-08, the plan
    removal.) work/.edition-shared.sha256 is a projection of work/, so moving 48 files out of work/ changed it: the
    projection went from 197 to 149 files and the digest from the old sha to 360c8f78. A commit that moved the files
    and left the digest behind would be a commit whose gate line 46 says the editions disagree about work/, which is
    the one line that cannot be true when both editions got the same move - and the honest reading of that red line is
    that the tree is inconsistent, not that the move was wrong. So the digest rewrite travels in the same commit as
    the move, both editions, and the gate is then run on the committed shape rather than before it: exit 46 reads
    "the shared fields of 149 work file(s) match the committed digest 360c8f78", the same digest in both editions.
    Corollary for any later move: recompute the projection before the commit, never after the push, and never push a
    digest that was computed against a tree you have since changed.

212. THREE STATES OF A DIGEST ARE THREE NUMBERS, AND A DIGEST IS NEVER BACKFILLED IN BULK. (main, 2026-12-08, exit
    52.) A published file's identity is the audio digest on its row, and counting the rows that carry one is not the
    same question as counting the rows that do not. The population has three states and the gate prints all three:
    10,898 of 12,986 entry-editions carry an audio digest; 290 are PRESENT with the sample facts and no digest, all
    290 in work/spans_part61.json, 145 files x 2 editions; and 1,798 have no edition block at all - 451 with no 128
    block (surahs 17, 18, 019, 020, whose rows keep the facts under a per-edition read/ key instead) and 1,347 with
    no 64 block (005, 006, 037, 065 to 078, and the same four). Collapsing the last two into one number is how a
    line comes to say "2,088 do not carry a digest" about two different repairs: an absent block is a schema shape
    and needs a row written, a present block without a digest needs a digest measured. The baseline therefore sits on
    the 290 only, and the fill is per surah, in the commit that next touches that surah. No bulk backfill: a digest
    written without re-reading the file is a claim about bytes nobody measured, and a wrong digest is worse than a
    missing one because a missing one says so. Where a path has more than one commit since it was published, the
    digest is recorded with the commit list beside it rather than as a clean fact, because the file the digest
    describes may not be the file the row's other fields were measured on. The 290 were also the next question this lane could not
    answer alone, and the answer came back the same day: check whether the surah-keyed files exist, and if they do the
    part-keyed one goes. They do - spans_055.json with 79 rows and 79 digests, spans_056.json with 97 and 97 - and all
    145 rows of work/spans_part61.json are present in a surah-keyed file (23 in 055, 97 in 056, 25 in 057), so the file
    was withdrawn under rule 210 with the digest rewrite in the same commit. The 290 therefore closed by REMOVAL and
    not by a fill, and the baseline ratchets from 290 to 0 in the commit after it. The removal also corrects a
    denominator this record had been quoting: the rows counted 6,493 and the published files on disk are 6,348 in each
    edition, the difference being exactly the 145 duplicated rows. And the two counts that look like a
    disagreement - 6,348 here and 4,126 reported from elsewhere - are two different builds, not two answers: 6,348 is
    the COMPLETE corpus in one edition, 6,236 ayahs plus 112 basmala files named 000, and this build is complete
    against it; 4,126 is the El-Khosht build at 94 of 114 surahs, whose twenty missing surahs and their basmalas come
    to 2,222, and 4,126 + 2,222 = 6,348. A reader who meets both numbers without that sentence will measure them
    against each other and find a defect that is not there.
