# Cut pipeline

Cuts one surah per ayah from a Minshawi master (Egyptian Quran Radio, 48 kHz) into
44100 Hz files for both editions. No transcription text ever becomes a boundary:
boundaries are the midpoints of measured quiet runs.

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
large is the encoder rounding, not the cut.

A branch that arrives without a read count and a grid waits, whatever else is right
about it.
