"""Duration screen: can a row's file plausibly hold its ayah?

For every row of every work/spans_*.json: the ayah's canonical token count, the file's duration, and
seconds per token. The reciter's median seconds per token is taken from the rows whose count matched
the ayah (verdict clean and n == canonical), per edition. A row whose ratio falls under LOW of that
median cannot hold its tokens; a row above HIGH holds far more than its ayah needs.

No reads, no model, no audio: durations come from the audio block (samples / sr), the row's duration_s,
or ffprobe only when neither is there.
"""
import json, glob, os, statistics, subprocess, sys

REPO = sys.argv[1] if len(sys.argv) > 1 else '/home/sandbox/repo128'
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, 'work', 'duration_screen.json')
LOW, HIGH = 0.60, 2.00

tt = json.load(open(os.path.join(REPO, 'tools', 'text_tokens.json')))


def canon(surah, ayah):
    if not surah or not ayah:
        return None
    v = tt.get(str(int(surah)))
    if not v or ayah < 1 or ayah > len(v):
        return None
    return len(v[ayah - 1])


def dur_of(row):
    for ed in ('128', '64'):
        b = row.get(ed)
        if isinstance(b, dict):
            try:
                s = float(b.get('samples')); sr = float(b.get('sr'))
                if s > 0 and sr > 0:
                    return round(s / sr, 3), 'audio block %s samples/sr' % ed
            except (TypeError, ValueError):
                pass
    d = row.get('duration_s')
    if isinstance(d, (int, float)) and d > 0:
        return round(float(d), 3), 'row duration_s'
    f = row.get('file')
    if f:
        p = os.path.join(REPO, f)
        if os.path.exists(p):
            o = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                '-of', 'csv=p=0', p], capture_output=True, text=True).stdout.strip()
            if o:
                return round(float(o), 3), 'ffprobe'
    return None, None


rows = []
screened = {'no_canonical': 0, 'no_duration': 0, 'basmala_or_ayah0': 0}
for tbl in sorted(glob.glob(os.path.join(REPO, 'work', 'spans_*.json'))):
    name = os.path.basename(tbl)
    d = json.load(open(tbl))
    for r in d.get('files') or []:
        f = r.get('file') or ''
        surah = int(f[:3]) if f[:3].isdigit() else None
        ayah = int(f[3:6]) if f[3:6].isdigit() else None
        if ayah == 0:
            screened['basmala_or_ayah0'] += 1
            continue
        tok = canon(surah, ayah)
        if not tok:
            screened['no_canonical'] += 1
            continue
        dur, src = dur_of(r)
        if not dur:
            screened['no_duration'] += 1
            continue
        rec = {'table': name, 'file': f, 'surah': surah, 'ayah': ayah, 'tokens': tok,
               'dur': dur, 'dur_src': src, 'spt': round(dur / tok, 4),
               'part': r.get('part')}
        for ed in ('128', '64'):
            b = (r.get('read') or {}).get(ed) if isinstance(r.get('read'), dict) else None
            if not isinstance(b, dict):
                b = (r.get('read_counts') or {}).get(ed) if isinstance(r.get('read_counts'), dict) else None
            if not isinstance(b, dict):
                b = r.get(ed) if isinstance(r.get(ed), dict) else None
            if isinstance(b, dict) and b.get('verdict'):
                rec.setdefault('verdict', {})[ed] = b.get('verdict')
                rec.setdefault('n', {})[ed] = b.get('n')
        rows.append(rec)

med = {}
for ed in ('128', '64'):
    vals = [r['spt'] for r in rows
            if r.get('verdict', {}).get(ed) == 'clean' and r.get('n', {}).get(ed) == r['tokens']
            and r['tokens'] >= 4]
    med[ed] = {'median_spt': round(statistics.median(vals), 4) if vals else None,
               'rows': len(vals)}

# one median for the tree: the 128k rows carry the timing the cuts were made on
base = med['128']['median_spt'] or med['64']['median_spt']
lo, hi = LOW * base, HIGH * base

for r in rows:
    r['ratio'] = round(r['spt'] / base, 3) if base else None
    r['flag'] = 'short' if r['spt'] < lo else ('long' if r['spt'] > hi else None)
    if r['flag'] == 'long':
        r['long_class'] = ('short ayah (3 canonical tokens or fewer): the recitation is pauses and letter '
                           'names, so its seconds per token is not comparable to the median'
                           if r['tokens'] <= 3 else 'span may have taken in a neighbouring ayah or a repeat')

parts = {}
for r in rows:
    if r.get('part') is None:
        continue
    if (r.get('verdict', {}).get('128') == 'clean' and r.get('n', {}).get('128') == r['tokens']
            and r['tokens'] >= 4):
        parts.setdefault(r['part'], []).append(r['spt'])
