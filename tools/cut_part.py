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


# One grid for the whole build, fixed at 0.45 s. A block can only hide an ayah boundary if
# the reciter's pause there is narrower than the grid; at 0.45 s that cannot happen, and a
# 0.45 s silence inside a word does not occur (part 59's mid-word splits were at 0.30 s).
# The grid is not chosen by score: a merged ayah can score perfectly well, which is exactly
# how part 65 shipped 069:34 inside 069:33 at a 0.8 s grid with a clean weak list.
GRID = 0.45
SUB0 = 0.5          # below this, the split edges are reported word by word
ISTI = ['اعوذ', 'بالله', 'من', 'الشيطان', 'الرجيم']
CLOSE = ['صدق', 'الله', 'العظيم']


def _hits(words, want):
    return sum(1 for w in want if w in words)


CLOSE_LETTERS = ''.join(CLOSE)
ISTI_REF = 'اعوذباللهمنالشيطانالرجيم'
BASM_REF = 'بسماللهالرحمنالرحيم'


def letter_f1(words, ref_letters):
    from collections import Counter
    A = Counter(''.join(words)); B = Counter(ref_letters)
    na = sum(A.values()); nb = sum(B.values())
    if not na or not nb:
        return 0.0
    hit = sum(min(A[c], B[c]) for c in B)
    rec = hit / nb; prec = hit / na
    return 0.0 if rec + prec <= 0 else 2 * rec * prec / (rec + prec)


def close_f1(words):
    """Letter-level F1 of a block against صدق الله العظيم. An exact string match is not a
    check: the recognizer returns "فدق الله العظيم" and every part would ship the phrase
    inside its last ayah."""
    from collections import Counter
    A = Counter(''.join(words)); B = Counter(CLOSE_LETTERS)
    na = sum(A.values()); nb = sum(B.values())
    if not na or not nb:
        return 0.0
    hit = sum(min(A[c], B[c]) for c in B)
    rec = hit / nb; prec = hit / na
    return 0.0 if rec + prec <= 0 else 2 * rec * prec / (rec + prec)


