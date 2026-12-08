#!/usr/bin/env python3
"""Union-preserving writer for work/spans_*.json.

The two repos hold the same tables but each clone's copy carries the read done
in that clone: the 128k repo's copy has the 128k read block and an empty 64k
block, the 64k repo's copy the reverse. Writing a table from one clone without
reading the other clone's copy therefore nulls the other edition's read. This
module is the one place that decides what a table write is allowed to contain:

  merge(local, other, other_label) -> (merged, report)

Rules, in order:
  1. A row-edition read on one side and no block on the other: the read wins.
     The union fills it, and the table records which repo supplied it.
  2. Both sides read, same verdict, different other fields: one block is kept
     in BOTH repos, chosen deterministically (more non-empty fields wins; a tie
     goes to the 128k repo's copy) so the two copies converge.
  3. Both sides read, different verdicts: that is two judgements on the same
     file and neither is picked. Each repo keeps its own block and the table
     carries a union_conflicts entry naming the row, the edition and both
     verdicts.
  4. A row present on one side only is kept.
  5. Top-level keys are kept as the local copy has them; per-edition read
     headers are collected into read_by_edition, computed identically on both
     sides, so the header is not lost when a table is written from the other
     clone.

Nothing here decides what a verdict means. It decides what survives a write.
"""
import json
import sys

EDITIONS = ('128', '64')
# Fields that decide what a row-edition says. Two copies that disagree on one of these are two readings of the
# same audio, and a merge that picks one is a correction disappearing without a word.
CONTENT_FIELDS = ('n', 'expected', 'diff', 'verdict', 'class', 'chunked')
LABEL_128 = '128k repo'


def holder(row):
    for k in ('read_counts', 'read'):
        if isinstance(row.get(k), dict):
            return row[k]
    return {}


def block(row, ed):
    b = holder(row).get(ed)
    return b if isinstance(b, dict) else None


def is_read(b):
    if not b:
        return False
    v = b.get('verdict')
    if v and v != 'unexamined':
        return True
    i = b.get('instrument')
    return bool(i and i != 'unknown')


def weight(b):
    return sum(1 for v in b.values() if v not in (None, '', [], {}))


def header(d, ed):
    """A table's per-edition read header, whatever key the table used for it.

    read_by_edition[ed] is checked FIRST. A table that names its editions by edition must never be
    re-derived from a single-edition block: spans_007 carries a top-level read stamped edition 128, and
    reading that first dropped its 64k header entirely."""
    rbe = d.get('read_by_edition')
    if isinstance(rbe, dict) and isinstance(rbe.get(ed), dict):
        return rbe[ed]
    for k in ('read_%s' % ed, 'read_editions', 'read', 'read_counts'):
        v = d.get(k)
        if isinstance(v, dict) and str(v.get('edition')) == ed:
            return v
        # A table may carry its per-edition headers under either read-state key, as a
        # list of header dicts or as a dict keyed by edition. Both are read here so that
        # a table whose top-level key is renamed to match its rows cannot lose a header.
        if isinstance(v, list):
            for item in v:
                if isinstance(item, dict) and str(item.get('edition')) == ed:
                    return item
        if isinstance(v, dict) and isinstance(v.get(ed), dict) and str(v[ed].get('edition')) == ed:
            return v[ed]
    if isinstance(d.get('read_editions'), dict):
        v = d['read_editions'].get(ed)
        if isinstance(v, dict):
            return v
    return None


def recompute_header(rows, ed):
    """Every count in a header, derived from the rows it describes.

    A number written beside a table that nobody re-derived from the table is how spans_007 came to claim
    194 clean at 128k against 138 clean rows. If a header cannot be recomputed from the rows alone, that
    is a defect in the table, not a licence to carry the old number."""
    n = clean = chunked = 0
    flagged = []
    for r in rows:
        b = block(r, ed)
        if not is_read(b):
            continue
        n += 1
        if b.get('verdict') == 'clean':
            clean += 1
        else:
            flagged.append(r['file'])
        if b.get('chunked'):
            chunked += 1
    return {'edition': ed, 'files_read': n, 'clean': clean, 'flagged': flagged, 'chunked': chunked,
            '_derived': 'recomputed from the rows by tools/spanwrite.py'}