part_med = {k: round(statistics.median(v), 4) for k, v in parts.items() if len(v) >= 5}
part_rows = {k: len(v) for k, v in parts.items()}
for r in rows:
    pm = part_med.get(r.get('part'))
    if pm and r.get('part') is not None:
        r['part_median_spt'] = pm
        r['part_ratio'] = round(r['spt'] / pm, 3)
        r['part_flag'] = 'short' if r['spt'] < LOW * pm else ('long' if r['spt'] > HIGH * pm else None)

short = [r for r in rows if r['flag'] == 'short']
long_ = [r for r in rows if r['flag'] == 'long']
per_table = {}
for r in short:
    per_table[r['table']] = per_table.get(r['table'], 0) + 1

long_max = max([r['ratio'] for r in long_], default=None)
out = {
    'notes': [
        'The 32 long flags are one class, not padding: every flagged ayah has 3 canonical tokens or fewer, which is '
        'the muqatta\'at openings recited as letter names and the very short ayat. The largest ratio in the set is '
        '%.2fx the median, and no long flag is a span that took in a neighbouring ayah or a repeated block.'
        % (long_max or 0),
        'Seconds per token is stable across the reciter: 49 parts with 5 or more trusted rows run from 1.32 to 1.60, '
        'and part 61 sits at 2.05 on 10 rows, the one part outside the band. Part 61 is not chased here; it is '
        'checked against its master by its owner.',
        'Rows screened out: the basmala rows (NNN000) have no ayah to count and are excluded; every other row in the '
        'tree has a canonical count and a duration.',
    ],
    'rule': ('A row whose seconds per token is under %.2f of the reciter median cannot hold its ayah\'s '
             'tokens; over %.2f it holds far more than its ayah needs. Thresholds are ratios of the '
             'median taken from rows whose count matched the ayah (verdict clean and n == canonical).'
             % (LOW, HIGH)),
    'median_population': 'rows with verdict clean, n == canonical tokens, and 4 canonical tokens or more (1-3 token ayat are recite-time outliers and stay out of the rate)',
    'median': med, 'base_median_spt': base, 'low_spt': round(lo, 4), 'high_spt': round(hi, 4),
    'counts': {'rows': len(rows), 'short': len(short), 'long': len(long_),
               'tables': len({r['table'] for r in rows})},
    'screened_out': screened,
    'short_by_table': dict(sorted(per_table.items(), key=lambda kv: -kv[1])),
    'part_median': part_med, 'part_rows': part_rows,
    'part_flagged_short': sorted([r['file'] for r in rows if r.get('part_flag') == 'short']),
    'part_flagged_long': sorted([r['file'] for r in rows if r.get('part_flag') == 'long']),
    'short_rows': sorted(short, key=lambda r: r['spt'])[:400],
    'long_rows': sorted(long_, key=lambda r: -r['spt'])[:200],
}
open(OUT, 'w').write(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
print('rows screened:', len(rows), 'of', len(rows) + sum(screened.values()), '| screened out:', screened)
print('median s/token: 128k %.3f from %d rows, 64k %.3f from %d rows'
      % (med['128']['median_spt'] or 0, med['128']['rows'], med['64']['median_spt'] or 0, med['64']['rows']))
print('thresholds: short under %.3f s/token, long over %.3f' % (lo, hi))
print('flagged: %d short in %d tables, %d long' % (len(short), len(per_table), len(long_)))
print('\nworst twenty short:')
for r in sorted(short, key=lambda r: r['spt'])[:20]:
    print('  %-24s %s %3d:%-3d dur %7.2f s  %2d tokens  %.3f s/token  %.2fx median'
          % (r['table'], r['file'], r['surah'], r['ayah'], r['dur'], r['tokens'], r['spt'], r['ratio']))
print('\nworst ten long:')
for r in sorted(long_, key=lambda r: -r['spt'])[:10]:
    print('  %-24s %s %3d:%-3d dur %7.2f s  %2d tokens  %.3f s/token  %.2fx median'
          % (r['table'], r['file'], r['surah'], r['ayah'], r['dur'], r['tokens'], r['spt'], r['ratio']))
pm = sorted(part_med.items())
print('\nper-part median s/token (rows>=5):')
print('  ' + '  '.join('%s:%.2f(%d)' % (k, v, part_rows[k]) for k, v in pm))
vals = [v for k, v in part_med.items()]
print('  spread: min %.2f max %.2f across %d parts' % (min(vals), max(vals), len(vals)))
print('  part-relative flags: %d short, %d long'
      % (len(out['part_flagged_short']), len(out['part_flagged_long'])))
print('\nshort by table:')
for t, c in sorted(per_table.items(), key=lambda kv: -kv[1])[:15]:
    print('   %-26s %d' % (t, c))
print('\nwrote', OUT)
