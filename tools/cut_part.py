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


# 0.45 s is the floor. On part 59 a 0.30 s grid split mid-word ("فسب|اح", "بذك|ارب");
# a refusal is better than a cut inside a word, so the ladder stops at 0.45 and refuses.
GAPS = (0.8, 0.6, 0.45)
SUB0 = 0.6          # below this, the split edges are reported word by word
ISTI = ['اعوذ', 'بالله', 'من', 'الشيطان', 'الرجيم']
CLOSE = ['صدق', 'الله', 'العظيم']


def _hits(words, want):
    return sum(1 for w in want if w in words)


def is_closing(words):
    """صدق الله العظيم, which this broadcaster appends at the end of every part."""
    return _hits(words, CLOSE) >= 3 and len(words) <= 8


def has_istihadha(words):
    return _hits(words, ISTI) >= 3


def _key(s, e):
    return f'{s:.2f}-{e:.2f}'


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
    ap.add_argument('--tokens', help='ASR token cache keyed by block times; resumes a part')
    ap.add_argument('--gap', type=float, help='force one quiet-run width instead of trying the ladder')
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
    segs_all = segments_for_part(p, None)
    tail_allowed = bool(only) and bool(segs) and segs[-1][0] != segs_all[-1][0]
    os.makedirs(a.out, exist_ok=True)

    runs = segblocks.runs_of(a.part, t0, t1)
    gaps = (a.gap,) if a.gap else GAPS

    # One cache for the whole run, keyed by block times. An older index-keyed list is mapped
    # through the 0.8 s grid, so a later, finer grid still reuses every block it did not
    # split and a cutter never pays twice for the same audio.
    cache = {}
    if a.tokens and os.path.exists(a.tokens):
        try:
            raw = json.load(open(a.tokens))
        except Exception:
            raw = {}
        if isinstance(raw, list):
            b08 = segblocks.blocks_from_runs(runs, 0.8)
            if len(raw) == len(b08):
                cache = {_key(s_, e_): t for (s_, e_), t in zip(b08, raw)}
                print(f'  migrated {len(cache)} index-keyed cached blocks onto the 0.8 s grid')
            else:
                print(f'  ignoring an index-keyed cache of {len(raw)} against {len(b08)} blocks at 0.8 s')
        else:
            cache = raw
    print(f'part {a.part_index} ref {p["ref"]} {t0:.1f}-{t1:.1f}s | {len(segs)} segments')

    tried = []
    accepted = None
    for gap in gaps:
        blks = segblocks.blocks_from_runs(runs, gap)
        note = {'gap': gap, 'blocks': len(blks)}
        print(f'  gap {gap:.2f}s -> {len(blks)} blocks')
        if len(blks) < len(segs):
            note['rejected'] = 'fewer blocks than segments'
            tried.append(note)
            continue

        asr = None
        toks = []
        for n, (s, e) in enumerate(blks):
            t = cache.get(_key(s, e))
            if t is None:
                if asr is None:
                    asr = asrblock.ASR(a.model)
                t, _ = asr.block(a.part, s, e)
                cache[_key(s, e)] = t
                if a.tokens:
                    json.dump(cache, open(a.tokens, 'w'), ensure_ascii=False)
                print(f'    block {n+1}/{len(blks)} {s:.2f}-{e:.2f} {" ".join(t)[:60]}')
            toks.append(t)

        # صدق الله العظيم: this broadcaster appends it at the end of every part. A short
        # closing block is dropped and the region ends at the pause before it; a long block
        # that carries it along with the last ayah is a sign this grid merged them, so the
        # ladder goes finer rather than letting the last ayah swallow the closing line.
        tail = t1
        nblk = len(blks)
        if nblk > 1 and is_closing(toks[-1]):
            g = (blks[-2][1], blks[-1][0])
            pr = joincut.pick(a.part, (g[0] + g[1]) / 2, gap=g)
            if pr:
                tail = pr['mid']
                nblk = nblk - 1
                note['closing_line'] = 'excluded, region ends %.3f' % tail
                print('  closing line: صدق الله العظيم dropped, region ends %.3f' % tail)
        elif nblk > 1 and _hits(toks[-1], CLOSE) >= 2 and len(toks[-1]) > 8:
            note['rejected'] = 'last block carries the closing line with ayah text'
            tried.append(note)
            continue

        # The opening block must match the first segment itself. Scored the same way as any
        # segment: recall alone matched the isti'adha block at exactly 0.5, because الرحيم
        # and الرجيم and الله and بالله are near-identical, so a lone isti'adha was taken for
        # the basmala and then rejected as "still carries the isti'adha" at every grid.
        start = 0
        for i in range(nblk):
            # Word recall at 0.75, not the segment score: letter overlap is too generous to
            # tell the isti'adha from the basmala (الرحيم/الرجيم, الله/بالله), and a lone
            # isti'adha block must simply be dropped, which is the healthy case.
            if CS.overlap_fuzzy(toks[i], segs[0][1]) / max(len(segs[0][1]), 1) >= 0.75:
                start = i
                break
        else:
            note['rejected'] = 'opening not found'
            tried.append(note)
            continue
        # The isti'adha belongs to no file. When it shares a block with the opening basmala
        # the scan cannot separate them, so this grid is rejected and the ladder splits that
        # block at its own measured pause.
        if has_istihadha(toks[start]) and CS.overlap_fuzzy(toks[start], segs[0][1]) / max(len(segs[0][1]), 1) < 0.95:
            note['rejected'] = "opening block carries the isti'adha together with the opening"
            tried.append(note)
            print("    opening block still carries the isti'adha:", ' '.join(toks[start])[:70])
            continue
        prev_end = blks[start - 1][1] if start else t0
        b2, t2 = blks[start:nblk], toks[start:nblk]

        r = CS.dp_assign(t2, segs, allow_tail=tail_allowed)
        if r is None:
            note['rejected'] = 'no assignment'
            tried.append(note)
            continue
        groups, scores = r
        weak = []
        for i in range(len(segs)):
            isb = segs[i][0].endswith('000')
            thr = 0.5 if isb else CS.MIN_SCORE
            nb = groups[i][1] - groups[i][0] + 1
            if isb and nb > 2:
                weak.append((segs[i][0], 'basmala over %d blocks' % nb))
            if CS.is_muq(segs[i][1]):
                m, exp, got = CS.muq_report(t2[groups[i][0]:groups[i][1] + 1], segs[i][1])
                print("    muqatta'at %s: %d/%d letters matched, expected %s, heard %s over %d block(s)"
                      % (segs[i][0], m, len(exp), ' '.join(exp), ' '.join(got), nb))
                if m < len(exp):
                    weak.append((segs[i][0], 'muq letters %d/%d' % (m, len(exp))))
                continue
            if scores[i] < thr:
                weak.append((segs[i][0], round(scores[i], 3)))
        note['min_score'] = round(min(scores), 3)
        print(f'    min score {round(min(scores), 3)} weak {weak}')
        if weak:
            note['rejected'] = 'weak segments'
            note['weak'] = weak
            tried.append(note)
            continue
        accepted = {'gap': gap, 'blks': b2, 'toks': t2, 'groups': groups, 'scores': scores,
                    'start': start, 'prev_end': prev_end, 'tail': tail}
        tried.append(note)
        break

    if accepted is None:
        json.dump({'refused': 'no gap clears the floor', 'segments': len(segs), 'tried': tried},
                  open(os.path.join(a.out, 'refuse.json'), 'w'), ensure_ascii=False)
        print('REFUSE no gap clears the floor', tried)
        return 2

    gap = accepted['gap']
    blks, toks = accepted['blks'], accepted['toks']
    groups, scores = accepted['groups'], accepted['scores']
    start, prev_end = accepted['start'], accepted['prev_end']
    t1 = accepted['tail']
    if start:
        print(f'  dropped {start} opening block(s) before {segs[0][0]}')

    # Boundaries. Every join is the midpoint of the longest measured quiet run inside the gap
    # the two blocks leave, so a cut can never land inside speech.
    if start:
        g = (prev_end, blks[0][0])
        pr = joincut.pick(a.part, (g[0] + g[1]) / 2, gap=g)
        bounds = [pr['mid'] if pr else t0]
    else:
        bounds = [t0]
    edges = []
    for i in range(len(groups) - 1):
        g = (blks[groups[i][1]][1], blks[groups[i + 1][0]][0])
        pr = joincut.pick(a.part, (g[0] + g[1]) / 2, gap=g)
        if not pr:
            json.dump({'refused': 'no quiet run at join', 'join': [segs[i][0], segs[i + 1][0]],
                       'gap': g}, open(os.path.join(a.out, 'refuse.json'), 'w'))
            print('REFUSE no quiet run at join', segs[i][0], segs[i + 1][0])
            return 2
        bounds.append(pr['mid'])
        if gap < SUB0:
            left = toks[groups[i][1]][-3:]
            right = toks[groups[i + 1][0]][:3]
            edges.append({'join': [segs[i][0], segs[i + 1][0]], 'quiet_s': round(g[1] - g[0], 2),
                          'mid': pr['mid'], 'heard_before': ' '.join(left),
                          'heard_after': ' '.join(right)})
            print('  split %s|%s quiet %.2fs mid %.3f | before "%s" after "%s"'
                  % (segs[i][0], segs[i + 1][0], g[1] - g[0], pr['mid'],
                     ' '.join(left), ' '.join(right)))
    if tail_allowed:
        last = groups[-1][1]
        if last + 1 < len(blks):
            g = (blks[last][1], blks[last + 1][0])
            pr = joincut.pick(a.part, (g[0] + g[1]) / 2, gap=g)
            bounds.append(pr['mid'] if pr else t1)
        else:
            bounds.append(t1)
    elif blks[-1][1] < t1 - 0.3:
        g = (blks[-1][1], t1)
        pr = joincut.pick(a.part, (g[0] + g[1]) / 2, gap=g)
        bounds.append(pr['mid'] if pr else t1)
    else:
        bounds.append(t1)

    wav = os.path.join(a.out, 'master_44100.wav')
    if not a.dry and not os.path.exists(wav):
        subprocess.run(['ffmpeg', '-v', 'error', '-i', a.part, '-ar', '44100', '-ac', '2',
                        '-c:a', 'pcm_s16le', wav, '-y'], check=True)
    src = wav if not a.dry else a.part

    rows = []
    for i, (name, _) in enumerate(segs):
        s, e = bounds[i], bounds[i + 1]
        plan = round(e * 44100) - round(s * 44100)
        row = {'file': name + '.mp3', 'start_s': round(s, 3), 'end_s': round(e, 3),
               'plan_span': plan, 'samples_44100_plan': plan, 'score': round(scores[i], 3)}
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
                       'samples': round(d * 44100), 'delta': round(d * 44100) - plan}
        rows.append(row)

    doc = {'part': a.part_index, 'ref': p['ref'], 'surah_range': [p['s1'], p['s2']],
           'gap_used_s': gap, 'gaps_tried': tried,
           'note': 'boundaries are midpoints of measured quiet runs; gap_used_s is the quiet-run '
                   'width the block splitter needed (0.8 is the default, below that the part was '
                   'split at shorter pauses)', 'split_edges': edges, 'files': rows}
    json.dump(doc, open(os.path.join(a.out, f'spans_part{a.part_index:02d}.json'), 'w'),
              ensure_ascii=False, indent=1)
    print(f'wrote {len(rows)} span rows, gap used {gap}s, {len(edges)} reported split edge(s)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
