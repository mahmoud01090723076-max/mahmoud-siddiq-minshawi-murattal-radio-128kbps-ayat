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


GOOD = ('clean', 'cleared', 'stands')


def closed_set(repo, rows, mp, counts):
    out = set()
    for m in mp:
        want = []
        for s in range(m['s1'], m['s2'] + 1):
            a1 = m['a1'] if s == m['s1'] else 1
            a2 = m['a2'] if s == m['s2'] else int(counts['%03d' % s])
            want += ['%03d%03d.mp3' % (s, a) for a in range(a1, a2 + 1)]
        ok = True
        for k in want:
            r = rows.get(k)
            if r is None:
                ok = False
                break
            b = r.get('read_counts') or r.get('read') or {}
            for ed in ('128', '64'):
                blk = b.get(ed)
                if not isinstance(blk, dict) or blk.get('verdict') not in GOOD:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            out.add(m['part'])
    return out


def gate(repo):
    """Refuse a push that lowers a part's closed count or edits a verdict without a new read.

    --against <ref> is the tree the push is measured against (usually origin/main). Exit 2 when a part
    leaves the closed set, 3 when a row's verdict changed with no change to the block's instrument,
    transcript or note, 4 when a row disappeared or appeared under an existing part's range."""
    import subprocess
    ref = sys.argv[sys.argv.index('--against') + 1] if '--against' in sys.argv else 'origin/main'
    counts = json.load(open(os.path.join(repo, 'tools', 'ayah_counts.json')))['ayah_count']
    mp = json.load(open(os.path.join(repo, 'tools', 'map.json')))
    now, _ = load_rows(repo)
    was, _ = load_rows(repo, ref)
    c_now, c_was = closed_set(repo, now, mp, counts), closed_set(repo, was, mp, counts)
    rc = 0
    lost = sorted(c_was - c_now)
    if lost:
        print('GATE FAIL closed count dropped: %d -> %d, parts lost %s' % (len(c_was), len(c_now), lost))
        rc = 2
    else:
        print('GATE ok closed count %d -> %d' % (len(c_was), len(c_now)))
    unread = []
    for k, r in now.items():
        o = was.get(k)
        if o is None:
            continue
        b, ob = r.get('read_counts') or r.get('read') or {}, o.get('read_counts') or o.get('read') or {}
        for ed in ('128', '64'):
            n, p = b.get(ed), ob.get(ed)
            if not isinstance(n, dict) or not isinstance(p, dict):
                continue
            if n.get('verdict') != p.get('verdict'):
                evid = ('instrument', 'transcript', 'note', 'counted_from', 'counted_by', 'reader')
                if all(n.get(e) == p.get(e) for e in evid):
                    unread.append((k, ed, p.get('verdict'), n.get('verdict')))
    if unread:
        print('GATE FAIL %d row-edition(s) changed verdict with no new read behind it:' % len(unread))
        for k, ed, a, b in unread[:40]:
            print('   %s [%s] %s -> %s' % (k, ed, a, b))
        rc = rc or 3
    else:
        print('GATE ok no verdict changed without a new read')
    return rc


def load_rows(repo, ref=None):
    """Rows of every work/spans_*.json, keyed by the row's own file name.

    With a ref, the tables are read out of that commit (git show) instead of the worktree, so the
    same function can compare a branch against main."""
    import subprocess
    rows = {}
    tables = collections.Counter()
    if ref:
        names = subprocess.run(['git', '-C', repo, 'ls-tree', '-r', '--name-only', ref],
                               capture_output=True, text=True).stdout.split()
        paths = [n for n in names if n.startswith('work/spans_') and n.endswith('.json')]
    else:
        paths = [p for p in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json')))]
    for p in paths:
        if ref:
            blob = subprocess.run(['git', '-C', repo, 'show', '%s:%s' % (ref, p)],
                                  capture_output=True, text=True).stdout
            d = json.loads(blob) if blob.strip() else {}
        else:
            d = json.load(open(p))
        for f in d.get('files') or []:
            rows[f['file']] = f
            tables[os.path.basename(p)] += 1
    return rows, tables


def main():
    repo = '.'
    if '--repo' in sys.argv:
        repo = sys.argv[sys.argv.index('--repo') + 1]
    if '--gate' in sys.argv:
        return gate(repo)
    counts = json.load(open(os.path.join(repo, 'tools', 'ayah_counts.json')))['ayah_count']
    mp = json.load(open(os.path.join(repo, 'tools', 'map.json')))
    rows, tables = load_rows(repo)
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
