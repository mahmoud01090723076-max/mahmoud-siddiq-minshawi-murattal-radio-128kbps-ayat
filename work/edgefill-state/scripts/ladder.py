#!/usr/bin/env python3
"""ladder.py - wL's edge ladder: exact, light normaliser, skeleton, containment, edit distance."""
import difflib, sys
sys.path.insert(0, '/tmp/r64/tools')
import asrblock

def N(x):
    if isinstance(x, str): x = [x]
    return asrblock.norm(' '.join(x or []))

def _light(w):
    w = ' '.join(N(w)).replace(' ', '')
    if w.startswith('ال') and len(w) > 3: w = w[2:]
    return w.replace('ض', 'ظ')

def _skel(w):
    return ''.join(c for c in _light(w) if c not in 'اويى')

def rung(heard, exp):
    h, e = ' '.join(N(heard)), ' '.join(N(exp))
    if not h or not e: return None, 'no-heard'
    if h == e: return 1, 'exact'
    if _light(h) == _light(e): return 2, 'light-normaliser'
    if _skel(h) == _skel(e): return 3, 'skeleton'
    lh, le = _light(h), _light(e)
    if le.startswith(lh) or lh.startswith(le) or le.endswith(lh) or lh.endswith(le):
        return 4, 'containment'
    if difflib.SequenceMatcher(None, lh, le).ratio() >= 0.8: return 5, 'edit-distance'
    return None, 'below-threshold'
