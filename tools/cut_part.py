"""Cut one PART into per-ayah files, for the surah spans that part carries.

Unit of work is the part, not the surah: a part is ~28 minutes of master audio and fits
a 35-minute run with per-file verification. A surah is pushed only when every part
carrying it is done.

  python3 tools/cut_part.py --ref 11483208 --part-index 68 --out /work/p68 --editions 128:128k,64:64k
  python3 tools/cut_part.py --ref 11483208 --part-index 68 --surahs 108-114 --out /work/p68   # slice

Segments, in order: for the first surah in the part, its basmala only if the part starts
at that surah's ayah 1 (the basmala is then the part opening's basmala); for every later
surah, its basmala then its ayahs from 1; ayahs carried over from the previous part start
at the ayah the map gives. A surah's basmala file is cut in the part where the surah
starts and nowhere else. The part's opening isti'adha belongs to no file: leading blocks
are dropped up to the first block that matches the first segment.
"""
import json, os, sys, argparse, subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import segblocks, asrblock, joincut, fetchpart, cut_surah as CS

HERE = os.path.dirname(os.path.abspath(__file__))
MAP = json.load(open(os.path.join(HERE, 'map.json')))


def segments_for_part(p, only=None):
    segs = []
    for s in range(p['s1'], p['s2'] + 1):
        if only and not (only[0] <= s <= only[1]):
            continue
        lo = p['a1'] if s == p['s1'] else 1
        hi = p['a2'] if s == p['s2'] else len(CS.TEXT[str(s)])
        if lo == 1 and s not in (1, 9):
            segs.append((f'{s:03d}000', CS.BASMALA))
        for a in range(lo, hi + 1):
            segs.append((f'{s:03d}{a:03d}', CS.TEXT[str(s)][a - 1]))
    return segs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ref')
    ap.add_argument('--part')
    ap.add_argument('--part-index', type=int, required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--editions', default='128:128k,64:64k')
    ap.add_argument('--model', default='small')
    ap.add_argument('--t0', type=float)
    ap.add_argument('--t1', type=float)
    ap.add_argument('--surahs')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--tokens', help='ASR token cache: resumes a part, one JSON entry per block')
    a = ap.parse_args()

    p = MAP[a.part_index - 1]
    only = None
    if a.surahs:
        x = a.surahs.split('-')
        only = (int(x[0]), int(x[-1]))
    if not a.part:
        if not a.ref:
            ap.error('give --part PATH or --ref REFNO')
        a.part = fetchpart.fetch(a.ref)
        print('master', a.part)

    dur = float(subprocess.run(
        ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', a.part],
        capture_output=True, text=True).stdout)
    t0 = a.t0 if a.t0 is not None else 0.0
    t1 = a.t1 if a.t1 is not None else dur
    segs = segments_for_part(p, only)
    os.makedirs(a.out, exist_ok=True)
    blks, qr = segblocks.blocks(a.part, t0, t1)
    print(f'part {a.part_index} ref {p["ref"]} {t0:.1f}-{t1:.1f}s | {len(segs)} segments | {len(blks)} blocks')
    if len(blks) < len(segs):
        json.dump({'refused': 'blocks<segments', 'blocks': len(blks), 'segments': len(segs)},
                  open(os.path.join(a.out, 'refuse.json'), 'w'))
        print('REFUSE blocks<segments')
        return 2

    toks = json.load(open(a.tokens)) if a.tokens and os.path.exists(a.tokens) else []
    if toks:
        print(f'  resuming ASR from {len(toks)} of {len(blks)} cached blocks')
        if len(toks) > len(blks):
            toks = toks[:len(blks)]
    asr = asrblock.ASR(a.model) if len(toks) < len(blks) else None
    for n in range(len(toks), len(blks)):
        s, e = blks[n]
        t, _ = asr.block(a.part, s, e)
        toks.append(t)
        if a.tokens:
            json.dump(toks, open(a.tokens, 'w'), ensure_ascii=False)
        print(f'  block {n+1}/{len(blks)} {s:.2f}-{e:.2f} {" ".join(t)[:60]}')

    start = 0
    for i in range(len(blks)):
        if CS.overlap_fuzzy(toks[i], segs[0][1]) / max(len(segs[0][1]), 1) >= 0.5:
            start = i
            break
    else:
        json.dump({'refused': 'opening not found'}, open(os.path.join(a.out, 'refuse.json'), 'w'))
        print('REFUSE opening not found')
        return 2
    if start:
        print(f'  dropped {start} opening block(s) before {segs[0][0]}')
    prev_end = blks[start - 1][1] if start else t0
    blks = blks[start:]
    toks = toks[start:]

    segs_all = segments_for_part(p, None)
    tail_allowed = bool(only) and bool(segs) and bool(segs_all) and segs[-1][0] != segs_all[-1][0]
    r = CS.dp_assign(toks, segs, allow_tail=tail_allowed)
    if r is None:
        json.dump({'refused': 'no assignment'}, open(os.path.join(a.out, 'refuse.json'), 'w'))
        print('REFUSE no assignment')
        return 2
    groups, scores = r
    weak = []
    for i in range(len(segs)):
        isb = segs[i][0].endswith('000')
        thr = 0.5 if isb else CS.MIN_SCORE
        nb = groups[i][1] - groups[i][0] + 1
        if isb and nb > 2:
            weak.append((segs[i][0], 'basmala over %d blocks' % nb))
        if CS.is_muq(segs[i][1]):
            m, exp, got = CS.muq_report(toks[groups[i][0]:groups[i][1] + 1], segs[i][1])
            print("  muqatta'at %s: %d/%d letters matched, expected %s, heard %s over %d block(s)" % (
                segs[i][0], m, len(exp), ' '.join(exp), ' '.join(got), nb))
            if m < len(exp):
                weak.append((segs[i][0], 'muq letters %d/%d' % (m, len(exp))))
            continue
        if scores[i] < thr:
            weak.append((segs[i][0], round(scores[i], 3)))
    print('min score', round(min(scores), 3), 'weak', weak)
    if weak:
        json.dump({'refused': 'weak', 'weak': weak}, open(os.path.join(a.out, 'refuse.json'), 'w'), ensure_ascii=False)
        return 2

    # The first file starts at the measured pause after whatever was dropped (the part's
    # opening isti'adha and basmala), not at t0. Starting at t0 gave the first ayah of a
    # part the opening recitation as well: on part 35 that made 019063 22.8 s against a
    # delivered 11.2 s.
    if start:
        gap = (prev_end, blks[0][0])
        pr = joincut.pick(a.part, (gap[0] + gap[1]) / 2, gap=gap)
        bounds = [pr['mid'] if pr else t0]
    else:
        bounds = [t0]
    for i in range(len(groups) - 1):
        gap = (blks[groups[i][1]][1], blks[groups[i + 1][0]][0])
        pr = joincut.pick(a.part, (gap[0] + gap[1]) / 2, gap=gap)
        if not pr:
            print('REFUSE no quiet run at join', segs[i][0], segs[i + 1][0])
            return 2
        bounds.append(pr['mid'])
    if tail_allowed:
        # The slice's last ayah ends at the measured join to the next ayah in the map, even
        # when that ayah belongs to a surah outside the slice and even at the part's edge.
        last = groups[-1][1]
        if last + 1 < len(blks):
            gap = (blks[last][1], blks[last + 1][0])
            pr = joincut.pick(a.part, (gap[0] + gap[1]) / 2, gap=gap)
            bounds.append(pr['mid'] if pr else t1)
        else:
            bounds.append(t1)
    elif blks[-1][1] < t1 - 0.3:
        # A full part whose last block ends before the part does: cut in the trailing pause
        # rather than letting the last ayah carry the tail.
        gap = (blks[-1][1], t1)
        pr = joincut.pick(a.part, (gap[0] + gap[1]) / 2, gap=gap)
        bounds.append(pr['mid'] if pr else t1)
    else:
        bounds.append(t1)

    # Decode the master once and cut every ayah from that PCM wav. Cutting straight from
    # the mp3 decodes it from sample 0 for every file, so a file at minute 25 of a part
    # pays for 25 minutes of decode; from the wav, input seeking is sample-exact and fast.
    wav = os.path.join(a.out, 'master_44100.wav')
    if not a.dry and not os.path.exists(wav):
        subprocess.run(['ffmpeg', '-v', 'error', '-i', a.part, '-ar', '44100', '-ac', '2',
                        '-c:a', 'pcm_s16le', wav, '-y'], check=True)
    src = wav if not a.dry else a.part

    rows = []
    for i, (name, _) in enumerate(segs):
        s, e = bounds[i], bounds[i + 1]
        row = {'file': name + '.mp3', 'start_s': round(s, 3), 'end_s': round(e, 3),
               'plan_span': round(e * 44100) - round(s * 44100), 'score': round(scores[i], 3)}
        for ed, br in [x.split(':') for x in a.editions.split(',')]:
            if a.dry:
                continue
            os.makedirs(os.path.join(a.out, ed), exist_ok=True)
            out = os.path.join(a.out, ed, name + '.mp3')
            subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{s:.3f}', '-t', f'{e-s:.3f}', '-i', src,
                            '-ar', '44100', '-ac', '2', '-c:a', 'libmp3lame', '-b:a', br, out, '-y'])
            pr = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0',
                                 '-show_entries', 'stream=sample_rate,channels,bit_rate',
                                 '-show_entries', 'format=duration', '-of', 'json', out],
                                capture_output=True, text=True)
            j = json.loads(pr.stdout)
            st = j['streams'][0]
            d = float(j['format']['duration'])
            row[ed] = {'sr': st['sample_rate'], 'ch': st['channels'], 'br': st['bit_rate'],
                       'samples': round(d * 44100), 'delta': round(d * 44100) - row['plan_span']}
        rows.append(row)
    json.dump(rows, open(os.path.join(a.out, f'spans_part{a.part_index:02d}.json'), 'w'),
              ensure_ascii=False, indent=1)
    print('wrote', len(rows), 'span rows')
    return 0


if __name__ == '__main__':
    sys.exit(main())
