# Cut pipeline

Cuts one surah per ayah from a Minshawi master (Egyptian Quran Radio, 48 kHz) into
44100 Hz files for both editions. No transcription text ever becomes a boundary:
boundaries are the midpoints of measured quiet runs.

## ASR runtime

The reader pins `cpu_threads=4` in `tools/asrblock.py`. ctranslate2 resolves the default
`cpu_threads=0` to a thread count it derives itself and it does not honour the container
cgroup: on a box where `nproc`, `os.cpu_count()` and `sched_getaffinity` all reported 1, a
two-second decode ran at a peak of 5 threads. The resolved number varies by host even
between identical CPU models, and thread count changes floating-point reduction order, so
an unpinned count is comparable to nothing.

Two counts may be compared only when `cpu_threads`, the CPU model, `faster_whisper`,
`ctranslate2` and the weights hash all match; otherwise the comparison is unversioned and
refused. Record all five in the instrument string of every read.

The two editions are two encodes of the same cut, so their counts differ by construction.
Judge each edition against the reference on its own encode; never use one edition as
corroboration for the other.

## Pushing from a depth-1 clone

Two pushes tonight were rejected on the first attempt and both were the shallow clone, not
the commit: one aborted the checkout because a generated file was dirty in the worktree, the
other came back from the server as `failed` after the pack had uploaded. What works on the
next attempt, every time:

    git fetch --no-tags --depth=1 origin +refs/heads/main:refs/remotes/origin/main
    git checkout -f -B <branch> origin/main
    # copy the files in, commit
    echo "behind=$(git rev-list --count HEAD..origin/main) D=$(git diff origin/main --name-status | grep -c '^D')"

Print those two numbers next to `git diff origin/main --name-only` before pushing. A branch
built on a base more than one fetch old will push a tree that is missing other workers'
files, and the `D` count is what catches it. Main moves every few minutes during a build
night; expect to fetch again rather than to push first time.

## False positives worth knowing by name

- **The vocative split.** `يا أيها` is two tokens to the recogniser and one to the Uthmani
  text, so a row that opens with it counts one high. A paired-count test then reports k=1 at
  a seam that is clean. Check whether the extra token is at the START of the file before
  re-cutting anything: 002254 was flagged this way and its seam was already at k=0.
- **The trailing hallucination.** A windowed or whole-file read can append junk after the
  ayah's last word (`مرحبا` after `خبير`). The ayah is complete; the extra token is the
  instrument.
- **The impossible tail gap.** A negative `tail_gap` larger than the file is long means the
  read put word times outside the audio it was given - a loop. Measure the file's duration
  and last-speech time before believing the count; 002049, 002159 and 002174 were all this.
- **The late cut.** A tail test cannot see it, because a late cut keeps its own tail and
  appends the next ayah's opening. It shows as a paired count - one row over by exactly what
  its neighbour is under by - with both rows' own last words present. The test is "ends on
  its own last word AND nothing after it". 002254|002255 was this, six words late.

## When a defect is found in a pushed row

Commit the defective state first, on its own branch, clearly named; then the fix on top. A
test that has never been run against a known positive is a test nobody can trust, and the
only positive for the paired-count check was lost by fixing it well in one commit.

## CLI

    python3 tools/cut_surah.py --ref 11483208 --surah 108 --t0 1440.630 --t1 1462.575 \
        --out /work/108 --editions 128:128k,64:64k

- `--ref REFNO` or `--part PATH` — one is required. With `--ref` the script downloads
  the master itself into `$MINSHAWI_CACHE` (default `/tmp/minshawi-parts`) using
  `tools/fetchpart.py`: `GET /api/MediaService/GetVideoHlsUrl?videoRefno=<ref>`, reads
  `response.video_url` (NOT a top-level key), takes the first variant URL from the
  master playlist, probes the codec and remuxes losslessly — `.mp3` when the stream is
  MP3, `.m4a` when it is AAC. It never transcodes. 61 parts are MP3, 7 are AAC.
- `--surah N` — 1..114. Segment list comes from `tools/text_tokens.json`.
- `--t0 --t1` — the surah's outer boundaries in master seconds. These are the two
  quiet-run midpoints that bracket the surah: the previous surah's tail boundary and
  the next surah's head boundary. The script does not invent them; you take them from
  the map and from the neighbouring cut.
- `--out DIR` — writes `DIR/128/*.mp3`, `DIR/64/*.mp3` and `DIR/spans_NNN.json`.
- `--editions 128:128k,64:64k` — edition directory and bitrate.
- `--dry` — run the analysis and print boundaries without cutting.

## Rules, in one place

Three rules decide the head, the tail and the block grid. They are rules, not patches: a
fourth special case is a sign one of these is wrong.

**The grid is fixed at 0.45 s for the whole build.** A block can only hide an ayah boundary
if the reciter's pause there is narrower than the grid, and a 0.45 s silence inside a word
does not occur (the mid-word splits observed were at 0.30 s and below). The grid is never
chosen by score, in either direction: a merged ayah can score perfectly well, which is how
one shipped inside its neighbour at a 0.8 s grid with a clean weak list, and a healthy part
can score badly. The score does two jobs only, assigning blocks to ayat and refusing when it
cannot. Extra candidate boundaries are free, because the DP only cuts where it assigns a
segment boundary.

**The head of a part is recitation that belongs to no file.** Drop leading blocks that are
the isti'adha, and leading basmalas when this part does not start its surah (this
broadcaster recites a basmala at the head of every part, so on a mid-surah part it repeats
the previous part's). The first segment then starts at the next block, whatever it
transcribed to. One rule for a lone isti'adha, an isti'adha plus basmala, and the repeated
basmala. Inside the region the basmala segment is exactly one block and is never extended,
so the block after it starts the first ayah even when a muqatta letter name transcribed to
nothing.

