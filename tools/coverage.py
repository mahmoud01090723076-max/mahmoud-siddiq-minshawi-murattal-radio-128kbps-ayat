"""Per-part coverage: rows expected, rows present, and row-editions without a positive verdict.

The artefact to check any coverage claim against. A part is CLOSED when every ayah of its map range
has a row and both editions carry a positive verdict (clean, cleared or stands). A row whose edition
block is missing yields no verdict, which is not a positive verdict, so absence opens a part; it never
closes one. That is the whole test, and it is per row-edition, not per table.

Two things this is written to survive:
  - tables are not named by surah. Five span tables are named spans_037_part50.json, spans_043_part56.json,
    spans_045_part56.json, spans_057_part62.json and spans_073020.json, and spans_063.json holds rows of
    another surah. Any sweep that enumerates spans_001..spans_NNN by number is blind to those, so this
    reads every work/spans_*.json and keys rows by the row's own file name.
  - a part spans several surahs, so a part's rows can sit in a table named for a different surah.

Usage: python3 tools/coverage.py [--repo .] [--closed]
  default prints one line per part; --closed prints only the closed parts, one per line, and the count.
"""
import collections
import glob
import json
import os
import sys


def main():
    repo = '.'
    if '--repo' in sys.argv:
        repo = sys.argv[sys.argv.index('--repo') + 1]
    counts = json.load(open(os.path.join(repo, 'tools', 'ayah_counts.json')))['ayah_count']
    mp = json.load(open(os.path.join(repo, 'tools', 'map.json')))
    rows = {}
    tables = collections.Counter()
    for p in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        for f in json.load(open(p)).get('files') or []:
            rows[f['file']] = f
            tables[os.path.basename(p)] += 1
    good = ('clean', 'cleared', 'stands')

    def verdict(name, ed):
        r = rows.get(name)
        if r is None:
            return None
        b = r.get('read_counts') or r.get('read') or {}
        blk = b.get(ed)
        return blk.get('verdict') if isinstance(blk, dict) else None

    closed = []
    print('part rows_expected rows_present no_positive_128 no_positive_64 state')
    tot = collections.Counter()
    for m in mp:
        want = []
        for s in range(m['s1'], m['s2'] + 1):
            a1 = m['a1'] if s == m['s1'] else 1
            a2 = m['a2'] if s == m['s2'] else int(counts['%03d' % s])
            want += ['%03d%03d.mp3' % (s, a) for a in range(a1, a2 + 1)]
        present = [k for k in want if k in rows]
        bad = {ed: sum(1 for k in present if verdict(k, ed) not in good) for ed in ('128', '64')}
        is_closed = len(present) == len(want) and bad['128'] == 0 and bad['64'] == 0
        if is_closed:
            closed.append(m['part'])
        tot['want'] += len(want)
        tot['present'] += len(present)
        print('%4d %13d %12d %16d %16d %s'
              % (m['part'], len(want), len(present), bad['128'], bad['64'],
                 'closed' if is_closed else 'open'))
    print('')
    print('closed parts: %d of %d' % (len(closed), len(mp)))
    print('closed: %s' % closed)
    print('ayahs: map wants %d, %d present, %d missing' % (tot['want'], tot['present'], tot['want'] - tot['present']))
    print('span tables read: %d, holding %d rows' % (len(tables), sum(tables.values())))
    print('tables not named spans_NNN.json: %s'
          % [t for t in sorted(tables) if not (t.startswith('spans_') and t[6:9].isdigit() and t[9:] == '.json')])
    return 0


if __name__ == '__main__':
    sys.exit(main())
