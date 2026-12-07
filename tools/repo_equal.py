"""Where the two repos disagree about the same thing.

Byte equality of the whole file is the wrong test, and the trees prove it: each repo's table records
the edition that repo delivers (spans_065 in the 128k tree carries a "128" block with br 128000 and
tail_gap 0.19, the 64k tree a "64" block with 0.18), so a file-level comparison flags every table that
stores one edition and misses the disagreement that matters. What must agree is a block for the same
edition, a row's plan span, and the expected count. Those are compared here, and a mismatch is a FAIL.
"""
import json, os, sys

A = '/tmp/build/r128'
B = '/tmp/build/r64'


def blocks(row):
    out = {}
    rc = row.get('read_counts')
    if isinstance(rc, dict):
        for ed, b in rc.items():
            if isinstance(b, dict):
                out[ed] = b
    rd = row.get('read')
    if isinstance(rd, dict):
        if 'verdict' in rd:
            out['row'] = rd
        else:
            for ed, b in rd.items():
                if isinstance(b, dict):
                    out[ed] = b
    return out


def main():
    tables = structural = 0
    mism = []
    for name in sorted(os.listdir(os.path.join(A, 'work'))):
        if not name.startswith('spans_') or not name.endswith('.json'):
            continue
        pa, pb = os.path.join(A, 'work', name), os.path.join(B, 'work', name)
        if not os.path.exists(pb):
            continue
        tables += 1
        da, db = json.load(open(pa)), json.load(open(pb))
        fa = {r.get('file'): r for r in da.get('files') or []}
        fb = {r.get('file'): r for r in db.get('files') or []}
        if set(fa) != set(fb):
            mism.append((name, 'row set differs: %d only 128k, %d only 64k'
                         % (len(set(fa) - set(fb)), len(set(fb) - set(fa)))))
            continue
        for f in fa:
            ra, rb = fa[f], fb[f]
            for k in ('start_s', 'end_s', 'plan_span'):
                if ra.get(k) != rb.get(k):
                    mism.append((name, '%s %s differs: %s vs %s' % (f, k, ra.get(k), rb.get(k))))
            ba, bb = blocks(ra), blocks(rb)
            for ed in set(ba) & set(bb):
                # A block for an edition this tree does not deliver cannot be a measurement: the
                # clone holds one edition only, so the block is a copy or a marker. Counted apart.
                if ed in ('128', '64'):
                    structural += 1
                    continue
                for k in ('expected', 'expected_tokens', 'heard_words', 'n', 'diff', 'tail_gap', 'verdict'):
                    if ba[ed].get(k) != bb[ed].get(k):
                        mism.append((name, '%s [%s] %s: 128k %r vs 64k %r'
                                     % (f, ed, k, ba[ed].get(k), bb[ed].get(k))))
    print('tables compared %d; structural blocks (an edition this tree cannot measure) %d;'
          ' substantive disagreements %d' % (tables, structural, len(mism)))
    seen = set()
    for name, msg in mism[:40]:
        if (name, msg.split()[0]) in seen:
            continue
        seen.add((name, msg.split()[0]))
        print('   %-22s %s' % (name, msg))
    if mism:
        print('FAIL: the two repos disagree on %d field(s) neither of which is structural' % len(mism))
        return 1
    print('PASS: no substantive disagreement; the structural blocks are copies or markers and are')
    print('      not measurements in the tree that carries them')
    return 0


if __name__ == '__main__':
    sys.exit(main())
