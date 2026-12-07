"""Close the edge audit's different-word rows: word-timestamped read of the whole file, then a window
over the passage the timestamps point at, then a decision.

Per-token durations first: a single token with a span over 3 s is a collapse, and the window goes there
rather than over the whole ayah (wE's tell, 002113 and 002101).

Decision, written into each record:
  cut_defect      the windowed read does not carry the ayah's last token and the speech stops well
                  before the file ends
  read_collapse   the window carries the ayah's tail, so the whole-file read collapsed
  disagree        the duration screen and the audio point different ways; printed, not decided
"""
import json, os, subprocess, sys, tempfile, time

REPO = sys.argv[1] if len(sys.argv) > 1 else '/home/sandbox/repo128'
OUT = '/home/sandbox/work/edge99_reads.jsonl'
sys.path.insert(0, '/home/sandbox/pipe/tools')
sys.path.insert(0, '/home/sandbox')
from asrblock import norm
from pinned_asr import PinnedASR

tt = json.load(open(os.path.join(REPO, 'tools', 'text_tokens.json')))
audit = json.load(open(os.path.join(REPO, 'work', 'edge_audit.json')))
screen = json.load(open(os.path.join(REPO, 'work', 'duration_screen.json')))
short_files = {r['file'] for r in screen['short_rows']}
short_files |= set(screen.get('part_flagged_short') or [])

targets = audit['rows_different_word_real']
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


def read(mp3, t0=None, t1=None):
    w = tempfile.mktemp(suffix='.wav')
    cmd = ['ffmpeg', '-v', 'error', '-i', mp3]
    if t0 is not None:
        cmd += ['-ss', str(t0)]
    if t1 is not None:
        cmd += ['-to', str(t1)]
    subprocess.run(cmd + ['-ac', '1', '-ar', '16000', w, '-y'], capture_output=True)
    segs, info = asr.m.transcribe(w, language='ar', vad_filter=False, word_timestamps=True)
    words = [{'w': wd.word, 's': round(wd.start, 2), 'e': round(wd.end, 2)}
             for s in segs for wd in (s.words or [])]
    try:
        os.unlink(w)
    except OSError:
        pass
    return words


for r in targets:
    f, ed = r['file'], r['edition']
    if (f, ed) in done:
        continue
    mp3 = os.path.join(REPO, f)
    if not os.path.exists(mp3):
        continue
    t0 = time.time()
    fd = dur(mp3)
    toks = tt[str(r['surah'])][r['ayah'] - 1]
    exp_last, exp_first = norm(toks[-1])[-1], norm(toks[0])[0]
    whole = read(mp3)
    wt = norm(' '.join(w['w'] for w in whole))
    spans = [(round(w['e'] - w['s'], 2), w['w'], w['s'], w['e']) for w in whole]
    longest = max(spans, default=None)
    # window: the long-token passage when there is one, otherwise the last 45% of the file
    if longest and longest[0] > 3.0:
        w0 = max(0.0, longest[2] - 1.0); w1 = min(fd, longest[3] + 1.5); why = 'token span %.2fs at %s' % (longest[0], longest[1])
    else:
        w0 = round(fd * 0.55, 2); w1 = fd; why = 'last 45% of the file, no long token span'
    win = read(mp3, round(w0, 2), None if w1 >= fd - 0.01 else round(w1, 2))
    wwin = norm(' '.join(w['w'] for w in win))
    last_end = max([w['e'] for w in whole], default=0.0)
    rec = {
        'table': r['table'], 'file': f, 'edition': ed, 'surah': r['surah'], 'ayah': r['ayah'],
        'verdict_in_tree': r['verdict'], 'expected_last': exp_last, 'expected_first': exp_first,
        'stored_last_heard': r['last_heard'],
        'file_dur': round(fd, 2), 'speech_end': last_end, 'tail_gap': round(fd - last_end, 2),
        'whole_n': len(wt), 'whole_last': wt[-1] if wt else None, 'whole_tail': ' '.join(wt[-6:]),
        'longest_token': None if not longest else {'span': longest[0], 'w': longest[1], 's': longest[2], 'e': longest[3]},
        'window': [round(w0, 2), round(w1, 2)], 'window_why': why, 'window_n': len(wwin),
        'window_tail': ' '.join(wwin[-8:]), 'window_has_last': bool(wwin) and wwin[-1] == exp_last,
        'last_token_anywhere_in_window': exp_last in wwin,
        'duration_screen_short': f in short_files,
        'secs': round(time.time() - t0, 1),
        'instrument': ('wF edge99 reader: faster-whisper small int8, word_timestamps on, vad_filter off, '
                       'whole file then a window at the longest token span or the last 45%; ctranslate2 '
                       'cpu_threads=4 PINNED'),
    }
    import re as _re, difflib as _dl
    strip = lambda s: _re.sub('[اوىه]$', '', s or '')
    if rec['whole_last'] == exp_last:
        rec['decision'] = 'edges_ok'
    elif strip(rec['whole_last']) == strip(exp_last):
        rec['decision'] = 'imlai_ok'
    elif rec['window_has_last'] or rec['last_token_anywhere_in_window']:
        rec['decision'] = 'read_collapse'
    elif _dl.SequenceMatcher(None, rec['whole_last'] or '', exp_last).ratio() >= 0.7:
        rec['decision'] = 'spelling_ok'
    elif rec['tail_gap'] > 2.0 or rec['duration_screen_short']:
        rec['decision'] = 'cut_defect'
    else:
        rec['decision'] = 'disagree'
    out.write(json.dumps(rec, ensure_ascii=False) + '\n'); out.flush()
    print('%-22s %s [%s] whole_last=%-12s exp=%-12s win_has=%s gap=%.2f dur_short=%s -> %s %.1fs'
          % (r['table'], f, ed, str(rec['whole_last']), str(exp_last), rec['window_has_last'],
             rec['tail_gap'], rec['duration_screen_short'], rec['decision'], rec['secs']), flush=True)
out.close()