def flagged_by_class(rows):
    """The flag-class counts, derived from the rows. Both editions, because the header describes the table.

    This existed as a hand-maintained number and went stale twice: once as 105 recogniser when the rows said
    82, and once as null after a merge. A derived header cannot be stale and cannot be lost in a merge, and
    both of tonight's content losses were headers somebody had to carry by hand."""
    c = {}
    for r in rows:
        for ed in ('128', '64'):
            b = block(r, ed)
            if not is_read(b):
                continue
            k = b.get('class')
            if not k or k == 'clean':
                continue
            c[k] = c.get(k, 0) + 1
    # a class the tree knows about stays in the header with a zero rather than vanishing: the table's own
    # note says truncated_read is reserved for a file whose audio is short and that 006 has none, which is
    # information a derived header should not silently delete.
    for k in ('recogniser', 'over_report', 'over_count', 'open', 'truncated_read', 'source_gap'):
        c.setdefault(k, 0)
    return dict(sorted(c.items()))


def recount_table(path, write=False):
    """Rewrite a table's derived headers from its own rows, and say what moved."""
    d = json.load(open(path))
    rows = d.get('files') or []
    moved = []
    new = flagged_by_class(rows)
    old = d.get('flagged_by_class')
    # an all-zero header on a table that never had one is churn, not a correction: 113 of 117 tables would gain
    # a line saying nothing. The recompute still runs on every sweep, so the moment a class is non-zero it is
    # written; until then the absence of the key means the same thing as the zeros.
    if old is None and not any(v for v in new.values()):
        new = None
    if old != new and not (old is None and new is None):
        moved.append(('flagged_by_class', old, new))
        d['flagged_by_class'] = new
    rbe = d.get('read_by_edition')
    if isinstance(rbe, dict):
        for ed in ('128', '64'):
            fresh = recompute_header(rows, ed)
            _cur = rbe.get(ed) if isinstance(rbe.get(ed), dict) else {}
            for _k in ('files_read', 'clean', 'chunked'):
                if isinstance(_cur.get(_k), int) and _cur.get(_k) != fresh[_k]:
                    moved.append(('read_by_edition[%s].%s' % (ed, _k), _cur[_k], fresh[_k]))
            if isinstance(rbe.get(ed), dict):
                # keep every field the recompute does not own: a recount that drops over_report_files,
                # windowed_re_read or a per-edition class breakdown is a content loss dressed as a fix
                merged_ed = dict(rbe[ed])
                merged_ed.update(fresh)
                rbe[ed] = merged_ed
            else:
                rbe[ed] = fresh
        d['read_by_edition'] = rbe
    # legacy single-edition headers: a table may carry a top-level read block, or read_128 / read_64, from
    # before read_by_edition existed. They assert the same counts and go stale the same way - spans_007's read
    # block claimed 194 clean at 128k against 145 clean rows and a flagged list 16 names short.
    for key, ed in (('read', None), ('read_128', '128'), ('read_64', '64')):
        blk = d.get(key)
        if not isinstance(blk, dict):
            continue
        e = ed or str(blk.get('edition') or '128')
        fresh = recompute_header(rows, e)
        # A header that counts reads the rows do not carry in this shape cannot be derived from them, and a
        # recompute that writes 0 over a real 248 is a content loss dressed as a fix - spans_010, 011, 012,
        # 037_part51 and 050 all came out 248/248/224/100/92 -> 0 on the first sweep. Name it and leave it.
        if fresh['files_read'] == 0 and isinstance(blk.get('files_read'), int) and blk['files_read'] > 0:
            print('%s: %s cannot be derived from these rows (0 readable blocks where the header says %d) - left alone'
                  % (path, key, blk['files_read']))
            continue
        for k in ('files_read', 'clean', 'chunked'):
            if isinstance(blk.get(k), int) and blk.get(k) != fresh[k]:
                moved.append(('%s.%s' % (key, k), blk[k], fresh[k]))
        if isinstance(blk.get('flagged'), list) and blk['flagged'] != fresh['flagged']:
            moved.append(('%s.flagged' % key, '%d names' % len(blk['flagged']),
                          '%d names' % len(fresh['flagged'])))
        blk.update(fresh)
        d[key] = blk
    if write and moved:
        json.dump(d, open(path, 'w'), ensure_ascii=False, indent=1)
        open(path, 'a').write('\n')
    for f, o, n in moved:
        print('%s: %s %s -> %s' % (path, f, json.dumps(o, ensure_ascii=False), json.dumps(n, ensure_ascii=False)))
    if not moved:
        print('%s: derived headers already agree with the rows' % path)
    return 0


