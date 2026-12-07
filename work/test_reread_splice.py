#!/usr/bin/env python3
"""Fixture for the read splice in work/reread_gaps.py.

Three cases, each a real loss or duplicate seen tonight in another lane, reproduced on a toy window:

  straddle_right  a word starts inside [a0-0.25, b0+0.25] and its midpoint falls past the right edge.
                  Deleted by a start test, not put back by a midpoint test: the 033-041 losses
                  (035 فأدق, 036 أراد, 039 وإنما, 041 هدار وكسته مكفرت محيط).
  straddle_left   a word starts before the window and its midpoint falls inside. Kept by the start
                  test and re-inserted by the midpoint test: the 074-079 duplicates (074 8 pairs,
                  076 7 pairs).
  empty_pass      the window heard nothing. Deleting first and inserting nothing removes every word
                  inside the window: the 002-004 losses (026 ميم, فأتبعوهم).

    python3 work/test_reread_splice.py --impl new     # the fixed predicate, all three pass
    python3 work/test_reread_splice.py --impl old     # the line as it stood, all three fail

Exit 0 only when every case behaves as required, so the fixture is a test and not a transcript.
"""
import argparse
import sys

sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/work')
from reread_gaps import _splice, _splice_old  # noqa: E402

A0, B0 = 10.0, 12.0          # the gap window; the tolerance band is 9.75 .. 12.25
W = lambda w, s, e: {'w': w, 's': s, 'e': e}  # noqa: E731


def cases():
    # a neighbour well outside the window, so a loss is not hidden by the list being empty
    far = W('بعيدا', 4.0, 4.5)
    yield ('straddle_right',
           [far, W('فأدق', 12.20, 12.60)],      # start 12.20 inside, midpoint 12.40 outside
           [W('ادق', 10.5, 10.9)],
           ['فأدق'], 1)
    yield ('straddle_left',
           [far, W('هدار', 9.60, 10.10)],       # start outside, midpoint 9.85 inside
           [W('هدار', 9.62, 10.12)],
           ['هدار'], 1)
    yield ('empty_pass',
           [far, W('ميم', 10.5, 11.0)],
           [],
           ['ميم'], 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--impl', choices=('new', 'old'), default='new')
    a = ap.parse_args()
    ok = True
    for name, words, got, must_keep, want_copies in cases():
        if a.impl == 'old':
            out = _splice_old(words, A0, B0, got)
        else:
            out, _applied = _splice(words, A0, B0, got)
        texts = [w['w'] for w in out]
        kept = all(t in texts for t in must_keep)
        copies = max((texts.count(t) for t in must_keep), default=0)
        good = kept and copies == want_copies
        ok = ok and good
        print('%-14s %-3s kept=%-5s copies=%d (want %d)  out=%s'
              % (name, 'PASS' if good else 'FAIL', kept, copies, want_copies, texts))
    print('%s: %d of %d case(s) behave as required'
          % (a.impl, sum(1 for _ in cases()) if ok else 0, sum(1 for _ in cases())))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
