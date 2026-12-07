#!/usr/bin/env python3
"""Gate a span table against the read-record schema.

Two violation classes, counted separately:
  SHAPE      a field is missing or under a different name. A spelling.
  JUDGEMENT  a verdict outside the four values, a non-zero diff with verdict clean,
             or a non-zero diff with no note. A decision that went missing.

Exits non-zero when any violation is found. With --require-reads, a file carrying no
per-row read record is also a failure (exit 2): a gate must not pass a file it never read.
"""
import json, sys, os, hashlib, subprocess

VERDICTS = {'clean', 'cleared', 'stands', 'unsettled'}
LEDGER_FIELDS = ['surah', 'edition', 'tree_sha', 'span_sha', 'instrument', 'joins_total',
                 'joins_measured', 'part_boundaries_excluded', 'hard', 'thin', 'nearby',
                 'adjudicated', 'verdict', 'measured_at', 'measured_by']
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
    if '--ledger' in sys.argv[1:]:
        av = sys.argv[1:]
        def opt(name, default=None):
            return av[av.index(name) + 1] if name in av else default
        return ledger_mode(opt('--ledger'), opt('--repo', '.'), opt('--tree', 'HEAD'))
    args = [a for a in sys.argv[1:] if a != '--require-reads']
    require = '--require-reads' in sys.argv[1:]

# ---------------------------------------------------------------- sweep ledger
# A sweep is a fact in the tree, not a claim in a message. An entry is good only for
# the tree it names and the span table it read; if the span table changed since, the
# entry is stale and the surah reads unswept. Appended, never rewritten.

def _git(repo, *args):
    r = subprocess.run(['git', '-C', repo] + list(args), capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write('sweepcheck: git %s failed: %s\n' % (' '.join(args), r.stderr.strip()))
        sys.exit(2)
    return r.stdout


def _blob_sha256(repo, tree, path):
    r = subprocess.run(['git', '-C', repo, 'show', '%s:%s' % (tree, path)], capture_output=True)
    if r.returncode != 0:
        return None
    return hashlib.sha256(r.stdout).hexdigest()


def _is_ancestor(repo, a, b):
    return subprocess.run(['git', '-C', repo, 'merge-base', '--is-ancestor', a, b]).returncode == 0


def ledger_mode(ledger_path, repo, tree):
    if not os.path.exists(ledger_path):
        sys.stderr.write('sweepcheck: no ledger at %s - refusing to call anything swept\n' % ledger_path)
        return 2
    try:
        doc = json.load(open(ledger_path))
    except Exception as e:
        sys.stderr.write('sweepcheck: ledger is not JSON (%s) - refusing to pass\n' % e)
        return 2
    entries = doc.get('entries')
    if not isinstance(entries, list):
        sys.stderr.write('sweepcheck: ledger has no entries list - refusing to pass\n')
        return 2
    bad = 0
    for i, e in enumerate(entries):
        miss = [f for f in LEDGER_FIELDS if f not in e]
        if miss:
            print('LEDGER-BAD entry %d: missing %s' % (i, ','.join(miss)))
            bad += 1
            continue
        if e['joins_measured'] != e['joins_total'] - e['part_boundaries_excluded']:
            print('LEDGER-BAD entry %d %s: joins_measured %s != %s - %s (a seam was skipped without saying so)'
                  % (i, e['surah'], e['joins_measured'], e['joins_total'], e['part_boundaries_excluded']))
            bad += 1
        if e['nearby'] and not e['adjudicated']:
            print('LEDGER-BAD entry %d %s: %s NEARBY with no adjudication' % (i, e['surah'], e['nearby']))
            bad += 1
        if e['verdict'] not in ('swept', 'partial', 'failed'):
            print('LEDGER-BAD entry %d %s: verdict %r is not swept/partial/failed' % (i, e['surah'], e['verdict']))
            bad += 1
    surahs = sorted({l.split()[0][:3] for l in _git(repo, 'ls-tree', '-r', '--name-only', tree).split('\n')
                     if l.endswith('.mp3')})
    swept = stale = unswept = 0
    for s in surahs:
        cur = _blob_sha256(repo, tree, 'work/spans_%s.json' % s)
        cand = [e for e in entries if e.get('surah') == s]
        live = [e for e in cand if e.get('span_sha') == cur and _is_ancestor(repo, e['tree_sha'], tree)]
        if live:
            e = sorted(live, key=lambda x: x['measured_at'])[-1]
            swept += 1
            print('SWEPT     %s  %s  %d/%d joins  H%d T%d N%d  on %s' % (
                s, e['edition'], e['joins_measured'], e['joins_total'],
                e['hard'], e['thin'], e['nearby'], e['tree_sha'][:12]))
        elif cand:
            stale += 1
            print('STALE     %s  %d entr(ies) exist but none for this span table on this tree' % (s, len(cand)))
        else:
            unswept += 1
            print('UNSWEPT   %s  no ledger entry' % s)
    print('')
    print('%d surah(s) on %s: %d swept, %d stale, %d unswept; %d malformed entr(ies)'
          % (len(surahs), tree[:12], swept, stale, unswept, bad))
    return 1 if (stale or unswept or bad) else 0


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