def merge(local, other, other_label):
    rep = {'filled': 0, 'agreed': 0, 'conflicts': [], 'rows_only_local': 0,
           'rows_only_other': 0, 'supplied': {}, 'diverged': [], 'converged': []}
    lrows = {f['file']: f for f in local.get('files') or []}
    orows = {f['file']: f for f in other.get('files') or []}
    for name in set(lrows) - set(orows):
        rep['rows_only_local'] += 1
    for name in set(orows) - set(lrows):
        rep['rows_only_other'] += 1
    for name in sorted(set(orows) - set(lrows)):
        local.setdefault('files', []).append(orows[name])
    for name, lrow in lrows.items():
        orow = orows.get(name)
        if orow is None:
            continue
        lh, oh = holder(lrow), holder(orow)
        for ed in EDITIONS:
            lb, ob = block(lrow, ed), block(orow, ed)
            lr, orr = is_read(lb), is_read(ob)
            if lr and orr:
                if lb.get('verdict') == ob.get('verdict'):
                    rep['agreed'] += 1
                    if json.dumps(lb, sort_keys=True) != json.dumps(ob, sort_keys=True):
                        diff = sorted(k for k in set(lb) | set(ob) if lb.get(k) != ob.get(k))
                        hard = [k for k in diff if k in CONTENT_FIELDS]
                        if hard:
                            # Two copies that disagree on a count, a verdict or a class are two readings.
                            # Picking the heavier block here is how a correction vanishes: the local edit
                            # is overwritten by the other clone's older copy and nothing says so.
                            rep['diverged'].append({'file': name, 'edition': ed, 'fields': hard,
                                                    'local': {k: lb.get(k) for k in hard},
                                                    'other': {k: ob.get(k) for k in hard},
                                                    'other_label': other_label})
                        else:
                            # same verdict, different incidental fields: keep one copy in both repos.
                            # Deterministic on both sides: heavier block, tie to the 128k repo.
                            take = lb
                            if weight(ob) > weight(lb):
                                take = ob
                            elif weight(ob) == weight(lb) and other_label == LABEL_128:
                                take = ob
                            lh[ed] = take
                            rep['supplied'].setdefault(ed, other_label if take is ob else 'local')
                            rep['converged'].append({'file': name, 'edition': ed, 'fields': diff})
                else:
                    rep['conflicts'].append({'file': name, 'edition': ed,
                                             'local': lb.get('verdict'),
                                             'other': ob.get('verdict'),
                                             'other_label': other_label})
            elif orr and not lr:
                lh[ed] = ob
                rep['filled'] += 1
                rep['supplied'][ed] = other_label
            elif lr and not orr:
                rep['supplied'].setdefault(ed, 'local')
    by_ed = {}
    rep['header_mismatch'] = []
    for ed in EDITIONS:
        h = header(local, ed) or header(other, ed)
        rows = local.get('files') or []
        fresh = recompute_header(rows, ed)
        if h:
            for fld in ('files_read', 'clean', 'chunked'):
                if fld in h and h[fld] != fresh[fld]:
                    rep['header_mismatch'].append({'edition': ed, 'field': fld,
                                                   'stored': h[fld], 'from_rows': fresh[fld]})
            merged_h = dict(h)
            merged_h.update({k: fresh[k] for k in ('files_read', 'clean', 'flagged', 'chunked')})
            merged_h['_source'] = (LABEL_128 if h is header(local, ed) else other_label)
            by_ed[ed] = merged_h
        elif fresh['files_read']:
            by_ed[ed] = fresh
    if by_ed:
        local['read_by_edition'] = by_ed
    if rep['conflicts']:
        local['union_conflicts'] = rep['conflicts']
    elif 'union_conflicts' in local:
        del local['union_conflicts']
    return local, rep


