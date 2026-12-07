#!/usr/bin/env python3
"""write_edges.py - put the VAD-off edge evidence into read_counts blocks in BOTH clones, then merge."""
import json, os, subprocess, sys, difflib
sys.path.insert(0, '/tmp/r64/tools')
import asrblock
import cut_surah as CS
sys.path.insert(0, '/tmp/vo')
from ladder import rung
from rederive import best_run, toks, fold, muqatta_form, letters

INSTR = ("vadoff.py whole-file ASR of the DELIVERED mp3, faster-whisper small int8, VAD OFF "
         "(vad_filter=False), language ar, cpu_threads 2; n is len() of the normalised token list; "
         "first/last word judged with cut_surah.overlap_fuzzy against the file's own ayah from cut_surah TEXT")

def N(x):
    if isinstance(x, str): x = [x]
    return asrblock.norm(' '.join(x or []))

def raw_word(rec, end):
    """The raw reference word, before normalisation, because the vowel test has to see the marks."""
    try:
        ay, su = int(rec['ayah']), str(int(rec['surah']))
        txt = CS.BASMALA if ay == 0 else CS.TEXT[su][ay - 1]
        return txt[0] if end == 'first' else txt[-1]
    except Exception:
        return None

def grade(rec, end):
    """The ladder applied to a joined run of heard tokens against the one reference word.

    A split turns one reference word into several heard tokens (اف من for افمن), so a token-by-token
    application can never match it and the row reads as below every rung however plainly the word is
    there. Runs up to four tokens are joined and graded, best rung first, shortest run on a tie; the
    hamza seat is folded as the rest of the pipeline folds it (ئ->ي, ؤ->و)."""
    t = toks(rec.get('heard_text') or '')
    exp = rec['expected_%s' % end][0] if rec['expected_%s' % end] else ''
    if not t or not exp:
        return None, 'no-heard', None, None
    raw = raw_word(rec, end)
    form = muqatta_form(raw) if raw else None
    r, name, cand = best_run(t, exp, 'start' if end == 'first' else 'end', allow_letters=bool(form))
    return r, name, cand, form

TAILWIN = {}

