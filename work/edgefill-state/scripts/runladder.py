#!/usr/bin/env python3
"""runladder.py - the edge ladder applied to a joined run of heard tokens against one reference token.

A split turns one reference token into several heard tokens (اف من for افمن), so a token-by-token
application can never match and the row reads as below every rung however plainly it is the ayah's own
word. Here every contiguous run of heard tokens up to max_run is joined and graded against the single
reference token, longest run first, best rung wins.
"""
import sys
sys.path.insert(0, '/tmp/vo')
from ladder import rung, N

RUNGS = {1: 'exact', 2: 'light-normaliser', 3: 'skeleton', 4: 'containment', 5: 'edit-distance'}

def runrung(heard, exp, max_run=4, start_at=0):
    """Best (rank, rung_name, run_text, run_len, run_start) for the reference token exp."""
    toks = N(heard) if isinstance(heard, str) else ' '.join(N(heard)).split()
    if isinstance(heard, str): toks = N(heard).split()
    best = (None, 'below-threshold', None, 0, None)
    for i in range(start_at, len(toks)):
        for n in range(min(max_run, len(toks) - i), 0, -1):
            cand = ' '.join(toks[i:i + n])
            r, name = rung([cand], exp)
            if r is not None:
                if best[0] is None or r < best[0] or (r == best[0] and n > best[3]):
                    best = (r, name, cand, n, i)
                break  # longest run that grades at this start wins for this start
    return best

if __name__ == '__main__':
    print(runrung(sys.argv[1].split(), sys.argv[2]))
