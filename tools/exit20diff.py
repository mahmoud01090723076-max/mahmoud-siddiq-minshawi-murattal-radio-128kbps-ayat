"""Diff two exit 20 populations mechanically: group by deficit, compare the groups, then name the rows.

    python3 tools/exit20diff.py --theirs reproduction.json [--mine work/exit20_population.json]

The point of the group step is that a disagreement is almost never one row out of a hundred: it is one
deficit cell, and the rows inside that cell are few enough to read. A reproduction can be in either shape,
a JSON object with a "rows" list, a bare JSON list, or one row per line as JSON objects, and each row can
carry dict fields or a 5-tuple (table, file, edition, count, ayah_tokens). Nothing here recomputes the
predicate: this compares two lists that were each produced somewhere else.
"""
import json
import sys


def load(path):
    text = open(path, encoding='utf-8').read().strip()
    try:
        d = json.loads(text)
    except ValueError:
        d = [json.loads(l) for l in text.split('\n') if l.strip()]
    if isinstance(d, dict):
        d = d.get('rows') or d.get('population') or []
    rows = []
    for r in d:
        if isinstance(r, dict):
            rows.append((str(r.get('table')), str(r.get('file')), str(r.get('edition')),
                         r.get('count'), r.get('ayah_tokens'), r.get('deficit')))
        elif isinstance(r, (list, tuple)) and len(r) >= 5:
            count, tokens = r[3], r[4]
            deficit = r[5] if len(r) > 5 else (tokens - count if isinstance(count, int) and isinstance(tokens, int) else None)
            rows.append((str(r[0]), str(r[1]), str(r[2]), count, tokens, deficit))
    return rows


def main(argv):
    mine = 'build/gate/exit20_population.json'
    theirs = None
    if '--mine' in argv:
        mine = argv[argv.index('--mine') + 1]
    if '--theirs' in argv:
        theirs = argv[argv.index('--theirs') + 1]
    if not theirs:
        print(__doc__)
        return 2
    a = load(mine)
    b = load(theirs)
    ka = set((t, f, e) for t, f, e, _, _, _ in a)
    kb = set((t, f, e) for t, f, e, _, _, _ in b)
    ha, hb = {}, {}
    for t, f, e, c, n, d in a:
        ha[d] = ha.get(d, 0) + 1
    for t, f, e, c, n, d in b:
        hb[d] = hb.get(d, 0) + 1
    cells = sorted(set(ha) | set(hb), key=lambda x: (-(x if isinstance(x, int) else -1)))
    print('%-10s %8s %8s   %s' % ('deficit', 'mine', 'theirs', 'state'))
    disagree = []
    for d in cells:
        x, y = ha.get(d, 0), hb.get(d, 0)
        state = 'ok' if x == y else 'DIFFERS'
        if x != y:
            disagree.append(d)
        print('%-10s %8d %8d   %s' % (d, x, y, state))
    print('total      %8d %8d   %s' % (len(a), len(b), 'ok' if len(a) == len(b) else 'DIFFERS'))
    if not disagree and ka == kb:
        print('the two populations are the same set of row-editions')
        return 0
    for d in disagree:
        cell_a = [(t, f, e, c, n) for t, f, e, c, n, dd in sorted(a) if dd == d]
        cell_b = [(t, f, e, c, n) for t, f, e, c, n, dd in sorted(b) if dd == d]
        side_a = [r for r in cell_a if r[:3] not in kb]
        side_b = [r for r in cell_b if r[:3] not in ka]
        print('')
        print('deficit %s: mine %d, theirs %d' % (d, ha.get(d, 0), hb.get(d, 0)))
        if side_a or side_b:
            for t, f, e, c, n in side_a:
                print('   only mine   %-24s %s [%s] count %s of %s' % (t, f, e, c, n))
            for t, f, e, c, n in side_b:
                print('   only theirs %-24s %s [%s] count %s of %s' % (t, f, e, c, n))
        else:
            # same row keys, different numbers: show the cell and let the counts speak
            for t, f, e, c, n in cell_a:
                print('   mine   %-24s %s [%s] count %s of %s' % (t, f, e, c, n))
            for t, f, e, c, n in cell_b:
                print('   theirs %-24s %s [%s] count %s of %s' % (t, f, e, c, n))
    only_a = sorted(ka - kb)
    only_b = sorted(kb - ka)
    if only_a:
        print('\nonly in mine (%d): %s' % (len(only_a), ', '.join('%s %s [%s]' % k for k in only_a[:12])))
    if only_b:
        print('only in theirs (%d): %s' % (len(only_b), ', '.join('%s %s [%s]' % k for k in only_b[:12])))
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