**صدق الله العظيم ends the part and belongs to no file.** Two tests: letter-level similarity
of the last block to the phrase, and position (a short final block after a pause over 1 s,
at the master's end). An exact string match is not a check, because the recognizer returns
things like "فدق الله العظيم". When the two tests disagree, the part is refused rather than
cut.

A master's probed duration must match map.json's seconds within 2 s before it is used, so a
truncated fetch cannot pass as a cached master.

## Output shape

Fixed, and not a worker's choice to tidy:

- `NNN000.mp3` is the basmala, its own file, one per surah (except 001, where the basmala is
  ayah 1, and 009, which has none). It is never merged into the first ayah.
- The isti'adha belongs to no file. It is part of no cut and appears nowhere in the output.
- Every other ayah is one file, named `NNNaaa.mp3`, the surah number and the ayah number.
- Surah 001 is the one exception: seven files, with the isti'adha and the basmala inside the
  first file.
- صدق الله العظيم appears only at the end of An-Nas (114), inside 114006.

## Requirements and speed

    pip install faster-whisper

The model downloads on first use into the box's own cache, so each box pays for it once.
ASR is CPU-only, int8, `small`, language `ar`, one block at a time.

Measured on a 1-CPU box, on the same eight blocks (81.7 s of audio):

| model | s per block | RTF (ASR s per audio s) | ASR per minute of audio |
|-------|-------------|-------------------------|-------------------------|
| small | 3.8         | 0.369                   | 22 s                    |
| base  | 1.3         | 0.124                   | 7 s                     |
| tiny  | 0.6         | 0.059                   | 4 s                     |

Only `small` is validated. `base` and `tiny` are 3x and 6x faster and visibly worse: on a
test ayah `small` gave "تكاد السماوات يتفطن منه وتنشق الارض وتخر", `base` dropped and
mangled words, `tiny` more so. Do not switch the model to make a box go faster, and never
lower the 0.34 floor to fit a model. If a box is slow, report its rate; a 9x slower box is
a box problem.

A part is about 28 minutes of audio, so expect about 10-11 minutes of ASR at `small`, and
a full part fits one 35-minute run. On a much slower box, run with `--tokens CACHE` and
resume: the cache holds one entry per block and every run continues where the last one
stopped, so no work is lost when a call is cut short.

## Slicing a part

`--surahs 37-38` cuts only those surahs from a part. The last ayah of the slice ends at
the measured join to the next ayah in the map, even when that ayah belongs to a surah
outside the slice, and even when it is not the last ayah of the part. A slice therefore
never produces a fat final file. You do not need to cut the following surah as well.

## What it does

1. Splits the region into speech blocks at quiet runs (10 ms RMS windows, threshold -45 dB).
   The grid starts at the default 0.8 s and only goes finer when it has to: if any ordinary
   ayah scores below the 0.34 floor, or the opening block still carries the isti'adha, or
   the last block carries صدق الله العظيم together with ayah text, the same run is retried
   at 0.6 and 0.45 s and the first grid that clears everything is the one used. The ladder
   stops at 0.45 s and refuses below it: on part 59 a 0.30 s grid split mid-word
   ("فسب|اح", "بذك|ارب"), and a refusal is better than a cut inside a word.
   Coarsest first, never finest first: a part that is healthy at 0.8 s is never touched.
   Every split is at a measured quiet run, and the run's own midpoint stays the join, so a
   boundary is never placed by anything but a pause. `--gap N` forces one grid instead.

   Why a grid change is needed at all: short surahs run their ayat together with pauses
   under 0.8 s, so one block can carry two or three ayat and the DP has fewer blocks than
   segments; and a single sub-0.8 s pause inside an otherwise healthy block splits an ayah
   pair while the block count still looks comfortable. Both are fixed by the same ladder.

   The span table records `gap_used_s` and every grid it tried, so any part that rests on a
   split below 0.8 s is visible at a glance. When the grid used is below 0.6 s, every split
   edge is printed and written to `split_edges` with the words heard on each side, because a
   short split can in principle land inside a word; those parts get a full whole-file read
   before they are pushed.

   The token cache (`--tokens`) is keyed by block times, not by block index, so moving the
   grid only costs the blocks the move actually split. A cutter's cached transcription is
   never thrown away because a parameter changed.
2. Transcribes each block **serially**, one at a time, with retry
   (`tools/asrblock.py`, faster-whisper `small`, int8). Serial is not an optimisation
   choice: three parallel streams produced "Did not transcribe audio" on 81 of 173
   blocks in one worker's run, and the same blocks transcribed with zero failures when
   run one stream at a time. Do not parallelise it.
3. Assigns consecutive blocks to consecutive segments (basmala, then each ayah) with a
   monotone DP: cost is 1 - word-overlap ratio, plus 0.02 per extra block in a group.
4. Scores each segment as letter-level F1 over both directions (how much of the ayah's
   letters are heard, and how much of what is heard belongs to it). Two reasons it is
   letters and not words: recall alone could only rise as a group of blocks grew, so the DP
   was rewarded for swallowing the next ayah, and a token-overlap score cannot see a merged
   or split word ("بلهم" for بل هم, "بيرق" for في رق), which read two correct ayat as 0.333
   and 0.0. Letter F1 keeps the precision side that stops the swallow. Its known blind spot:
   a block that matches nothing still earns credit for shared letters, so a recognizer
   degeneration on a muqatta letter name can be absorbed by its neighbour instead of failing.
   Refuses to cut if any segment scores below 0.34. The basmala is the exception and is
   scored on its own rule: threshold 0.5, and at most 2 blocks (one when the surah
   starts mid-part, two when the part's opening basmala is preceded by the isti'adha).
   A 0.00 basmala score never passes silently.
5. Places each join at the midpoint of the measured quiet run that lies inside the gap
   the two blocks leave (`tools/joincut.py`). Candidates are confined to that gap, so a
   quieter dip inside a speech block is never a candidate, however low its mean; the
   longest run in the gap wins, tie-broken by the lowest mean. If the gap holds no quiet
   run, it refuses rather than moving the cut somewhere else.
6. Cuts both editions with ffmpeg at 44100 stereo, and writes the span table with plan
   span, decoded sample count, delta, header rate and channels per file.

Exit code 2 means refused; the reason is in `DIR/refuse.json`. A refusal is a report,
not a failure to work around — send it back rather than forcing a cut.

The opening scan that drops the part's isti'adha looks at every block in the part, not a
fixed head window, so a part that opens mid-surah cannot be mis-dropped. If the opening
block still carries the isti'adha alongside the basmala, the grid goes finer until the
pause between them is a block edge, and the isti'adha ends up in no file. `--t0` and `--t1`
still override the part's own edges when a part genuinely needs hand boundaries.

صدق الله العظيم is appended by this broadcaster at the end of every part, not only 114. A
short final block that reads as the closing line is dropped and the region ends at the pause
before it, automatically, so no part needs a hand-set `--t1` for it. If the closing line
shares a block with the last ayah, the grid goes finer until they separate.

## Text

`tools/text_tokens.json` is Hafs Uthmani, fetched from api.alquran.cloud
(`/v1/quran/quran-uthmani`), validated as 114 surahs / 6236 ayahs with per-surah counts
matching, and with the basmala stripped from ayah 1 of every surah except 001 (where it
is ayah 1) and 009 (which has none). Tokens are diacritic-stripped and letter-normalised.

Letter normalisation must fold every shape of the same letter to one code point, in both
the reference text and the ASR output, or a token that should match scores zero and can
steal or split an ayah. Covered: alef shapes (آ أ إ ٱ) to bare alef; alef maqsura to yeh;
teh marbuta to heh; bare hamza dropped; Persian/Urdu yeh and yeh barree to yeh; keheh to
kaf; heh goal, heh with yeh above and heh with hamza above to heh. A new shape is a
one-line addition to `asrblock.norm`, not a workaround in the DP.

## Reading the token cache, and never re-reading a part

A token cache is JSON with top-level `_grid` and `_blocks`: `len()` on the parsed file reads 2,
and the block count is `len(_blocks)`. An empty cache and a stamped-but-empty cache look alike
otherwise, and two of us have been one step from re-transcribing a whole part over that.

A read pass writes to a named JSON file and resumes from it. Never restart one from scratch
because a run died: wB lost part 7's read to a 2 GB box and resumed it from
`/downloads/work/read_p7c.json` instead of paying for 81 files again.

## Worker branches

Every worker branch must commit its span table (`spans_NNN.json`) alongside the audio,
at the same path the script writes it. The merge gate reads that file: it proves each
file's plan span, decoded sample count, delta, header rate and channel count. A file-name
set alone only proves which ayahs were produced, not that their durations are right.
A branch without its span table is sent back, not merged.

## Reference outputs

Surah 108 الكوثر and surah 001 الفاتحة were cut by hand before this script existed and
are on main. Running this script on 108 with `--t0 1440.630 --t1 1462.575` reproduces
the hand cut exactly: same three joins (1446.940, 1453.170, 1457.345), same span table,
same deltas 0, 0, +1, -1. That is the regression test.

## The gate cannot see a segment that is too long

A segment carrying the next ayah's opening still recalls its own letters, so the letter-recall
floor passes it. 003153 carried 21 words belonging to 003154 and 003154 started on token 33 of
its own ayah; the pair read +21 and -26, and 003153 scored 0.644, the lowest in its part, and
passed. Every test was right about the question it asked; the question was too narrow.

## A flagged pair is a boundary defect

The word count closes that blind spot from both sides: a boundary that lands late shows as a
short file at -2 or below and a long file at +4 or above, and a flagged pair on adjacent files
is a boundary defect until proven otherwise. After a re-cut both deltas move toward zero
together, or the re-cut did not fix it.

The count runs on every surah before it is called clean, not only as a census afterwards, and
it needs no windowed read to earn that place. A single-sided flag is a screen and not a
verdict: 050030 and 053026 were cleared by a windowed re-read, words fused in one transcript
and لمن يشاء dropped from the middle of the other, and 002023 cleared the same way. Both
records belong in the span, the count and the re-read that answered it. A census hit rate
measures how often whole-file ASR drops words, which is a property of the recogniser and not
of the mushaf.

## The text score outranked a measured silence

Four cases placed a boundary the audio does not contain: 022004|005 on scores 0.436 and 0.863
with the DP 47.565 s from the ayah end, 022077|078 on 0.832 and 0.933 with the DP 9.185 s late,
and wA's two cascades 16.70 and 18.00 s late. In two of the four the cause is a repeated
phrase the DP followed; in the other two there is no repeat and the DP stopped inside the ayah
on text alone. The repeat is one way this happens, not the mechanism, and a cutter who reads
"repeat" as the cause will hunt for a repeat that is not there while the pause goes unmeasured.

The rule that follows is the one in "No measured silence, no candidate": the text score ranks
segments and does not choose the point between them. Inside the gap between two consecutive
segments the longest measured run wins, and the difference is recorded rather than overridden.

## A repair, as distinct from a merge

A merged surah can change after it merges. The word count finds files that are cut correctly
but missing words inside, and the fix is one file, not a branch. That is a repair, and it
carries its own record so a re-cut cannot arrive looking like a merge.

A repair names, in one place:

- the file, and only that file, per edition;
- the words missing and where they were heard;
- the counts before and after, transcript words against expected tokens, per edition;
- the read of the new file, whole and windowed, in both editions;
- a statement that no boundary moved, and the join sweep re-run over that file's two seams;
- the owner's decision, recorded by name, because a change to merged content is not a
  cutter's branch fix.

The span row is amended in place with a `repair` block holding those numbers and the date. The
audio file is replaced rather than added, so the surah's file count never changes and a repair
can never be mistaken for a new surah arriving.

A repair that moves a boundary is not a repair. It is a re-cut of that surah and goes through
the merge gate from the beginning, with the branch and the diff that gate expects.

## The two post-merge instruments

`joinsweep.py` measures every seam on the delivered audio itself, decoded gapless so one
file's last sample is adjacent to the next one's first. Run it after every merge. On the
merged mushaf it measured 2239 joins across 2264 files per edition and every one sits inside
a measured quiet run at least 0.48 s wide and at least 11 dB below the -45 dBFS floor, median
1.50 s at -81.9 dB. Calibrated on 086-114 first, where it returned silence. Its ranked list is
two entries, 050:2 and 029:23, both explained by the next ayah's boundary on the far side of a
short ayah with speech between them: a different boundary, not a better place for this one. It
takes about 105 seconds per edition.

Two seams it does not measure, and the gap matters: where the part changes, and where surahs
are missing between two delivered files. The first is where a part's last file sits, so the
last-file rule is not covered by this sweep.

`wordcount.py` is the read gate's completeness check: the transcript's word count against the
ayah's expected token count from `text_tokens.json`, per file and per edition. Calibrated on
086-114, 334 files per edition, against reads that had already been audited:
0: 288 / 293, -1: 17 / 15, +1: 25 / 22, +2: 3 / 3, +3: 1 / 1, and nothing at -2 or below. So
the rule is: flag at -2 or below, report +2 and +3 as informational, flag +4 or above unless
the file is on the documented override list. Those thresholds are empirical and are not to be
changed without re-running the calibration.

It earns its place on one case: 089021 stopped before the second دكا of كلا اذا دكت الارض دكا
دكا, the edge gate passed it because the last heard word ended at the last speech end, and the
count caught the missing word at the shoulder. A muqatta'at opening is counted and never
judged, because whisper hears the letters as names or noise.

A read of a superseded cut is not evidence about the file in the repo. wA's ledger held a read
of the pre-override 002061 whose text began فدعو لنا ربك, and the tool reported it at -8: a hit
on a file that no longer exists, and a repair waiting to be opened on correct audio.
`wordcount.py` stamps a read with the file's sha256 (`--hash-out` writes the hashes for a
repo) and treats a mismatch as stale: reported separately, never a hit, never a failure. A read
with no hash is reported as unverified, also never a hit. Timestamps are not used, because a
timestamp cannot tell two cuts of the same file apart.

The limit that decides how far it reaches: stored transcripts exist only for 086-114. Every
other range kept verdicts and prose and no text, so the check runs there only against the
cutter's own ASR cache. Each cutter runs it and reports its flagged count; there is no central
re-ASR.

## A clean read is not coverage

Whole-file ASR under-reports in the middle of a file, not only at its tail. A file was found
whose transcript dropped a five-word interior run, the clause "أذلة على المؤمنين أعزة على
الكافرين", which sits at 26.80-31.96 s of audio that is correct. Every edge number was zero,
tail_gap 0.32 s and the letter ratio 0.974. It passed every check in this document.

Two consequences, both now required:

- Every span row carries the transcript's word count and the ayah's expected token count from
  `text_tokens.json`, per file and per edition. A verdict is not evidence. A count can be
  audited after the fact, and 105 flags left unclosed across the merged ranges show what a
  verdict alone is worth.
- A clean whole-file read is not sufficient. A file whose transcript is short against its own
  ayah gets a windowed re-read of the missing region before it is called clean. The only way to
  see a dropped interior run is to compare the transcript with the ayah rather than with the
  file's edges, which is what readcheck's last-speech-end test does and why it cannot see this.

## The merge gate, as applied

A branch reaches main only when every one of these holds. They are checked against the
branch and its artefacts, never against the cutter's message.

1. Changed paths against current main are additions only, inside the surahs the branch
   claims, contiguous, with no deletions.
2. Every added file reads 44100 stereo from its own frame header, and its decoded sample
   count is within 48 samples of its plan span.
3. Its span table carries, per file and per edition, rate, channels, decoded samples and
   delta - required for anything cut from 5f1c47d0 on; for older parts the gate reads the
   four from the audio instead.
