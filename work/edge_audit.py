"""Edge audit: does each stored read end on the ayah's last token?

Metadata only, no audio and no model. For every row-edition that carries a verdict: the stored edge words
against the ayah's own first and last canonical tokens, and the stored transcript end time against the
file's duration (the second, independent signal for a read that stopped mid-ayah).

Canonical tokens come from tools/text_tokens.json. Edge words are compared after norm(), the same
normalisation the readers count with, so punctuation and diacritics do not create a mismatch.
"""
import json, glob, os, sys

REPO = sys.argv[1] if len(sys.argv) > 1 else '/home/sandbox/repo128'
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, 'work', 'edge_audit.json')
GAP_S = 2.0          # seconds of file after the stored transcript's last word end
sys.path.insert(0, '/home/sandbox/pipe/tools')
from asrblock import norm

tt = json.load(open(os.path.join(REPO, 'tools', 'text_tokens.json')))


def canon(surah, ayah):
    v = tt.get(str(int(surah)))
    if not v or ayah < 1 or ayah > len(v):
        return None
    return v[ayah - 1]


def edge(w, which):
    """first or last token of a stored edge field, which may hold a phrase"""
    if not isinstance(w, str) or not w.strip():
        return None
    t = norm(w)
    if not t:
        return None
    return t[0] if which == 'first' else t[-1]


def dur_of(row, b):
    for k in ('dur', 'file_dur', 'duration_s'):
        v = b.get(k) if isinstance(b, dict) else None
        if isinstance(v, (int, float)) and v > 0:
            return float(v)
    for ed in ('128', '64'):
        a = row.get(ed)
        if isinstance(a, dict):
            try:
                s, sr = float(a.get('samples')), float(a.get('sr'))
                if s > 0 and sr > 0:
                    return s / sr
            except (TypeError, ValueError):
                pass
    d = row.get('duration_s')
    return float(d) if isinstance(d, (int, float)) and d > 0 else None


rows, nograde = [], []
per = {}
for tbl in sorted(glob.glob(os.path.join(REPO, 'work', 'spans_*.json'))):
    name = os.path.basename(tbl)
    d = json.load(open(tbl))
    for r in d.get('files') or []:
        f = r.get('file') or ''
        if not (f[:3].isdigit() and f[3:6].isdigit()):
            continue
        surah, ayah = int(f[:3]), int(f[3:6])
        toks = canon(surah, ayah) if ayah else None
        for ed in ('128', '64'):
            b = None
            for holder in ('read', 'read_counts'):
                h = r.get(holder)
                if isinstance(h, dict) and isinstance(h.get(ed), dict):
                    b = h[ed]; break
            if b is None and isinstance(r.get(ed), dict) and r[ed].get('verdict'):
                b = r[ed]
            if not isinstance(b, dict) or not b.get('verdict'):
                continue
            rec = {'table': name, 'file': f, 'edition': ed, 'verdict': b.get('verdict'),
                   'n': b.get('n'), 'surah': surah, 'ayah': ayah}
            lh = edge(b.get('last_heard') or b.get('last'), 'last')
            fh = edge(b.get('first_heard') or b.get('first'), 'first')
            rec['last_heard'] = lh
            rec['first_heard'] = fh
            if not toks:
                nograde.append(dict(rec, why='no canonical tokens'))
                continue
            exp_l, exp_f = edge(toks[-1], 'last'), edge(toks[0], 'first')
            rec['expected_last'] = exp_l
            rec['expected_first'] = exp_f
            rec['last_bad'] = (lh != exp_l) if lh else None
            rec['first_bad'] = (fh != exp_f) if fh else None
            dur = dur_of(r, b)
            lwe = b.get('last_word_end')
            if dur and isinstance(lwe, (int, float)):
                rec['dur'] = round(dur, 3)
                rec['last_word_end'] = lwe
                rec['tail_gap'] = round(dur - lwe, 3)
                rec['tail_flag'] = rec['tail_gap'] > GAP_S
            rows.append(rec)
            p = per.setdefault(name, {'verdicts': 0, 'last_bad': 0, 'first_bad': 0, 'no_last': 0,
                                      'tail_flag': 0, 'bad_by_verdict': {}})
            p['verdicts'] += 1
            if lh is None:
                p['no_last'] += 1
            elif rec['last_bad']:
                p['last_bad'] += 1
                v = rec['verdict']
                p['bad_by_verdict'][v] = p['bad_by_verdict'].get(v, 0) + 1
            if rec['first_bad']:
                p['first_bad'] += 1
            if rec.get('tail_flag'):
                p['tail_flag'] += 1

