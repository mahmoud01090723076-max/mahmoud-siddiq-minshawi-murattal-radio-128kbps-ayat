"""Who owns each prose-only table, and whether a "none" in it is a measured zero.

A prose-only table carries rows and prose but no per-row read record: nothing in it can
be re-checked from the row, so its "none" answers rest on the author's word. Two things
must be printed beside each one: the owner, taken from the merge that brought the file
into main (not from memory), and whether that owner ever confirmed its box answered at
the moment it looked. An unconfirmed "none" is unknown, not zero.
"""
import json, os, re, subprocess, glob

CONF = 'tools/box_confirmed.json'
NONEISH = re.compile(r'\bnone\b|\bno rows?\b|\b0 rows?\b|nothing (?:to|found)|zero', re.I)


def owners():
    """file -> (sha, worker, subject) from the newest merge whose branch touched the file."""
    out = {}
    log = subprocess.run(['git', 'log', '--merges', '--name-only', '--diff-merges=first-parent',
                          '--pretty=FORMAT:%h %s'],
                         capture_output=True, text=True).stdout
    cur = None
    for line in log.splitlines():
        if line.startswith('FORMAT:'):
            cur = line[7:]
        elif line.strip():
            f = line.strip()
            if f in out or not f.startswith('work/spans_'):
                continue
            out[f] = cur
    res = {}
    for f, msg in out.items():
        sha = msg.split()[0]
        m = re.search(r'\bw[A-L]\b', msg)
        res[f] = (sha, m.group(0) if m else None, msg[9:].strip()[:70])
    return res


def prose_claims(doc):
    hits = []
    for k, v in doc.items():
        if isinstance(v, str) and NONEISH.search(v):
            hits.append((k, v.strip()[:100]))
    return hits


def main():
    conf = {}
    if os.path.exists(CONF):
        conf = json.load(open(CONF))
    own = owners()
    print('%-24s %5s %9s %-6s %-6s %s' % ('table', 'rows', 'prose/reads', 'owner', 'box?', 'the "none" it claims'))
    tally = {'attributed': 0, 'unattributed': 0, 'confirmed': 0, 'unknown': 0}
    for p in sorted(glob.glob('work/spans_*.json')):
        doc = json.load(open(p))
        files = doc.get('files') or []
        if not files:
            continue
        reads = prose = 0
        for r in files:
            for blk in ((r.get('read_counts') or {}).values() if isinstance(r.get('read_counts'), dict) else
                        ([r['read']] if isinstance(r.get('read'), dict) else [])):
                if not isinstance(blk, dict):
                    continue
                reads += 1
                if not any(isinstance(blk.get(k), (int, float))
                           for k in ('n', 'heard_words', 'count', 'expected', 'diff')):
                    prose += 1
        if not reads or not prose:
            continue
        sha, w, msg = own.get(p, (None, None, None))
        claims = prose_claims(doc)
        if not claims:
            continue
        c = 'yes' if w and w in conf else ('unknown' if w else 'no owner')
        tally['attributed' if w else 'unattributed'] += 1
        tally['confirmed' if c == 'yes' else 'unknown'] += 1
        print('%-24s %5d %4d/%4d %-6s %-6s %s' % (os.path.basename(p), len(files), prose, reads, w or '-', c,
                                              '; '.join('%s: %s' % h for h in claims[:2])))
    print('   tables with prose-only rows: %d attributed to a merge, %d unattributed'
          % (tally['attributed'], tally['unattributed']))
    print('   of the attributed, %d have an owner who confirmed its box answered when it looked;'
          ' %d do not, and their "none" is unknown, not zero'
          % (tally['confirmed'], tally['unknown']))
    if not conf:
        print('   no box confirmations on record in %s' % CONF)


if __name__ == '__main__':
    main()