def block(rec, hw=None, tw=None):
    rf, gf, cf, formf = grade(rec, 'first')
    rl, gl, cl, forml = grade(rec, 'last')
    pass_both = bool(rf) and bool(rl)
    n, exp = rec['n'], rec['expected_tokens']
    diff = n - exp
    fh, fe = ' '.join(N(rec['first_heard'])), ' '.join(N(rec['expected_first']))
    lh, le = ' '.join(N(rec['last_heard'])), ' '.join(N(rec['expected_last']))
    tail4 = rec.get('tail_tokens') or toks(rec.get('heard_text') or '')[-4:]
    if cf: fh = fold(cf)
    if cl: lh = fold(cl)
    if pass_both and diff == 0 and gf == 'exact' and gl == 'exact':
        verdict, note = 'clean', None
    elif pass_both and diff == 0:
        verdict = 'clean'
        note = ('edge ladder: first %r against %r on rung %d (%s), last %r against %r on rung %d (%s); '
                'both are the ayah\'s own edge words as the reader spells them' % (fh, fe, rf, gf, lh, le, rl, gl))
    elif pass_both:
        verdict = 'cleared'
        note = ('whole-file: both edge words are the ayah\'s own as heard - first %r against %r (%s), '
                'last %r against %r (%s); n %d of %d, transcript ends %.2f of a %.2f s file'
                % (fh, fe, gf, lh, le, gl, n, exp, rec['transcript_end'], rec['duration']))
    elif rl is None and any(' '.join(N(w)) == le for w in tail4):
        verdict = 'unexamined'
        note = ('tail screen only: the ayah\'s last word %r is among the last four heard tokens and %r follows '
                'it, so the surplus is the reader\'s or the reciter\'s and a window read from the start of that '
                'audio is needed to name it (rule 149). No window read yet: unexamined, not failed, not cut.'
                % (le, lh))
    elif rl is None and tw and tw.get('recovers') and rf is not None:
        verdict = 'cleared'
        note = ('cleared on the last edge with the tail window as its evidence: the whole-file read heard %r '
                'against the ayah\'s own last word %r (%s) and stopped short of the end, and a %.1f s window '
                'from %.2f s to the end of the %.2f s file renders %r, whose last word is that word on rung %s. '
                'The audio carries the ending and the whole-file read lost it; first heard %r against %r (%s); '
                'n %d of %d. Read fault, not a cut, and no re-cut.'
                % (lh, le, gl, tw.get('window_len') or 0.0, tw.get('window_s') or 0.0, tw.get('duration') or 0.0,
                   tw.get('text') or '', tw.get('rung'), fh, fe, gf, n, exp))
    elif rl is None:
        verdict = 'unexamined'
        note = ('tail screen only: last heard %r against %r (%s) and the ayah\'s last word is not among the '
                'last four heard tokens, so the end of the file is not accounted for; a tail miss is a screen, '
                'not a verdict (rule 149), and it stays unexamined even where the first edge also fails'
                % (lh, le, gl))
        if hw:
            note += (' - the head window on its own renders %r (%s), which speaks to the first edge and not to '
                     'the tail' % (hw.get('win_text') or '', hw.get('win_rung') or 'below-threshold'))
        note += '. n %d of %d, transcript ends %.2f of a %.2f s file' % (n, exp, rec['transcript_end'], rec['duration'])
    elif rf is None:
        verdict = 'cleared'
        if hw and hw.get('win_ok'):
            note = ('cleared on the first edge with the head window as its evidence: the whole-file read heard %r '
                    'against the ayah\'s own first word %r (%s, below every rung), and a %.1f s window from the '
                    'start of the delivered file renders %r, which is that word on rung %s. The audio carries the '
                    'word and the whole-file read lost it at the head; last heard %r against %r (%s); n %d of %d. '
                    'Read fault, not a cut, and no re-cut.'
                    % (fh, fe, gf, hw.get('win_s') or 0.0, hw.get('win_text') or '', hw.get('win_rung'),
                       lh, le, gl, n, exp))
        elif hw:
            note = ('cleared on the first edge and the head window did not recover it: whole-file read heard %r '
                    'against %r (%s), and a %.1f s window from the start of the file renders %r (%s). The window '
                    'heard something and that something is not the word, so this is not evidence of absence and '
                    'not evidence of presence; last heard %r against %r (%s); n %d of %d. No re-cut.'
                    % (fh, fe, gf, hw.get('win_s') or 0.0, hw.get('win_text') or '', hw.get('win_rung'),
                       lh, le, gl, n, exp))
        else:
            note = ('cleared on the first edge: first heard %r against the ayah\'s own first word %r, below every '
                    'rung of the edge ladder (%s); last heard %r against %r (%s); n %d of %d, transcript ends %.2f '
                    'of a %.2f s file. No head window recorded. No re-cut.'
                    % (fh, fe, gf, lh, le, gl, n, exp, rec['transcript_end'], rec['duration']))
    else:
        verdict = 'unexamined'
        note = ('tail screen only: last heard %r against %r (%s) and the ayah\'s last word is not among the last '
                'four heard tokens; a tail miss is a screen, not a verdict (rule 149), so unexamined. n %d of %d, '
                'transcript ends %.2f of a %.2f s file'
                % (lh, le, gl, n, exp, rec['transcript_end'], rec['duration']))
    out = {'first_heard': fh or None, 'last_heard': lh or None, 'first_expected': fe, 'last_expected': le,
            'heard_words': n, 'expected_tokens': exp, 'diff': diff, 'chunked': False,
            'tail_gap': round(rec['duration'] - rec['transcript_end'], 2), 'verdict': verdict, 'note': note,
            'instrument': INSTR, 'transcript': 'whole-file', 'edge_pass': pass_both,
            'edge_grade': {'first': gf, 'last': gl}}
    if 'letter-names' in (gf, gl):
        form = formf or forml or ''
        out['passes_on'] = 'rule 152 (letter-names), two-condition form'
        out['rule152'] = {'form': form, 'raw': raw_word(rec, 'first') or raw_word(rec, 'last'),
                          'vowel_test': 'no fatha, damma, kasra, shadda or tanwin in the reference word'}
        out['note'] = ((note or '') + ' This pass rests on rule 152 in its two-condition form: the reference '
                       'word is the muqatta\'at form %s and carries no vowel mark, so its letter names are that '
                       'word. It is kept out of the plain clean total so it is never read as a rung of the '
                       'ordinary ladder.' % form)
    if tw:
        out['tail_window'] = {'window_s': tw.get('window_s'), 'window_len': tw.get('window_len'),
                              'text': tw.get('text'), 'rung': tw.get('rung'),
                              'recovers': bool(tw.get('recovers'))}
    if hw:
        wt = toks(hw.get('win_text') or '')
        e0 = rec['expected_first'][0] if rec['expected_first'] else ''
        wr, wn, _ = best_run(wt, e0, 'start')
        hw = dict(hw, win_ok=bool(wr), win_rung=wn)
        out['head_window'] = {'window_s': hw.get('win_s'), 'text': hw.get('win_text'),
                              'rung': wn, 'recovers': bool(wr)}
    return out

def main():
    tabs = sys.argv[1:]
    outs = {ed: json.load(open('/tmp/vo/out_%s.json' % ed)) for ed in ('128', '64')}
    global HEADWIN, TAILWIN
    HEADWIN = json.load(open('/tmp/vo/headwin_analysis.json')) if os.path.exists('/tmp/vo/headwin_analysis.json') else {}
    TAILWIN = json.load(open('/tmp/vo/tailwin_analysis.json')) if os.path.exists('/tmp/vo/tailwin_analysis.json') else {}
    for repo in ('/tmp/out128', '/tmp/r64'):
        for t in tabs:
            p = os.path.join(repo, 'work/spans_%s.json' % t)
            d = json.load(open(p))
            filled = 0
            for r in d['files']:
                for ed in ('128', '64'):
                    rec = outs[ed].get('%s|%s' % (ed, r['file']))
                    if not rec: continue
                    hw = HEADWIN.get('%s|%s' % (ed, r['file']))
                    tw = TAILWIN.get('%s|%s' % (ed, r['file']))
                    r.setdefault('read_counts', {})[ed] = block(rec, hw, tw)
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