4. `split_edges` is empty, or every entry is explained.
5. Every dropped opening block is named with both scores and classifies as isti'adha or
   basmala; `head_scan` shows the decision for every block the scan looked at.
6. Letter recall of each ayah's own reference letters is at or above 0.6 for every segment.
7. Every file is read whole in both editions, with the count stated in the span table's
   `read` block, and a file whose transcript stops more than 1.5 s before its last speech
   end counts as unread until it is re-read in overlapping chunks (`readcheck.py`).

8. Every flagged file is classified in the span table's `read` block under one of three
   names, and the count of each is stated: **recogniser**, meaning the boundary is right
   and the transcript mangled the edge word; **truncated read**, meaning the ayah's words
   are present in the file and the transcript simply stopped early, so the file was
   re-read in chunks; **source gap**, meaning the ayah's closing words are absent from
   the file AND absent from the master's audio at that point. A source gap is not a
   cleared flag: it is a hole in the broadcast master, it is named in the merge message
   with the file and the missing words, and the count of source gaps across the whole
   build is carried in every merge report.

The closing line is dropped at every part end and retained in the final file of the mushaf,
deliberately. 114006 ends on صدق الله العظيم and records it as a documented override with the
block times and the reason; a last file that stops dead on والناس is not how the recording
ends, and every other file in the build still excludes the line.

The classification lives in an `adjudicated` map keyed by file. `flagged_note` stays legal
for a block-wide remark that applies to the whole read, and a flag with no `adjudicated`
entry is an open flag - prose in a note does not close it. A per-file map can be counted
across the build; free text cannot, and the build-wide count per category is the number that
says whether the reads are working or only being performed.

## What a range audit looks like

086-114 was audited table against file and is the shape every range should get: 330 files per
edition against the span tables with no extra, missing or duplicate row; 302 joins per edition
with every row end equal to the next row start to 1e-6 and the 128k and 64k time tables
identical row for row; every join at the midpoint of a measured quiet run of at least 0.49 s,
median 0.99 s, worst midpoint deviation one envelope frame; ayah numbering complete and in
order for all 28 surahs with counts matching Hafs; the single override, 114006, naming a pause
measured 1.74 s below the -45 dBFS floor rather than a whisper estimate; and all 660 encoder
deltas matching ffprobe.

Three things the audit explains rather than flags, recorded so nobody re-opens them:

- 088's last row ends 4.27 s before part 67's container end, which is the part-end closing
  line the pipeline drops as normal.
- 114006 ends 11 ms before the master's last sample, inside trailing silence.
- 108 exists on main as four hand-cut files with no spans file, and the 107-to-109 gap of
  21.945 s equals their duration exactly. It is a reference island, not a hole.

## No measured silence, no candidate

A boundary candidate must be a measured silence in the gap the two adjacent segments leave,
between the last speech of the previous segment and the first speech of the next. Text
similarity may rank candidates; it may not create one. Where several silences sit inside that
gap the longest wins, because whisper's word times are estimates and the envelope is a
measurement.

Two cases, from opposite directions:

- Part 15 admitted two sub-0.1 s speech islands as blocks, at 535.17-535.25 and
  544.72-544.82, so the DP could use a hundredth of a second as an ayah boundary. 6:72, 6:73
  and 6:74 broke at both ends and the coverage wall emptied and refused the part.
- Surah 022 has seams placed inside the ayah where a measured silence sat in the
  neighbourhood, because the text model scored the wrong boundary higher.

The second case carries a trap. "Longest silence anywhere in the region" is not the rule
either: a part holds many silences, and the longest one near a seam may belong to the surah's
own end. The candidate set is the gap between the two segments, and only inside that set does
the longest win.

Both 022 seams measure as reported, each on the master its own part owns. 022:4|5 is part 37
(11483160) and 022:77|78 is part 38 (11483203), not the same part:
  1082.600-1084.140, 1.54 s, -71.7 dB, midpoint 1083.370
  1225.880-1227.020, 1.14 s, -70.1 dB, midpoint 1226.450
A time on its own says nothing. Measured against another part's master both of these read as
speech, which is how this table briefly came to hold a wrong row: part 44 is 028:7-75, and it
was never the right audio for either seam.

## A breath is not a block

At a 0.45 s grid a speech island shorter than a breath still becomes a block, and then the DP
can use a hundredth of a second as an ayah boundary. Part 15 has three: 326.23-326.31,
535.17-535.25 and 544.72-544.82. One of them opened 6:73, which broke the tail of 6:72 and
both ends of 6:73 and 6:74, and the coverage wall then emptied and refused the part.

`segblocks.MIN_BLOCK_S = 0.20` absorbs such an island into its neighbour before the DP sees it,
taking its quiet gap with it, so the two pauses either side of a breath are one candidate and
not two. Part 34 is unchanged at 109 rows and edge_bad 3; part 15 goes from 172 blocks to 169
with no island left under 0.30 s.

Where the floor sits, and why it is on the island rather than on the pause. The measured
minimum quiet width across the 302 joins of 086-114 is 0.49 s, and the strict-edge calibration
puts the reader's resolution at about 1.2 s. A floor on the pause therefore has to sit under
0.49 s or it starts refusing joins that are real, and above a breath or it admits the
artefact - a narrow band, and one that would have to be re-argued for every part. The island
floor has no such tension: a block under 0.20 s is never a recitation unit, and no real join is
affected, which part 34's unchanged output demonstrates. The pause side needs no floor of its
own because the longest measured run in the gap is what the join is taken from.

## A pause comes from the envelope

A pause named in a span table must come from the envelope, not from the transcript. On
002060|002061 whisper's word times put the pause at 1393.16-1395.02 and a 10 ms RMS envelope
of the master puts true silence at 1393.98-1395.93, mean -75.6 dB. Whisper is about 0.9 s
early at both ends, because the window it calls silence still holds the previous word's decay
at -35 dB. The cut moved to 1394.96, the real midpoint. A span row that cites a pause which
is not silent is wrong even when the cut it justifies is safe, and every boundary reasoned
from word times alone carries that risk.

## Where a boundary must land

Interior joins and the end of a part's last file are two different assertions, and asserting
the midpoint on both flags every part.

- Every interior join is the midpoint of a measured quiet run in the master's envelope.
- The last file of a part ends inside a measured pause after its last word and before the
  closing line. That is a range, not a point. Part 38's last file ends at 1784.725 inside the
  run 1784.29-1786.07 whose midpoint is 1785.18, and 022025 ends at 1710.18 against a run
  midpoint of 1710.714, because the closing line follows the last word and the region end is
  not the file end.

Measured on 106 (part 68): the joins at 1361.935, 1366.04, 1373.99, 1379.585 and 1390.26
each sit inside a silence detected at -40 dB lasting 0.12 s or more, and within 0.08 s of
that silence's midpoint, the largest being 0.075 s at 1373.99.

## A repeat by the reciter

107:4 is repeated in the broadcast. The repeat attaches to the earlier file's tail, not the
next file's head: a file carrying its own ayah twice is redundant and honest, while a file
whose head carries another ayah's words teaches the wrong opening. When a measured pause
separates the repeat from the continuation, the join moves to that pause's midpoint and the
earlier file takes the repeat as a documented override. When there is none, the cut stays as
it is and the repeat is named in the span table. No boundary is invented in continuous
speech.

## The source-gap category, after its first three claims

Three claims went into the category in one night and one survived.

- 7:92 survives, on two independent reads: a letter search across all 146 blocks of part 18's
  cache, best match anywhere 0.444 on an unrelated block, and the master at 318-345 s read
  three ways, whole and in halves with overlap. All three hear the repeat of the same ayah
  where the missing words should be, with the gap between 330 and 342 s filled by it.
- 007160 does not survive. It is a cut defect: part 19 at 190-258 s in three chunkings hears
  one ayah to 251.00 and the next from 252.36, and 007160 stops at 251.725 in the pause
  between them, so 007161 opens on the tail of 7:160.
- 003076 does not survive either: بلى is in the recording and in the file, the recogniser
  writes a final ى as ا, and the old read that showed otherwise was the previous cut's
  boundary.

So the rule is two reads with different chunking before the words are written down, and the
category is the exception, not a normal outcome: two of its first three claims were something
else wearing its name.

## Next build: one global alignment per part

Every defect in this pipeline has the same shape: a local decision made without knowing what
the rest of the surah needs. The edge term bought a seam with 48 s of the next ayah because
1000 outscored a segment's own letters. The repeat in 002:61 anchored the DP because a
repeated phrase is a second dense local match. A segment ended on its neighbour's tail
because nothing in the objective knew the next ayah needed those words. Coverage stayed
blind to a missing short block because that block was a minority of a long ayah's letters.
Write that sentence down and keep it: the argument against the next proposed edge weight is
that it is another local score, not that it is badly tuned.

The formulation that has none of these is one global monotone alignment per part:

- Build the reference as the part's ayat in their own order, concatenated, with a marker at
  every ayah boundary, and a repeat appearing as many times as the text contains it.
- Build the hypothesis as the block transcripts in order, with a marker at every block
  boundary.
- Align them once, word level with letter-level scoring inside words.
- Read the ayah boundaries off the alignment and snap each to the nearest block boundary.

A repeat cannot be used twice because the alignment is monotone and must consume the whole
reference, so 002:61's repeated phrase stops being an attractor and becomes what it is - a
phrase the reference also contains twice. A borrowed tail is not a local choice; the
alignment has already assigned that stretch of hypothesis to the next ayah. There are no edge
windows, no EDGE_BIG, no coverage floor, no K words: the only tunable is the substitution
cost and it is the same everywhere. Coverage and the ayah count become assertions about the
alignment rather than constraints imposed on it.

The one caveat, and it is small: an alignment boundary lands at a word, and a word is not a
cut. The cut still has to be the midpoint of a measured quiet run, so the snap chooses which
block boundary to prefer and the envelope still validates it. Nothing in the alignment
replaces the quiet-run rule.

The failures cluster at the head of a file. 002060/002061, 039006/039007 and 007160/007161
each carried a neighbour's words at a head, and all three were found by reading the file,
none by an objective. That is the strongest argument for this build: a head is exactly where
a per-segment edge window looks and exactly what a monotone global alignment cannot get
wrong.

## A coarse grid, and when it is accepted

0.45 s is the default, not the only admissible grid. A part cut on 0.8 s is accepted when
the cutter reports the shortest measured quiet run at any interior join, and that number
is at least the grid step: re-decode four seconds around every boundary, rebuild the 10 ms
envelope at -45 dB, and take the width of the quiet run containing the boundary. 010 passed
this way, shortest run 0.840 s at the 010068|010069 seam against a 0.8 grid.