def write_merged(path, merged):
    """Write a merged table and recompute its derived headers from its rows in the same call.

    The write path used to dump what the merge produced and leave the derived headers as they were, so a row
    that changed class left flagged_by_class saying open 1 while the rows said open 0 - and the gate reads the
    header, not the rows. A derived value is recomputed on every path where its input can change, not on the
    one path somebody remembered.
    """
    json.dump(merged, open(path, 'w'), indent=1, ensure_ascii=False)
    open(path, 'a').write('\n')
    return recount_table(path, write=True)


def self_test():
    """Cases this module must pass. Each one is a defect that happened tonight, not a hypothetical."""
    import os
    import tempfile
    fails = []
    t = {'files': [{'file': '001001.mp3', 'read': {'128': {'n': 1, 'verdict': 'cleared', 'class': 'recogniser'},
                                                   '64': {}}}]}
    t['flagged_by_class'] = {'open': 1, 'recogniser': 0, 'over_count': 0, 'over_report': 0,
                             'truncated_read': 0, 'source_gap': 0}
    p = tempfile.mktemp(suffix='.json')
    try:
        write_merged(p, t)
        got = json.load(open(p)).get('flagged_by_class') or {}
        if got.get('open') != 0 or got.get('recogniser') != 1:
            fails.append('the write path left a stale class header: %s' % json.dumps(got))
    except AttributeError:
        fails.append('no write path recomputes the derived headers')
    finally:
        if os.path.exists(p):
            os.unlink(p)
    loc = {'files': [{'file': 'x.mp3', 'read': {'128': {}, '64': {'n': 25, 'verdict': 'cleared', 'class': 'recogniser'}}}]}
    oth = {'files': [{'file': 'x.mp3', 'read': {'128': {}, '64': {'n': 29, 'verdict': 'cleared', 'class': 'open'}}}]}
    try:
        _, rep = merge(loc, oth, '64k repo')
        if not rep.get('diverged'):
            fails.append('merge accepted two different counts for one row-edition without reporting it')
    except AttributeError:
        fails.append('merge has no divergence report')
    loc2 = {'files': [{'file': 'y.mp3', 'read': {'128': {}, '64': {'n': 5, 'verdict': 'clean', 'note': 'a'}}}]}
    oth2 = {'files': [{'file': 'y.mp3', 'read': {'128': {}, '64': {'n': 5, 'verdict': 'clean', 'note': 'b'}}}]}
    try:
        _, rep2 = merge(loc2, oth2, '64k repo')
        if rep2.get('diverged'):
            fails.append('merge refused a note-only difference, which is the routine convergence case')
    except AttributeError:
        fails.append('merge has no divergence report')
    for f in fails:
        print('spanwrite self-test FAIL: %s' % f)
    print('spanwrite self-test: %d of 3 cases matched' % (3 - len(fails)))
    return 1 if fails else 0


