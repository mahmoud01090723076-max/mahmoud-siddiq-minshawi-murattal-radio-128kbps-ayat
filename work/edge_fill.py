"""Fill the edge words on the rows in wF's tables that store none, and grade them.

For each row-edition: whole-file read, first and last word heard after norm, against the ayah's canonical
first and last token. A failure is classed as:
  read_stopped_early  the transcript's last word ends well before the file does
  cut_wrong_edge      the file's speech runs to its end and still ends (or opens) on the wrong word
Writes work/edge_fill.jsonl, one record per row-edition.
"""
import json, os, subprocess, sys, tempfile, time

REPO = '/home/sandbox/repo128'
OUT = '/home/sandbox/work/edge_fill.jsonl'
sys.path.insert(0, '/home/sandbox/pipe/tools')
sys.path.insert(0, '/home/sandbox')
from asrblock import norm
from pinned_asr import PinnedASR

tt = json.load(open(os.path.join(REPO, 'tools', 'text_tokens.json')))
TARGETS = [('spans_023.json', f) for f in ('023007.mp3', '023014.mp3', '023021.mp3', '023023.mp3', '023027.mp3', '023044.mp3', '023047.mp3', '023051.mp3', '023055.mp3', '023081.mp3', '023086.mp3', '023092.mp3', '023101.mp3', '023104.mp3', '023105.mp3', '023110.mp3')]

asr = PinnedASR('small')
done = set()
if os.path.exists(OUT):
    for l in open(OUT):
        try:
            o = json.loads(l); done.add((o['file'], o['edition']))
        except Exception:
            pass
out = open(OUT, 'a')


def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                 '-of', 'csv=p=0', p], capture_output=True, text=True).stdout or 0)


for tbl, f in TARGETS:
    for ed in ('64',):
        if (f, ed) in done:
            continue
        mp3 = os.path.join(REPO, f)
        if not os.path.exists(mp3):
            continue
        t0 = time.time()
        fd = dur(mp3)
        w = tempfile.mktemp(suffix='.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-i', mp3, '-ac', '1', '-ar', '16000', w, '-y'], capture_output=True)
        segs, _ = asr.m.transcribe(w, language='ar', vad_filter=False, word_timestamps=True)
        words = [{'w': wd.word, 's': round(wd.start, 2), 'e': round(wd.end, 2)} for s in segs for wd in (s.words or [])]
        try:
            os.unlink(w)
        except OSError:
            pass
        toks = norm(' '.join(x['w'] for x in words))
        surah, ayah = int(f[:3]), int(f[3:6])
        ref = tt[str(surah)][ayah - 1]
        exp_first, exp_last = norm(ref[0])[0], norm(ref[-1])[-1]
        got_first = toks[0] if toks else None
        got_last = toks[-1] if toks else None
        last_end = max([x['e'] for x in words], default=0.0)
        gap = round(fd - last_end, 2)
        rec = {'table': tbl, 'file': f, 'edition': ed, 'surah': surah, 'ayah': ayah,
               'expected_first': exp_first, 'first_heard': got_first,
               'expected_last': exp_last, 'last_heard': got_last,
               'first_ok': got_first == exp_first, 'last_ok': got_last == exp_last,
               'file_dur': round(fd, 2), 'speech_end': last_end, 'tail_gap': gap,
               'n': len(toks), 'expected_n': len(ref), 'secs': round(time.time() - t0, 1),
               'instrument': ('wF edge fill: faster-whisper small int8, word_timestamps on, vad_filter off, '
                              'whole-file single pass; ctranslate2 cpu_threads=4 PINNED')}
        rec['pass'] = bool(rec['first_ok'] and rec['last_ok'])
        if not rec['pass']:
            rec['class'] = 'read_stopped_early' if gap > 2.0 else 'cut_wrong_edge'
        out.write(json.dumps(rec, ensure_ascii=False) + '\n'); out.flush()
        print('%-10s %s [%s] %s first %-12s/%-12s last %-12s/%-12s gap %.2f %s'
              % (tbl, f, ed, 'PASS' if rec['pass'] else 'FAIL', str(got_first), exp_first,
                 str(got_last), exp_last, gap, rec.get('class', '')), flush=True)
out.close()