Boundary-identity is the weaker evidence - a 0.45 cut that reproduces a 0.8 cut proves only
that the two grids agreed on that part - so it is accepted only when the per-seam numbers
are not available. A coarse-grid branch that offers neither is re-cut at 0.45.

## Two gate notes that keep getting re-derived

The ayah-count check is part-aware. Expect only the ayat whose part is merged: part 65 ends
at 73:19 and part 66, which starts at 73:20, is not merged, so 073 reads one file short on
main and is correct. Reading 1662.33-1676.09 of part 65 gives ayah 19 alone. Do not spend an
hour on it.

The sample-delta limit is 48 and the highest passed so far is 42 (029, part 45). Anything
within 6 samples of the limit gets the encoder looked at rather than waived - a delta that
large is the encoder rounding, not the cut. The limit is absolute samples, not a fraction of
the file, so the shortest file in a surah deserves the closer look: 110's worst delta of 38
is on its basmala file, a few seconds long, where the same 38 on a ninety-second ayah would
be a different thing.

A branch that arrives without a read count and a grid waits, whatever else is right
about it.

## A documented override

Overriding the DP's choice is legitimate only when the entry names what the DP did and why
the measurement beats it. The reference example is 039's `dp_overrides` entry: the seams 6|7
and 7|8, the old cuts 342.245 and 386.03, the new cuts 346.840 and 392.995, the blocks that
moved and the quiet runs that carry them, and the reason stated. The old cuts were not
merely imprecise, they were the midpoints of the wrong quiet runs - 341.51-343.00 and
384.87-387.21 against real seams at 345.99-347.69 and 392.21-393.78 - so a whole block sat
on the wrong side of each one. Only the three affected files were re-cut, 039006 to 039008,
with sample deltas 0, 0 and +1 in both editions, not the part.

## The strict edge read

`tools/strict_edge.py` reports four numbers per file and no verdict: `extra_head`,
`extra_tail`, `missing_head`, `missing_tail`, with the joined-letter ratio kept as a
diagnostic and `tail_gap` from `readcheck.last_speech`. `tools/edgecheck.py` runs it over a
surah directory. The four numbers go into the span table as numbers; `flags()` says what it
would flag and the reader decides.

Calibration, which is why the numbers stay numbers:

- On 091, a surah on main we consider clean, 15 of 16 files are zero on all four counts and
  one flags: 091010, extra_tail 4, missing_tail 4, ratio 0.769, on a short ayah whose last
  letters the recogniser writes as a sound-alike. Expect about one tail flag per sixteen
  files, and expect it on a short ayah.
- 051009, a real boundary fault on a merged surah, flags extra_head 6, missing_head 4,
  ratio 0.815.
- The side of the count is not its meaning. 038011 is a head-side flag on a file we believe
  correct: a garbled first word. A garbled edge word fires the same count as a borrowed
  neighbour, so the discriminating question is whether the file's first words are the ayah's
  own first words, and only a read answers it.

Controls, run on synthetic faults built from 091's own files, to prove the instrument can
fail before it is trusted to say a file is fine:

- 2.0 s of the previous ayah's middle prepended to 091012: extra_head 6, flagged.
- 2.0 s of the next ayah's opening appended to 091003: extra_tail 9, flagged.
- First 2.5 s dropped from 091015: all four counts 99, no matching block of two letters
  survives, flagged.
- First 1.2 s dropped from 091013: missing_head 3, not flagged.

The last control is the gate's limit and it belongs in the gate rather than in a footnote.
Below about 1.2 s of head loss the count lands on the tolerance of 3 and the gate cannot see
it. That is a word or two of audio, and it is a read question, not a counting one. It also
says what the gate is for: catching a boundary that is a phrase out, not a boundary that is a
syllable out. Those are different failures and only the first one ships silently.

A count above 3 that is not explained by a recogniser mangle on the edge word is worth a
direct read of that file. The instrument describes; the reader decides.

A read that compares only the first and last two tokens and has no last-speech-end check
does not show a repeat after the ayah's end that the ASR skipped. Say so in the span note
rather than leaving the limit implicit.

## A phrase twice in a file: the reciter, or a pasted block

A phrase that appears twice in one delivered file is either the reciter repeating himself or
a block pasted twice by the pipeline. Until now the difference was an assertion by the cutter.
It is a number: cross-correlate the two occurrences.

- Reciter's repeat: 005016 has ويخرجهم من الظلمات إلى النور at 8.70-13.78 and again at
  17.64-22.30, correlation 0.0998, lengths differing by 0.42 s. 005095 has يحكم به ذوا عدل
  منكم at 25.60-30.98 and again at 32.38-36.16, correlation 0.1061, lengths differing by
  0.32 s. Two performances, not one stretch pasted twice.
- Duplicated block: the same samples at the same length, so the correlation is near 1.0 and
  the lengths match to the sample.

So the test is two-sided and both sides are measurable: near 1.0 at identical length is a
pipeline fault and the file is rejected; near 0.1 at a length difference of a few tenths is
the reciter and the file keeps the repeat as broadcast. The pipeline cannot duplicate a block
in the first place, but the test does not rest on that: it measures the audio.

A repeat also breaks the read, which is why it cannot be left as a content note. 005016's
whole-file read looped on its own repeat and stopped 6.5 s before the ayah's last word. A
reader that treats a short transcript as "the file is short" will call that file clean.

## Whole-file first, windowed as the adjudication