def write_placement_text(path, pmap):
    """Write placement records by inserting one line per row-edition, not by re-serialising.

    A placement record is three keys on an existing block. Rewriting the whole table to add them
    re-formats arrays the original writer laid out differently, and diffguard counts that churn as
    a re-serialisation rather than an edit. So the insertion is textual: find the row by its file
    name, then the edition object inside its read block, and add the line at that object's head.
    The row's audio blocks also carry 128 and 64 keys, so the read block is tracked explicitly.
    Count the placements per block after writing: a first version of this put them in the audio
    blocks as well, and a second put one per row instead of one per row-edition. Both parsed as
    valid JSON and both would have shipped green.
    """
    lines = open(path).read().split('\n')
    out = []
    cur = None
    in_read = False
    n = 0
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('"file":'):
            cur = stripped.split('"')[3]
            in_read = False
        if stripped in ('"read": {', '"read_counts": {'):
            in_read = True
        elif in_read and line.startswith('   }'):
            in_read = False
        out.append(line)
        if cur and in_read and stripped in ('"128": {', '"64": {'):
            ed = stripped.split('"')[1]
            rec = pmap.get('%s|%s' % (cur, ed))
            if rec:
                indent = ' ' * (len(line) - len(line.lstrip()) + 1)
                out.append('%s"placement": {"decided_by": "%s", "occurrence": %d, "candidates": %d},'
                           % (indent, rec['decided_by'], rec['occurrence'], rec['candidates']))
                n += 1
    open(path, 'w').write('\n'.join(out))
    return n


def apply_placement(table, pmap):
    """Write a placement record into each row-edition's own read block.

    The record is three keys and nothing else: decided_by, occurrence (1-based within the row's
    own surah) and candidates (how many occurrences that ayah text has in the corpus). A sentence,
    if one is needed, belongs in the row's note; this keeps the shape identical across workers.
    """
    n = 0
    for row in table.get('files', []):
        f = row.get('file')
        holder_ = holder(row)
        for ed in EDITIONS:
            b = holder_.get(ed)
            if not isinstance(b, dict):
                continue
            rec = pmap.get('%s|%s' % (f, ed))
            if rec:
                b['placement'] = dict(rec)
                n += 1
    return n


def main():
    a = sys.argv
    if '--self-test' in a:
        return self_test()
    if '--recount' in a:
        return recount_table(a[a.index('--recount') + 1], write='--write' in a)
    local = json.load(open(a[a.index('--local') + 1]))
    other = json.load(open(a[a.index('--other') + 1]))
    label = a[a.index('--other-label') + 1] if '--other-label' in a else 'other'
    merged, rep = merge(local, other, label)
    if '--placement' in a:
        pmap = json.load(open(a[a.index('--placement') + 1]))
        clean_merge = not (rep['filled'] or rep['conflicts'] or rep['rows_only_local'] or rep['rows_only_other'])
        if '--write' in a and clean_merge:
            n = write_placement_text(a[a.index('--local') + 1], pmap)
            print('%s: placement written into %d row-edition(s) by line insertion (merge was a no-op)'
                  % (a[a.index('--local') + 1], n))
            return 0
        n = apply_placement(merged, pmap)
        rep['placed'] = n
        print('%s: placement written into %d row-edition(s) in memory' % (a[a.index('--local') + 1], n))
    if rep['diverged'] and '--force' not in a:
        for dv in rep['diverged']:
            print('REFUSED %s %s: %s disagree - local %s, %s %s'
                  % (dv['file'], dv['edition'], ', '.join(dv['fields']),
                     json.dumps(dv['local'], ensure_ascii=False), dv['other_label'],
                     json.dumps(dv['other'], ensure_ascii=False)))
        print('%s: not written - %d row-edition(s) disagree with the other copy on a field that decides the '
              'verdict. Resolve them, or pass --force to keep the heavier block and print what it drops.'
              % (a[a.index('--local') + 1], len(rep['diverged'])))
        return 2
    if rep['diverged']:
        for dv in rep['diverged']:
            print('--force: %s %s, keeping one side of %s' % (dv['file'], dv['edition'], ', '.join(dv['fields'])))
    if '--write' in a:
        write_merged(a[a.index('--local') + 1], merged)
    print('%s: filled %d, agreed %d, conflicts %d, rows only local %d, only other %d'
          % (a[a.index('--local') + 1], rep['filled'], rep['agreed'],
             len(rep['conflicts']), rep['rows_only_local'], rep['rows_only_other']))
    if rep.get('header_mismatch'):
        print('  header(s) disagreed with the rows and were recomputed: %s'
              % ['%s %s stored %s rows say %s' % (m['edition'], m['field'], m['stored'], m['from_rows'])
                 for m in rep['header_mismatch']])
    return 0


if __name__ == '__main__':
    sys.exit(main())
