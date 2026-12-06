"""Count flagged files and their classification across every spans file on a branch.

    python3 tools/adjudicate_report.py --ref origin/main

Each read block's flagged files are counted once per edition. A file is classified from its
own `adjudicated` entry when the block has one; otherwise from the block's `flagged_note` or
`method` text if that text names the file; otherwise it is UNNAMED, which is an open flag.
Categories are keyword reads of the text, so the output is a count to check, not a verdict.
"""
import argparse, json, re, subprocess, sys


def sh(c):
    return subprocess.run(c, shell=True, capture_output=True, text=True).stdout


def classify(text):
    t = text.lower()
    if 'source gap' in t: return 'source_gap'
    if 'truncat' in t or 'stopped' in t or 'chunk' in t: return 'truncated_read'
    if 'boundary' in t or 'misjoin' in t or 'neighbour' in t or 'neighbor' in t: return 'boundary_fault'
    if 'recognis' in t or 'recognizer' in t or 'heard' in t or 'mangl' in t or 'respell' in t \
       or 'cleared' in t or 'split' in t: return 'recogniser'
    return 'unclassified'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ref', default='origin/main')
    ap.add_argument('--json-out')
    a = ap.parse_args()
    names = [n for n in sh('git ls-tree -r --name-only %s' % a.ref).split()
             if re.match(r'work/spans_.*\.json$', n)]
    totals = {}
    rows = []
    for n in sorted(names):
        d = json.loads(sh('git show %s:%s' % (a.ref, n)) or '{}')
        blocks = [(k, v) for k, v in d.items() if k == 'read' or k.startswith('read_')]
        counts = {}
        unnamed = []
        for k, v in blocks:
            if not isinstance(v, dict):
                continue
            prose = ' '.join(str(v.get(x) or '') for x in ('flagged_note', 'method', 'note'))
            adj = v.get('adjudicated') or {}
            for f in (v.get('flagged') or []):
                if f in adj:
                    c = classify(str(adj[f]))
                else:
                    stem = f.replace('.mp3', '')
                    if stem in prose or f in prose:
                        i = prose.find(stem)
                        c = classify(prose[max(0, i - 60):i + 260])
                    else:
                        c = 'unnamed'
                        unnamed.append((k, f))
                counts[c] = counts.get(c, 0) + 1
                totals[c] = totals.get(c, 0) + 1
        rows.append({'spans': n, 'surah': d.get('surah'), 'flagged': sum(counts.values()),
                     'by_category': counts, 'unnamed': unnamed})
    print(json.dumps({'totals': totals, 'files': rows}, ensure_ascii=False, indent=1))
    if a.json_out:
        json.dump({'totals': totals, 'files': rows}, open(a.json_out, 'w'), ensure_ascii=False, indent=1)


main()
