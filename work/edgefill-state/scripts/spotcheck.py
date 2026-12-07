#!/usr/bin/env python3
"""spotcheck.py - regrade one table's cleared rows with rule 151, from transcripts this lane reads itself.

Reads the delivered mp3 for every cleared row-edition of the given table, VAD off, and reports two things
separately: how many edge grades move between the token-by-token ladder and the run-based one, and how
many verdicts move. The verdict rule is the lane's own: clean when the count matches and both edges pass a
rung, cleared otherwise, with a tail miss that no window settles left unexamined (rule 149).

usage: spotcheck.py work/spans_043_part56.json
"""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, '/tmp/r64/tools')
sys.path.insert(0, '/tmp/vo')
import asrblock, cut_surah as CS
from ladder import rung
from rederive import best_run, toks
from faster_whisper import WhisperModel

def expected(surah, ayah):
    return CS.BASMALA if int(ayah) == 0 else CS.TEXT[str(int(surah))][int(ayah) - 1]

def main(tab):
    global OUTP
    OUTP = '/tmp/vo/spot_%s.json' % os.path.basename(tab).replace('spans_', '').replace('.json', '')
    d = json.load(open(tab))
    surah = int(d['surah'])
    rows = []
    for r in d['files']:
        for ed in ('128', '64'):
            b = (r.get('read_counts') or {}).get(ed) or {}
            if b.get('verdict') != 'cleared':
                continue
            ayah = int(r['file'].split('.')[0][3:])
            rows.append((r['file'], ed, ayah, b))
    done = set()
    if os.path.exists(OUTP):
        done = {(x['file'], x['edition']) for x in json.load(open(OUTP))}
        rows = [r for r in rows if (r[0], r[1]) not in done]
    print('cleared row-editions', len(rows), 'to read;', len(done), 'already done', flush=True)
    if not rows:
        return
    m = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=2)
    out = json.load(open(OUTP)) if os.path.exists(OUTP) else []
    for f, ed, ayah, b in rows:
        path = ('/tmp/out128/' if ed == '128' else '/tmp/r64/') + f
        exp = expected(surah, ayah)
        wav = tempfile.mktemp(suffix='.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '16000', wav, '-y'], capture_output=True)
        segs = list(m.transcribe(wav, language='ar', vad_filter=False, condition_on_previous_text=False)[0])
        os.unlink(wav)
        t = asrblock.norm(' '.join(s.text.strip() for s in segs).strip())
        # both ladders on the SAME transcript: the only difference is token-by-token vs joined run
        old_f, old_fn = rung(t[:1], exp[:1])
        old_l, old_ln = rung(t[-1:], exp[-1:])
        new_f, new_fn, cf = best_run(t, exp[0], 'start')
        new_l, new_ln, cl = best_run(t, exp[-1], 'end')
        diff = len(t) - len(exp)
        v_old = b.get('verdict')
        v_new = 'clean' if (diff == 0 and new_f and new_l) else 'cleared'
        out.append({'file': f, 'edition': ed, 'ayah': ayah, 'n': len(t), 'exp': len(exp), 'diff': diff,
                    'old': [old_fn, old_ln], 'new': [new_fn, new_ln], 'verdict_old': v_old, 'verdict_new': v_new,
                    'head': ' '.join(t[:3]), 'tail': ' '.join(t[-3:]), 'tokens': ' '.join(t)})
        print('%-14s %-3s diff %+d  %-16s %-16s -> %-16s %-16s  %s' % (f, ed, diff, old_fn, old_ln, new_fn, new_ln, v_new), flush=True)
        json.dump(out, open(OUTP, 'w'), ensure_ascii=False, indent=1)
    gm = sum(1 for x in out if x['old'] != x['new'])
    passmoves = [x for x in out if (x['old'][0] and not x['new'][0]) or (x['old'][1] and not x['new'][1])
                 or (not x['old'][0] and x['new'][0]) or (not x['old'][1] and x['new'][1])]
    print('edges crossing the pass line:', len(passmoves), [ (x['file'],x['edition'],x['old'],x['new']) for x in passmoves], flush=True)
    vm = sum(1 for x in out if x['verdict_old'] != x['verdict_new'])
    print('DONE rows %d | grade movements %d | verdict movements %d' % (len(out), gm, vm), flush=True)

if __name__ == '__main__':
    main(sys.argv[1])
