#!/usr/bin/env python3
"""Guard a merge request's table writes: a diff must be the change, and it must not make main's debt worse.

Two failures this catches, both seen on wL's branches on 2026-12-07:

  churn       a table rewritten in a different serialisation - every key re-sorted - so a four-row edit
              arrives as 8,347 changed lines. A reviewer cannot see the change inside that, and anything
              else in the same commit hides in it. Each table is written in its own canonical form
              (indent 1, key order kept), so changed lines stay proportional to changed rows.
  regression  a table taken from the other clone's copy, or an older snapshot, carries the other tree's
              rows: stamped or hollow row-editions go UP against origin/main. A branch may leave main's
              debt where it is or reduce it; a write that increases it is a revert wearing a commit.

Usage, inside the clone whose branch is being merged:
    python3 tools/diffguard.py [--against origin/main] [--tolerance 60]

Exit 0 when every changed table is proportional and none increases stamp/hollow; exit 2 otherwise.
"""
import argparse, glob, json, os, subprocess, sys


def load_gate():
    here = os.path.dirname(os.path.abspath(__file__))
    spec_path = os.path.join(here, 'coverage.py')
    if not os.path.exists(spec_path):
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location('coverage_gate', spec_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(*args):
    return subprocess.run(['git'] + list(args), capture_output=True, text=True).stdout


def blocks(doc):
    return {r.get('file'): r for r in (doc.get('files') or [])}


def counts(gate, doc):
    stamp = hollow = 0
    for r in doc.get('files') or []:
        for ed in ('128', '64'):
            b = gate.row_block(r, ed)
            if not isinstance(b, dict) or b.get('verdict') not in gate.GOOD_SET:
                continue
            if gate.stamp_reason(b):
                stamp += 1
            if gate.is_hollow(b):
                hollow += 1
    return stamp, hollow


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--against', default='origin/main')
    ap.add_argument('--tolerance', type=float, default=60.0,
                    help='changed lines allowed per changed row (a row block is ~30 lines)')
    a = ap.parse_args()
    gate = load_gate()
    if gate is None:
        print('diffguard: tools/coverage.py is not beside this file; refusing to invent its definitions')
        return 1
    ref = a.against
    numstat = git('diff', '--numstat', ref, '--', 'work/spans_*.json')
    changed = []
    for line in numstat.splitlines():
        add, dele, path = line.split('\t', 2)
        if add == '-' or dele == '-':
            continue
        changed.append((path, int(add), int(dele)))
    if not changed:
        print('DIFFGUARD ok no table changed against %s' % ref)
        return 0
    bad = []
    for path, add, dele in sorted(changed):
        try:
            now = json.loads(open(path, encoding='utf-8').read())
        except Exception as exc:
            bad.append(('unreadable', path, str(exc)))
            continue
        old_txt = git('show', '%s:%s' % (ref, path))
        old = json.loads(old_txt) if old_txt.strip() else {'files': []}
        nb, ob = blocks(now), blocks(old)
        touched = [f for f in nb if f not in ob or json.dumps(nb[f], sort_keys=True) != json.dumps(ob[f], sort_keys=True)]
        lines = add + dele
        allowance = a.tolerance * max(len(touched), 1) + 100
        if lines > allowance:
            bad.append(('churn', path, '%d changed lines for %d changed row(s) (allowance %d): the table was '
                                       're-serialised, not edited' % (lines, len(touched), int(allowance))))
        s_now, h_now = counts(gate, now)
        s_old, h_old = counts(gate, old)
        if s_now > s_old:
            bad.append(('regression', path, 'stamped row-editions %d -> %d (+%d)' % (s_old, s_now, s_now - s_old)))
        if h_now > h_old:
            bad.append(('regression', path, 'row-editions with no per-row count %d -> %d (+%d)'
                        % (h_old, h_now, h_now - h_old)))
        print('   %-26s rows %3d changed, lines %5d (allowance %5d), stamps %d -> %d, hollow %d -> %d'
              % (os.path.basename(path), len(touched), lines, int(allowance), s_old, s_now, h_old, h_now))
    if bad:
        print('DIFFGUARD FAIL %d table(s):' % len(bad))
        for kind, path, why in bad:
            print('   %-10s %-26s %s' % (kind, os.path.basename(path), why))
        return 2
    print('DIFFGUARD ok every changed table is proportional to its rows and leaves main\'s stamp/hollow counts no worse')
    return 0


if __name__ == '__main__':
    sys.exit(main())
