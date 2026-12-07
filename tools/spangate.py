#!/usr/bin/env python3
"""Gate a span table against the read-record schema.

Two violation classes, counted separately:
  SHAPE      a field is missing or under a different name. A spelling.
  JUDGEMENT  a verdict outside the four values, a non-zero diff with verdict clean,
             or a non-zero diff with no note. A decision that went missing.

Exits non-zero when any violation is found. With --require-reads, a file carrying no
per-row read record is also a failure (exit 2): a gate must not pass a file it never read.
"""
import json, sys, os

VERDICTS = {'clean', 'cleared', 'stands', 'unsettled'}
FIELDS = ['n', 'expected', 'diff', 'chunked', 'tail_gap', 'verdict', 'note']


def rows_of(doc):
    for r in doc.get('files') or []:
        name = r.get('file', '?')
        if isinstance(r.get('read'), dict) and 'verdict' in r['read']:
            yield name, doc.get('edition', '?'), r['read']
        elif isinstance(r.get('read'), dict):
            for ed, rd in r['read'].items():
                if isinstance(rd, dict):
                    yield name, ed, rd
        else:
            for ed in ('128', '64'):
                blk = r.get(ed)
                if isinstance(blk, dict) and isinstance(blk.get('read'), dict):
                    yield name, ed, blk['read']


def check(path):
    doc = json.load(open(path))
    shape, judge, seen = [], [], 0
    for name, ed, rd in rows_of(doc):
        seen += 1
        missing = [f for f in FIELDS if f not in rd]
        if missing:
            shape.append((name, ed, 'missing ' + ','.join(missing)))
        v = rd.get('verdict')
        if v is not None and v not in VERDICTS:
            judge.append((name, ed, 'verdict %r not one of the four' % (v,)))
        diff = rd.get('diff')
        if diff not in (0, None):
            if v == 'clean':
                judge.append((name, ed, 'non-zero diff %s with verdict clean' % diff))
            if not (rd.get('note') or '').strip():
                judge.append((name, ed, 'non-zero diff %s with no note' % diff))
    return seen, shape, judge


def main():
    args = [a for a in sys.argv[1:] if a != '--require-reads']
    require = '--require-reads' in sys.argv[1:]
    total = passed = noread = 0
    files_shape = files_judge = files_both = 0
    n_shape = n_judge = 0
    for p in args:
        total += 1
        seen, shape, judge = check(p)
        if seen == 0:
            noread += 1
            print('NO-READ   %s' % os.path.basename(p))
            continue
        if not shape and not judge:
            passed += 1
            print('PASS      %s  %d read(s)' % (os.path.basename(p), seen))
            continue
        if shape and judge:
            files_both += 1
        elif shape:
            files_shape += 1
        else:
            files_judge += 1
        n_shape += len(shape)
        n_judge += len(judge)
        print('FAIL      %s  shape %d  judgement %d' % (os.path.basename(p), len(shape), len(judge)))
        for name, ed, why in shape[:3]:
            print('            SHAPE     %s [%s] %s' % (name, ed, why))
        for name, ed, why in judge[:3]:
            print('            JUDGEMENT %s [%s] %s' % (name, ed, why))
        if len(shape) > 3 or len(judge) > 3:
            print('            ... %d shape, %d judgement in total' % (len(shape), len(judge)))
    print('')
    print('%d files: %d pass, %d shape-only, %d judgement-only, %d both, %d no per-row read record'
          % (total, passed, files_shape, files_judge, files_both, noread))
    print('violations: %d shape (spelling), %d judgement (a decision missing)' % (n_shape, n_judge))
    if require and noread:
        print('FAIL: %d file(s) carry no per-row read record, and --require-reads was given' % noread)
        return 2
    return 1 if (files_shape or files_judge or files_both) else 0


if __name__ == '__main__':
    sys.exit(main())