The read is a whole-file decode, and the verdict is the two-sided truncation test plus the
count against the ayah. A windowed read is what a flagged file gets: it adjudicates, it is not
the default, and its count is not the count. Measured cost of the other arrangement: on 029029
the whole-file read through readcheck's own transcribe returns 23 words and on 029039 13, while
the windowed reads return 29 and 20 with fragment tokens on the overlap seams ("الرقم تون
الرجال" for "الرجال"). Windowed-by-default trades a collapse problem for a noise problem, and
the noise lands inside the tolerance of a long ayah and outside it for a short one.

The count stays the gate. Below -2 against the ayah, a file gets a windowed read before it is
called clean; the two-sided tail test stays as the coverage check. Both rest on numbers that
reproduce.

What does not reproduce is the size of the collapse. 029029 read 9 of 23 words and 029039 3 of
13 in one call path; through readcheck's transcribe the same files read 23 and 13. The small
numbers came from a different path, not the same instrument, so they are not a reason to change
the default. The 64k read of 073020 is the case that does reproduce: whole file 68 words against
78 tokens, windowed 79, with the interior run وما تقدموا لأنفسكم من خير تجدوه عند الله هو خيرا
وأعظم أجرا dropped and both edges correct.

## The longest-pause rule, as measured on part 34

Inside the gap between two consecutive segments the boundary is the longest measured quiet
run in that gap. The text score ranks segments; it does not choose the point within a gap.
The term is off by default and runs behind `--prefer-longest-pause`.

Measured on part 34 (109 rows, 0 split edges, edge_bad 3) with and without the flag: 0
boundaries moved. The rule is therefore not a re-cut of anything already merged; it can only
change a cut where the text score and the longest quiet run disagree inside one gap, and part
34 has no such gap.

## An addition is a repair whose count changes

The repair path says a repair replaces a file, so a surah's count never changes. That was
written before a missing ayah turned up. 073 was delivered as 073000 to 073019: basmala and
ayat 1 to 19, with 073:20 never cut, in both editions and in the source branch. The cause is
the part division - map.json puts 073:1-19 in part 65 and 073:20-078:40 in part 66, the cutter
cut 073 from part 65 and closed the surah there - and nothing caught it because the surah's
header said 19 files and 19 ayat and the gate checked the header against the rows. A header
that is wrong agrees with itself.

So an addition is a repair with a count that changes, and its authority is not the header:

- The canonical Hafs ayah count is the authority. It comes from a fixed 114-entry table in
  tools/canon_count.py, not from the repo and not from the surah header.
- The evidence is the same as any repair: the read of the added file, the measured quiet runs
  on both sides, and the ayah's text against the reference.
- The surah's header is corrected in the same commit, so the count and the rows agree after it.
  A repair that adds a file and leaves the header at the old number has moved the fault, not
  fixed it.

`canon_count.py --repo <clone> --ref origin/main` checks every surah's file count against the
table, subtracting the basmala file (001 is the exception: its seven files include the isti'adha
and basmala in the first, so file count equals ayah count). Run over both editions on the night
073 was found, the answer was the same in each: 56 surahs, 2336 files, two disagreements -
073 at 19 of 20, and 002 at 71 of 286 because only part 1 is merged. Every other merged surah
agreed with the canon. The check cannot agree with a wrong header, which is the whole point of
it, and it costs one table.

## Three failure modes of a single whole-file decode

The fleet now has a live case of each, and they need three different detectors:

- It collapses and under-reports. 029039 read 3 of 13 words whole-file against 13 of 13
  windowed; 029029 read 9 of 23. Caught by the count below -2 against the ayah.
- It loops and over-reports. 022054: 30.27 s of audio, last speech at 29.13 s, 39 tokens
  against 21 expected, last_word_end 51.0 s, tail_gap -21.87 s. 039071 looped on a phrase.
  Caught by the count above +4, and by a tail test that is two-sided: the coverage test used
  to be `last_speech - last_word_end <= 1.5`, which passes an overrun. It is now the absolute
  difference, and the next largest negative tail gap across 79 files is -0.11 s, so that side
  has the same clean shoulder as the count side.
- It duplicates a phrase that appears once. 074031, verified against the envelope: no hole at
  the repeated position and a longest quiet run of 2.92 s. Neither count trip sees this one -
  the count can land inside tolerance - and only a windowed read plus an envelope check does.
  That is why the windowed read is the default and the whole-file pass is the fast first pass.

The longest-pause term also cannot be validated on part 34: with and without
`--prefer-longest-pause` the part gives 109 rows, 0 split edges, edge_bad 3, and 0 boundaries
moved. There is nothing there for it to change, which is the right result and the reason part 34
proves nothing about the flag. The case it exists for is 6:73|74 in part 15, where the text score
placed a boundary at an internal 1.41 s pause with a 2.32 s ayah-final pause nine and a half
seconds away; the flag should place it at 562.68 without an override.

## A branch is compared to its merge-base

Gate a worker branch against its own merge-base with main, never against main's tip. Three
wrong answers in one night came from comparing against a moving reference: a two-dot diff that
showed main's newer files as the branch's deletions, a stale HEAD read as a branch tip, and a
path gate that counted 965 deletions on a branch whose own changes were additions only. The
branch's changes are `git diff --name-status $(git merge-base origin/main origin/<branch>) origin/<branch>`;
whether it can merge is a separate question, answered by whether the merge-base is still main's
tip. A branch behind main is rebased by its own cutter, never by the merger.

## Two files in 005 carry their content twice, and both are correct

005016 and 005095 each carry a phrase twice: ويخرجهم من الظلمات إلى النور at 8.70-13.78 and
17.64-22.30, and يحكم به ذوا عدل منكم at 25.60-30.98 and 32.38-36.16. Cross-correlated against
themselves they give 0.0998 and 0.1061 with durations differing by 0.42 s and 0.32 s, so they
are two performances, not one stretch pasted twice. Both editions were read end to end by a
reader who did not cut them - 121 files each, whole-file, 15 windowed re-reads, no defect and
no source gap.

So a future coverage check, a letter-recall check, or any count of words per file will see extra
content on those two files and flag it. The extra content is correct. Write the number down now,
because the next reader will otherwise spend an hour on it: these two files are expected to run
long against their ayah and are not a fault.

One more rule from the same read: when a brief and map.json disagree about which part a file
belongs to, the map wins and the disagreement is stated. The audit brief put 005106-005120 in
part 12; map.json makes them part 14, and the reader used the map and said so in its report.

## The longest-pause rule failed on the case it was built for, and the reason is the finding

Part 15 at --gap 0.45, with its own cache, dry: 62 rows, 0 split edges, and 6:73|74 still lands
at 552.615 on the internal 1.41 s pause. The 2.32 s ayah-final pause at 561.52-563.84 is still
not chosen.

The rule never had a chance. The blocks at 553.33-556.93 and 558.36-561.52 - "alimu al-ghayb
wa-l-shahada" and "wa-huwa al-hakim al-khabir", which are 6:74's opening - were assigned to
6:73's segment before any boundary was placed. The longest-pause rule chooses among the pauses
between blocks that two consecutive segments already own, so it cannot see that the join belongs
two blocks later. The error is upstream of the rule.

So the boundary rule is not the lever; the block-to-segment assignment is. A rule that picks the
best pause inside a wrong assignment produces a confidently wrong answer, which is worse than a
low score because it looks settled. Do not trust `--prefer-longest-pause` on new cuts. The
override list stays as the record of where the assignment failed, and each override is a case
study for the real fix.

What that fix looks like: the assignment has to be scored against the measured pause structure
of the whole part, not against text similarity alone, so a segment cannot claim blocks that sit
on the far side of a two-second silence. That is a larger change than anything built tonight.

## A private copy of the instrument does not drift, it manufactures defects

Three instances in one night, one root cause: an instrument that is not the repo's instrument.

- last_speech drifted across five agents because each held its own copy of the reader.
- A pre-override read reported 002061 at -8, a number the current file cannot produce.
- wH re-derived 027 and 026 in 128k with the repo instrument after switching its import from a
  private copy: 027 read 94, clean 94, flagged 0, chunked 0; 026 read 228, clean 228, flagged 0,
  chunked 0. Neither reproduces a single file it had flagged earlier. The flags were artifacts
  of its own truncation copy, not of the audio.

The earlier form of the rule said a stale cache gives you a wrong count. The sharper statement
is worse than that: a private copy sends a reader to re-read files that are already clean, which
costs real time and, more damagingly, teaches the reader to distrust its own flags. An instrument
that cries wolf gets ignored on the night it is right.

So the repo instrument is the only instrument, and a flag raised anywhere else is not evidence.
Import from the repo, print the commit the tool came from alongside the numbers, and if a flag
cannot be reproduced from the repo instrument, the flag is withdrawn rather than investigated.

## Two shapes that look like flags and are not

**The يا / يايها split.** The token table holds "يايها" as one token; the reader returns "يا"
then "أيها". Nine flagged rows in 008 across both editions are this and nothing else - a
tokenisation mismatch between the table and the reader, the same shape as "the transcript
mangles a word". If a canon or letter-recall check ever compares token counts instead of words,
this class fires on every one of those nine files in both editions. Name it here so nobody
re-cuts them: it is not a boundary fault and the audio is right.

**A lone high count with quiet neighbours.** 008070 reads +8 while its neighbours read -1 and 0,
and the transcript runs the full ayah to "والله غفور الرحيم". That is over-production, not a
boundary error. A boundary error shows on both sides of a join - the file that lost the audio
and the file that gained it - so a single high file with quiet neighbours on both sides cannot be
one. Read the whole ayah in the transcript before calling it a fault; if the closing words are
there and the neighbours are clean, the file is long and correct.

## A single short file is not evidence of a bad cut

wI adjudicated every file at -2 or below across its whole range: 21 distinct files, 33 reads out
of 452. Not one was missing audio. Every one was an ASR under-report cleared by a windowed read,
with the cover and the heard/expected counts in the span table and the species moved from tail to
cleared-windowed. The three lowest covers were still whole ayat end to end.

So, in the shortfall direction, the adjudications produced zero true positives: 220 reads from
wE, 33 from wI, wH's two re-derived counts at zero, and wB's and wD's cleared - hundreds of
reads across five workers, both editions, and five reciters' worth of material. A rule backed by
"33 adjudications" invites someone to test it once and call the sample small; this is the number
we can actually stand behind. The cause is
always the recogniser dropping words and the adjudication is always a windowed re-read, never a
re-cut. What is evidence is a short file with a long neighbour. 003153|003154 is the one real
boundary fault of the night and it announced itself as +29/-26, not as a lone -26.

The asymmetry runs the other way at the top too: 008070 at +8 with neighbours at -1 and 0 is
over-production, and wB's +8 and +6 files had quiet neighbours and were repeats. A boundary error
is the only fault that shows on both sides of a join, which is what makes the pair the instrument
and the single file the noise.

Rule: lone shortfall, re-read; paired shortfall with a long neighbour, re-cut; lone surplus,
check the transcript for a repeat before anything else. This is the same failure as a flat
threshold on a length-dependent quantity, in the opposite direction - treating a one-sided
number as if it were structural.

## A derived field is a cache

The sample gate on 007 and 008 reported one file out by 442,763 samples - about ten seconds on a
ten-second file. The audio was fine: 007092 is 424,463 samples against its span's 424,462, one
sample out. The gate had read a convenience "samples" field in the span row that disagreed with
that same row's start and end.

The shape is worth separating from the ratio failures. Here nothing was wrong with the
threshold or the measurement; the row carried the truth in start_s and end_s and a derived field
beside them said something else. A derived field is a cache, and a cache that disagrees with its
source is wrong by definition. So a check computes from start_s and end_s, and reads "samples"
only to compare the two: if they disagree, the disagreement is the finding and it is reported as
a span-row defect, not as a file defect.

That is the sixth instrument of the night to fail, and like the other five it failed by trusting
a number instead of the measurement the number came from.

## The one-line test for a surplus at the tail

When the transcript's last word ends after the audio's last speech, the recogniser has placed
words in silence: extra_tail 16 with last_word_end 29.74 against last_speech 28.58, as 005067
presented. That surplus is invented by construction and the file is not the suspect. The real
boundary signature is the opposite - speech that runs past the file's end. So before spending a
windowed read: last_word_end greater than last_speech means transcript artefact; last_speech
greater than last_word_end means go and read it.

## A cache carries its own shape, and a consumer refuses what it cannot read

There are two cache shapes in the fleet and one of them lies.

- A block-grid cache - p64, p66, p67 - is {"_grid": 0.45, "_blocks": {"t0-t1": [tokens]}} with
  disjoint blocks covering the part. A file's count is the sum of the blocks whose midpoint falls
  in its span.
- p65_tokens.json is a flat map of 330 "start-end" span keys over a 176-file part, holding
  whole-ayah reads and nested partial re-reads of the same span side by side: 069017 carries a
  10-token whole-ayah entry plus 3-, 6-, 3- and 4-token fragments of the same ayah; 072002's only
  entry is a 5-token fragment of a 9-token ayah; four entries hold no tokens at all.

Both consequences are measured. A consumer that assumes the grid shape and sums every entry
overlapping a file's span over-counts, worst case 069017 at 26 heard against 9 expected, and
another file at +28. A consumer that de-duplicates by keeping the largest covering entry
under-counts every file whose only entry is a fragment, which is 21 of the 176 against their own
whole-file reads.

So: every cache file declares its shape - grid with its value, or spanmap - and the count
function raises on anything it does not recognise rather than guessing. p65 is regenerated as a
grid rather than left as the one file that lies.

This is the third instance of the same defect: a derived "samples" field that disagreed with its
own span, a private copy of the instrument, and now a cache whose shape is not in the file. In
all three a convenience artefact looked authoritative and was not, and the fix is identical - the
artefact states what it is, and the consumer refuses what it cannot verify.

## A repeated phrase defeats chunking, and the window has to be shorter than the repeat

024021 says "خطوات الشيطان" twice. The whole-file read heard 31 of 34 tokens and dropped the
second occurrence. A 20 s chunk read also dropped it. Only an 8 s window positioned over the
phrase heard it.

So duplicate-phrase suppression is not defeated by chunking: the decoder suppresses the repeat at
any window longer than the phrase's own repeat spacing, and keeps doing so until the window is
short enough that only one occurrence sits inside it. This matters because the natural response to
a shortfall is a chunked re-read, and a chunked re-read here confirms the false conclusion - the
reader sees the words missing twice and concludes the audio is short.

Rule: when a shortfall involves a phrase the ayah repeats, the adjudication window must be shorter
than the gap between the two occurrences, or the test cannot distinguish suppression from absence.
An 8 s window over the phrase is the working size; 20 s is not.

Both part 39 cases came out clean this way - 024003 heard 11 of 18 with the whole read skipping a
full clause, and 024021 as above; 112 of 112 read, zero at +5, zero overruns.

And both were invisible to every edge test: the head and tail of each file were right, and only
the word count saw the interior omission. The count is not redundant with the edge reads - it is
the only instrument that sees a missing clause in the middle of an ayah, which is why it stays the
gate even though its false-positive rate in the shortfall direction is high.

## Junk after the ayah's last word is invented, and the chunk seam manufactures it

Nine of part 3's ten flags are the recogniser writing junk past the ayah's own last word: 002149
ends "بغافل عما تعملون اوه", 002181 ends "سميع عليم اوووو", and so on. In every case the ayah's
last word is present and the junk sits beyond it. That is the last_word_end-past-last_speech rule
seen from the other side - content after the last speech is invented, whether it arrives as extra
words or as a shifted end time - so a file whose tail read shows junk after a correct last word is
clean, and the adjudication is one glance rather than a re-read.

Two of those files were the two chunked reads in the part, and both chunked reads are the ones
that produced مرحبا. A chunked read is not a neutral substitute for a whole-file read: it
generates artefacts at the seam that then have to be adjudicated, and a reader who does not know
that will attribute the seam artefact to the audio. So chunk when the whole-file read fails for
length, never as a default, and when a chunked read produces a tail anomaly, re-read whole-file
before believing it.

## A cost function inside a DP must be memoized

cut_part spent over 115 s in the DP on a 189-block part with a 163-segment slice; faulthandler put
it in cut_surah.edge_sim, inside difflib, called from the cost function inside dp_assign. A
208-block part had passed the same step in about 80 s, so it was not size: the same
(segment, block-range) pairs were scored over and over as the DP explored. edge_sim is a pure
function of its words and side, so it is now memoized on (words, reference, side) and the same
part completes in 79 s with the call ceiling no longer binding. A cost function called from inside
a DP is memoized on its inputs or it becomes a timeout.

## A plan file belongs to a part, not to a surah - and a part cannot be the provenance for a surah

The member is withdrawn. A plan file is keyed by the master ref, so when a part carries two surahs the first one
cut from it owns the path; the segments_<surah> convention that was meant to answer this is used in 2 of the 48
files. Measured over the 126 surah-part pairs whose spans file carries one surah: 77 plan files hold that surah's
own segments, 33 do not exist, 12 hold only another surah's, 4 are empty. 004 is the case: no plan file carries a
single 004 segment, and the one file naming a 004 part holds 005000-005002. Segment names and the grid live in
spans_<surah>.json, which everything reads and which carries start_s, end_s and plan_span that a plan file never
did; so the member is removed rather than qualified, and the 48 files sit in work/scratch/ as history.

## A dip cut cannot be cleared by reading

The Mansour build delivered three seams that a transcript check had cleared and the envelope
later found wrong: 020103, 018058, 019008. All three were dip cuts - the plan's cut was not in a
silence. 019008|019009 was cut at 1126.985, inside عتيا, with a real silence at 1128.02-1130.5;
018058|018059 was cut with 018058 voiced to its last sample. All three are fixed at the silence
midpoints.

The class matters because of why the reads missed them: a fragment of a word at a boundary reads
as recogniser garble, so a transcript check passes a cut that is inside a word. Only the envelope
can clear it - is the tail voiced to the last sample, and is there a voiced fragment before the
opening silence. That is the same test joinsweep's thin category applies: a join with no measured
quiet run at the cut is a dip cut.

So the quiet-run measurement is the gate and the transcript check is not, and any plan carrying a
dip cut needs an explicit envelope reading at that seam before it can merge. The Minshawi run
reported 0 hard and 0 thin across 2310 joins, which is the evidence that the merged mushaf does
not carry this defect.

## The two editions' tools are compared, not assumed

The 64k pipeline ran for several rounds without the edge_sim memo, without the
--prefer-longest-pause wiring, without MIN_BLOCK_S and without the report classifier, because the
mirror step in those rounds copied only the README on the assumption that the code had crossed in
an earlier full mirror. "It should already be there" is a cache, and a cache that disagrees with
its source is wrong by definition.

The rule is not "mirror the tools tree" - that was already the rule and it failed. The rule is that
the two editions' trees are compared each round: a checksum over every .py in both pipelines, and a
mismatch stops the round. What was checked after the fix, and should be checked every time: the
file lists match and every .py is byte-identical.

The consequence that mattered was not cost but provenance: whether files cut in that window were
cut from a different block structure than their twins. Measured across every merged surah, 3246
files carry spans in both editions, the file sets are identical, and there are zero differences in
start or end beyond a sample and zero differences in cut_type. So the divergence cost time and
provenance, and it did not produce a paired release whose two editions disagree on where ayat
begin.

## Spans live in the repo, which is why this build can be re-verified

The Mansour repos carry no span tables at all - the README, the exceptions note and the mp3s, and
nothing that says where each file was cut. The Minshawi repos carry work/spans_XXX.json for every
surah, plus the plan files they were cut from.

The consequence is not cosmetic. Tonight's Mansour audit could only cover the two ranges whose
workers still held their spans on their own boxes; everything else in that delivered build cannot
be re-verified by anyone else, tonight or later, because the provenance never left the machine that
produced it. A file that cannot be checked against the span it came from is only as good as the
memory of whoever cut it.

So spans per surah, and the plan a surah was cut from, are part of the deliverable and not working
files. That is what makes "the two editions agree on where ayat begin" a statement someone else can
test: 3246 span rows, compared across editions, is a claim anyone with the repos can reproduce.

## A clean tip on a stale base is not a merge candidate, and audio-free is not additive

Two tests that get confused under time pressure.

The first: a branch whose tip commit is clean can still be unmergeable because its merge-base is a
hundred commits back. wH's metadata commit was five work files and nothing else - no audio, no
tools - and the branch still carried 025's old audio and nine tools paths from before the reset
rule. Gate the commit, then gate the branch: if the merge-base is not main's tip, the answer is a
rebase, not a merge, whatever the tip looks like.

The second: "audio-free and tools-free" is not the same test as "additive". The same commit removed
78 per-file "edition": "128" keys from spans_025 and put one at the top level, which is a schema
change to a file already on main. A table that can describe a single edition only at its top level
cannot describe a mixed one, and these tables exist to record which edition a measurement came
from.

The acceptance test: every deleted line in the diff must be a line the branch itself added. A
deleted line older than the branch means a file was regenerated rather than amended.

## A line diff reports a comma as a deletion

The acceptance test above counts lines, and a line count cannot tell a rewritten table from a
regenerated one when the only thing that moved is punctuation. wH's rebuilt spans_025 through
spans_028 showed 491 deleted lines. Eight of the ten distinct deleted lines were the per-row
"edition" line gaining a comma because new keys now follow it, and the other two were the closing
brace of a file that lost its trailing newline. Nothing was removed: parsed as JSON, every table
had the same rows in the same order, no key missing from any row, no value changed on any key the
two revisions share, and the only additions were read_expected_tokens, read_counts, read_note and,
on two tables, adjudication.

So the gate is: compare parsed structure, not lines, whenever a table is rewritten rather than
appended to. Load both revisions, compare row count and row order, diff the key set per row, and
compare the values on the keys the two share. Report the added keys as a set, because an added key
is a measurement and a missing key is a defect. The line test still stands for audio and for a file
that is only appended to; it is the wrong instrument for a rewritten table, and it has now produced
a false alarm twice in one night.

## The read record has one schema, and it is per row

Three branches arrived in one night with three different read records: 003 nested a per-edition read
inside each row, 023 shipped a bare count table with no verdict field at all, and 017 put a single
top-level block with a list of flagged files. All three were defensible and none of them could be
checked against another. So the record is now a spec, and this is it.

Every span row carries, for every file:

    file, ayah, part, ref, start_s, end_s, duration_s

and, per edition, a nested read object:

    read: { n, expected, diff, chunked, tail_gap, verdict, note }

`verdict` has four values on one axis, and the axis is whether the flag has been settled:

- `clean`: never flagged.
- `cleared`: flagged, then resolved as not a defect; the note names the settling instrument.
- `stands`: flagged, investigated, and confirmed a real defect.
- `unsettled`: flagged and not yet adjudicated.

Four, not three, because two states were being spelled with two names each: `flag` and `short` both
mean unsettled, while `stands` means a defect. With one name per state the end-of-surah check is a
single query - `unsettled` must be zero before a push, and every `stands` must be listed and
explained in the report. With two names for one state that count cannot be made, and a surah with
an unexamined flag cannot be told apart from one with a known defect.

`note` is required whenever `diff` is non-zero or
the file was flagged for any other reason, and it says what was heard and which instrument settled
it. A row with a non-zero diff and no note fails the gate, whatever the file's audio is like: the
audio can be perfect and the record still fails, because the next reader cannot tell a cleared flag
from an unexamined one.

Named against this spec, as written:

- 003 has eight flagged rows with no note: 003034, 003043, 003069, 003125, 003129, 003131, 003158,
  003186. 003073 and 003144 do carry a note, inside the read object, so they comply.
- 023 has no `verdict` field and no note anywhere in work/read_023.json; 18 rows in 128k and 19 in
  64k carry a non-zero diff with nothing said about them.
- 017 has no per-row read at all; its read block is one object at the top of the file.

## start_s and end_s are seconds on the row's own ref

The correct form, and 023 is the reference: `start_s` and `end_s` are seconds on the named master,
the master of the row's own part, and `ref` names it. They do not reset per file, and they do not
pretend to a continuous timeline across parts. A part-local clock stitched into one timeline would
be a fiction; each part is a separate master and the table says which one.

The failure that looks like it and is not: 017's table resets to zero at the first delivered file of
each part, because its cut run did not persist its cut points. Those are file-relative seconds
wearing a master's label. The two forms look alike in a table and only one of them can be checked
against the master, which is the only reason the table is in the repo.

017 is the one that needs its cut points recovered.

## A diff inside the shoulder clears on count, and the shoulder is a number

A count difference inside the calibrated shoulder clears on the count plus a first-and-last-word
match, and the note names that rule. A difference outside the shoulder needs a windowed read. Do not
require a windowed read for an in-shoulder row: the count is the instrument that catches interior
omission, and a shoulder-sized difference is tokenisation, not audio.

The shoulder is declared as a number in the file, in a header field, not inferred from which notes
happen to mention windows. If a reader has to read 21 notes to learn where the shoulder is, the
shoulder is not documented.

## A flag cleared by the instrument that raised it

003186 was reported as a repeat, extra_tail 65, count +8. It is not a repeat. The whole-file pass
stopped at 20.0 s, 10.54 s short of the file's end, and when it chunked it read 24 tokens in ayah
order ending عزم الأمور against 24 expected, with no clause heard twice. The +8 came from the pass,
not the audio.

040061's 64k minus 11 was a whole-file decode that stopped after nine tokens. 040021's 64k plus 21
was an ASR loop inside the whole decode, while the 128k read of the same audio returned exactly 30
tokens.

That is a class, and it is worse than an unadjudicated flag: a wrong reason survives review in a way
a blank one does not. Two rules come out of it.

When one edition flags a file and the other does not, treat the disagreement as a fact about the
instrument before treating it as a fact about the audio. The two editions carry the same audio; a
reader that disagrees with itself has told you which side to doubt.

And a flag may only be cleared by a read that can see the thing the flag was raised about. A
whole-file pass that truncates cannot clear a count, and a chunked pass cannot be cited for a
repeat unless the chunk boundary is shorter than the repeat.

## The duration check is an accepted instrument

Decoded sample count per file against that file's own plan span, both editions, reported as the
worst absolute delta and the count beyond 48 samples. On 014, 015 and 016 that was 53, 100 and 129
files with worst deltas of 43, 2 and 43 samples and nothing beyond 48, in either edition.

It settles one question and only one: if every file carries exactly the audio the plan specifies,
an over-report cannot be in the audio, so the count's over-report class is closed for that surah
without a second full read. It does not separate recogniser splitting from real excess words, and
it must not be reported as if it did; the note says which question it answered.

## A verified merge commit is allowed

Fast-forward-only was never about linear history. It was about a diff someone can verify. A merge
commit that passes all three of these gives the same guarantee:

- against the pre-merge tip, the merge is additions only;
- blob hashes of the files the branch did not touch are unchanged across the merge;
- canon_count is clean after it, apart from a declared partial.

It is bounded. It is for a branch that is one commit behind with a disjoint set of files, which is
what a merge produces when two workers land in the same hour. It is not for a branch that predates a
measurement it does not carry: wJ-040 was branched before the 014-016 duration record landed, and
merging it as it stands would revert the three duration_check blocks, so it goes back for a rebase.
One commit behind with disjoint files, or a rebase; there is no third option.

## A declared null is not a defect, an unexplained one is

017's rows carry `tail_gap: null` on all 224 of them. That reader recorded coverage as a chunked
flag against last speech end rather than a gap in seconds, so the value is not recoverable without
re-running the audio, and the file says so in `tail_gap_note`. That is a limit, declared. The gate
does not fail it. A null with no note would fail, because a reader cannot tell it from a measurement
that was never taken.

The same applies to any field a reader could not produce. Say which field, say why, say from when
it will be populated. Silence reads as a pass.

## A short count is a boundary only if the first or last word moved

For any file whose count comes up short, check whether the first and last words moved. If they did,
it is a boundary and the file needs re-cutting. If they did not, it is a decode collapse and the
file is fine.

033053 is the worked example: windowed at 6 s with 1.5 s overlap on the 64k file, cover 0.652, 70
tokens against 69 expected, and the transcript is the whole of 33:53 with يا first and حجاب last.
Both editions read identically at 50 of 69 with the read ending at 68.00 against last speech at
67.88. A shared decode failure looks like that. A boundary fault moves the first or last word, and
neither moved. The -19 stays in the table as a cleared entry with the numbers and the transcript
rather than vanishing.

## A sweep records which version of a span table it saw

spans_003.json changed at the tip after the audio it describes had been measured. The audio did not
change; the table did. Any sweep, gate or audit that reports numbers against a tree should record
the version of the span tables it read alongside the tree it read them from, or the next reader will
assume the table in hand is the one the numbers were computed against.

## The seam measurement is trusted because three instruments agree

The 10 ms junction sweep, the sweeper's own join measurement at 10 ms across all 70 surahs (1692
joins, 27 part boundaries verified individually, 0 defects), and the per-surah gate runs agree
number for number on 003 and 023. Different code, different authors, same answer. That agreement,
not the sweep's own green line, is why a clean seam run is taken as evidence.

