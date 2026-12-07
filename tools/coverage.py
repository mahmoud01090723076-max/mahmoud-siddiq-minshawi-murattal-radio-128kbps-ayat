"""Per-part coverage: rows expected, rows present, and row-editions without a positive verdict.

The artefact to check any coverage claim against. A part is CLOSED when every ayah of its map range
has a row and both editions carry a positive verdict (clean, cleared or stands). A row whose edition
block is missing yields no verdict, which is not a positive verdict, so absence opens a part; it never
closes one. That is the whole test, and it is per row-edition, not per table.

Two things this is written to survive:
  - tables are not named by surah. Five span tables are named spans_037_part50.json, spans_043_part56.json,
    spans_045_part56.json, spans_057_part62.json and spans_073020.json, and spans_063.json holds rows of
    another surah. Any sweep that enumerates spans_001..spans_NNN by number is blind to those, so this
    reads every work/spans_*.json and keys rows by the row's own file name.
  - a part spans several surahs, so a part's rows can sit in a table named for a different surah.

Usage: python3 tools/coverage.py [--repo .] [--closed]
  default prints one line per part; --closed prints only the closed parts, one per line, and the count.
"""
import collections
import glob
import json
import os
import sys


GOOD = ('clean', 'cleared', 'stands')
NEG_WORDS = {'waivered', 'waived', 'unresolved', 'unexamined', 'unsettled', 'pending', 'open'}


def load_counts(repo):
    path = os.path.join(repo, 'tools', 'ayah_counts.json')
    if not os.path.exists(path):
        raise FileNotFoundError(2, 'No such file', path)
    return json.load(open(path))['ayah_count']


def held_out(repo):
    """Parts held out of the closed count while a known audio fault stands.

    tools/held_out.json names them with the reason. A part held out is printed as held, not closed and
    not open, so the count cannot claim a part whose audio is known wrong - the same absence-reads-as-
    health failure this file exists to prevent."""
    path = os.path.join(repo, 'tools', 'held_out.json')
    if not os.path.exists(path):
        return {}
    return json.load(open(path)).get('parts') or {}


def closed_set(repo, rows, mp, counts):
    held = held_out(repo)
    out = set()
    for m in mp:
        want = []
        for s in range(m['s1'], m['s2'] + 1):
            a1 = m['a1'] if s == m['s1'] else 1
            a2 = m['a2'] if s == m['s2'] else int(counts['%03d' % s])
            want += ['%03d%03d.mp3' % (s, a) for a in range(a1, a2 + 1)]
        ok = True
        for k in want:
            r = rows.get(k)
            if r is None:
                ok = False
                break
            b = r.get('read_counts') or r.get('read') or {}
            for ed in ('128', '64'):
                blk = b.get(ed)
                if not isinstance(blk, dict) or blk.get('verdict') not in GOOD:
                    ok = False
                    break
            if not ok:
                break
            for ed in ('128', '64'):
                blk = b.get(ed)
                if isinstance(blk, dict) and blk.get('verdict') in GOOD:
                    cnt = blk.get('n') if blk.get('n') is not None else blk.get('heard_words')
                    tok = (blk.get('expected') if blk.get('expected') is not None else blk.get('expected_tokens')) \
                        or blk.get('transcript') or blk.get('first_heard') or blk.get('counted')
                    inst = blk.get('instrument') or blk.get('counted_by') or blk.get('reader')
                    if cnt is None or not tok or not inst:
                        ok = False
                        break
            if not ok:
                break
            # a classification field that contradicts the verdict opens the part, so a waiver cannot
            # hide beside a positive verdict
            words = {r.get(f) for f in ('head_class', 'class', 'classification', 'count_status', 'token_status')}
            hw = r.get('head_waiver')
            if isinstance(hw, dict):
                words.add(hw.get('class'))
            if any(isinstance(w, str) and w.lower() in NEG_WORDS for w in words):
                ok = False
                break
        if ok and str(m['part']) not in held:
            out.add(m['part'])
    return out


