"""Run wK's strict edge read over one surah directory: four numbers per file, no verdict.

    python3 tools/edgecheck.py --dir DIR --surah 91 --out edge_091.json

extra_head, extra_tail, missing_head, missing_tail, tail_gap and ratio are written per file.
The ratio is a diagnostic. flags() says what would be flagged; the reader decides.
"""
import argparse, glob, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asrblock, cut_surah as CS, strict_edge, readcheck


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True)
    ap.add_argument('--surah', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--model', default='small')
    a = ap.parse_args()
    asr = asrblock.ASR(a.model)
    rows = []
    files = sorted(glob.glob(os.path.join(a.dir, '%s*.mp3' % a.surah)))
    for p in files:
        ayah = int(os.path.basename(p)[3:6])
        ref = CS.BASMALA if ayah == 0 else CS.TEXT[str(int(a.surah))][ayah - 1]
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                    '-of', 'default=nw=1:nk=1', p],
                                   capture_output=True, text=True).stdout or 0)
        toks, _ = asr.block(p, 0.0, dur)
        heard = asrblock.norm(' '.join(toks))
        refn = asrblock.norm(' '.join(ref))
        if isinstance(heard, str): heard = heard.split()
        if isinstance(refn, str): refn = refn.split()
        try:
            lse = readcheck.last_speech(p)
        except Exception:
            lse = dur
        r = strict_edge.edge_read(heard, refn, tail_gap=max(0.0, (lse or dur) - dur))
        r['file'] = os.path.basename(p)
        r['flags'] = strict_edge.flags(r, first_of_muqatta=(ayah == 1 and CS.is_muq(ref)))
        rows.append(r)
        print(json.dumps(r, ensure_ascii=False), flush=True)
        json.dump(rows, open(a.out, 'w'), ensure_ascii=False, indent=1)
    print('files', len(rows), 'flagged', sum(1 for r in rows if r['flags']))


main()
