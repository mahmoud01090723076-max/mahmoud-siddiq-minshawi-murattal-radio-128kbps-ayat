#!/usr/bin/env python3
"""vadoff.py - test the DELIVERED mp3, not the read layer.

Reads each delivered file whole with vad_filter=False and answers one question:
does the audio contain the ayah's first word, and its last word.

usage: vadoff.py <shard.json> <out.json> [cpu_threads]
shard.json = [{"file":..., "edition":..., "surah":..., "ayah":..., "path":..., "vad_on_last":[...], "vad_on_first":[...]}]
"""
import sys, json, os, subprocess, time, hashlib
sys.path.insert(0, '/tmp/r128/tools')
import cut_surah as CS, asrblock
from faster_whisper import WhisperModel

INSTR = ("vadoff.py whole-file ASR of the DELIVERED mp3, faster-whisper small int8, cpu_threads per worker, "
         "VAD OFF (vad_filter=False) so nothing is deleted before the recogniser sees it, language ar; "
         "count is len() of the normalised token list of the full transcript; first/last word judged with "
         "cut_surah.overlap_fuzzy against the file's own ayah from cut_surah TEXT (BASMALA for ayah 000)")

def expected(surah, ayah):
    return CS.BASMALA if int(ayah) == 0 else CS.TEXT[str(int(surah))][int(ayah)-1]

def main():
    shard, out = sys.argv[1], sys.argv[2]
    thr = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    items = json.load(open(shard))
    res = json.load(open(out)) if os.path.exists(out) else {}
    todo = [it for it in items if '%s|%s' % (it['edition'], it['file']) not in res]
    print('shard', os.path.basename(shard), 'todo', len(todo), 'of', len(items), flush=True)
    if not todo:
        return
    m = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=thr)
    for it in todo:
        p = it['path']
        d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                 capture_output=True, text=True).stdout.strip())
        t0 = time.time()
        segs, _ = m.transcribe(p, language='ar', vad_filter=False)
        segs = list(segs)
        el = round(time.time() - t0, 2)
        toks = asrblock.norm(' '.join(s.text.strip() for s in segs).strip())
        exp = expected(it['surah'], it['ayah'])
        first_ok = bool(toks) and CS.overlap_fuzzy(toks[:1], exp[:1]) > 0
        last_ok = bool(toks) and CS.overlap_fuzzy(toks[-1:], exp[-1:]) > 0
        res['%s|%s' % (it['edition'], it['file'])] = {
            'file': it['file'], 'edition': it['edition'], 'surah': it['surah'], 'ayah': it['ayah'],
            'duration': round(d, 2), 'transcript_end': round(max((s.end for s in segs), default=0.0), 2),
            'n': len(toks), 'expected_tokens': len(exp),
            'first_heard': toks[:1], 'last_heard': toks[-1:], 'tail_tokens': toks[-4:],
            'expected_first': exp[:1], 'expected_last': exp[-1:],
            'first_ok': first_ok, 'last_ok': last_ok,
            'cover': round(CS.overlap_fuzzy(toks, exp) / max(len(exp), 1), 3),
            'vad_on_first': it.get('vad_on_first'), 'vad_on_last': it.get('vad_on_last'),
            'heard_text': ' '.join(toks), 'read_secs': el, 'instrument': INSTR}
        json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
    print('done', len(res), flush=True)

if __name__ == '__main__':
    main()
