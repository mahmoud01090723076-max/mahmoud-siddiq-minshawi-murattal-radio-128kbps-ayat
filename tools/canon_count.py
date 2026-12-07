"""Every surah's file count against the canonical Hafs ayah count, from a fixed table.

073 was delivered with 19 of its 20 ayat and nothing caught it: the surah's own header said 19
files and 19 ayat, and the gate checked the header against the rows. A header that is wrong
agrees with itself. So the count is checked against a table that cannot agree with the repo.

Convention: 001 is seven files with the isti'adha and basmala inside the first, so its file
count equals its ayah count. Every other surah carries one basmala file, <surah>000, which is
not an ayah. A surah present with fewer ayat than the canon is reported, never repaired here.
"""
import argparse, collections, subprocess, sys

CANON = [7,286,200,176,120,165,206,75,129,109,123,111,43,52,99,128,111,110,98,135,112,78,
         118,64,77,227,93,88,69,60,34,30,73,54,45,83,182,88,75,85,54,53,89,59,37,35,38,29,
         18,45,60,49,62,55,78,96,29,22,24,13,14,11,11,18,12,12,30,52,52,44,28,28,20,56,40,
         31,50,40,46,42,29,19,36,25,22,17,19,26,30,20,15,21,11,8,8,19,5,8,8,11,11,8,3,9,5,
         4,7,3,6,3,5,4,5,6]
assert len(CANON) == 114


def counts(paths):
    by = collections.defaultdict(list)
    for p in paths:
        n = p.rsplit('/', 1)[-1]
        if n.endswith('.mp3') and n[:3].isdigit():
            by[int(n[:3])].append(n)
    return by


def audit(by, partial=()):
    rows = []
    for s in sorted(by):
        names = sorted(by[s])
        has_basmala = any(n.endswith('000.mp3') for n in names)
        ayat = len(names) - (1 if has_basmala and s != 1 else 0)
        if ayat != CANON[s - 1]:
            rows.append({'surah': s, 'files': len(names), 'basmala': has_basmala,
                         'ayat_present': ayat, 'canon': CANON[s - 1],
                         'delta': ayat - CANON[s - 1], 'partial': s in partial})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default='.')
    ap.add_argument('--ref', default='origin/main')
    ap.add_argument('--dir', help='audit a directory of files instead of a git ref')
    ap.add_argument('--partial', type=int, action='append', default=[],
                    help='surah known to be delivered in part so far; still reported, marked')
    ap.add_argument('--json')
    a = ap.parse_args()
    if a.dir:
        import os
        paths = [os.path.join(a.dir, n) for n in os.listdir(a.dir)]
    else:
        r = subprocess.run(['git', '-C', a.repo, 'ls-tree', '-r', '--name-only', a.ref],
                           capture_output=True, text=True)
        if r.returncode:
            print(r.stderr.strip() or 'git ls-tree failed'); return 2
        paths = r.stdout.split()
    by = counts(paths)
    rows = audit(by, set(a.partial))
    print(f'{a.ref if not a.dir else a.dir}: {len(by)} surah(s), '
          f'{sum(len(v) for v in by.values())} files, {len(rows)} disagree(s) with the canon')
    for r in rows:
        tag = ' (declared partial)' if r['partial'] else ''
        print(f"  {r['surah']:03d}: {r['ayat_present']} ayat present of {r['canon']} "
              f"({r['delta']:+d}) in {r['files']} files, basmala file {r['basmala']}{tag}")
    if a.json:
        import json; json.dump(rows, open(a.json, 'w'), indent=1)
    hard = [r for r in rows if not r['partial']]
    return 1 if hard else 0


if __name__ == '__main__':
    sys.exit(main())