def tot(field):
    return sum(p[field] for p in per.values())


by_verdict = {}
for r in rows:
    v = r['verdict']
    e = by_verdict.setdefault(v, {'verdicts': 0, 'last_bad': 0, 'first_bad': 0, 'no_last': 0, 'tail_flag': 0})
    e['verdicts'] += 1
    if r['last_heard'] is None:
        e['no_last'] += 1
    elif r['last_bad']:
        e['last_bad'] += 1
    if r['first_bad']:
        e['first_bad'] += 1
    if r.get('tail_flag'):
        e['tail_flag'] += 1

bad = [r for r in rows if r['last_bad']]
agree = [r for r in bad if r.get('tail_flag')]
disagree = [r for r in bad if 'tail_flag' in r and not r['tail_flag']]
tail_only = [r for r in rows if r.get('tail_flag') and not r['last_bad']]

out = {
    'rule': ('A stored read is graded on its own edge words against the ayah\'s canonical first and last '
             'token after norm(). tail_flag marks a read whose stored transcript ends more than %.1f s '
             'before the file does, the second independent signal for a read that stopped mid-ayah; every '
             'cut lands in a pause of up to about 1.7 s, so a gap beyond that is the read, not the cut.'
             % GAP_S),
    'totals': {'row_editions_with_a_verdict': len(rows), 'last_bad': tot('last_bad'),
               'first_bad': tot('first_bad'), 'no_last_heard': tot('no_last'),
               'tail_flag': tot('tail_flag'), 'tables': len(per),
               'cannot_grade': len(nograde)},
    'by_verdict': by_verdict,
    'per_table': dict(sorted(per.items(), key=lambda kv: -kv[1]['last_bad'])),
    'rows_last_bad': sorted(bad, key=lambda r: (r['table'], r['file'], r['edition'])),
    'rows_tail_flag_only': sorted(tail_only, key=lambda r: -r['tail_gap'])[:200],
    'last_bad_with_tail_flag': len(agree),
    'last_bad_without_tail_flag': len(disagree),
    'cannot_grade': nograde[:100],
}
open(OUT, 'w').write(json.dumps(out, ensure_ascii=False, indent=1) + '\n')

t = out['totals']
print('row-editions with a verdict:', t['row_editions_with_a_verdict'], 'in', t['tables'], 'tables')
print('last_heard is not the ayah\'s last token:', t['last_bad'],
      '(%.1f%%)' % (100.0 * t['last_bad'] / max(1, t['row_editions_with_a_verdict'])))
print('first_heard is not the ayah\'s first token:', t['first_bad'])
print('no stored last_heard at all:', t['no_last_heard'], '| cannot grade:', t['cannot_grade'])
print('tail_flag (transcript ends >%.1f s before the file):' % GAP_S, t['tail_flag'])
print('of the last_bad rows: %d also tail-flagged, %d not' % (len(agree), len(disagree)))
print('\nby verdict:')
for v, e in sorted(by_verdict.items()):
    print('  %-10s %5d verdicts  %4d last_bad  %4d first_bad  %4d no_last  %4d tail_flag'
          % (v, e['verdicts'], e['last_bad'], e['first_bad'], e['no_last'], e['tail_flag']))
print('\nper table (last_bad, worst first):')
for k, p in list(out['per_table'].items())[:20]:
    print('  %-26s %4d verdicts  %3d last_bad  %3d first_bad  %3d no_last  %3d tail_flag'
          % (k, p['verdicts'], p['last_bad'], p['first_bad'], p['no_last'], p['tail_flag']))
print('\nfirst ten last_bad rows:')
for r in out['rows_last_bad'][:10]:
    print('  %-24s %s [%s] %-8s last %-14s vs %-14s gap %s'
          % (r['table'], r['file'], r['edition'], r['verdict'], r['last_heard'], r['expected_last'], r.get('tail_gap')))
print('\nwrote', OUT)
