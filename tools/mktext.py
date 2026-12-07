"""Build tools/text_tokens.json from the pinned Uthmani source.

Usage:
  python3 mktext.py SRC.json OUT.json              # old conventions, reproduces the committed file
  python3 mktext.py SRC.json OUT.json --dagger-alif  # the fix: U+0670 resolved to ا

Conventions (the old run reproduces the committed file byte for byte, sha 051867f1...):
  * the dagger alif U+0670 is DELETED with the harakat under the old conventions; with
    --dagger-alif it is mapped to ا BEFORE the harakat are stripped. That is the whole fix.
  * harakat and marks removed: U+0610-061A, U+064B-065F, U+06D6-06ED, U+0640, U+0670
  * alef forms U+0671 U+0623 U+0625 U+0622 -> U+0627 ; U+0649 -> U+064A ; U+0629 -> U+0647
  * hamza U+0621 deleted: the recogniser does not write it (22 of 24,584 stored heard edge
    words carry one), so restoring it in the reference would break the comparison
  * BOM removed
  * the basmala is stripped from ayah 1 of every surah except 1 and 9
  * output is json.dumps(..., ensure_ascii=False) with default separators, one list of
    token lists per surah keyed by number as a string
"""
import json, re, sys, hashlib

SRC = sys.argv[1]
OUT = sys.argv[2]
DAGGER = '--dagger-alif' in sys.argv

HARAKAT = re.compile(r'[\u0610-\u061A\u064B-\u065F\u06D6-\u06ED\u0640]')
MAP = (('\u0671', '\u0627'), ('\u0623', '\u0627'), ('\u0625', '\u0627'), ('\u0622', '\u0627'),
       ('\u0649', '\u064A'), ('\u0629', '\u0647'), ('\u0621', ''))


def norm(w):
    w = w.replace('\ufeff', '')
    if DAGGER:
        w = w.replace('\u0670', '\u0627')
    w = HARAKAT.sub('', w)
    w = w.replace('\u0670', '')
    for a, b in MAP:
        w = w.replace(a, b)
    return w


BASM = ''.join(norm(x) for x in ['بِسْمِ', 'ٱللَّهِ', 'ٱلرَّحْمَٰنِ', 'ٱلرَّحِيمِ'])

q = json.load(open(SRC))
surahs = {s['number']: [a['text'] for a in s['ayahs']] for s in q['data']['surahs']}

out = {}
for su in range(1, 115):
    ayahs = []
    for i, text in enumerate(surahs[su]):
        ws = text.split()
        if i == 0 and su not in (1, 9) and len(ws) >= 4 and ''.join(norm(x) for x in ws[:4]) == BASM:
            ws = ws[4:]
        ayahs.append([t for t in (norm(w) for w in ws) if t])
    out[str(su)] = ayahs

blob = json.dumps(out, ensure_ascii=False)
open(OUT, 'w', encoding='utf-8').write(blob)
print('wrote %s %d bytes sha256 %s' % (OUT, len(blob), hashlib.sha256(blob.encode()).hexdigest()))
