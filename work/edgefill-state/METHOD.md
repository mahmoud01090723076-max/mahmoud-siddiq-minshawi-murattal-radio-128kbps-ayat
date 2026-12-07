# Testing the delivered mp3 (not the read layer), VAD off

Purpose: answer one question per delivered file - does the audio contain the ayah's first word
and its last word - when the recogniser is not allowed to delete audio first.

## 1. Build the shard list

    python3 /tmp/vo/build.py /tmp/vo work/spans_XXX.json [work/spans_YYY.json ...]

Run it from /tmp/r64 (the tables live there). It writes /tmp/vo/all_128.json and /tmp/vo/all_64.json,
one item per row per edition: file, edition, surah, ayah, path to the delivered mp3, and the
row's existing VAD-ON first_heard/last_heard lifted from its read record (used only for the
after-the-fact classification, never for the verdict). Missing files are printed as MISSING.

## 2. Read

    python3 /tmp/vo/vadoff.py /tmp/vo/all_128.json /tmp/vo/out_128.json 2

Whole file, faster-whisper small int8, language ar, **vad_filter=False**. Resumable: keys already in
the out file are skipped, so a killed run restarts where it stopped. Each record stores duration,
transcript_end, n, expected_tokens, first_heard, last_heard, expected_first, expected_last,
first_ok, last_ok, cover, the VAD-on words for comparison, heard_text, read_secs and the instrument
string.

Resource rules on this box: two workers, cpu_threads=2 each, one worker per edition. Three workers
at cpu_threads=1 got one worker OOM-killed (2 GB). Never run this beside a cut.

## 3. Analyse

- A file passes an end when `first_ok` / `last_ok` is true: overlap_fuzzy of the heard token against
  the reference token, the same test the read layer uses.
- **Muqatta'at exception.** When the ayah's reference is a muqatta'at string, the single-token test
  fails by construction: 029001 الم is heard as الف لاميم, so the transcript is longer than the
  reference and neither token matches. Compare at letter level (strip the ال prefix and the
  articulation spellings) before calling it a fault. This is a known shape, not a cut fault.
- Classification of a failure, which is the whole point:
  - last_ok False under VAD off **and** the row's VAD-on last_heard matched -> **cut fault**: the
    delivered audio really is short.
  - last_ok False under VAD off but the VAD-on record also missed it -> same class, a cut fault that
    the read layer already flagged.
  - last_ok True under VAD off but the VAD-on record missed the word -> **read-layer fault**: the
    audio is fine, the verdict was computed on a truncated transcript. Re-read, do not re-cut.
- Report per surah and per edition: files, pass both ends, last word missing (with the row, the
  expected last word, what the transcript ended on, duration vs transcript_end), first word missing,
  same detail.

## 4. Known reading of a clean result

A VAD-off transcript whose last token matches the ayah's last word proves the audio carries it. A
transcript that ends early and still carries the last word is silence-trimmed, not short audio:
transcript_end well under duration is normal and is not evidence by itself.