## Failure modes that must be loud

A script that cannot find its input fails loudly, or writes a value that cannot be
mistaken for a measurement. Null with no note is the one thing it must never write
quietly. wB's 003 record carried `tail_gap: null` on all 402 reads while the report
said measured, because the script opened its read files by relative path from inside
the clone, found nothing, and said nothing. `--require-reads` and the ledger's exit 2
exist for the same reason: an instrument that cannot fail is not an instrument.

A record branch states the base sha it was cut from in its first line, and the gate
checks that base against main before reading the diff. A branch built on a stale base
can be schema-correct and still wrong for the tree it lands on.

## The sweep ledger

`work/sweep_ledger.json` records every join sweep as a fact in the tree instead of a
claim in a message. One entry per surah per edition, appended, never rewritten; a
re-sweep is a new entry, because a ledger that overwrites cannot show a regression.

Required fields: `surah, edition, tree_sha, span_sha, instrument, joins_total,
joins_measured, part_boundaries_excluded, hard, thin, nearby, adjudicated[],
verdict, measured_at, measured_by`.

- `tree_sha` is the commit whose audio was measured, not a branch tip and not main.
- `span_sha` is sha256 of the span file at that tree. A span file that changed makes
  the entry stale by definition and the surah reads unswept. This is the rule that
  distinguishes "the audio moved" from "the record moved", which no message can.