def is_closing(words, dur=None, pause_before=None, ends_part=False):
    """صدق الله العظيم, appended by this broadcaster at the end of every part. Two tests,
    because the transcription of it is unreliable: the letters, or the position (a short
    final block after a long pause, at the master's end) whether or not it read correctly."""
    # Position is a requirement, not a tie-breaker: the phrase is only ever the last short
    # block of a part, after a long pause, at the master's end. Without all three, a real
    # ayah that happens to score 0.5 against the phrase (088:26 did) would be cut off.
    if not (ends_part and dur is not None and dur <= 5.0
            and (pause_before is None or pause_before >= 1.0)):
        return False
    return close_f1(words) >= 0.5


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
    # A truncated fetch used to pass as a cached master and then fail in a way that looked
    # like a pipeline bug. The map's own seconds are the check.
    sec = p.get('sec')
    if sec and abs(dur - float(sec)) > 2.0:
        json.dump({'refused': 'master duration does not match map.json',
                   'master': os.path.basename(a.part), 'probed_s': round(dur, 2),
                   'map_s': sec, 'diff_s': round(dur - float(sec), 2)},
                  open(os.path.join(a.out, 'refuse.json'), 'w'))
        print(f'REFUSE master duration {dur:.2f}s against map.json {sec}s, diff {dur-float(sec):+.2f}s')
        return 2
    t0 = a.t0 if a.t0 is not None else 0.0
    t1 = a.t1 if a.t1 is not None else dur
    segs = segments_for_part(p, only)
    segs_all = segments_for_part(p, None)
    tail_allowed = bool(only) and bool(segs) and segs[-1][0] != segs_all[-1][0]
    os.makedirs(a.out, exist_ok=True)

    gap = a.gap if a.gap else GRID
    asr = None
    cache = {}
    if a.tokens and os.path.exists(a.tokens):
        try:
            raw = json.load(open(a.tokens))
        except Exception:
            raw = {}
        cache = raw if isinstance(raw, dict) else {}
    if only and a.t0 is None:
        # A slice must restrict the BLOCK SET, not only the segment list. The first surah of
        # a slice starts at ayah 1, so its head is a basmala: anchor the region on the first
        # clear basmala after the part's own head. Without this the opening match can land on
        # an earlier surah's basmala and every score downstream collapses.
        runs_all = segblocks.runs_of(a.part, t0, t1)
        blks_all = segblocks.blocks_from_runs(runs_all, gap)
        anchor = None
        if segs and segs_all and segs[0][0] != segs_all[0][0]:
            seen_ayah = False
            for i in range(1, len(blks_all)):
                s_, e_ = blks_all[i]
                pause = s_ - blks_all[i - 1][1]
                w = cache.get(_key(s_, e_))
                if w is None:
                    if asr is None:
                        asr = asrblock.ASR(a.model)
                    w, _ = asr.block(a.part, s_, e_)
                    cache[_key(s_, e_)] = w
                    if a.tokens:
                        json.dump(cache, open(a.tokens, 'w'), ensure_ascii=False)
                f_b, f_i = letter_f1(w, BASM_REF), letter_f1(w, ISTI_REF)
                # A part can open on a spurious isti'adha+basmala and then finish the previous
                # surah before the slice's own basmala (wI's p45: 028:76 then 029's basmala).
                # So only a basmala heard after real recitation has begun can anchor a slice.
                if f_b >= 0.85 and f_b - f_i >= 0.15 and pause >= 1.0 and seen_ayah:
                    anchor = s_
                    print(f'  slice anchored on basmala at {s_:.2f} ({f_b:.2f}, pause {pause:.2f}s)')
                    break
                if not (f_i >= 0.75 or f_b >= 0.75):
                    seen_ayah = True
        if anchor is None:
            json.dump({'refused': 'slice anchor not found: no clear basmala after the part head',
                       'slice': a.surahs}, open(os.path.join(a.out, 'refuse.json'), 'w'))
            print('REFUSE slice anchor not found', a.surahs)
            return 2
        t0 = anchor
    runs = segblocks.runs_of(a.part, t0, t1)
    blks = segblocks.blocks_from_runs(runs, gap)
    print(f'  grid {gap:.2f}s -> {len(blks)} blocks')
    if len(blks) < len(segs):
        json.dump({'refused': 'blocks<segments', 'blocks': len(blks), 'segments': len(segs),
                   'grid': gap}, open(os.path.join(a.out, 'refuse.json'), 'w'))
        print('REFUSE blocks<segments', len(blks), len(segs))
        return 2


    toks = []
    for n, (s_, e_) in enumerate(blks):
        t = cache.get(_key(s_, e_))
        if t is None:
            if asr is None:
                asr = asrblock.ASR(a.model)
            t, _ = asr.block(a.part, s_, e_)
            cache[_key(s_, e_)] = t
            if a.tokens:
                json.dump(cache, open(a.tokens, 'w'), ensure_ascii=False)
            print(f'    block {n+1}/{len(blks)} {s_:.2f}-{e_:.2f} {" ".join(t)[:60]}')
        toks.append(t)

    # صدق الله العظيم at the end of the part: dropped, and the region ends at the pause
    # before it. Two tests, letters or position, because the transcription of it is not
    # reliable ("فدق الله العظيم" matched nothing and every part would ship the phrase).
    tail = t1
    nblk = len(blks)
    if nblk > 1:
        dur_last = blks[-1][1] - blks[-1][0]
        pause = blks[-1][0] - blks[-2][1]
        ends_part = blks[-1][1] >= t1 - 1.0
        if is_closing(toks[-1], dur_last, pause, ends_part):
            g = (blks[-2][1], blks[-1][0])
            pr = joincut.pick(a.part, (g[0] + g[1]) / 2, gap=g)
            if pr:
                tail = pr['mid']
                nblk -= 1
                print('  closing line dropped (letters %.2f), region ends %.3f'
                      % (close_f1(toks[-1]), tail))

    # The head of a part is recitation that belongs to no file. Drop leading blocks that are
    # the isti'adha, and leading basmalas when this part does not start its surah, whatever
    # they transcribed to; then the first segment starts at the next block. One rule for a
    # lone isti'adha, an isti'adha plus basmala, and the basmala this broadcaster recites at
    # the head of every part even mid-surah.
    opening_is_basmala = segs[0][0].endswith('000')
    start = 0
    while start < nblk - 1 and start < 4:
        w = toks[start]
        f_i, f_b = letter_f1(w, ISTI_REF), letter_f1(w, BASM_REF)
        dur_w = blks[start][1] - blks[start][0]
        # A lone block scores about 0.65 against the other phrase too, so both tests pass for
        # any single phrase; classify by the higher score. "Together" means one block that is
        # both long and reads well as both, which the head rule cannot split by identity.
        # Clear margin, not bare resemblance: a real ayah block must never classify as either,
        # or the scan walks past the basmala and eats the surah's first ayah (part 37 did).
        is_isti = f_i >= 0.75 and f_i - f_b >= 0.15
        is_basm = f_b >= 0.75 and f_b - f_i >= 0.15
        together = dur_w > 7.0 and f_i >= 0.6 and f_b >= 0.6
        if opening_is_basmala and together:
            json.dump({'refused': 'opening block holds the isti adha and the basmala together',
                       'block': blks[start]}, open(os.path.join(a.out, 'refuse.json'), 'w'))
            print('REFUSE opening block holds the isti adha and the basmala together', blks[start])
            return 2
        if is_isti or (is_basm and not opening_is_basmala):
            start += 1
            continue
        break
    dropped = [{'block': [round(blks[i][0], 2), round(blks[i][1], 2)],
                'heard': ' '.join(toks[i]),
                'isti': round(letter_f1(toks[i], ISTI_REF), 2),
                'basm': round(letter_f1(toks[i], BASM_REF), 2)} for i in range(start)]
    prev_end = blks[start - 1][1] if start else t0
    blks2, toks2 = blks[start:nblk], toks[start:nblk]
    if start:
        print(f'  dropped {start} opening block(s) before {segs[0][0]}')
    if not blks2:
        json.dump({'refused': 'nothing left after the opening'},
                  open(os.path.join(a.out, 'refuse.json'), 'w'))
        print('REFUSE nothing left after the opening')
        return 2

    # The basmala is exactly one block: four known words the reciter does not run into the
    # ayah. Pinning it means the block after it starts the first ayah whatever it transcribed
    # to, which is how a muqatta letter name heard as nothing (wK's ق as "بواااو اوذه") still
    # lands in the right file instead of being absorbed by the basmala.
    groups, scores = [], []
    body_b, body_t, body_segs = blks2, toks2, segs
    if opening_is_basmala:
        groups.append((0, 0))
        scores.append(CS.seg_score([toks2[0]], segs[0][1]))
        body_b, body_t, body_segs = blks2[1:], toks2[1:], segs[1:]
        if not body_segs:
            pass
    if body_segs:
        r = CS.dp_assign(body_t, body_segs, allow_tail=tail_allowed)
        if r is None:
            json.dump({'refused': 'no assignment', 'grid': gap, 'blocks': len(body_b),
                       'segments': len(body_segs)}, open(os.path.join(a.out, 'refuse.json'), 'w'))
            print('REFUSE no assignment')
            return 2
        g2, s2 = r
        off = 1 if opening_is_basmala else 0
        groups += [(a_ + off, b_ + off) for a_, b_ in g2]
        scores += s2
    # wA's case, part 1 002061: the ASR truncated an 88 s block, the DP called the ayah covered
    # at 0.898 and pushed the leftover blocks into the next ayah, so 002062 opened on its
    # neighbour's last phrase with every score high. A score cannot see a short transcript;
    # coverage of the ayah's own reference words can.
    weak_cov = []
    for i, (g0, g1) in enumerate(groups):
        if segs[i][0].endswith('000'):
            continue
        ref = set(segs[i][1])
        have = set(w for b in range(g0, g1 + 1) for w in toks[b])
        cov = len(have & ref) / max(1, len(ref))
        if cov < 0.9:
            weak_cov.append({'ayah': segs[i][0], 'coverage': round(cov, 3), 'score': round(scores[i], 3),
                             'blocks': [g0, g1],
                             'dur': round(blks[g1][1] - blks[g0][0], 2),
                             'heard': ' '.join(w for b in range(g0, g1 + 1) for w in toks[b])[:200]})
    if weak_cov:
        json.dump({'refused': 'transcript covers less than 0.9 of the ayah reference words',
                   'grid': gap, 'segments': weak_cov[:20],
                   'count': len(weak_cov)}, open(os.path.join(a.out, 'refuse.json'), 'w'),
                  ensure_ascii=False, indent=1)
        print(f'REFUSE coverage: {len(weak_cov)} segment(s) under 0.9, first {weak_cov[0]["ayah"]} '
              f'{weak_cov[0]["coverage"]}')
        return 2

    accepted = {'dropped': dropped, 'gap': gap, 'blks': blks2, 'toks': toks2, 'groups': groups, 'scores': scores,
                'start': start, 'prev_end': prev_end, 'tail': tail}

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
        if (g[1] - g[0]) < SUB0:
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
           'grid_s': gap,
           'note': 'boundaries are midpoints of measured quiet runs; gap_used_s is the quiet-run '
                   'width the block splitter needed (0.8 is the default, below that the part was '
                   'split at shorter pauses)', 'dropped_opening_blocks': accepted['dropped'], 'split_edges': edges, 'files': rows}
    json.dump(doc, open(os.path.join(a.out, f'spans_part{a.part_index:02d}.json'), 'w'),
              ensure_ascii=False, indent=1)
    print(f'wrote {len(rows)} span rows, gap used {gap}s, {len(edges)} reported split edge(s)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
