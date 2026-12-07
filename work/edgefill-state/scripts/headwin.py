#!/usr/bin/env python3
"""headwin.py - the head window, applied to every row whose first edge is not exact.

A whole-file read can lose the ayah's opening word in the middle of a long transcript. This reads only
the first N seconds of the DELIVERED file, VAD off, and asks whether that word is there: 3.0 s first,
6.0 s only if the 3 s window returns nothing. Results merge into headwin_analysis.json keyed
"<edition>|<file>", so a table can be written with its windows already in place.

usage: headwin.py <table>        e.g. headwin.py 040
"""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, '/tmp/r64/tools')
sys.path.insert(0, '/tmp/vo')
import asrblock
from rederive import best_run, toks, muqatta_form
from faster_whisper import WhisperModel
from write_edges import raw_word

WIN = (3.0, 6.0)
OUT = '/tmp/vo/headwin_analysis.json'
INSTR = ("headwin.py: the first 3.0 s of the DELIVERED mp3 (6.0 s only if the 3 s window returns nothing), "
         "faster-whisper small int8, VAD OFF, language ar, condition_on_previous_text=False, cpu_threads 2; "
         "graded with rule 151 against the ayah's first word")

def read(m, path, secs):
    wav = tempfile.mktemp(suffix='.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-ss', '0', '-i', path, '-t', str(secs), '-ac', '1', '-ar', '16000',
                    wav, '-y'], capture_output=True)
    try:
        segs = list(m.transcribe(wav, language='ar', vad_filter=False, condition_on_previous_text=False)[0])
        return asrblock.norm(' '.join(s.text.strip() for s in segs).strip())
    finally:
        try: os.unlink(wav)
        except OSError: pass

def main(table):
    outs = {ed: json.load(open('/tmp/vo/out_%s.json' % ed)) for ed in ('128', '64')}
    paths = {}
    for ed in ('128', '64'):
        for it in json.load(open('/tmp/vo/phase_%s.json' % ed)):
            paths['%s|%s' % (ed, it['file'])] = it['path']
    res = json.load(open(OUT)) if os.path.exists(OUT) else {}
    todo = []
    for ed in ('128', '64'):
        for k, rec in outs[ed].items():
            if not rec['file'].startswith(table):
                continue
            t = toks(rec.get('heard_text') or '')
            exp = rec['expected_first'][0] if rec['expected_first'] else ''
            allow = bool(muqatta_form(raw_word(rec, 'first')))
            r, _, _ = best_run(t, exp, 'start', allow_letters=allow)
            if r is not None:   # the first edge already passes a rung: no window needed
                continue
            if k in res:
                continue
            todo.append((k, rec, exp))
    print('table', table, 'windows to read', len(todo), flush=True)
    if not todo:
        return
    m = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=2)
    for k, rec, exp in todo:
        p = paths[k]
        got, used = [], None
        for secs in WIN:
            got = read(m, p, secs)
            if got:
                used = secs
                break
        allow = bool(muqatta_form(raw_word(rec, 'first')))
        r, name, cand = best_run(got, exp, 'start', allow_letters=allow) if got else (None, 'nothing heard', None)
        res[k] = {'win_s': used, 'win_text': ' '.join(got), 'win_rung': name,
                  'win_ok': bool(r), 'expected_first': exp, 'instrument': INSTR}
        print('%-16s %-3s %-5s %-16s %r' % (rec['file'], rec['edition'], used, name, ' '.join(got)[:60]), flush=True)
        json.dump(res, open(OUT, 'w'), ensure_ascii=False, indent=1)
    print('done', len(res), flush=True)

if __name__ == '__main__':
    main(sys.argv[1])