- `joins_measured` must equal `joins_total - part_boundaries_excluded`, or the entry
  is refused. A seam skipped without saying so is the failure this project is about.
- `nearby` entries need `adjudicated[]` with the numbers that decided them: cut gap
  and level, better gap and offset, speech between, verdict, and one line why.
- `verdict` is `swept`, `partial` or `failed`. There is no `ok`.

Read it with `spangate.py --ledger work/sweep_ledger.json --repo . --tree <sha>`.
It prints SWEPT / STALE / UNSWEPT per surah, exits 1 if any surah on that tree is
unswept or stale or any entry is malformed, and exits 2 when the ledger is missing
or unreadable - a missing ledger can never read as swept.

## What spangate does and does not gate

spangate gates RECORD branches. An AUDIO branch carries the audio gate and its record
shape is reported, not enforced. Exit 2 on a record branch means the table has no
per-row read record and is not adjudicated by this instrument - it is not a failure of
the audio and must never be quoted as a pass.

Every invocation runs a self-test over four cases (missing file, zero rows, short rows,
good table) before it touches any file, and exits 3 if the self-test itself fails. The
night this gate was vacuous, main() had lost its body and sys.exit(None) is exit 0, so
every file "passed" because nothing ran. A gate has to prove it can fail.

## Two cleared classes that will recur in most surahs

VOCATIVE CLASS. The tokeniser splits the vocative particle off the following name, so
one reference token is heard as two - يا هود heard for يهود, يا نوح for ينوح, يا صالح
for يصلح, يا شعيب for يشعيب, يا لوط for يلوط, يا قوم for يقوم. Net +1 per occurrence,
both edges matched, no word lost. Cleared with the words named in the note.

A RECOGNISER LOOP is the opposite and must not be confused with it: 011018 repeated a
whole phrase twice inside the ayah, +6, both edges matched. The transcript is wrong and
the audio is fine, but a word count alone cannot tell a loop from a dropped run, so a
loop note has to say the audio was heard intact.

## One copy per row

A read record stored twice in the same row - once under row[ed].read and once under
row.read[ed] - is two records after any JSON round-trip. wI patched one and left the
other stale, so 029001 read diff 0 clean in one place and diff 1 clean in the other, and
two honest checks disagreed because each read a different copy. That is a trap, not a
mistake: one copy per row, or a check that compares the copies to each other before
checking either.

## The hook is not installed, on purpose

tools/hooks/pre-push exists and works - proved by 003005, diff 3, verdict clean, no note,
REFUSED with exit 1 - but every git command in this environment runs with
`-c core.hooksPath=/dev/null` on the command line, which outranks repo config, so no hook
can fire for anyone. Do not spend an hour installing it. The rule lives in the merger's
lane instead: run spangate yourself on every work/spans_*.json in the branch's diff
against main, before the merge, and refuse anything but exit 0 with the self-test line.

## The seam inside the next ayah's text

The most dangerous defect of the night, because no instrument in this repo can see it.
Five seams in surah 024 were placed inside the next ayah's text, all on the 0.45 grid,
all clearing the score floor, every one with a measured quiet run sitting unused between
the last block of one ayah and the first of the next. 024031 was cut 35 s short and ayah
32 carried 35 s of ayah 31. The span table was well-formed, the shoulder header was
clean, the score floor was satisfied, and the audio was wrong by half a minute.

Signature: a seam inside the next ayah's text WITH a real quiet run between the two
ayahs means the DP found a local low inside speech and preferred it to the true boundary.
The score floor cannot catch it, the grid cannot catch it, spangate cannot catch it. Only
a whole-file read of the assembled surah can. That is the argument for reading every file
whole rather than sampling, and it belongs beside the shoulder rule.

## "Additive" is technically true and materially misleading

A branch cut before a directory existed looks like a branch adding that directory. wF's
014-018 diff read `A tools/` fourteen times against today's main - a whole second tools
tree and five __pycache__ .pyc files - because its base predates tools/ on main. Every
line was an addition and no reader would guess what that meant.

Same shape as an empty main() that exits 0 and a row that records `read: true`: a true
statement about the diff that a reader takes to mean something else. When you check a
branch is additive, check it against the tree you are merging into, not against the base
it was cut from, and look at what the added paths actually are.

## What "flagged" means in verify.py

The flag test, verbatim:
  bad=[x for x in res if x[6]<2 or x[7]<2 or abs(x[3])>48 or x[2]!='44100' or x[12]>0.5]
Fuzzy overlap of the transcript's first two words against the ayah's first two below 2,
or of its last two below 2, or sample delta against the plan span above 48, or a sample
rate that is not 44100, or tail_gap above 0.5 s.

The WORD COUNT IS NOT PART OF THE FLAG TEST. Two honest reads of the same surah flagged
22 and 19 files for that reason, and 006070 at +8 words was never flagged by either. A
reader who assumes "flagged" means "word count off" will misread every number in these
tables.

tail_gap > 0.5 catches a transcript that stops early and is blind to one that runs past
the end, so over-reporting had no rule until wC wrote one. That is the general shape:
a test that only looks one direction, read as if it looked both.

A loop in one recogniser run is a fact about that run, not a property of the file.
over_report describes the file. wC reclassed 006044 and 006046 after a windowed re-read
showed each ayah ending on its own last word.

## The record debt, stated so it only goes one direction

At the time of writing, of 85 span tables on main: 25 pass spangate, 5 fail with 193
judgement violations (025-028), and 56 carry no per-row read record at all because they
predate the schema. The 56 are the audio-branch class - their audio is verified by the
audio gate and by the sweep, and their record cannot be checked by this instrument.

Every new table is born in the schema, so the 56 can only shrink. State it in the same
breath as the sweep sentence: "measured join by join" is a claim about the sound, not
about the documentation, and a reader who takes it for the second thing will believe the
record is as verified as the audio.

## What a pass rule is worth: run it against the wrong reference

To know what a pass rule is worth, run it against the NEXT ayah's reference and count the
survivors. Mansour w13 did that on 128k: 16 of 343 transcripts still passed against the
wrong ayah - a 4.7% false-pass rate, measured rather than assumed. Every other report
that night said what the validator accepted; this one said what it would accept wrongly,
in the same message as the pass. It costs minutes and it turns "346 of 346 pass" into a
measurement with a stated error bar.

Two cases where a whole-file read passes a rule and is still wrong:
- 018110 stops after إله واحد and pads a filler tail, so the last-speech-end test passes
  while the second half of the ayah is gone. A chunked re-read with 4 s overlap recovered
  it. The coverage floor caught it; the end test could not.
- A word split into two shifts the two-word overlap window, so the head-edge test fails
  for the wrong reason and the split hides behind a failure that looks real - لولا heard
  as "لو لا" on 024012 and 024013. A split can hide from the edge check by breaking it.

Both are the same shape as tail_gap: a test that looks one direction, read as if it
looked both.

## First qualifying pause, not best

