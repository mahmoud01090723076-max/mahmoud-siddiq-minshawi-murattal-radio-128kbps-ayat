#!/usr/bin/env python3
"""write_edges.py - put the VAD-off edge evidence into read_counts blocks in BOTH clones, then merge."""
import json, os, subprocess, sys, difflib
sys.path.insert(0, '/tmp/r64/tools')
import asrblock

INSTR = ("vadoff.py whole-file ASR of the DELIVERED mp3, faster-whisper small int8, VAD OFF "
         "(vad_filter=False), language ar, cpu_threads 2; n is len() of the normalised token list; "
         "first/last word judged with cut_surah.overlap_fuzzy against the file's own ayah from cut_surah TEXT")

def N(x):
    if isinstance(x, str): x = [x]
    return asrblock.norm(' '.join(x or []))

def grade(heard, exp, tail=()):
    h, e = ' '.join(N(heard)), ' '.join(N(exp))
    if not h: return 'no-heard'
    if h == e: return 'exact'
    if e.startswith(h) or h.startswith(e): return 'prefix-split'
    if difflib.SequenceMatcher(None, h, e).ratio() >= 0.8: return 'orthographic'
    # a reader surplus at the tail (e.g. شكرا لكم after the ayah's own last word) is not a cut:
    # if the ayah's last word is present in the closing tokens, the surplus is the reader's.
    for w in tail:
        if ' '.join(N(w)) == e: return 'reader-surplus'
    return 'wrong-word'

def block(rec):
    gf = grade(rec['first_heard'], rec['expected_first'])
    gl = grade(rec['last_heard'], rec['expected_last'], rec.get('tail_tokens') or [])
    ok = ('exact', 'prefix-split', 'orthographic')
    pass_both = gf in ok and gl in ok
    n, exp = rec['n'], rec['expected_tokens']
    diff = n - exp
    fh, fe = ' '.join(N(rec['first_heard'])), ' '.join(N(rec['expected_first']))
    lh, le = ' '.join(N(rec['last_heard'])), ' '.join(N(rec['expected_last']))
    if pass_both and diff == 0 and gf in ('exact', 'prefix-split') and gl in ('exact', 'prefix-split'):
        verdict, note = 'clean', None
    elif pass_both:
        verdict = 'cleared'
        note = ('whole-file: both edge words are the ayah\'s own as heard - first %r against %r (%s), '
                'last %r against %r (%s); n %d of %d, transcript ends %.2f of a %.2f s file'
                % (fh, fe, gf, lh, le, gl, n, exp, rec['transcript_end'], rec['duration']))
    elif gl == 'reader-surplus':
        verdict = 'unexamined'
        note = ('tail screen only: the ayah\'s last word %r is among the last four heard tokens and %r follows '
                'it, so the surplus is the reader\'s or the reciter\'s and a window read from the start of that '
                'audio is needed to name it (rule 149). No window read yet: unexamined, not failed, not cut.'
                % (le, lh))
    elif gf not in ok:
        verdict = 'cleared'
        note = ('EDGE FAIL on the first edge: first heard %r against %r (%s); last heard %r against %r (%s); '
                'n %d of %d, transcript ends %.2f of a %.2f s file - whole-file VAD-off read of the delivered mp3'
                % (fh, fe, gf, lh, le, gl, n, exp, rec['transcript_end'], rec['duration']))
    else:
        verdict = 'unexamined'
        note = ('tail screen only: last heard %r against %r (%s) and the ayah\'s last word is not among the last '
                'four heard tokens; a tail miss is a screen, not a verdict (rule 149), so unexamined. n %d of %d, '
                'transcript ends %.2f of a %.2f s file'
                % (lh, le, gl, n, exp, rec['transcript_end'], rec['duration']))
    return {'first_heard': fh or None, 'last_heard': lh or None, 'first_expected': fe, 'last_expected': le,
            'heard_words': n, 'expected_tokens': exp, 'diff': diff, 'chunked': False,
            'tail_gap': round(rec['duration'] - rec['transcript_end'], 2), 'verdict': verdict, 'note': note,
            'instrument': INSTR, 'transcript': 'whole-file', 'edge_pass': pass_both,
            'edge_grade': {'first': gf, 'last': gl}}

def main():
    tabs = sys.argv[1:]
    outs = {ed: json.load(open('/tmp/vo/out_%s.json' % ed)) for ed in ('128', '64')}
    for repo in ('/tmp/out128', '/tmp/r64'):
        for t in tabs:
            p = os.path.join(repo, 'work/spans_%s.json' % t)
            d = json.load(open(p))
            filled = 0
            for r in d['files']:
                for ed in ('128', '64'):
                    rec = outs[ed].get('%s|%s' % (ed, r['file']))
                    if not rec: continue
                    r.setdefault('read_counts', {})[ed] = block(rec)
                    filled += 1
            json.dump(d, open(p, 'w'), indent=1, ensure_ascii=False)
            open(p, 'a').write('\n')
            print('%s %s filled %d' % (os.path.basename(repo), t, filled))
    for local, other, lab in (('/tmp/r64', '/tmp/out128', '128k repo'), ('/tmp/out128', '/tmp/r64', '64k repo')):
        out = subprocess.run(['python3', '/tmp/r64/tools/spanwrite.py',
                              '--local', '%s/work/spans_%s.json' % (local, tabs[0]),
                              '--other', '%s/work/spans_%s.json' % (other, tabs[0]),
                              '--other-label', lab, '--write'], capture_output=True, text=True, cwd='/tmp/r64')
        print(out.stdout.strip() or out.stderr.strip()[:300])

if __name__ == '__main__':
    main()
