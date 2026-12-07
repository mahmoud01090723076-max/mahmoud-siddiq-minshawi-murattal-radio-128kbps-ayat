#!/usr/bin/env python3
"""Acceptance test for read evidence: every row-edition is read, a stamp, or missing.

A row-edition is READ when its block carries a verdict, a numeric count (heard_words or n),
and a named instrument, and is not an edition_block stamp. It is a STAMP when it carries a
verdict but no count behind it, or an instrument of "unknown", or edition_block true - a
verdict copied from an edition summary onto a row that was never individually read. It is
MISSING when there is no block at all.

Prints one line per table with the three counts per edition, then a summary. Exits 0 when
the tree carries no stamp and no missing row-edition, 2 when it carries any, and 1 when it
cannot read the tree. Run from the root of a repo clone:

    python3 tools/stampcheck.py            # whole tree
    python3 tools/stampcheck.py --quiet    # summary only
"""
import json, os, sys, glob

def surah_of(d):
    s = str(d.get('surah'))
    try:
        return int(s)
    except ValueError:
        try:
            return int(s.split('-')[0])
        except ValueError:
            return 0

def classify(block):
    if not block or not block.get('verdict'):
        return 'missing'
    count = block.get('heard_words')
    if count is None:
        count = block.get('n')
    if count is None or block.get('edition_block'):
        return 'stamp'
    inst = block.get('instrument')
    if not inst or inst == 'unknown':
        return 'stamp'
    return 'read'

def blocks(row):
    """Yield (edition, block) for both dialects; block is None when absent."""
    rc = row.get('read_counts')
    if rc:
        for ed in ('128', '64'):
            yield ed, rc.get(ed)
        return
    rd = row.get('read')
    if isinstance(rd, dict):
        for ed in ('128', '64'):
            yield ed, rd.get(ed)
        return
    for ed in ('128', '64'):
        yield ed, None

def main(argv):
    quiet = '--quiet' in argv
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    tables = sorted(glob.glob(os.path.join(root, 'work', 'spans_*.json')))
    if not tables:
        print('stampcheck: no work/spans_*.json found under %s' % root)
        return 1
    tot = {'128': {'read': 0, 'stamp': 0, 'missing': 0},
           '64': {'read': 0, 'stamp': 0, 'missing': 0}}
    stamped = []
    for path in tables:
        try:
            d = json.load(open(path, encoding='utf-8'))
        except Exception as e:
            print('stampcheck: cannot read %s: %s' % (path, e))
            return 1
        per = {'128': {'read': 0, 'stamp': 0, 'missing': 0},
               '64': {'read': 0, 'stamp': 0, 'missing': 0}}
        for row in d.get('files', []):
            for ed, blk in blocks(row):
                k = classify(blk)
                per[ed][k] += 1
                tot[ed][k] += 1
                if k != 'read':
                    stamped.append((os.path.basename(path), row.get('file'), ed, k))
        if not quiet and any(per[ed]['stamp'] or per[ed]['missing'] for ed in per):
            print('%-28s 128 read %4d stamp %4d missing %4d | 64 read %4d stamp %4d missing %4d'
                  % (os.path.basename(path), per['128']['read'], per['128']['stamp'], per['128']['missing'],
                     per['64']['read'], per['64']['stamp'], per['64']['missing']))
    print('STAMPCHECK 128 read %d stamp %d missing %d | 64 read %d stamp %d missing %d'
          % (tot['128']['read'], tot['128']['stamp'], tot['128']['missing'],
             tot['64']['read'], tot['64']['stamp'], tot['64']['missing']))
    for name, fn, ed, k in stamped[:40]:
        print('  %s %s [%s] %s' % (name, fn, ed, k))
    if len(stamped) > 40:
        print('  ... and %d more' % (len(stamped) - 40))
    return 0 if not stamped else 2

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