The cut must be the FIRST qualifying pause after the current ayah's last word. Any later
pause is inside the next ayah by definition.

Join 002219|002220: the cut landed at 811.065. 002:219's last word تتفكرون ends 805.92
and the silence after it runs 805.89-807.52 at -78.3 dB. A second pause sits at
810.24-811.91, and that is where the DP went - 4.37 s past the ayah end, carrying
002:220's opening into 002:219's file and leaving 002:220 starting mid-ayah. No repeat
was involved, so this is the same mechanism as the seam-inside-the-next-ayah class seen
from the boundary side.

A later pause will often score better than the first. That is why the DP prefers it and
why no score floor can catch it, however the floor is tuned. A scorer that maximises will
walk past the correct boundary to a better-scoring wrong one. The constraint is not a
threshold, it is an ordering: first, not best.

## Gate rules, each from a failure on the night of 6-7 December 2026

These are rules, not advice. Each one cost a published file, a lost pass, or a wrong
number in a report. A rule that lives in a message is a rule somebody has to remember
at 04:00; the ones below live in `tools/spangate.py` or in the shell line that pushes.

1. **The gate's exit code gates the push in the same shell line.** Printing the gate
   above the push and pushing anyway is not a gate.
2. **Any branch diff with a non-zero D line is refused, on any file**, including files
   the branch was not supposed to touch. Three stale span tables would have removed 97
   lines from main and the old gate passed them.
3. **A duplicated read record with divergent values is refused.** One table carried a
   top-level copy and a per-edition block, six rows disagreed, and the gate read the
   non-authoritative one.
4. **A count that lands short of its reference triggers a windowed read as a matter of
   course**, not only when the tail test trips. A row is settled when the two passes
   agree, or when the disagreement is explained by naming which pass was right and why.
   Whole-file passes silently dropped interior runs (029029, 029039, 006052, 004059,
   003075, 024003, 030019) and windowed stitches inflated by 2 to 5 tokens. Neither
   pass is evidence alone, in either direction.
5. **`first_heard` and `first_expected` are required on every row that carries a count.**
   The boundary pair test can only read the rows that carry them: 764 of 2,958
   row-editions today. A count with no first token is a row outside the screen.
6. **`--merge-check` resolves its own base, fetches `origin/main` itself, and prints the
   sha it compared against.** A stale base is informational; a deletion is a refusal.
7. **A cleared note repeated on 10 or more rows in one table is a template**, whatever it
   says, and is not a clearance.
8. **A transcript that contains a reader failure is not a transcript.** `FAILED`, `empty`,
   `Traceback`, `None` and a bare 0-byte string are refused, and the row is unsettled.
   One table stored `FAILED:empty` as the text of a windowed read and carried a count
   against it. A transcript that exists is not a transcript that says something.
9. **A cached intermediate is not evidence of anything until its own duration is checked
   against its source.** `master_44100.wav` is reused if it exists; a killed ffmpeg left
   one at 1261.117 s of a 1823.928 s part and every later run cut from it, publishing
   files with 39 s of digital silence that passed every check the tool made.
10. **The gate checked the shape of the thing and not the thing.** Three defects of one
    family, none of which any earlier check could see: silent audio at the right length
    from a truncated cached master; a reader failure cached as a transcript; 128 kbps
    audio pushed into the 64 kbps repo. Every mp3 in the 128k repo must probe within
    128000 +/- 10 percent and every mp3 in the 64k repo within 64000 +/- 10 percent.
11. **A chunked read may not support `clean`, but it may be the sole evidence for
    `cleared`** when it covers the whole ayah and names its first and last pair, with the
    failed whole-file attempt recorded. `unsettled` is for a claim that cannot be
    certified, not for a claim whose alternative instrument broke.
12. **A rebase is a code change.** Re-run the tests after one; a rebase can quietly change
    which side of a conflict won.
13. **A cutter whose command line lacks `--tokens` will redo two and a half hours of work
    on the next interruption**, silently.
14. **Two adjacent parts cut by different workers have a seam neither table covers.** It is
    its own named check: the earlier worker's last word end and last speech end against the
    later worker's opening token and file start.
15. **A self-test must prove the instrument reports zero on a clean input**, not only that
    it catches the cases it was written for. The gate's own self-test used to increment the
    backfill counter it reports, so every run printed four phantom rows and the number in
    the report was 2,198 instead of 2,194.
16. **A cache is keyed by block edges and stamped by grid.** Moving the grid, or moving
    t0/t1 so the block edges shift, invalidates every key and everything decodes again; the
    only warning is one printed line that reads like routine. An old flat-shape cache is
    announced and discarded, not silently reused, so the fault there is a warning nobody
    notices rather than wrong audio. Fix the grid and the slice before the first block, not
    after: wE's 013 cut survived six 100-second chunks because 161 of 162 blocks were still
    there when the last one started.
17. **`--editions --other PATH` compares the two checkouts' tables on the facts that must be
    identical**: file list and order, boundaries, durations, sample plans, parts and refs.
    Per-edition read data and the edition label are excluded by design. A byte comparison is
    not this check and refuses 60 correct tables.

### Cross-edition check, copy-pasteable

Two explicit table paths, which is the form to use:

    python3 tools/spangate.py --editions work/spans_034.json /path/to/other-edition/work/spans_034.json

Every table in a checkout, against the sibling checkout (directory names must be
`...-128kbps-ayat` / `...-64kbps-ayat`, or pass `--other`):

    python3 tools/spangate.py --editions --repo . --other ../mahmoud-siddiq-minshawi-murattal-radio-64kbps-ayat

A missing counterpart is an ERROR and exits 3. It is never reported as a structural
difference: a comparison against nothing used to print "1 table(s) compared, 1 with a
structural difference", which reads like a finding and is not one.

20. **A check that cannot identify its inputs must refuse.** A comparison against nothing
    returns a clean-looking difference, and a difference looks like a finding. Three
    workers lost runs to a flag whose failure mode was a plausible answer about the wrong
    input; the fix is two explicit paths and a nonzero exit when the counterpart is absent.

### Settling a disagreement between two records: the three-input check

Two records that disagree are not evidence about the audio until their inputs have been
compared. Three inputs can differ, and each has a cheap check:

1. **Reader version.** Compare the reader blob in each checkout:
   `git rev-parse origin/main:tools/readcheck.py` in both clones. Identical blobs mean the
   same code produced both counts.
2. **Weights.** One model file, one hash: sha256 of `model.bin` under the shared
   `~/.cache/huggingface/hub/models--Systran--faster-whisper-small/`. Two runs that loaded
   the same file cannot have used different weights.
3. **Audio.** sha256 of each delivered mp3. This is the check that always gets skipped,
   because the two files have the same duration, the same frame count and the same name in
   two directories, and they are still different bytes.

Then decide: if all three match and the counts differ, the reader is unstable on that audio
and no count from it is evidence until a third pass shows which result reproduces. If any
input differs, the disagreement belongs to the input and not to the reader, and the third
pass should be run on one of the two files unchanged - if it reproduces that file's count,
the reader is reproducible and the other count belongs to the other input.

Worked case, 025018, in one line: same reader blob (95f1340c...), same weights hash
(3e305921...), different audio hashes (128k 092bce14..., 64k 11d9daa9..., both 31.475 s);
a third pass on the 128k file reproduced 29 exactly. So the reader is reproducible, the 33
belongs to the 64k encode, and neither count is evidence of the ayah's word count. The row
is cleared on the energy pass plus presence of the ayah's words, with all three hashes
recorded in it.

Corollary, and it is a rule rather than a preference: **the two editions are two encodes,
so a difference between them can never be evidence of a fault.** A row is judged per edition
against the reference, on its own encode; the other edition is a second independent attempt,
not a witness. Any verdict that rests on the editions agreeing rests on a comparison that
does not hold.

### Edition agreement as evidence: the sweep, and the zero it found

Swept every span table in both clones, reading `note`, `instrument`, `reopened_reason` and
`transcript` on every row-edition, for the language of edition agreement - first the hard
phrasings ("both editions", "editions agree", "both agree", "confirmed in both", "identical
in both", Arabic النسختين / اتفق), then the soft ones a note can use without naming
agreement ("same count", "returned the same", "same words", "corroborat", "witness",
"cross-check", "second edition confirms").

Result: **no row rests on edition agreement as a basis.** 13 row-editions in 8 files across
6 tables mention the editions at all (spans_002 002049/002159/002174 both editions,
spans_016 016092, spans_020 020081 both editions, spans_022 022054, spans_057 057010,
spans_058 058007 both editions), and every one is colour or a measurement stated for both
files. Three of them already carry the rule in their own words: "Two editions agreeing on an
impossible transcript is one recogniser reading one span twice, not corroboration."
016092 says it in another shape: "The duration agrees but with a thin margin, and the margin
is not the proof."

The soft pass found 16 further row-editions and retired all of them: either the same
anti-corroboration sentence or a recogniser rendering inside a single edition ("closes غليض
where the ayah closes غليظ, a recogniser rendering of the last word"), which is a named pair
and not an edition comparison.

## What a part join carries, measured on all 67

68 parts make 67 joins, and the joins were read in both editions rather than sampled: 134 reads per edition, no
errors, and the editions agree join for join. Two statements belong beside each other, because either one alone
misleads:

- On the master recordings, 63 of 67 joins carry audio that is not the ayah: صدق الله العظيم at the tail, the
  isti'adhah at the head (66 heads open with it), the basmala in 54 of them. Median rms across the join 0.027.
- In the published files, none of it reaches a file in either edition: zero of 67 joins carry a join defect, and
  no join shows the tail phrase inside a published file. The cut is what separates the two statements - the masters
  are full transmissions with the announcer's furniture, and every published file begins at its ayah's first word
  and ends at its last.

Ten of the 67 joins are surah changes - 22, 27, 49, 58, 59, 62, 63, 64, 66, 67 - and in every one the head file is
NNN001.mp3, never NNN000: the basmala belongs to the head surah's first ayah file, which is the placement rule, not
an accident of the cut.

Six joins open inside a surah on an ayah whose first word is not a normal onset, and each was read by name rather
than by pattern: 053001 والنجم, 060001 يا أيها النبي, 065001 يا أيها النبي, 069001 الحاقة, 079001 والنازعات, 089001
والفجر. Four open on a muqatta: 010001 الر, 013001 المر, 036001 يس, 050001 ق. A recogniser renders those four as
spelled-out letters - ألف لاااا, أليف لاااا, ياسي, and a stretched vowel for ق - and that transcription is expected,
not a defect: the letters are recited as names, the vowel is held, and the rms of those four sits at 0.024 to 0.045
against a median of 0.027. The test for a muqatta read is the letter names in order, not a word match, because
there is no word to match.
