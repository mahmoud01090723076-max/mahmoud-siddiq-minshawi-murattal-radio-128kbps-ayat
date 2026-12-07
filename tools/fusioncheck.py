#!/usr/bin/env python3
"""Ask, for every row in the exit 20 population, whether its shortfall is a FUSED PAIR or a MISSING WORD.

Why this exists: a count two or three below the ayah's tokens has two very different causes. A cut that
started late loses words and the audio is wrong. A recogniser that writes two reference words as one token
("ان ما" heard as "انما") loses no audio at all and the cut is fine. Only the heard token list can tell
them apart, because the count alone cannot: 21 heard against 23 expected is the same number either way.

The reference is indexed tools/text_tokens.json[surah][ayah - 1]. Not [ayah]: index 0 is ayah 1 in every
surah, and in surah 1 ayah 1 is the basmala, so the offset is uniform. An ad-hoc script that used [ayah]
reported every read as off by one ayah before this was written down.

A row that carries no token list is COULD-NOT-CHECK and is printed as such. It is not a pass and it is not
a failure: the row has a count and nothing to compare it with.

Usage: python3 tools/fusioncheck.py [--population work/exit20_population.json] [--repo .]
Exits 0 always: this is a census for whoever owns the rows, not a gate on the closed count.
"""
import json
import os
import sys
import difflib
import glob

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))


def align(expected, heard):
    """Return (fused, omitted). Fused is a pair of adjacent expected words that appear inside one heard
    token; omitted is an expected word that appears in no heard token of its replaced segment."""
    sm = difflib.SequenceMatcher(a=expected, b=heard, autojunk=False)
    fused, omitted = [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag not in ('replace', 'delete'):
            continue
        seg = heard[j1:j2]
        for i in range(i1, i2):
            if not any(expected[i] in h for h in seg):
                omitted.append(expected[i])
        if tag == 'replace':
            for h in seg:
                hits = [i for i in range(i1, i2) if expected[i] in h]
                if len(hits) >= 2:
                    fused.append((expected[hits[0]], expected[hits[1]], h))
    return fused, omitted


def self_test():
    """The instrument must find a fusion and an omission before it is allowed to report neither on a row."""
    exp = ['قل', 'هو', 'الله', 'احد']
    fused, omitted = align(exp, ['قل', 'هوالله', 'احد'])
    assert fused == [('هو', 'الله', 'هوالله')], fused
    assert omitted == [], omitted
    fused, omitted = align(exp, ['قل', 'هو', 'احد'])
    assert fused == [] and omitted == ['الله'], (fused, omitted)
    fused, omitted = align(exp, exp)
    assert fused == [] and omitted == [], (fused, omitted)
    return True


def main():
    args = sys.argv[1:]
    repo = args[args.index('--repo') + 1] if '--repo' in args else '.'
    pop_p = args[args.index('--population') + 1] if '--population' in args else os.path.join(
        repo, 'build', 'gate', 'exit20_population.json')
    assert self_test(), 'self-test failed: the instrument cannot find a fusion it was given'
    ref = json.load(open(os.path.join(repo, 'tools', 'text_tokens.json')))
    pop = json.load(open(pop_p))
    rows = pop['rows'] if isinstance(pop, dict) else pop
    # index the read blocks the same way the gate does
    import spangate
    idx = {}
    for p in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(p))
        for f, e, b in spangate.rows_of(d):
            if isinstance(b, dict):
                idx[(str(f), str(e))] = b
    n_list = n_nolist = n_fused = n_omitted = n_clean = 0
    lines = []
    for r in rows:
        f, ed = str(r.get('file')), str(r.get('edition'))
        b = idx.get((f, ed)) or {}
        toks = b.get('tokens')
        if not (isinstance(toks, list) and toks):
            n_nolist += 1
            continue
        n_list += 1
        s, a = int(f[:3]), int(f[3:6])
        exp = ref[str(s)][a - 1]
        heard = [str(t) for t in toks]
        fused, omitted = align(exp, heard)
        if fused:
            n_fused += 1
        if omitted:
            n_omitted += 1
        if not fused and not omitted:
            n_clean += 1
        lines.append('  %s [%s] ref %d heard %d diff %+d | fused %d %s | omitted %d %s' % (
            f, ed, len(exp), len(heard), len(heard) - len(exp), len(fused), fused[:2],
            len(omitted), omitted[:4]))
    print('fusioncheck: %d row(s) in the population; %d carry a token list, %d carry none (could-not-check, '
          'not a pass)' % (len(rows), n_list, n_nolist))
    for l in lines:
        print(l)
    print('  of the %d testable: %d show a fused pair, %d show expected words the read never heard, %d show '
          'neither' % (n_list, n_fused, n_omitted, n_clean))
    print('  the %d without a token list cannot be classified from the tree: their read must write the heard '
          'token list beside the count, or the next reader inherits the same could-not-check' % n_nolist)


if __name__ == '__main__':
    main()
