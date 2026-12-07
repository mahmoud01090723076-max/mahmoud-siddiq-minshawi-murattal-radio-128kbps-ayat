#!/usr/bin/env python3
"""Acceptance test for read evidence: every row-edition is read, a stamp, hollow, negative or missing.

This tool does not define "stamp" or "hollow" itself. It imports tools/coverage.py, which holds the
one definition the gate and the report use, so the two can never drift apart. If coverage.py is not
beside this file the tool refuses to run rather than inventing a second definition.

Agreement with the gate is therefore a tautology, not a corroboration. Two tools that share one
definition cannot disagree, so a clean run here says only that nothing has drifted between this file
and coverage.py - never that a row was read. The independent check on a row is the row's own
transcript, and no amount of agreement between these two replaces it.

  read      a positive verdict with a count, tokens and a named instrument, not stamped
  stamp     a verdict whose count was copied onto the row rather than measured there
            (edition_block flag, a note that says stamped, a replaced instrument, or whole_file_asr
            with no per-row count)
  hollow    a positive verdict with no count, no tokens or no named instrument
  negative  a verdict outside clean/cleared/stands (unsettled, unexamined, waivered, ...)
  missing   no block at all

Prints one line per table that carries anything but reads, then a summary. Exit 0 when the tree has
no stamp, hollow, negative or missing row-edition; exit 2 when it has any; exit 1 when it cannot run.

    python3 tools/stampcheck.py            # whole tree
    python3 tools/stampcheck.py --quiet    # summary and the offending rows only
"""
import glob
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_gate():
    path = os.path.join(HERE, 'coverage.py')
    if not os.path.exists(path):
        print('stampcheck: tools/coverage.py is not beside this tool; refusing to define a second '
              'notion of a stamp')
        return None
    spec = importlib.util.spec_from_file_location('coverage_gate', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def flags(gate, block):
    """Return the set of defects on one row-edition. Stamp and hollow are counted independently,
    the way coverage.py counts them, because a block can be both."""
    if not isinstance(block, dict) or not block.get('verdict'):
        return {'missing'}
    if block.get('verdict') not in gate.GOOD_SET:
        return {'negative'}
    out = set()
    if gate.stamp_reason(block):
        out.add('stamp')
    if gate.is_hollow(block):
        out.add('hollow')
    return out or {'read'}


def main(argv):
    quiet = '--quiet' in argv
    gate = load_gate()
    if gate is None:
        return 1
    root = os.path.dirname(HERE)
    tables = sorted(glob.glob(os.path.join(root, 'work', 'spans_*.json')))
    if not tables:
        print('stampcheck: no work/spans_*.json found under %s' % root)
        return 1
    kinds = ('read', 'stamp', 'hollow', 'negative', 'missing')
    tot = {ed: dict.fromkeys(kinds, 0) for ed in ('128', '64')}
    bad = []
    for path in tables:
        try:
            doc = json.load(open(path, encoding='utf-8'))
        except Exception as exc:
            print('stampcheck: cannot read %s: %s' % (path, exc))
            return 1
        per = {ed: dict.fromkeys(kinds, 0) for ed in ('128', '64')}
        for row in doc.get('files') or []:
            for ed in ('128', '64'):
                kinds_here = flags(gate, gate.row_block(row, ed))
                for kind in kinds_here:
                    per[ed][kind] += 1
                    tot[ed][kind] += 1
                    if kind != 'read':
                        bad.append((os.path.basename(path), row.get('file'), ed, kind))
        if not quiet and any(per[ed][k] for ed in per for k in ('stamp', 'hollow', 'missing')):
            print('%-26s 128 read %4d stamp %3d hollow %3d negative %3d missing %3d | '
                  '64 read %4d stamp %3d hollow %3d negative %3d missing %3d'
                  % (os.path.basename(path), per['128']['read'], per['128']['stamp'], per['128']['hollow'],
                     per['128']['negative'], per['128']['missing'], per['64']['read'], per['64']['stamp'],
                     per['64']['hollow'], per['64']['negative'], per['64']['missing']))
    print('STAMPCHECK 128 read %d stamp %d hollow %d negative %d missing %d | '
          '64 read %d stamp %d hollow %d negative %d missing %d'
          % (tot['128']['read'], tot['128']['stamp'], tot['128']['hollow'], tot['128']['negative'],
             tot['128']['missing'], tot['64']['read'], tot['64']['stamp'], tot['64']['hollow'],
             tot['64']['negative'], tot['64']['missing']))
    blocking = [b for b in bad if b[3] in ('stamp', 'hollow', 'missing')]
    for name, fn, ed, kind in blocking[:40]:
        print('  %s %s [%s] %s' % (name, fn, ed, kind))
    if len(blocking) > 40:
        print('  ... and %d more' % (len(blocking) - 40))
    return 0 if not blocking else 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
