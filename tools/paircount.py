#!/usr/bin/env python3
"""The paired-count test: a late cut cannot be seen by any tail test, only by its neighbour.

A late cut keeps its own last word and appends the next ayah's opening, so the file ends on real
speech, the seam is legal, the duration is plausible and every tail test passes. What it does show
is arithmetic: the row is over by exactly what the next row is under by, and the over-row's
transcript ends on the next ayah's first word while the under-row starts mid-ayah.

    python3 tools/paircount.py [--repo .]

Prints every adjacent ayah pair whose counts move in opposite directions by the same k, then the
subset that carries the fingerprint. A zero here means the arithmetic signature is absent from the
tree; it does not mean the test works, because the known positive (002254|002255, part 5) is not in
the tree until part 5 is read. Validate the instrument against that pair before quoting a zero.
"""
import json, glob, os, re, sys

def norm(s):
    if not s:
        return ''
    s = re.sub(r'[\u064B-\u0652\u0670\u0640]', '', str(s))
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ؤ', 'و'), ('ئ', 'ي'), ('ى', 'ي'), ('ة', 'ه')):
        s = s.replace(a, b)
    return re.sub(r'[^\u0621-\u064A]', '', s)

def blk(f):
    b = f.get('read_counts')
    if not isinstance(b, dict):
        b = f.get('read')
    return b if isinstance(b, dict) else {}

def ed(f, e):
    b = blk(f).get(e)
    return b if isinstance(b, dict) else {}

def key(f):
    m = re.match(r'(\d{3})(\d{3})\.mp3', f['file'])
    return (int(m.group(1)), int(m.group(2))) if m else (999, 999)

def main():
    repo = '.'
    if '--repo' in sys.argv:
        repo = sys.argv[sys.argv.index('--repo') + 1]
    pairs = 0
    evaluable = 0
    hits = []
    for p in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(p))
        rows = sorted(d.get('files') or [], key=key)
        for a, b in zip(rows, rows[1:]):
            ka, kb = key(a), key(b)
            if not (ka[0] == kb[0] and kb[1] == ka[1] + 1):
                continue
            for e in ('128', '64'):
                A, B = ed(a, e), ed(b, e)
                ha = A.get('heard_words') or A.get('n'); ea = A.get('expected_tokens') or A.get('expected')
                hb = B.get('heard_words') or B.get('n'); eb = B.get('expected_tokens') or B.get('expected')
                if None in (ha, ea, hb, eb):
                    continue
                pairs += 1
                if (A.get('last_heard') and B.get('first_heard')):
                    evaluable += 1
                da, db = ha - ea, hb - eb
                if da > 0 and db < 0 and da == -db:
                    ends_on_next = bool(A.get('last_heard')) and norm(A.get('last_heard')) == norm(B.get('first_expected'))
                    starts_mid = bool(B.get('first_heard')) and norm(B.get('first_heard')) != norm(B.get('first_expected'))
                    hits.append((os.path.basename(p), e, a['file'], b['file'], da, ha, ea, hb, eb,
                                 ends_on_next, starts_mid))
    print('adjacent ayah pairs with both counts present: %d' % pairs)
    print('of those, pairs carrying the first/last heard tokens the fingerprint needs: %d (%.0f%%)'
          % (evaluable, 100.0 * evaluable / pairs if pairs else 0.0))
    print('pairs whose counts move in opposite directions by the same k: %d' % len(hits))
    for h in hits:
        print('  %-20s %s  %s +%d (%d/%d) | %s -%d (%d/%d)' % (h[0], h[1], h[2], h[4], h[5], h[6], h[3], h[4], h[7], h[8]))
    strong = [h for h in hits if h[9] and h[10]]
    print('carrying the late-cut fingerprint (over-row ends on the next ayah first word, under-row')
    print('starts mid-ayah): %d' % len(strong))
    for h in strong:
        print('  %s %s %s | %s' % (h[0], h[1], h[2], h[3]))
    if not strong:
        print('A zero here is weaker than it looks. The fingerprint needs first_heard and first_expected')
        print('on both rows, and only the fraction printed above carries them: where a table records')
        print('counts and no tokens, the fingerprint cannot fire whatever the audio says. Part 5 is the')
        print('worked case: 002254|002255 was a late cut of about four words, found by the count test and')
        print('fixed by re-cutting at the quiet-run midpoint, and its rows carry counts with no tokens -')
        print('so this instrument could not have found it and its zero says nothing about that table.')
        print('Quote a zero here with the fraction, never on its own.')
    return 0

if __name__ == '__main__':
    sys.exit(main())
