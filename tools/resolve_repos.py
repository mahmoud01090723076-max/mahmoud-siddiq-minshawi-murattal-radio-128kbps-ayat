"""Resolve the two repos' disagreements by precedence, and report what is left.

Precedence, in order:
  1. A block carrying a read record for that edition beats one that does not: an unexamined block
     cannot outvote a measured one.
  2. Between two records, the one carrying a measurement of the file on disk (a measured block, or a
     note saying so) beats one carrying only a stored number.
  3. Otherwise leave it. Do not invent a winner; report the residue.
The counts at each stage are the interesting part: they say how much of the drift is one tree never
being updated rather than two trees disagreeing.
"""
import json, os, sys

A = '/tmp/build/r128/work'
B = '/tmp/build/r64/work'
FIELDS = ('expected', 'expected_tokens', 'heard_words', 'n', 'diff', 'tail_gap', 'verdict')
MEASURED = ('measured_now', 'measured', 'energy_pass', 'measured_on_disk')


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
            out.setdefault('row', rd)
        else:
            for ed, b in rd.items():
                if isinstance(b, dict):
                    out.setdefault(ed, b)
    return out


def has_record(b):
    return bool(b.get('verdict') or b.get('heard_words') is not None or b.get('n') is not None)


def has_measurement(b):
    if any(k in b for k in MEASURED):
        return True
    note = str(b.get('note') or '') + ' ' + str(b.get('tail_gap_note') or '')
    return 'measured on the file on disk' in note or 'measured now' in note.lower()


def main():
    stage = {'0 structural': 0, '1 record vs none': 0, '2 measurement vs stored': 0, '3 residue': 0}
    residue = []
    for name in sorted(os.listdir(A)):
        if not name.startswith('spans_') or not name.endswith('.json'):
            continue
        pb = os.path.join(B, name)
        if not os.path.exists(pb):
            continue
        da, db = json.load(open(os.path.join(A, name))), json.load(open(pb))
        fa = {r.get('file'): r for r in da.get('files') or []}
        fb = {r.get('file'): r for r in db.get('files') or []}
        for f in set(fa) & set(fb):
            ba, bb = blocks(fa[f]), blocks(fb[f])
            for ed in set(ba) & set(bb):
                if ed in ('128', '64'):
                    stage['0 structural'] += 1
                    continue
                for k in FIELDS:
                    va, vb = ba[ed].get(k), bb[ed].get(k)
                    if va is None or vb is None or va == vb:
                        continue
                    ra, rb = has_record(ba[ed]), has_record(bb[ed])
                    if ra != rb:
                        stage['1 record vs none'] += 1
                    elif has_measurement(ba[ed]) != has_measurement(bb[ed]):
                        stage['2 measurement vs stored'] += 1
                    else:
                        stage['3 residue'] += 1
                        residue.append((name, f, ed, k, va, vb))
    total = sum(stage.values())
    print('contradictions %d' % total)
    for k, v in stage.items():
        print('   %-26s %d' % (k, v))
    print('residue: %d field(s) where neither side has evidence behind it' % len(residue))
    for r in residue[:15]:
        print('   %-22s %s [%s] %s: 128k %r vs 64k %r' % r)
    return 0


if __name__ == '__main__':
    sys.exit(main())
