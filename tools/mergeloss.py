"""Post-merge evidence loss: did a merge silently reduce what a row says about its read?

A merge that conflicts stops and gets read. A merge that takes one side's body wholesale for a table
does not stop, and the side it dropped leaves no mark: the row still has a verdict, it still has a
count, and only the read_run, the n or the instrument that recorded the read are gone. This prints
that comparison for every spans table a merge touched, against both parents, and prints the line
whether or not it finds anything.

Usage: python3 tools/mergeloss.py [--merge SHA] [--repo .]
  --merge SHA   the merge commit to audit (default: HEAD). A commit with one parent audits against it.
Exit: 0 nothing lost, 2 at least one row-edition lost evidence, 3 could not run.
"""
import argparse
import json
import os
import subprocess
import sys

NO_INSTRUMENT = ('', 'unknown', 'none', 'n/a', 'null')


def git(repo, *a):
    return subprocess.run(['git', '-C', repo] + list(a), capture_output=True, text=True)


def blob(repo, rev, path):
    r = git(repo, 'show', '%s:%s' % (rev, path))
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except Exception:
        return None


def rows_of(d):
    return {r.get('file'): r for r in (d.get('files') or []) if isinstance(r, dict)}


def block(row, ed):
    b = row.get('read_counts') if isinstance(row.get('read_counts'), dict) else row.get('read')
    if not isinstance(b, dict):
        return None
    v = b.get(ed)
    return v if isinstance(v, dict) else None


def inst(b):
    return str((b or {}).get('instrument') or (b or {}).get('counted_by') or (b or {}).get('reader') or '').strip()


def losses(name, before, after, ed):
    """Evidence present in `before` and absent in `after`, for one row-edition."""
    out = []
    if before is None:
        return out
    if after is None:
        return ['the %s block is gone entirely (verdict %r, n %r)' % (ed, before.get('verdict'), before.get('n'))]
    if before.get('read_run') and not after.get('read_run'):
        out.append('read_run %r -> none' % (before.get('read_run'),))
    bn, an = before.get('n'), after.get('n')
    if isinstance(bn, int) and not isinstance(an, int):
        out.append('n %d -> %r' % (bn, an))
    bi, ai = inst(before), inst(after)
    if bi and bi.lower() not in NO_INSTRUMENT and (not ai or ai.lower() in NO_INSTRUMENT):
        out.append('instrument %r -> %r' % (bi, ai))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--merge', default='HEAD')
    ap.add_argument('--repo', default='.')
    a = ap.parse_args()
    repo = a.repo
    sha = git(repo, 'rev-parse', a.merge).stdout.strip()
    if not sha:
        print('MERGE EVIDENCE: could not resolve %s' % a.merge)
        return 3
    parents = git(repo, 'rev-list', '--parents', '-n', '1', sha).stdout.split()[1:]
    if not parents:
        print('MERGE EVIDENCE: %s has no parent, nothing to compare' % sha[:7])
        return 0
    p1 = parents[0]
    p2 = parents[1] if len(parents) > 1 else parents[0]
    files = [f for f in git(repo, 'diff', '--name-only', p1, sha).stdout.split() if f.startswith('work/spans_')]
    nrows = 0
    found = []
    for f in sorted(files):
        res = blob(repo, sha, f)
        if res is None:
            continue
        a1, a2 = blob(repo, p1, f) or {}, blob(repo, p2, f) or {}
        r1, r2, rm = rows_of(a1), rows_of(a2), rows_of(res)
        for key, row in rm.items():
            for ed in ('128', '64'):
                nrows += 1
                got = block(row, ed)
                for side, src in (('first parent', r1), ('second parent', r2)):
                    base = src.get(key)
                    if base is None:
                        continue
                    for msg in losses(os.path.basename(f), block(base, ed), got, ed):
                        found.append('%s %s [%s]: %s (%s)' % (os.path.basename(f), key, ed, msg, side))
    if found:
        print('MERGE EVIDENCE: %d row-edition(s) lost evidence in %s across %d table(s):'
              % (len(found), sha[:7], len(set(x.split()[0] for x in found))))
        for line in found:
            print('   ' + line)
        return 2
    print('MERGE EVIDENCE: no row lost a read_run, a count or an instrument in %s (%d table(s) touched, %d row-editions compared against both parents)'
          % (sha[:7], len(files), nrows))
    return 0


if __name__ == '__main__':
    sys.exit(main())
