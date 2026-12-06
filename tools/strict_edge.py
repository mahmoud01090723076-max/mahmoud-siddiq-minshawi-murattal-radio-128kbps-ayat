"""Strict edge read: where do the heard letters sit against the ayah's own letters.

edge_read(heard_tokens, ref_tokens, tail_gap) -> dict with four separate numbers and no gate on one ratio:
  extra_head   heard letters before the first matching block (a neighbour's words or a garbled opening)
  extra_tail   heard letters after the last matching block (a neighbour's words or a swallowed ayah)
  missing_head reference letters before the first match that were never heard (clipped or garbled opening)
  missing_tail reference letters after the last match that were never heard (clipped closing)
  tail_gap     last speech end minus last transcribed word end, seconds (from readcheck.last_speech)
  ratio        joined-letter SequenceMatcher ratio, a DIAGNOSTIC only, not a gate

heard_tokens: asrblock.norm() output of the transcript. ref_tokens: text_tokens.json tokens for the ayah
(cut_surah.TEXT[str(surah)][ayah-1], or cut_surah.BASMALA for ayah 000).
Matching blocks of 2 letters or more are used so a lone shared letter does not anchor an edge.
Flag a file when extra_head>3, extra_tail>3, missing_head>3 (not for the first ayah of a muqatta surah,
whose letter name is not transcribed to the ref token), missing_tail>3, or tail_gap>1.5.
"""
import difflib

def edge_read(heard_tokens, ref_tokens, tail_gap=0.0, min_block=2):
    H = ''.join(heard_tokens); R = ''.join(ref_tokens)
    sm = difflib.SequenceMatcher(None, H, R, autojunk=False)
    mb = [b for b in sm.get_matching_blocks() if b.size >= min_block]
    if mb:
        extra_head = mb[0].a; extra_tail = len(H) - (mb[-1].a + mb[-1].size)
        missing_head = mb[0].b; missing_tail = len(R) - (mb[-1].b + mb[-1].size)
    else:
        extra_head = extra_tail = missing_head = missing_tail = 99
    return {'extra_head': extra_head, 'extra_tail': extra_tail,
            'missing_head': missing_head, 'missing_tail': missing_tail,
            'tail_gap': round(tail_gap, 3), 'ratio': round(sm.ratio(), 3)}

def flags(r, first_of_muqatta=False, tol=3, tail_tol=1.5):
    # 99 is the no-match sentinel, not a count: no matching block of two letters survived at all.
    # A muqatta'at opening is heard as letter names or noise, so the sentinel is expected there
    # and every such surah was reporting 99 three times over (019001, 020001, 026001).
    if first_of_muqatta and 99 in (r['extra_head'], r['extra_tail'], r['missing_head'], r['missing_tail']):
        return []
    out = []
    if r['extra_head'] > tol: out.append('extra_head %d' % r['extra_head'])
    if r['extra_tail'] > tol: out.append('extra_tail %d' % r['extra_tail'])
    if r['missing_head'] > tol and not first_of_muqatta: out.append('missing_head %d' % r['missing_head'])
    if r['missing_tail'] > tol: out.append('missing_tail %d' % r['missing_tail'])
    if r['tail_gap'] > tail_tol: out.append('tail_gap %.2f' % r['tail_gap'])
    return out
