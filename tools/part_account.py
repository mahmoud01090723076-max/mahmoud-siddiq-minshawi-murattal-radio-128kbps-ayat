"""Per-part accounting that closes, instead of a sum that happens to be close.

For each part: the first row's start, every internal gap between consecutive rows, the last row's end,
and the residual against the catalogue. A normal part is preamble + spans + closing and nothing else.
A hole shows as one transition with an impossible gap, or as a head far longer than a preamble. Rows
out of order show as negative transitions, which means overlapping or duplicated ranges.
"""
import collections, glob, json

ROWS = collections.defaultdict(list)
for p in sorted(glob.glob('work/spans_*.json')):
    d = json.load(open(p))
    for r in d.get('files') or []:
        if r.get('part') is None or r.get('start_s') is None:
            continue
        ROWS[r['part']].append((r['start_s'], r['end_s'], r['file']))
MP = {e['part']: e.get('sec') for e in json.load(open('tools/map.json'))}


def account(part):
    rs = sorted(ROWS[part])
    gaps = [(round(rs[i][0] - rs[i - 1][1], 2), rs[i - 1][2], rs[i][2]) for i in range(1, len(rs))]
    span = sum(e - s for s, e, _ in rs)
    cat = MP.get(part) or 0
    return {'rows': len(rs), 'first': round(rs[0][0], 2), 'last_end': round(rs[-1][1], 2),
            'spans': round(span, 1), 'internal_gap_sum': round(sum(g for g, _, _ in gaps), 1),
            'tail': round(cat - rs[-1][1], 1), 'catalogue': cat,
            'largest': sorted(gaps, reverse=True)[:3], 'worst_negative': sorted(gaps)[:3]}


if __name__ == '__main__':
    import sys
    parts = [int(x) for x in sys.argv[1:]] or sorted(ROWS)
    for part in parts:
        a = account(part)
        print('part %-3s rows %4d first %8.2f last_end %8.2f spans %7.1f gaps %7.1f tail %6.1f catalogue %s'
              % (part, a['rows'], a['first'], a['last_end'], a['spans'], a['internal_gap_sum'],
                 a['tail'], a['catalogue']))
        if a['largest']:
            print('    largest gaps %s' % (a['largest'],))
        if a['worst_negative'] and a['worst_negative'][0][0] < -1:
            print('    out of order %s' % (a['worst_negative'],))
