"""Two numbers from the gate: what this branch introduces, and what main already carries.

A gate that blocks on pre-existing violations freezes work on a failing table, and the human response
is to stop running it. A gate that permits them teaches everyone that a red exit means nothing. So
the exit code is about the branch, and main's own debt is printed beside it as a named work item.
"""
import re, subprocess, sys


def counts(paths):
    out = subprocess.run(['python3', 'tools/spangate.py'] + paths, capture_output=True, text=True).stdout
    m = re.search(r'violations: (\d+) shape[^,]*, (\d+) judgement', out)
    pv = re.search(r'provenance: (\d+) row\(s\)', out)
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(pv.group(1)) if pv else 0)


def main():
    paths = sys.argv[1:]
    if not paths:
        print('usage: gate_delta.py WORK/spans_NNN.json [...]')
        return 2
    here = counts(paths)
    if here is None:
        print('FAIL: the gate produced no violation summary; a screen that cannot report is not a pass')
        return 2
    base = subprocess.run(['git', 'show', 'origin/main:' + paths[0]], capture_output=True, text=True).stdout
    import os, tempfile
    tmp = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False)
    tmp.write(base)
    tmp.close()
    there = counts([tmp.name])
    os.unlink(tmp.name)
    if there is None:
        print('   main carries no readable copy of %s, so pre-existing is 0 by absence, not by measurement' % paths[0])
        there = (0, 0, 0)
    delta = tuple(a - b for a, b in zip(here, there))
    print('   this branch: %d shape, %d judgement, %d provenance' % here)
    print('   main already: %d shape, %d judgement, %d provenance' % there)
    print('   introduced by this branch: %d shape, %d judgement, %d provenance' % delta)
    if any(d > 0 for d in delta):
        print('FAIL: this branch introduces violations; the exit code is about the branch, not about main')
        return 1
    print('PASS for this branch; main carries %d violation(s) of its own, which is a work item with an owner,'
          % sum(there))
    print('      not a reason to freeze the table and not a clean bill for it either')
    return 0


if __name__ == '__main__':
    sys.exit(main())
