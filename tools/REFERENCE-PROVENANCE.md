# The reference text: what the Minshawi build reads, and how it compares to Tanzil

Audited 2026-12-08 against Tanzil Uthmani (tanzil.net, txt-2 download).
Applies to both editions: `mahmoud-siddiq-minshawi-murattal-radio-128kbps-ayat` and
`mahmoud-siddiq-minshawi-murattal-radio-64kbps-ayat`. Both carry identical copies of
every file named below.

## Where the reference lives

There is no `work/tools/quran-uthmani.txt` in either repo, on any branch. That path does
not exist; a 404 on it says nothing about the reference. The reference is:

- **`data/quran-uthmani.json`**, sha256 `0df03e1d6da4fc8138208fec1688f2b416f0dd4ebbd514179f3e5e0fbaf4195f`.
  The pinned source, committed 2026-12-07 in `04055505`. It is the api.alquran.cloud
  `/v1/quran/quran-uthmani` payload: 114 surahs, 6236 ayahs, ayah text at
  `data.surahs[].ayahs[].text`.
- **`tools/text_tokens.json`**, sha256 `8a864b98d0aee618f1623e8bd95998b242183b793b87314c6eb7e353e002fb4c`.
  This is the file every grading script actually reads (`fusioncheck.py`, `wordcount.py`,
  `nonword.py`, `cut_surah.py`, `joinsweep.py`, `coverage.py`). It is exactly
  `python3 tools/mktext.py data/quran-uthmani.json OUT.json --dagger-alif`, verified byte
  for byte (655,442 bytes). Without `--dagger-alif`, mktext writes `051867f1...`, the
  known-bad variant that deletes the superscript alef.
- `coverage.py` pins both shas in `CANON_REF` and refuses to grade against anything else.
  The json itself is read only by `mktext.py` (to build the tokens) and by `coverage.py`
  (sha only), so the raw json's standalone pause-mark tokens never reach a count.

## Against Tanzil

Tanzil Uthmani, txt-2: sha256 `bf4f57b968d03f4131c070b1e285da9be0e0a108a21c910e872801ca273312c8`.
Not byte-identical to `data/quran-uthmani.json`; different renderings of the same text.

**Ayah split: identical.** 114 surahs, 6236 ayahs, no missing and no extra ayah key, and
every per-surah count equals the official count (sum 6236). This reference cannot shift an
ayah file: there is no merge, no split, no compensating line anywhere.

**Raw bytes: 4,360 of 6,236 ayahs differ, all of them in encoding.** The alquran.cloud text
writes pause marks as standalone words (`ۛ` between spaces) and writes hamza as a letter
where Tanzil uses a combining mark (`ٱلْءَاخِرَةِ` against `ٱلْـَٔاخِرَةِ`). No letter and no
boundary differs in those 4,360.

**At the build's own normalisation (mktext `--dagger-alif`), 5 of 6,236 ayahs differ, and
only these:**

| ayah | ref tokens | Tanzil tokens | difference |
|---|---|---|---|
| 2:181 | 13 | 14 | `بعدما` as one word; Tanzil has `بعد ما` |
| 8:6 | 11 | 12 | same join |
| 13:37 | 19 | 20 | same join |
| 12:39 | 9 | 9 | ref `يَٰصَىٰحِبَىِ` has an extra alef maqsura after ص, token `ياصياحبي`; Tanzil has a dagger alef, token `ياصاحبي` |
| 12:41 | 19 | 19 | same word as 12:39 |

Total 77,430 tokens here against 77,433 on Tanzil: three tokens short, all from the
`بعدما` joins.

The `بعدما` join is in the payload, not in `mktext.py`. The json's own word there is
`بَعْدَمَا` as one whitespace-delimited token (ب ع د م ا: 0x628 0x64e 0x639 0x652 0x62f 0x64e
0x645 0x64e 0x627) at all three ayahs, and Tanzil has `بَعْدَ` (0x628 0x64e 0x639 0x652
0x62f 0x64e) plus `مَا` (0x645 0x64e 0x627). `mktext.py` only calls `text.split()`, so it
cannot join two words: no normaliser change can undo this. It needs an explicit,
documented split keyed on surah and ayah, the same class of correction as 12:39 and 12:41
below, with Tanzil and api.quran.com named as the witnesses.

12:39 and 12:41 are the only place the reference's *letters* are wrong rather than its
encoding. api.quran.com `/api/v4/quran/verses/uthmani` reads `يَـٰصَـٰحِبَىِ` there, dagger
alef, no alef maqsura, agreeing with Tanzil. The audible word is "صاحبي", so the reference
token `ياصياحبي` cannot match a correct recitation at all.

## Files this touches

`002181`, `008006`, `012039`, `012041`, `013037`, in both editions.

012039 and 012041 are the two where the gate's own notes in `work/spans_012.json` record
the reciter as right and the reference as wrong: "يصيحبي heard as يا صاحبي", count +1 in
both 128k and 64k. Part of that +1 is the reference token being unmatchable, so those rows
should be re-graded against a corrected word before their count is trusted. The `بعدما`
joins make the reference one token shorter than Tanzil at 2:181, 8:6 and 13:37, which is a
risk at those three files rather than a proven cause: the 013037 note attributes its +1 to
a different split ("ما لك" for مالك).

## Reproduce

    curl -s 'https://tanzil.net/pub/download/index.php?quranType=uthmani&outType=txt-2&agree=true' -o tanzil.txt
    sha256sum tanzil.txt data/quran-uthmani.json tools/text_tokens.json
    python3 tools/mktext.py data/quran-uthmani.json /tmp/tok.json --dagger-alif && sha256sum /tmp/tok.json

The last line must print `8a864b98d0aee618...` and 655442 bytes. If it prints `051867f1...`,
the run is missing `--dagger-alif`.

## Not done here

`data/quran-uthmani.json` was not edited and must not be: it stays byte-identical to the
payload that was fetched, so its provenance stays checkable against the source. The
corrections belong in `mktext.py`:

- 12:39 and 12:41: a wrong letter in the payload (`صَىٰحِبَىِ` for `صَٰحِبَىِ`), so it gets an
  explicit two-ayah correction keyed on surah and ayah, with the reason and both witnesses
  (Tanzil, api.quran.com) named in the code.
- 2:181, 8:6, 13:37: the payload's `بَعْدَمَا` split into two tokens, the same shape of
  explicit documented correction. This is not a normalisation bug and cannot be fixed by
  one.

## Next step: a planned change, sequenced, not a patch

Either correction changes `tools/text_tokens.json`, and therefore its sha, and therefore
`CANON_REF` in `coverage.py`. Consequences to plan for:

- Every record that cites the current tokens sha `8a864b98...` is invalidated by the change:
  every spans row whose `ref_sha256`/grading sentence carries it, every gate output derived
  from those rows, and the baselines that came down on the strength of them. They are not
  wrong records of what was heard; they are counts measured against a reference that is
  being replaced, and each one needs re-grading, not re-stamping.
- `CANON_REF` moves in the same commit as the new tokens file, or `coverage.py` exit 27/28
  will refuse to grade, which is the correct behaviour and should not be worked around.
- Ordering: after the current census and the exit-39 triage finish. A sha change mid-census
  invalidates work in flight, so this lands as one planned change with a full re-gate, not
  as a patch during one.
- The affected files to re-grade first: `002181`, `008006`, `012039`, `012041`, `013037`, in
  both editions.
