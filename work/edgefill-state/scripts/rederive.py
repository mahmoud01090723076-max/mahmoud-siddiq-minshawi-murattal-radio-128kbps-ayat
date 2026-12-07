#!/usr/bin/env python3
"""rederive.py - whole-file edges regraded with the ladder applied to a joined run of heard tokens.

Two changes over ladder.rung applied token by token:
  1. every contiguous run of heard tokens up to RUN tokens is joined and graded against the single
     reference word, longest run first, best rung wins (a split cannot match token by token);
  2. the hamza seat is folded the way the rest of the pipeline folds it (ئ->ي, ؤ->و, from
     tools/spangate.py and tools/nonword.py), so a hamza written as a bare seat letter grades as the
     same letter and the skeleton then drops the glide.
"""
import json, sys
sys.path.insert(0, '/tmp/vo')
from ladder import rung, N, _light

def _same(a, b):
    return _light([a]) == _light([b])

RUN = 4
# A muqatta'at opening is read aloud as the names of its letters: حم is heard حاميم, يس is heard ياسين.
# The reference word is the letters, the audio is their names, and no rung of the ladder can see that.
LETTER_NAME = {'ا': 'الف', 'ح': 'حا', 'ر': 'را', 'س': 'سين', 'ص': 'صاد', 'ط': 'طا', 'ع': 'عين',
               'ق': 'قاف', 'ك': 'كاف', 'ل': 'لام', 'م': 'ميم', 'ن': 'نون', 'ه': 'ها', 'ي': 'يا'}

# The two-condition form of rule 152 (S2's correction, Mansour tree). A letter-set test alone clears
# أَلَّا, because stripping it leaves الا and every letter of it is a muqatta'at letter - the pass count
# moved without the audio moving, which is the tell. So a word qualifies only if its stripped letters are
# one of the muqatta'at forms AND it carries no vowel mark: a muqatta'at is written with madda, sukun or a
# dagger alef and never with fatha, damma, kasra, shadda or tanwin.
MUQATTA_FORMS = {'الم', 'المص', 'المر', 'الر', 'كهيعص', 'طه', 'طسم', 'طس', 'يس', 'ص', 'حم', 'عسق', 'ق', 'ن'}
VOWEL_MARKS = set('\u064b\u064c\u064d\u064e\u064f\u0650\u0651')

def muqatta_form(raw):
    """The muqatta'at form the raw reference word matches, or None. Both conditions or nothing."""
    if not raw:
        return None
    if any(c in VOWEL_MARKS for c in raw):
        return None
    stripped = ''.join(c for c in raw if not ('\u064b' <= c <= '\u065f' or c in '\u0670\u0640'))
    return stripped if stripped in MUQATTA_FORMS else None

def letters(exp):
    """The letter names of a muqatta'at word, joined; None if the word is not one."""
    e = ' '.join(N(exp)).replace(' ', '')
    if not e or len(e) > 5 or any(c not in LETTER_NAME for c in e):
        return None
    return ''.join(LETTER_NAME[c] for c in e)
SEAT = {'\u0626': '\u064A', '\u0624': '\u0648'}

def fold(tok):
    for a, b in SEAT.items():
        tok = tok.replace(a, b)
    return tok

def toks(s):
    return [fold(t) for t in N(s)]

def best_run(tokens, exp, anchored='start', allow_letters=False):
    exp = fold(' '.join(N(exp)))
    best = (None, 'below-threshold', None)
    idx = [0] if anchored == 'start' else range(len(tokens) - 1, -1, -1)
    for i in idx:
        for n in range(1, min(RUN, len(tokens) - i) + 1):
            if anchored == 'end' and i + n != len(tokens):
                continue
            cand = ' '.join(tokens[i:i + n])
            r, name = rung([cand], exp)
            if r is None and allow_letters:
                ln = letters(exp)
                if ln and _same(cand, ln):
                    r, name = 1, 'letter-names'
            if r is None:
                continue
            # best rung wins; on a tie the shortest run wins, so a single exact token is never
            # reported as a long run that merely contains it
            if best[0] is None or r < best[0]:
                best = (r, name, cand)
    return best

def main(part='039'):
    outs = {ed: json.load(open('/tmp/vo/out_%s.json' % ed)) for ed in ('128', '64')}
    moves = []
    for ed in ('128', '64'):
        for k, rec in outs[ed].items():
            if not rec['file'].startswith(part):
                continue
            t = toks(rec.get('heard_text') or '')
            if not t:
                continue
            for end in ('first', 'last'):
                old_r, old_n = rung(rec['%s_heard' % end], rec['expected_%s' % end])
                exp = rec['expected_%s' % end][0] if rec['expected_%s' % end] else ''
                new_r, new_n, cand = best_run(t, exp, 'start' if end == 'first' else 'end')
                if (old_r, old_n) != (new_r, new_n):
                    moves.append((rec['file'], ed, end, old_n, old_r, new_n, new_r, cand))
    print('rows regraded with a different rung:', len(moves))
    for m in moves:
        print('  %-14s %-3s %-5s %-18s(%s) -> %-18s(%s) %r' % (m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7]))
    return moves

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '039')
