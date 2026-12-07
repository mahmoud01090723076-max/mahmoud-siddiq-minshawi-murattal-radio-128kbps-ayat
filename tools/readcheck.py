"""Read a delivered file whole, and refuse to call it clean when the transcript stopped early.

wD's 007092 spanned 321.555-341.220 and held a repeated block at 332.00-340.29, but the
transcription stopped at "فيها" and never covered the repeat: the file read clean while holding
audio that did not belong to it. A read that under-reports is not a read. So: transcribe the
file, and if the last transcribed word ends more than 1.5 s before the file ends, re-read in
overlapping chunks until a chunk's last word reaches the end. The verdict is the chunked one.
"""
import argparse, json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asrblock, segblocks

TAIL_TOL = 1.5
WIN = 30.0
OVERLAP = 5.0

def duration(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', path], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)

def transcribe(model, path, t0=0.0, t1=None):
    """Return (tokens, last_word_end_seconds_absolute, raw_text)."""
    wav = tempfile.mktemp(suffix='.wav')
    dur = (t1 - t0) if t1 is not None else duration(path)
    subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t0:.3f}', '-i', path,
                    '-t', f'{max(0.2, dur):.3f}', '-ac', '1', '-ar', '16000', wav, '-y'],
                   capture_output=True)
    try:
        segs, _ = model.transcribe(wav, language='ar', vad_filter=False)
        segs = list(segs)
        txt = ' '.join(s.text.strip() for s in segs).strip()
        last = max([s.end for s in segs], default=0.0)
        return asrblock.norm(txt), t0 + last, txt
    finally:
        try: os.unlink(wav)
        except OSError: pass

def last_speech(path):
    """End of the last audio above the speech threshold. Every file ends in up to 1.7 s of
    trailing silence because cuts land on pause midpoints, so the read must be judged against
    the last speech, not the file's duration."""
    db = segblocks.env(path, 0.0, duration(path))
    idx = [i for i, v in enumerate(db) if v >= -45.0]
    return (idx[-1] + 1) * 0.01 if idx else 0.0

WIN_SHORT = 5.0
OVERLAP_SHORT = 1.0

def transcribe_windowed(model, path, t0=0.0, t1=None, win=WIN_SHORT, ov=OVERLAP_SHORT):
    """Read in short windows with overlap and merge the tokens.

    A whole-file decode collapses on some files: it emits a handful of words and stops, silently.
    029029 read 9 of 23 words whole-file and 22 of 23 windowed; 029039 read 3 of 13 whole-file and
    13 of 13 windowed; a 22 s file collapsed entirely. No window sees more than `win` seconds, so
    no window can collapse that way. Overlap is merged by dropping the longest run of tokens at
    the head of the new window that repeats the tail of what is already held."""
    dur = (t1 - t0) if t1 is not None else duration(path)
    toks, txts, last_end, t = [], [], t0, t0
    end = t0 + dur
    while t < end - 0.05:
        e = min(end, t + win)
        tk, le, raw = transcribe(model, path, t, e)
        if tk:
            if toks and ov > 0:
                k = 0
                for L in range(min(len(tk), len(toks), 12), 0, -1):
                    if toks[-L:] == tk[:L]:
                        k = L
                        break
                tk = tk[k:]
            toks += tk
            txts.append(raw)
            last_end = le
        t = e - ov if e < end else end
    return toks, last_end, ' '.join(txts)

def read_file(model, path, tol=None, windowed=True, expected=None, over=5):
    """Whole-file decode first as the fast pass, then a windowed read as a matter of course.

    The counted transcript is the windowed one. A whole-file decode can collapse silently on a
    short file (029029: 9 of 23 words; 029039: 3 of 13; a 22 s file: nothing), so a short whole-file
    read is no longer a finding to investigate but the expected case the windowed read settles. The
    whole-file number is kept beside it so the collapse stays visible."""
    dur = duration(path)
    ls = last_speech(path)
    toks, last_end, txt = transcribe(model, path)
    out = {'file': os.path.basename(path), 'dur': round(dur, 3), 'last_speech': round(ls, 3),
           'first_pass_words': len(toks), 'windowed': bool(windowed),
           'chunked': False, 'chunks': 0, 'tokens': toks, 'text': txt[:300],
           'last_word_end': round(last_end, 3), 'tail_gap': round(ls - last_end, 3)}
    if windowed:
        wtoks, wend, wtxt = transcribe_windowed(model, path)
        out['windowed_words'] = len(wtoks)
        out['windowed_added'] = len(wtoks) - len(toks)
        toks, last_end, txt = wtoks, wend, wtxt
        out.update({'tokens': toks, 'text': txt[:300], 'last_word_end': round(last_end, 3),
                    'tail_gap': round(ls - last_end, 3)})
    t = tol if tol is not None else TAIL_TOL
    # two-sided: a transcript that stops short and one that runs past the audio are both unread.
    # 022054 read 39 tokens against 21 expected with last_word_end 51.0 s on 30.27 s of audio and
    # a tail_gap of -21.87 s, and the one-sided test called it covered.
    out['tail_abs'] = round(abs(ls - last_end), 3)
    if abs(ls - last_end) <= t and (expected is None or len(toks) - expected <= over):
        return out
    out['trip'] = ('count' if expected is not None and len(toks) - expected > over else 'tail')
    # still short after the windowed read: read again in wider overlapping windows to the end
    out['chunked'] = True
    chunk_toks, t0 = [], 0.0
    while t0 < dur - 0.05:
        t1 = min(dur, t0 + WIN)
        ct, ce, _ = transcribe(model, path, t0, t1)
        chunk_toks += ct
        out['chunks'] += 1
        if abs(ce - ls) <= t:
            break
        t0 = max(t1 - OVERLAP, t0 + 1.0)
    out['chunked_tokens'] = chunk_toks
    out['verdict_changed'] = chunk_toks != toks
    out['covered_to'] = round(ce, 3)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--file', action='append', default=[])
    ap.add_argument('--dir')
    ap.add_argument('--model', default='small')
    ap.add_argument('--out')
    ap.add_argument('--expect', type=int, default=None,
                    help='canonical token count for this ayah: more than +5 over it is unread')
    ap.add_argument('--tail-tol', type=float, default=None,
                    help='force the chunking path: treat any transcript that stops this far before '
                         'the end as early, for testing the reader itself')
    a = ap.parse_args()
    paths = list(a.file)
    if a.dir:
        for n in sorted(os.listdir(a.dir)):
            if n.lower().endswith(('.mp3', '.m4a', '.wav', '.flac')):
                paths.append(os.path.join(a.dir, n))
    if not paths:
        print('nothing to read'); return 2
    import asrblock as AB
    model = AB.ASR(a.model).m
    rows = [read_file(model, p, a.tail_tol, expected=a.expect) for p in paths]
    bad = [r for r in rows if r['chunked']]
    changed = [r for r in rows if r.get('verdict_changed')]
    print(f'read {len(rows)} file(s); {len(bad)} needed chunking, {len(changed)} changed verdict when chunked')
    for r in bad[:10]:
        print(f"  {r['file']} dur {r['dur']} first pass stopped at {r['last_word_end']} "
              f"({r['tail_gap']} s short), {r['chunks']} chunk(s), covered to {r.get('covered_to')}")
    if a.out:
        json.dump(rows, open(a.out, 'w'), ensure_ascii=False, indent=1)
    return 0

if __name__ == '__main__':
    sys.exit(main())