def gate(repo):
    """Refuse a push that lowers a part's closed count or edits a verdict without a new read.

    --against <ref> is the tree the push is measured against (usually origin/main). Exit 2 when a part
    leaves the closed set, 3 when a row's verdict changed with no change to the block's instrument,
    transcript or note, 4 when a row disappeared or appeared under an existing part's range."""
    import subprocess
    ref = sys.argv[sys.argv.index('--against') + 1] if '--against' in sys.argv else 'origin/main'
    try:
        counts = load_counts(repo)
    except FileNotFoundError as e:
        print('GATE cannot judge: %s is missing, so this branch predates the canonical counts and its'
              ' coverage cannot be computed. Rebase onto current main; this is a stale base, not a bad edit.' % e.filename)
        return 5
    mp = json.load(open(os.path.join(repo, 'tools', 'map.json')))
    now, _ = load_rows(repo)
    was, _ = load_rows(repo, ref)
    c_now, c_was = closed_set(repo, now, mp, counts), closed_set(repo, was, mp, counts)
    rc = 0
    lost = sorted(c_was - c_now)
    if lost:
        print('GATE FAIL closed count dropped: %d -> %d, parts lost %s' % (len(c_was), len(c_now), lost))
        rc = 2
    else:
        print('GATE ok closed count %d -> %d' % (len(c_was), len(c_now)))
    # a closed count that differs between the two clones is not a count, it is a bug report
    if '--other' in sys.argv:
        other = sys.argv[sys.argv.index('--other') + 1]
        try:
            o_counts = load_counts(other)
            o_rows, _ = load_rows(other)
            o_mp = json.load(open(os.path.join(other, 'tools', 'map.json')))
            c_other = closed_set(other, o_rows, o_mp, o_counts)
            if c_other != c_now:
                print('GATE FAIL the two clones disagree on the closed count: this repo %d, %s %d'
                      % (len(c_now), other, len(c_other)))
                print('   only here: %s | only there: %s'
                      % (sorted(c_now - c_other), sorted(c_other - c_now)))
                rc = rc or 6
            else:
                print('GATE ok both clones agree on the closed count: %d' % len(c_now))
            # the closed count agreeing is not the trees agreeing: compare every table byte for byte
            import subprocess as _s2
            mine = {}
            for p2 in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
                mine[os.path.basename(p2)] = open(p2, 'rb').read()
            theirs = {}
            for p2 in sorted(glob.glob(os.path.join(other, 'work', 'spans_*.json'))):
                theirs[os.path.basename(p2)] = open(p2, 'rb').read()
            diff_t = sorted(k for k in set(mine) | set(theirs) if mine.get(k) != theirs.get(k))
            if diff_t:
                print('GATE FAIL %d table(s) differ between the clones: %s' % (len(diff_t), diff_t))
                rc = rc or 11
            else:
                print('GATE ok every span table is byte-identical in both clones (%d tables)' % len(mine))
        except FileNotFoundError as e:
            print('GATE cannot compare clones: %s is missing in %s' % (e.filename, other))
            rc = rc or 5
    # a note that describes work the tree does not contain is worse than no note
    bad_audio = []
    import subprocess as _sp
    # which edition this clone holds, so a [64] claim is checked against the 64k clone's file and a
    # [128] claim against the 128k clone's. Without --other the local clone is used for both, which is
    # only correct when the clone holds the edition in question.
    other = sys.argv[sys.argv.index('--other') + 1] if '--other' in sys.argv else None
    clone_ed = None
    if '--clone-edition' in sys.argv:
        clone_ed = sys.argv[sys.argv.index('--clone-edition') + 1]
    if clone_ed is None:
        # without --other, learn this clone's edition from a file it holds, so a [64] block is never
        # hashed against a 128k file just because the process happens to be standing in the 128k clone
        for name in ('001001.mp3', '002000.mp3', '005001.mp3'):
            here = os.path.join(repo, name)
            if not os.path.exists(here):
                continue
            b0 = _sp.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                          'stream=bit_rate', '-of', 'csv=p=0', here], capture_output=True, text=True).stdout.strip()
            if b0 == '128000':
                clone_ed = '128'
            elif b0 == '64000':
                clone_ed = '64'
            if clone_ed:
                break
    if clone_ed is None and other:
        probe = ['012043.mp3', '001001.mp3', '002000.mp3']
        for name in probe:
            here, there = os.path.join(repo, name), os.path.join(other, name)
            if os.path.exists(here) and os.path.exists(there):
                bh = _sp.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                              'stream=bit_rate', '-of', 'csv=p=0', here], capture_output=True, text=True).stdout.strip()
                bt = _sp.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                              'stream=bit_rate', '-of', 'csv=p=0', there], capture_output=True, text=True).stdout.strip()
                if (bh, bt) == ('128000', '64000'):
                    clone_ed = '128'
                elif (bh, bt) == ('64000', '128000'):
                    clone_ed = '64'
                if clone_ed:
                    break
    def audio_path(name, ed):
        if other and clone_ed and ed != clone_ed:
            return os.path.join(other, name)
        return os.path.join(repo, name)

    def checkable(ed):
        # a [64] block cannot be checked in the 128k clone unless the 64k clone is given: hashing the
        # 128k file of that name and calling it a mismatch is the edition-scoping defect again
        return (other is not None) or (clone_ed is None) or (ed == clone_ed)
    import hashlib
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        note = str(d.get('edition_note') or '')
        if 're-encod' not in note and 'reencod' not in note:
            continue
        ed = '64' if '64k edition' in note else ('128' if '128k edition' in note else None)
        if ed is None:
            continue
        want_br = '64000' if ed == '64' else '128000'
        for r in d.get('files') or []:
            path = audio_path(r['file'], ed)
            if not os.path.exists(path):
                continue
            out = _sp.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0',
                           '-show_entries', 'stream=bit_rate', '-of', 'csv=p=0', path],
                          capture_output=True, text=True).stdout.strip()
            if out and out != want_br:
                bad_audio.append((r['file'], ed, out, want_br))
    # where a row records the file's own sha256 and size, the file in that edition's clone must match:
    # a re-encode that merely probes at the right bitrate still fails this, and a clobbered file that
    # was never re-encoded fails it too
    bad_hash = []
    unchecked = 0
    import re as _re
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        for r in d.get('files') or []:
            b = r.get('read_counts') or r.get('read') or {}
            for ed in ('128', '64'):
                blk = b.get(ed) if isinstance(b.get(ed), dict) else {}
                audio = r.get(ed) if isinstance(r.get(ed), dict) else {}
                want_sha = None
                want_sz = None
                for src in (audio, blk):
                    for k2, v2 in src.items():
                        if isinstance(v2, str) and _re.fullmatch(r'[0-9a-f]{64}', v2):
                            want_sha = v2
                        if isinstance(v2, int) and ('byte' in k2.lower() or 'size' in k2.lower()):
                            want_sz = v2
                if not want_sha and not want_sz:
                    unchecked += 1
                    continue
                if not checkable(ed):
                    unchecked += 1
                    continue
                path = audio_path(r['file'], ed)
                if not os.path.exists(path):
                    bad_hash.append((r['file'], ed, 'missing file', 'present'))
                    continue
                if want_sz and int(want_sz) != os.path.getsize(path):
                    bad_hash.append((r['file'], ed, 'size %d' % os.path.getsize(path), str(want_sz)))
                    continue
                if want_sha:
                    h = hashlib.sha256(open(path, 'rb').read()).hexdigest()
                    if h != want_sha:
                        bad_hash.append((r['file'], ed, 'sha ' + h[:16], want_sha[:16]))
    if bad_hash:
        print('GATE FAIL %d file(s) do not match the sha256/size their row records (%d row-editions could not be checked, no sha recorded):' % (len(bad_hash), unchecked))
        for k, ed, got, want in bad_hash[:20]:
            print('   %s [%s] file has %s, row records %s' % (k, ed, got, want))
        rc = rc or 8
    else:
        print('GATE ok every row that records a sha256 or a size matches its file (%d row-editions could not be checked: no sha recorded)' % unchecked)
    # a verdict with nothing behind it is a claim, not a measurement: no count, no tokens or transcript,
    # no instrument. Such a row is unread, not cleared, and it does not close its part.
    hollow = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        bad_here = 0
        for r in d.get('files') or []:
            b = r.get('read_counts') or r.get('read') or {}
            for ed in ('128', '64'):
                blk = b.get(ed)
                if not isinstance(blk, dict) or blk.get('verdict') not in GOOD:
                    continue
                cnt = blk.get('n') if blk.get('n') is not None else blk.get('heard_words')
                tok = (blk.get('expected') if blk.get('expected') is not None else blk.get('expected_tokens')) \
                    or blk.get('transcript') or blk.get('first_heard') or blk.get('counted')
                inst = blk.get('instrument') or blk.get('counted_by') or blk.get('reader')
                missing = []
                if cnt is None:
                    missing.append('count')
                if not tok:
                    missing.append('tokens/transcript')
                if not inst:
                    missing.append('instrument')
                if missing:
                    bad_here += 1
                    hollow.append((os.path.basename(tbl), r['file'], ed, blk.get('verdict'), ','.join(missing)))
        if bad_here:
            pass
    if hollow:
        per = {}
        for t, f, ed, v, m in hollow:
            per[t] = per.get(t, 0) + 1
        print('GATE FAIL %d row-edition(s) carry a verdict with nothing behind it (per table: %s):'
              % (len(hollow), ', '.join('%s %d' % (k, v) for k, v in sorted(per.items()))))
        for t, f, ed, v, m in hollow[:15]:
            print('   %s %s [%s] %s with no %s' % (t, f, ed, v, m))
        rc = rc or 13
    else:
        print('GATE ok every verdict carries a count, tokens or a transcript, and an instrument')
    # a header is a stamp, not evidence: recompute every count from the rows and fail when it disagrees
    stamp_bad = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        for ed in ('128', '64'):
            h = None
            rbe = d.get('read_by_edition')
            if isinstance(rbe, dict) and isinstance(rbe.get(ed), dict):
                h = rbe[ed]
            else:
                for k2 in ('read_%s' % ed, 'read'):
                    v2 = d.get(k2)
                    if isinstance(v2, dict) and str(v2.get('edition')) == ed:
                        h = v2
                        break
            if not h:
                continue
            n = clean = 0
            for r in d.get('files') or []:
                b = r.get('read_counts') or r.get('read') or {}
                blk = b.get(ed)
                if isinstance(blk, dict) and blk.get('verdict') and blk.get('verdict') != 'unexamined':
                    n += 1
                    if blk.get('verdict') == 'clean':
                        clean += 1
            for fld, got in (('files_read', n), ('clean', clean)):
                if fld in h and h[fld] != got:
                    stamp_bad.append((os.path.basename(tbl), ed, fld, h[fld], got))
    if stamp_bad:
        print('GATE FAIL %d stored header count(s) disagree with the rows they describe:' % len(stamp_bad))
        for t, ed, fld, stored, got in stamp_bad[:20]:
            print('   %s [%s] %s stored %s, rows say %s' % (t, ed, fld, stored, got))
        rc = rc or 12
    else:
        print('GATE ok every stored header count matches the rows')
    # a block that records the other edition's bitrate is a contradiction on its face: the copied-block
    # fault wrote the 128k measurement into the 64 block, and no audio is needed to see it
    br_bad = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        for r in d.get('files') or []:
            b = r.get('read_counts') or r.get('read') or {}
            for ed, want in (('128', '128000'), ('64', '64000')):
                got = None
                for cand in (b.get(ed), r.get(ed)):
                    if isinstance(cand, dict):
                        got = cand.get('br') or cand.get('bit_rate') or cand.get('audio_bit_rate')
                        if got:
                            break
                if got is None:
                    continue
                if str(got) != want:
                    br_bad.append((r['file'], ed, str(got), want))
    if br_bad:
        print('GATE FAIL %d block(s) record a bitrate that belongs to the other edition:' % len(br_bad))
        for k, ed, got, want in br_bad[:20]:
            print('   %s [%s] records br %s, the edition is %s' % (k, ed, got, want))
        rc = rc or 10
    # a classification field that contradicts a positive verdict fails the row: the waiver lived in a
    # different field from the verdict, so the verdict check never saw it
    NEG = NEG_WORDS
    contra = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        for r in d.get('files') or []:
            b = r.get('read_counts') or r.get('read') or {}
            for ed in ('128', '64'):
                blk = b.get(ed)
                if not isinstance(blk, dict) or blk.get('verdict') not in GOOD:
                    continue
                words = set()
                for fld in ('head_class', 'class', 'classification', 'count_status', 'token_status'):
                    if isinstance(r.get(fld), str):
                        words.add(r[fld])
                hw = r.get('head_waiver')
                if isinstance(hw, dict) and isinstance(hw.get('class'), str):
                    words.add(hw['class'])
                bad = sorted(w for w in words if w.lower() in NEG)
                if bad:
                    contra.append((r['file'], ed, blk.get('verdict'), ','.join(bad)))
    if contra:
        print('GATE FAIL %d row-edition(s) carry a positive verdict beside a contradicting classification:' % len(contra))
        for k, ed, v, w in contra[:20]:
            print('   %s [%s] verdict %s beside %s' % (k, ed, v, w))
        rc = rc or 9
    for k, r in now.items():
        b = r.get('read_counts') or r.get('read') or {}
        for ed, want_br in (('128', '128000'), ('64', '64000')):
            blk = b.get(ed)
            if not isinstance(blk, dict):
                continue
            note = ' '.join(str(blk.get(f) or '') for f in ('edition_note', 'note'))
            if 're-encod' not in note and 'reencod' not in note:
                continue
            path = os.path.join(repo, k)
            if not os.path.exists(path):
                continue
            import subprocess
            out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0',
                                  '-show_entries', 'stream=bit_rate', '-of', 'csv=p=0', path],
                                 capture_output=True, text=True).stdout.strip()
            if out and out != want_br:
                bad_audio.append((k, ed, out, want_br))
    if bad_audio:
        print('GATE FAIL %d file(s) carry a re-encode note but the file is not that encode:' % len(bad_audio))
        for k, ed, got, want in bad_audio[:20]:
            print('   %s [%s] probes %s bps, the note says %s' % (k, ed, got, want))
        rc = rc or 7
    # a table write that drops a read block the ref already had is the hand-written-table hazard:
    # it nulls the other edition or wipes a decision, and no verdict "changed" so the checks above miss it
    lost = []
    for k, o in was.items():
        ob = o.get('read_counts') or o.get('read') or {}
        r = now.get(k)
        nb = (r.get('read_counts') or r.get('read') or {}) if r else {}
        for ed in ('128', '64'):
            pblk, nblk = ob.get(ed), nb.get(ed)
            pr = isinstance(pblk, dict) and (pblk.get('verdict') and pblk.get('verdict') != 'unexamined'
                                             or pblk.get('instrument') and pblk.get('instrument') != 'unknown')
            nr = isinstance(nblk, dict) and (nblk.get('verdict') and nblk.get('verdict') != 'unexamined'
                                             or nblk.get('instrument') and nblk.get('instrument') != 'unknown')
            if pr and not nr:
                lost.append((k, ed, pblk.get('verdict') if isinstance(pblk, dict) else None,
                             nblk.get('verdict') if isinstance(nblk, dict) else None))
    if lost:
        print('GATE FAIL %d row-edition(s) lost a read the ref already had:' % len(lost))
        for k, ed, a, b in lost[:20]:
            print('   %s [%s] was %s, now %s' % (k, ed, a, b))
        rc = rc or 4
    else:
        print('GATE ok no read lost against the ref')
    unread = []
    for k, r in now.items():
        o = was.get(k)
        if o is None:
            continue
        b, ob = r.get('read_counts') or r.get('read') or {}, o.get('read_counts') or o.get('read') or {}
        for ed in ('128', '64'):
            n, p = b.get(ed), ob.get(ed)
            if not isinstance(n, dict) or not isinstance(p, dict):
                continue
            if n.get('verdict') != p.get('verdict'):
                evid = ('instrument', 'transcript', 'note', 'counted_from', 'counted_by', 'reader')
                if all(n.get(e) == p.get(e) for e in evid):
                    unread.append((k, ed, p.get('verdict'), n.get('verdict')))
    if unread:
        print('GATE FAIL %d row-edition(s) changed verdict with no new read behind it:' % len(unread))
        for k, ed, a, b in unread[:40]:
            print('   %s [%s] %s -> %s' % (k, ed, a, b))
        rc = rc or 3
    else:
        print('GATE ok no verdict changed without a new read')
    print('EXIT %d' % rc)
    return rc


