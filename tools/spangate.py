#!/usr/bin/env python3
"""Gate a span table against the read-record schema. Exits non-zero on any offending row."""
import json, sys, os, glob

VERDICTS = {'clean', 'cleared', 'stands', 'unsettled'}
FIELDS = ['n', 'expected', 'diff', 'chunked', 'tail_gap', 'verdict', 'note']


def rows_of(doc):
    """Yield (file, edition, read-object) for every read the table records per row."""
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
    bad, seen = [], 0
    for name, ed, rd in rows_of(doc):
        seen += 1
        why = []
        missing = [f for f in FIELDS if f not in rd]
        if missing:
            why.append('missing ' + ','.join(missing))
        v = rd.get('verdict')
        if v is not None and v not in VERDICTS:
            why.append(f'verdict {v!r} not one of the four')
        diff = rd.get('diff')
        if diff not in (0, None):
            if v == 'clean':
                why.append(f'non-zero diff {diff} with verdict clean')
            if not (rd.get('note') or '').strip():
                why.append(f'non-zero diff {diff} with no note')
        if why:
            bad.append((name, ed, '; '.join(why)))
    return seen, bad


def main():
    paths = sys.argv[1:]
    total = passed = failed = noread = 0
    for p in paths:
        total += 1
        seen, bad = check(p)
        if seen == 0:
            noread += 1
            print(f'NO-READ   {os.path.basename(p)}')
        elif bad:
            failed += 1
            print(f'FAIL      {os.path.basename(p)}  {len(bad)} row(s)')
            for name, ed, why in bad:
                print(f'            {name} [{ed}] {why}')
        else:
            passed += 1
            print(f'PASS      {os.path.basename(p)}  {seen} read(s)')
    print(f'\n{total} files: {passed} pass, {failed} fail, {noread} with no per-row read record')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
