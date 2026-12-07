#!/usr/bin/env python3
"""tailwin.py - the tail window: does the end of the DELIVERED file carry the ayah's last word?

A whole-file read can stop early - 040061 at 64k transcribed the first half and then emitted one junk
token, with the audio present at full level to the end of the file. This reads the last stretch of the
file, VAD off, and asks whether the ayah's last word is there: 15 s first, 25 s only if the 15 s window
does not carry it. Results merge into tailwin_analysis.json keyed "<edition>|<file>".

usage: tailwin.py <table>        e.g. tailwin.py 040
"""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, '/tmp/r64/tools')
sys.path.insert(0, '/tmp/vo')
import asrblock
from rederive import best_run, toks, muqatta_form
from faster_whisper import WhisperModel
from write_edges import raw_word

WINS = (15.0, 25.0)
OUT = '/tmp/vo/tailwin_analysis.json'
INSTR = ("tailwin.py: the last 15.0 s of the DELIVERED mp3 (25.0 s only if the 15 s window does not carry the "
         "word), faster-whisper small int8, VAD OFF, language ar, condition_on_previous_text=False, "
         "cpu_threads 2; graded with rule 151 against the ayah's last word")

def read(m, path, t0, t1):
    wav = tempfile.mktemp(suffix='.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % t0, '-i', path, '-t', '%.3f' % (t1 - t0),
                    '-ac', '1', '-ar', '16000', wav, '-y'], capture_output=True)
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
            exp = rec['expected_last'][0] if rec['expected_last'] else ''
            allow = bool(muqatta_form(raw_word(rec, 'last')))
            r, _, _ = best_run(t, exp, 'end', allow_letters=allow)
            if r is not None or k in res:   # a tail window is for a miss, not for a passing rung
                continue
            todo.append((k, rec, exp))
    print('table', table, 'tail windows to read', len(todo), flush=True)
    if not todo:
        return
    m = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=2)
    for k, rec, exp in todo:
        p = paths[k]
        dur = rec['duration']
        got, used = [], None
        for w in WINS:
            t0 = max(0.0, dur - w)
            got = read(m, p, t0, dur)
            if got:
                allow = bool(muqatta_form(raw_word(rec, 'last')))
                r, name, cand = best_run(got, exp, 'end', allow_letters=allow)
                if r:
                    used = (t0, dur, w)
                    break
            else:
                r, name = None, 'nothing heard'
        res[k] = {'window_s': round(used[0], 2) if used else None, 'window_len': used[2] if used else None,
                  'text': ' '.join(got), 'rung': name, 'recovers': bool(used),
                  'expected_last': exp, 'duration': dur, 'instrument': INSTR}
        print('%-16s %-3s %-6s %-16s %r' % (rec['file'], rec['edition'], res[k]['window_s'], name,
                                            ' '.join(got)[-60:]), flush=True)
        json.dump(res, open(OUT, 'w'), ensure_ascii=False, indent=1)
    print('done', len(res), flush=True)

if __name__ == '__main__':
    main(sys.argv[1])