def load_rows(repo, ref=None):
    """Rows of every work/spans_*.json, keyed by the row's own file name.

    With a ref, the tables are read out of that commit (git show) instead of the worktree, so the
    same function can compare a branch against main."""
    import subprocess
    rows = {}
    tables = collections.Counter()
    if ref:
        names = subprocess.run(['git', '-C', repo, 'ls-tree', '-r', '--name-only', ref],
                               capture_output=True, text=True).stdout.split()
        paths = [n for n in names if n.startswith('work/spans_') and n.endswith('.json')]
    else:
        paths = [p for p in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json')))]
    for p in paths:
        if ref:
            blob = subprocess.run(['git', '-C', repo, 'show', '%s:%s' % (ref, p)],
                                  capture_output=True, text=True).stdout
            d = json.loads(blob) if blob.strip() else {}
        else:
            d = json.load(open(p))
        for f in d.get('files') or []:
            rows[f['file']] = f
            tables[os.path.basename(p)] += 1
    return rows, tables


def main():
    repo = '.'
    if '--repo' in sys.argv:
        repo = sys.argv[sys.argv.index('--repo') + 1]
    if '--gate' in sys.argv:
        return gate(repo)
    counts = load_counts(repo)
    mp = json.load(open(os.path.join(repo, 'tools', 'map.json')))
    rows, tables = load_rows(repo)
    good = GOOD

    def verdict(name, ed):
        r = rows.get(name)
        if r is None:
            return None
        b = r.get('read_counts') or r.get('read') or {}
        blk = b.get(ed)
        return blk.get('verdict') if isinstance(blk, dict) else None

    closed = []
    held = held_out(repo)
    print('part rows_expected rows_present no_positive_128 no_positive_64 state')
    tot = collections.Counter()
    for m in mp:
        want = []
        for s in range(m['s1'], m['s2'] + 1):
            a1 = m['a1'] if s == m['s1'] else 1
            a2 = m['a2'] if s == m['s2'] else int(counts['%03d' % s])
            want += ['%03d%03d.mp3' % (s, a) for a in range(a1, a2 + 1)]
        present = [k for k in want if k in rows]
        bad = {ed: sum(1 for k in present if verdict(k, ed) not in good) for ed in ('128', '64')}
        is_closed = len(present) == len(want) and bad['128'] == 0 and bad['64'] == 0
        state = 'closed' if is_closed else 'open'
        if str(m['part']) in held:
            state = 'held: %s' % held[str(m['part'])]
            is_closed = False
        if is_closed:
            closed.append(m['part'])
        tot['want'] += len(want)
        tot['present'] += len(present)
        print('%4d %13d %12d %16d %16d %s'
              % (m['part'], len(want), len(present), bad['128'], bad['64'], state))
    # the report and the gate must not disagree: closed means what closed_set says, including the
    # contradiction rule, so a waiver cannot show as closed in one place and open in the other
    closed = [p for p in closed if p in closed_set(repo, rows, mp, counts)]
    print('')
    print('closed parts: %d of %d' % (len(closed), len(mp)))
    print('closed: %s' % closed)
    print('ayahs: map wants %d, %d present, %d missing' % (tot['want'], tot['present'], tot['want'] - tot['present']))
    print('span tables read: %d, holding %d rows' % (len(tables), sum(tables.values())))
    print('tables not named spans_NNN.json: %s'
          % [t for t in sorted(tables) if not (t.startswith('spans_') and t[6:9].isdigit() and t[9:] == '.json')])
    return 0


if __name__ == '__main__':
    sys.exit(main())
