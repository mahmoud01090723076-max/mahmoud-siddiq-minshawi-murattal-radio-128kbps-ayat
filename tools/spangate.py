#!/usr/bin/env python3
"""Gate a span table against the read-record schema.

Two violation classes, counted separately:
  SHAPE      a field is missing or under a different name. A spelling.
  JUDGEMENT  a verdict outside the four values, a non-zero diff with verdict clean,
             or a non-zero diff with no note. A decision that went missing.

Classification, so nobody re-derives it:
  spangate gates RECORD branches. An AUDIO branch carries the audio gate and its
  record shape is reported, not enforced. Exit 2 on a record branch means the table
  has no per-row read record and is not adjudicated by this instrument - it is not a
  failure of the audio and must never be quoted as a pass.

Every invocation runs a self-test over four cases (missing file, zero rows, short
rows, good table) before it touches your files. If the self-test fails the gate exits
3 and says so: an instrument that cannot fail is not an instrument.

Provenance rules, added after a night of verdicts that meant "a decision was recorded":
  a CLEAN row must name the instrument that produced its count and the transcript it
  came from; a whole-file transcript is eligible, a windowed or truncated one is not.
  a CLEARED row must carry a note naming its evidence class (whole-file, re-read,
  named pair, fused/duplicated, window, waveform, cache, strict-edge/tail); a note that
  names none of them is a template and is not a clearance.
  UNEXAMINED is a legal verdict and never satisfies a clean-required check.

Boundary rules, from three real cut defects in one night (033:53|54 early, 063:4|5 early,
042:14|15 late):
  PAIR TEST. A file whose first heard token matches the previous ayah's text better than its
  own opening is a boundary that MIGHT be wrong. False-positive classes, excluded by name:
  muqatta at letter level, a vocative split off, a fused conjunction or preposition, merged
  or split tokens, recogniser orthography.
  SILENCE TEST. A cut inside speech cannot leave silence behind it. A file that ends with its
  own last speech and 0.45 s or more of silence after it was not cut inside that word.
  A cut defect loses a CONTIGUOUS head or tail; a gap in the MIDDLE of an ayah with the file
  fully covered is a recogniser gap, not a cut.
  A duration-per-word screen divides by the EXPECTED token count, never by the read's own.
  A DURATION ARGUMENT IS DECISIVE ONLY WHEN THE IMPLIED WORDS PER SECOND EXCEEDS THE
  FASTEST EXACT READ IN THE SAME SURAH. Otherwise it is a screen, not a proof: a file that
  could hold the words says nothing about whether it does. Rates for the surahs where this was
  applied: 014 0.838 words/s (014038), 015 0.823 (015032), 016 0.848 (016073).
  INSTRUMENT IDENTITY. A read record must carry the reader's faster_whisper version, its
  ctranslate2 version, the model.bin sha256 and its intra_threads, as fields or inside the
  instrument string - intra_threads (or cpu_threads) because it is the one setting shown to change
  the answer between boxes, and the fleet pin is 4 with the CPU model beside it. cut_part also writes catalogue_s, master_measured_s, master_probed_s and
  master_tolerance_s into every table it cuts: the evidence that the master was whole.
  A comparison between two records whose three values differ is refused (--compare, exit 13),
  because two installs are two instruments: ctranslate2 4.9.x changed the int8 CPU path, so the
  same script on the same audio decodes differently across builds. A record that carries no
  versions cannot be compared with anything (exit 14) - it is unversioned, not equal.
Run it with --pair.

Exits non-zero when any violation is found. With --require-reads, a file carrying no
per-row read record is also a failure (exit 2): a gate must not pass a file it never read.
An exit 2 names what it found, not only what it wanted - "read recorded as a boolean on
121 rows" and "no per-row read record" are different facts about different work.
"""
import json, sys, os, re, hashlib, subprocess, glob

VERDICTS = {'clean', 'cleared', 'stands', 'unsettled', 'unexamined'}
# 'unexamined' says nobody looked. It is a true answer and it never satisfies a
# clean-required check: a vocabulary that cannot say "nobody looked" gets a lie instead.
EVIDENCE = ['whole-file', 'whole file', 're-read', 'reread', 'named pair', 'fused', 'duplicat',
            'window', 'waveform', 'strict-edge', 'tail', 'cache']
LEDGER_FIELDS = ['surah', 'edition', 'tree_sha', 'span_sha', 'instrument', 'joins_total',
                 'joins_measured', 'part_boundaries_excluded', 'hard', 'thin', 'nearby',
                 'adjudicated', 'verdict', 'measured_at', 'measured_by']
FIELDS = ['n', 'expected', 'diff', 'chunked', 'tail_gap', 'verdict', 'note']

# A transcript field that carries a READER FAILURE is not a transcript. One table stored
# "FAILED:empty" as the text of a windowed read and then carried a count against it; a
# transcript that exists is not the same as a transcript that says something. The row is
# refused, not cleared, because there is nothing to count and nothing to compare.
TRANSCRIPT_FAILURE = re.compile(r'FAILED|Traceback|\bempty\b|^none$|^null$|^0 ?bytes?$', re.I)


def rows_of(doc):
    """Yield (file, edition, record) for every per-row read record in the table.

    Three shapes are accepted, because three have been written:
      row['read'][ed] / row[ed]['read']  a per-edition read block with a verdict
      row['read_counts'][ed]             heard_words, expected_tokens, diff, chunked, tail_gap
    A row with read_counts but no verdict is clean by implication when diff is 0:
    demanding a verdict string nobody writes only teaches people to invent one.
    """
    for r in doc.get('files') or []:
        name = r.get('file', '?')
        if isinstance(r.get('read'), dict) and 'verdict' in r['read']:
            yield name, doc.get('edition', '?'), _norm_first_tokens(r['read'])
        elif isinstance(r.get('read'), dict):
            for ed, rd in r['read'].items():
                if isinstance(rd, dict):
                    yield name, ed, _norm_first_tokens(rd)
        elif isinstance(r.get('read_counts'), dict) or 'read_expected_tokens' in r:
            adj = r.get('adjudication') if isinstance(r.get('adjudication'), dict) else {}
            expected = r.get('read_expected_tokens')
            blocks = r.get('read_counts') if isinstance(r.get('read_counts'), dict) else {}
            if not blocks:
                blocks = {'row': {}}
            for ed, blk in blocks.items():
                blk = blk if isinstance(blk, dict) else {}
                diff = blk.get('diff')
                verdict = blk.get('verdict') or adj.get('verdict')
                if verdict is None and diff == 0:
                    verdict = 'clean'
                def _first(*vals):
                    for v in vals:
                        if isinstance(v, str) and v.strip():
                            return v
                    return None
                yield name, ed, {
                    'n': blk.get('heard_words'),
                    'expected': blk.get('expected_tokens', expected),
                    'diff': diff,
                    'chunked': blk.get('chunked'),
                    'tail_gap': blk.get('tail_gap'),
                    'verdict': verdict,
                    'note': blk.get('note') or r.get('read_note') or '',
                    # carry provenance through the normaliser. Dropping it here made the
                    # checker report "no instrument named" on rows that name one, which is
                    # a gate fault wearing a row fault's message.
                    'instrument': _first(blk.get('instrument'), blk.get('counted_by'), blk.get('reader'),
                                         r.get('instrument'), r.get('counted_by'), r.get('reader'),
                                         doc.get('instrument'), doc.get('reader')),
                    'transcript': _first(blk.get('transcript'), blk.get('counted_from'), blk.get('source'),
                                         r.get('transcript'), r.get('counted_from'), r.get('source'),
                                         doc.get('transcript'), doc.get('counted_from')),
                    # The four token fields must survive this branch too. Dropping them
                    # here made every table written with read_counts look unscreenable -
                    # 71 of 105 tables "carrying no tokens" was this fault, not the data.
                    'first_heard': _first(blk.get('first_heard'), blk.get('first'), blk.get('first_word'), r.get('first_heard')),
                    'first_expected': _first(blk.get('first_expected'), blk.get('exp_first'), r.get('first_expected')),
                    'last_heard': _first(blk.get('last_heard'), blk.get('last'), blk.get('last_word'), r.get('last_heard')),
                    'last_expected': _first(blk.get('last_expected'), blk.get('exp_last'), r.get('last_expected')),
                }
        else:
            for ed in ('128', '64'):
                blk = r.get(ed)
                if isinstance(blk, dict) and isinstance(blk.get('read'), dict):
                    yield name, ed, _norm_first_tokens(blk['read'])


def _norm_first_tokens(rd):
    """Three generations of field name for the same two facts.

    first_heard / first_expected are canonical; first / exp_first and first_word /
    expected_first are what earlier tables wrote. A normaliser that drops them makes the
    pair test report "0 rows screened" on a table where every row carries its opening
    token, and counts the whole table as backfill - a gate fault wearing a row fault's
    message, which is the same fault this file already carries a comment about.
    """
    if not isinstance(rd, dict):
        return rd
    out = dict(rd)
    for canon, aliases in (('first_heard', ('first', 'first_word', 'heard_first')),
                           ('first_expected', ('exp_first', 'expected_first')),
                           ('last_heard', ('last', 'last_word', 'heard_last')),
                           ('last_expected', ('exp_last', 'expected_last'))):
        if not out.get(canon):
            for k in aliases:
                if out.get(k):
                    out[canon] = out[k]
                    break
    return out


BACKFILL = [0]

def check(path):
    doc = json.load(open(path))
    shape, judge, prov, seen = [], [], [], 0
    cleared_notes = []
    # A sample-count mismatch larger than the 48-sample tolerance outranks any verdict.
    # The count is arithmetic; a clearance is a judgement. 003:153|154 carried a delta of
    # -1,920,776 samples and passed because its read verdict was clean.
    DELTA_TOL = 48
    for r in doc.get('files') or []:
        nm = r.get('file')
        for ed in ('128', '64'):
            blocks = []
            for holder in (r, r.get('read') if isinstance(r.get('read'), dict) else None,
                           r.get('read_counts') if isinstance(r.get('read_counts'), dict) else None):
                if isinstance(holder, dict) and isinstance(holder.get(ed), dict):
                    blocks.append(holder[ed])
            for b in blocks:
                d = b.get('delta')
                if isinstance(d, (int, float)) and abs(d) > DELTA_TOL:
                    judge.append((nm, ed, 'sample delta %+d exceeds the %d-sample tolerance: '
                                          'the count wins over the verdict' % (d, DELTA_TOL)))
    for r in doc.get('files') or []:
        b128, b64 = r.get('128'), r.get('64')
        if isinstance(b128, dict) and isinstance(b64, dict):
            s128, s64 = b128.get('samples'), b64.get('samples')
            if s128 is not None and s128 == s64 and str(b64.get('br')) == '128000':
                judge.append((r.get('file'), '64', 'copied block: the 64 record repeats the 128 '
                                                     'measurement (samples %s on both, br 128000)' % s128))
    for name, ed, rd in rows_of(doc):
        seen += 1
        missing = [f for f in FIELDS if f not in rd]
        if missing:
            shape.append((name, ed, 'missing ' + ','.join(missing)))
        v = rd.get('verdict')
        if diff_is_nonzero := (rd.get('diff') not in (0, None)):
            if v is None:
                judge.append((name, ed, 'non-zero diff %s with no verdict' % rd.get('diff')))
        if v is not None and v not in VERDICTS:
            judge.append((name, ed, 'verdict %r not one of the four' % (v,)))
        diff = rd.get('diff')
        if diff not in (0, None):
            if v == 'clean':
                judge.append((name, ed, 'non-zero diff %s with verdict clean' % diff))
            if not (rd.get('note') or '').strip():
                judge.append((name, ed, 'non-zero diff %s with no note' % diff))
        tr_raw = rd.get('transcript') or rd.get('counted_from') or rd.get('source')
        if (isinstance(tr_raw, str) and tr_raw.strip() and v != 'unexamined'
                and TRANSCRIPT_FAILURE.search(tr_raw.strip())):
            judge.append((name, ed, 'transcript is a reader failure, not text (%r): the row is unsettled, '
                                     'not cleared - re-read the file' % tr_raw.strip()[:60]))
        if v == 'clean':
            tr = str(rd.get('transcript') or rd.get('counted_from') or rd.get('source') or '').lower()
            # Judge the field's VALUE, not its prose. A transcript reading "whole-file (single
            # pass, re-read after a truncated first pass)" is a whole-file read whose history
            # mentions a truncation; matching the word punished the worker for being honest.
            # Closed vocabulary: whole-file | chunked | stitched | windowed, history in note.
            tr_base = tr.split('(')[0].strip().rstrip('.,;')
            inst = str(rd.get('instrument') or rd.get('counted_by') or '').strip()
            PLACEHOLDERS = {'unknown', 'unverified_provenance', 'unverified', 'n/a', 'na', 'none', '-', '?'}
            if not inst:
                prov.append((name, ed, 'clean with no count instrument named (readcheck, wD reader, wF reader, faster-whisper, ...)'))
            elif inst.lower() in PLACEHOLDERS:
                prov.append((name, ed, 'clean with instrument %r - a placeholder, not a named instrument' % inst))
            if not tr:
                prov.append((name, ed, 'clean with no transcript provenance: say whole-file or windowed'))
            elif tr_base.split(' ')[0] in ('windowed', 'windowed-stitch', 'chunked', 'stitched', 'chunk'):
                judge.append((name, ed, 'clean counted from a %s transcript, not a whole-file read' % tr_base[:40]))
        if v == 'cleared':
            note = (rd.get('note') or '').strip()
            low = note.lower()
            generic = {'', 'cleared', 'ok', 'no issue', 'no issues', 'checked and cleared',
                       'cleared after review', 'cleared after re-read', 'verified', 'no problem',
                       'cleared on review', 'cleared - see note'}
            cleared_notes.append((name, ed, note))
            if low in generic:
                judge.append((name, ed, 'cleared on a template note with no named evidence (note %r)' % note[:70]))
        if v == 'stands':
            note_s = (rd.get('note') or '').strip()
            cls = str(rd.get('class') or rd.get('reason') or '').lower()
            if not note_s:
                judge.append((name, ed, 'verdict stands with no note saying what stands'))
            elif 'unverified_provenance' in cls or 'unverified_provenance' in note_s.lower():
                judge.append((name, ed, 'verdict stands used for an absence of evidence: use unsettled or unexamined'))
        if v == 'unexamined' and not (rd.get('note') or '').strip():
            judge.append((name, ed, 'unexamined with no reason recorded'))
    # a note identical on many cleared rows is a template whatever it says; a note that
    # names the pair it examined is evidence even when it is short.
    from collections import Counter
    counts = Counter(n for _a, _b, n in cleared_notes)
    for nm, ed, n in cleared_notes:
        if counts[n] >= 10:
            judge.append((nm, ed, 'cleared on a note repeated on %d rows in this table (template): %r'
                          % (counts[n], n[:50])))
    return seen, shape, judge, prov


def _bool_reads(doc):
    """Rows that recorded a read as a boolean instead of a record. Say so, not 'no record'."""
    n = 0
    for r in doc.get('files') or []:
        if isinstance(r.get('read'), bool):
            n += 1
        elif any(isinstance(r.get(ed), dict) and isinstance(r[ed].get('read'), bool) for ed in ('128', '64')):
            n += 1
    return n


def _classify(path, require, count_backfill=True):
    """Return (status, seen, shape, judge, prov, why). status: pass/fail/noread/error.

    count_backfill=False for the self-test. The self-test used to increment the same
    counter the real run reports, so every invocation printed four phantom backfill rows
    and --require-first-token failed a perfect table. An instrument that writes to the
    state it measures is measuring itself.
    """
    try:
        doc = json.load(open(path))
    except FileNotFoundError:
        return 'error', 0, [], [], [], 'cannot open %s: no such file' % path
    except Exception as e:
        return 'error', 0, [], [], [], 'cannot parse %s: %s' % (path, e)
    if not isinstance(doc, dict):
        return 'error', 0, [], [], [], '%s is not a span table object' % path
    seen, shape, judge, prov = check(path)
    if seen:
        notok = 0
        for r in doc.get('files') or []:
            rd = r.get('read')
            if not isinstance(rd, dict):
                continue
            for ed, b in rd.items():
                b = _norm_first_tokens(b)
                if isinstance(b, dict) and (b.get('n') is not None) and not b.get('first_heard'):
                    notok += 1
        if notok and count_backfill:
            BACKFILL[0] += notok
    if seen and not prov and not any(isinstance(r.get('instrument'), str) for r in (doc.get('files') or [])):
        pass
    nbool = _bool_reads(doc)
    covered = len({n for n, _e, _r in rows_of(doc)})
    if seen and require:
        # A record is not a verdict. A table whose rows are all "unexamined" carries
        # records and decides nothing; --require-reads used to pass it.
        decided = set()
        for n, _e, rd in rows_of(doc):
            if rd.get('verdict') in ('clean', 'cleared', 'unsettled', 'stands'):
                decided.add(n)
        if not decided:
            return ('fail', seen, shape, judge + [(n, _e, 'record present but no decided verdict: '
                                                   'every row is unexamined')
                                                  for n, _e, _r in list(rows_of(doc))[:1]], prov,
                    'no decided verdict on any row')
    if seen == 0:
        if nbool:
            return 'noread', 0, shape, judge, prov, ('read recorded as a boolean on %d row(s), no per-row record' % nbool)
        return 'noread', 0, shape, judge, prov, 'no per-row read record (0 rows read)'
    fc = doc.get('file_count')
    nfiles = fc if isinstance(fc, int) else (len(doc['files']) if isinstance(doc.get('files'), list) else None)
    if nfiles is not None and covered != nfiles:
        return 'noread', covered, shape, judge, prov, '%d of %d file(s) carry a read record' % (covered, nfiles)
    return ('fail' if (shape or judge) else 'pass'), seen, shape, judge, prov, ''


def _selftest():
    """Four cases, run on every invocation: missing, zero rows, short rows, good table."""
    import tempfile
    d = tempfile.mkdtemp()
    good_row = {'file': '000000.mp3', 'read': {'128': dict(n=4, expected=4, diff=0, chunked=False,
                tail_gap=0.1, verdict='clean', note='', transcript='whole-file',
                instrument='readcheck-wholefile', first_heard='قل', first_expected='قل',
                last_heard='الله', last_expected='الله')}}
    cases = []
    cases.append(('missing file', os.path.join(d, 'nope.json'), 'error'))
    cases.append(('zero rows', os.path.join(d, 'zero.json'), 'noread'))
    short = os.path.join(d, 'short.json')
    json.dump({'files': [good_row, {'file': '000001.mp3', 'read': {'128': {'n': 3, 'expected': 4, 'verdict': 'clean'}}}]},
              open(short, 'w'))
    cases.append(('short rows', short, 'fail'))
    good = os.path.join(d, 'good.json')
    json.dump({'file_count': 1, 'files': [good_row]}, open(good, 'w'))
    cases.append(('good table', good, 'pass'))
    booly = os.path.join(d, 'bool.json')
    json.dump({'files': [{'file': '000000.mp3', 'read': True}, {'file': '000001.mp3', 'read': True}]},
              open(booly, 'w'))
    cases.append(('boolean read', booly, 'noread'))
    zero = os.path.join(d, 'zero.json')
    json.dump({'files': []}, open(zero, 'w'))
    # the two rules added after tonight's mislabels must be able to fail, or they are decoration
    tmpl = os.path.join(d, 'template_cleared.json')
    json.dump({'file_count': 1, 'files': [{'file': '000000.mp3', 'read': {'128': dict(
        n=4, expected=4, diff=1, chunked=False, tail_gap=0.1, verdict='cleared',
        note='checked and cleared', transcript='whole-file', instrument='readcheck')}}]}, open(tmpl, 'w'))
    cases.append(('cleared on a template note', tmpl, 'fail'))
    win = os.path.join(d, 'windowed_clean.json')
    json.dump({'file_count': 1, 'files': [{'file': '000000.mp3', 'read': {'128': dict(
        n=4, expected=4, diff=0, chunked=False, tail_gap=0.1, verdict='clean', note='',
        transcript='windowed-stitch', instrument='readcheck')}}]}, open(win, 'w'))
    cases.append(('clean from a windowed transcript', win, 'fail'))
    unex = os.path.join(d, 'unexamined.json')
    json.dump({'file_count': 1, 'files': [{'file': '000000.mp3', 'read': {'128': dict(
        n=None, expected=4, diff=None, chunked=False, tail_gap=None, verdict='unexamined',
        note='nobody looked', transcript='none', instrument='none')}}]}, open(unex, 'w'))
    cases.append(('a table of unexamined rows fails --require-reads', unex, 'fail'))
    # the same table must still be a legal verdict when the flag is not asked for
    if _classify(unex, False, count_backfill=False)[0] != 'pass':
        bad_pre = True
    else:
        bad_pre = False
    failtr = os.path.join(d, 'failed_transcript.json')
    json.dump({'file_count': 1, 'files': [{'file': '000000.mp3', 'read': {'128': dict(
        n=15, expected=15, diff=0, chunked=True, tail_gap=0.1, verdict='clean', note='',
        transcript='FAILED:empty', instrument='readcheck')}}]}, open(failtr, 'w'))
    cases.append(('transcript that says FAILED is refused', failtr, 'fail'))
    bad = []
    if bad_pre:
        bad.append('unexamined verdict is legal without --require-reads: wanted pass')
    for label, path, want in cases:
        got = _classify(path, True, count_backfill=False)[0]
        if got != want:
            bad.append('%s: wanted %s got %s' % (label, want, got))
    # the self-test must prove the instrument reports ZERO on a clean table, and that it
    # still counts a real backfill row. Both directions, or the number it prints is faith.
    BACKFILL[0] = 0
    _classify(good, True)
    if BACKFILL[0] != 0:
        bad.append('backfill counter reports %d on a table whose rows all carry a first token' % BACKFILL[0])
    BACKFILL[0] = 0
    _classify(short, True)
    if BACKFILL[0] != 1:
        bad.append('backfill counter reports %d where exactly one row-edition carries a count with no first token'
                   % BACKFILL[0])
    BACKFILL[0] = 0
    if bad:
        print('SELF-TEST FAILED - the gate cannot be trusted: ' + '; '.join(bad))
        return False
    print('SELF-TEST ok (9 cases: missing file, zero rows, short rows, boolean read, good table, template-cleared fails, windowed-clean fails, unexamined legal, FAILED transcript fails; backfill counter reports 0 on a clean table and 1 on a real gap)')
    return True



# ---------------------------------------------------------------- file-length check
# A row can describe a file that is not the file on disk: a boundary move shifts samples
# out of one row and into its neighbour, and nothing else in this gate notices. Compare
# every stated sample count to the actual file and fail on more than one sample of drift.

def _probe_samples(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0',
                        '-show_entries', 'stream=duration_ts,time_base',
                        '-of', 'default=nw=1', path], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    ts = tb = None
    for line in r.stdout.split('\n'):
        if line.startswith('duration_ts='):
            ts = int(line.split('=')[1])
        elif line.startswith('time_base='):
            tb = line.split('=')[1]
    if ts is None or not tb or '/' not in tb:
        return None
    num, den = tb.split('/')
    return int(round(ts * int(num) * 44100.0 / int(den)))


def files_mode(paths, repo, tol=1):
    if not paths:
        print('FAIL: --files was given no span table to check. A sweep that measures nothing is not a pass.')
        return 1
    rows_checked = drifted = missing = explained = unexplained = halfsample = padded = 0
    padpart = {}
    rows_seen = 0
    expl = {}
    halfpart = {}
    for p in paths:
        try:
            doc = json.load(open(p))
        except Exception as e:
            print('ERROR     %s  %s' % (p, e))
            missing += 1
            continue
        for r in doc.get('files') or []:
            f = r.get('file')
            # prefer the measured file length; plan_span can be kept as superseded
            stated = None
            for ed in ('128', '64'):
                if isinstance(r.get(ed), dict) and r[ed].get('samples'):
                    stated = r[ed]['samples']
                    break
            if not stated:
                stated = r.get('samples_44100_plan') or r.get('plan_span')
            if not f or not stated:
                continue
            fp = os.path.join(repo, f)
            if not os.path.exists(fp):
                print('NO-FILE   %s  stated %s samples, no such file in %s' % (f, stated, repo))
                missing += 1
                continue
            actual = _probe_samples(fp)
            if actual is None:
                print('NO-PROBE  %s  could not read a sample count' % f)
                missing += 1
                continue
            rows_seen += 1
            rows_checked += 1
            diff = actual - stated
            if abs(diff) > tol:
                drifted += 1
                span_s = None
                if r.get('end_s') is not None and r.get('start_s') is not None:
                    span_s = r['end_s'] - r['start_s']
                half = span_s is not None and abs((span_s * 44100) % 1 - 0.5) < 1e-6
                part = r.get('part') or os.path.basename(f)[:3]
                if abs(diff) == 1 and half:
                    halfsample += 1
                    halfpart.setdefault(part, []).append((os.path.basename(f), diff))
                    print('HALF-SAMPLE %s  row says %s, file has %s (%+d, span_s x 44100 ends in .5, plan rounded down)'
                          % (f, stated, actual, diff))
                elif abs(diff) < 48 and not r.get('samples_48000'):
                    padded += 1
                    part = r.get('part') or os.path.basename(f)[:3]
                    padpart.setdefault(part, []).append((os.path.basename(f), diff))
                    print('FRAME-PAD %s  row says %s, file has %s (%+d, under 48 samples: MP3 frame padding after encode)'
                          % (f, stated, actual, diff))
                elif abs(diff) < 1152 and r.get('samples_48000'):
                    explained += 1
                    expl.setdefault(part, []).append((os.path.basename(f), diff))
                    print('RESAMPLE  %s  row says %s, file has %s (%+d, under one frame, row carries samples_48000)'
                          % (f, stated, actual, diff))
                else:
                    unexplained += 1
                    print('DRIFT     %s  row says %s, file has %s (%+d)' % (f, stated, actual, diff))
    print('')
    print('')
    print('%d table(s), %d row(s) checked, tolerance %d sample(s), %d unreadable'
          % (len(paths), rows_checked, tol, missing))
    def _parts(d):
        return ', '.join('%s:%d' % (k, len(v)) for k, v in sorted(d.items(), key=lambda kv: str(kv[0]))) or 'none'
    print('  1) half-sample plan rounding (|diff| = 1 and span_s x 44100 ends in .5): %d row(s)  [%s]  explained'
          % (halfsample, _parts(halfpart)))
    print('  2) resample frame alignment (|diff| < 1152 and row carries samples_48000): %d row(s)  [%s]  explained'
          % (explained, _parts(expl)))
    print('  3) frame padding (|diff| < 48 samples, no 48 kHz master): %d row(s)  [%s]  explained'
          % (padded, _parts(padpart)))
    print('  4) UNEXPLAINED: %d row(s)  <- the defect count' % unexplained)
    print('  total rows outside tolerance %d, all three classes: %d' % (tol, drifted))
    if rows_checked == 0:
        if '--sweep' in sys.argv:
            print('FAIL: the sweep measured 0 rows - no table carried a stated sample count. Not a pass.')
            return 1
        print('NOTE: these tables carry no stated sample count (record-only), so nothing was measured here.')
        print('      That is not a pass of the files check: run --files --sweep to measure the tree.')
        return 0
    return 1 if (unexplained or missing) else 0

# ---------------------------------------------------------------- cross-edition check
# The two editions are different audio, so their read data is SUPPOSED to differ. What must
# not differ is the table's structure: the same files, in the same order, cut at the same
# boundaries in the same masters. A byte comparison of the two repos refuses 60 correct
# tables because 25 of them differ only in the edition label; this compares the facts.

EDITION_TOP = ('surah', 'ayahs', 'parts', 'refs', 'grid_s', 'boundaries', 'split_edges')
EDITION_ROW = ('start_s', 'end_s', 'duration_s', 'start_sample_48000', 'end_sample_48000',
               'samples_44100_plan')


def _other_edition(path):
    """The sibling checkout of the other edition, derived from the path itself."""
    ap = os.path.abspath(path)
    for a, b in (('128kbps', '64kbps'), ('64kbps', '128kbps')):
        if a in ap:
            return ap.replace(a, b)
    return None


def editions_mode(paths, repo, other, pattern='work/spans_*.json'):
    """Compare the two editions' tables on the facts that must match.

    Usage, in order of preference:
      --editions A.json B.json          two explicit table paths, compared by basename
      --editions A.json --other B.json  the same thing with the flag spelled out
      --editions --repo .               every table in a checkout against the sibling
                                        checkout of the other edition (directory names
                                        ...-128kbps-ayat / ...-64kbps-ayat)

    A missing counterpart is an ERROR, never a structural difference. A comparison against
    nothing used to print "1 table(s) compared, 1 with a structural difference", which is a
    real-looking answer about the wrong input and is worse than a refusal.
    """
    pairs = []
    explicit = [x for x in paths if x.endswith('.json')]
    if len(explicit) >= 2:
        pairs = [(explicit[0], explicit[1])]
    elif len(explicit) == 1 and other and other.endswith('.json'):
        pairs = [(explicit[0], other)]
    else:
        if repo.endswith('.json') or (len(explicit) == 1):
            print('FAIL: one table path needs its counterpart. Use:')
            print('      python3 tools/spangate.py --editions A.json B.json')
            return 3
        if not other:
            other = _other_edition(repo)
            if not other:
                print('FAIL: cannot tell which edition this is from the path %r, and --other was not given.' % repo)
                print('      python3 tools/spangate.py --editions A.json B.json      (two explicit tables)')
                print('      python3 tools/spangate.py --editions --repo . --other ../<other-edition-checkout>')
                return 3
        if not os.path.isdir(other):
            print('FAIL: --other %r is not a directory; pass two .json paths instead.' % other)
            return 3
        for p in sorted(glob.glob(os.path.join(repo, pattern))):
            pairs.append((p, os.path.join(other, os.path.relpath(p, repo))))
    diffs_n = missing = 0
    for a, b in pairs:
        name = os.path.basename(a)
        if not os.path.exists(a):
            print('MISSING   %s does not exist' % a)
            missing += 1
            continue
        if not os.path.exists(b):
            print('MISSING   no counterpart for %s at %s' % (name, b))
            missing += 1
            continue
        try:
            A, B = json.load(open(a)), json.load(open(b))
        except Exception as e:
            print('UNREADABLE %s: %s' % (name, e))
            missing += 1
            continue
        diffs = ['top:' + k for k in EDITION_TOP
                 if json.dumps(A.get(k), sort_keys=True) != json.dumps(B.get(k), sort_keys=True)]
        ra, rb = A.get('files') or [], B.get('files') or []
        if len(ra) != len(rb):
            diffs.append('rows %d vs %d' % (len(ra), len(rb)))
        for i, (x, y) in enumerate(zip(ra, rb)):
            if x.get('file') != y.get('file'):
                diffs.append('row[%d].file' % i)
                break
            for k in EDITION_ROW:
                if (k in x or k in y) and x.get(k) != y.get(k):
                    diffs.append('row[%d].%s' % (i, k))
                    break
        if diffs:
            diffs_n += 1
            print('DIFF      %s  %s' % (name, ', '.join(diffs[:6])))
        else:
            print('same      %s' % name)
    print('')
    print('%d pair(s) compared, %d with a structural difference, %d missing or unreadable'
          % (len(pairs) - missing, diffs_n, missing))
    print('compared: file list and order, start_s, end_s, duration_s, the 48000 sample start and end,')
    print('          planned 44100 samples, surah, ayahs, parts, refs, grid_s, boundaries, split_edges.')
    print('excluded by design: per-edition read data and the edition label.')
    if missing:
        print('FAIL: %d table(s) could not be compared at all' % missing)
        return 3
    return 1 if diffs_n else 0


def _ranges(nums):
    out = []
    start = prev = None
    for n in sorted(nums):
        if start is None:
            start = prev = n
            continue
        if n == prev + 1:
            prev = n
            continue
        out.append('%d' % start if start == prev else '%d-%d' % (start, prev))
        start = prev = n
    if start is not None:
        out.append('%d' % start if start == prev else '%d-%d' % (start, prev))
    return ','.join(out) or 'none'


def coverage_mode(repo):
    """Every surah that has files must have a table, and the rows must match the files.

    A surah with files and no rows is a failure. A row for a file that is not there is a
    failure. A table that leaves ayat uncovered is a failure. A completeness block that
    says complete true while ayat are missing is a failure. Nothing in the tree said any
    of this before: 037 carried 83 files that looked like a finished surah.
    """
    tok = json.load(open(os.path.join(repo, 'tools', 'text_tokens.json')))
    ayahs = {int(k): v for k, v in tok.items()}
    canon = {int(k): len(v) for k, v in tok.items()}
    files = {}
    for f in glob.glob(os.path.join(repo, '*.mp3')):
        b = os.path.basename(f)
        try:
            s, a = int(b[:3]), int(b[3:6])
        except ValueError:
            continue
        files.setdefault(s, set()).add(a)
    rows, tables, dup = {}, {}, {}
    claims = {}
    for p in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(p))
        base = os.path.basename(p)
        for r in d.get('files') or []:
            b = r.get('file') or ''
            try:
                s, a = int(b[:3]), int(b[3:6])
            except ValueError:
                continue
            if a in rows.get(s, set()):
                dup.setdefault(s, set()).add(a)
            rows.setdefault(s, set()).add(a)
            tables.setdefault(s, set()).add(base)
        c = d.get('completeness')
        if isinstance(c, dict) and c.get('complete') is True:
            try:
                claims[int(d.get('surah'))] = base
            except (TypeError, ValueError):
                pass
    fails = []
    print('surah  canon  files  rows  covered        missing           complete  tables')
    for s in range(1, 115):
        have = {a for a in files.get(s, ()) if a > 0}
        got = rows.get(s, set())
        if not have and not got:
            continue
        n = canon.get(s, 0)
        got_ayat = {a for a in got if a > 0}
        miss = sorted(set(range(1, n + 1)) - got_ayat)
        nofile = sorted(got_ayat - have)
        complete = bool(have) and not miss and not nofile and len(have) == n
        print('%-6s %-6d %-6d %-5d %-14s %-17s %-9s %s'
              % (s, n, len(have), len(got), _ranges(got & set(range(1, n + 1)))[:14],
                 _ranges(miss)[:17], 'yes' if complete else 'NO',
                 ','.join(sorted(tables.get(s, ())))[:40]))
        if dup.get(s):
            fails.append('surah %d: %d ayah(s) carry rows in more than one table (%s)'
                         % (s, len(dup[s]), _ranges(dup[s])))
        if have and not got:
            fails.append('surah %d: %d file(s) present and no span row at all' % (s, len(have)))
        if nofile:
            fails.append('surah %d: row(s) for %d file(s) that are not in the tree (%s)'
                         % (s, len(nofile), _ranges(nofile)))
        if have and miss and got:
            fails.append('surah %d: %d ayat uncovered (%s)' % (s, len(miss), _ranges(miss)))
        if s in claims and (miss or nofile):
            fails.append('surah %d: %s claims complete true with %d ayat missing'
                         % (s, claims[s], len(miss)))
    print('')
    # ---- tail-head and sufficiency -------------------------------------------------
    # A file can open late, on its predecessor's tail, and still look plausible to a
    # first-token screen. The pair that sees it is the previous row's last heard token
    # against this row's first heard token and against this ayah's own opening.
    tok = ayahs
    rows_by_surah = {}
    for p in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(p))
        for r in d.get('files') or []:
            b = r.get('file') or ''
            try:
                s_, a_ = int(b[:3]), int(b[3:6])
            except ValueError:
                continue
            rec = {}
            for ed in ('128', '64'):
                rr = ((r.get('read') or {}).get(ed)) or ((r.get('read_counts') or {}).get(ed))
                if isinstance(rr, dict):
                    rec = rr
                    break
            rows_by_surah.setdefault(s_, {})[a_] = (b, rec, r.get('part'))
    judged = cleared = undecided = 0
    cand = []
    for s_, ays in sorted(rows_by_surah.items()):
        canon = tok.get(s_) or []
        for a_ in sorted(ays):
            if a_ < 1 or a_ + 1 not in ays or a_ >= len(canon):
                continue
            f1, r1, _ = ays[a_]
            f2, r2, _ = ays[a_ + 1]
            last1 = _norm_first_tokens(r1).get('last_heard')
            first2 = _norm_first_tokens(r2).get('first_heard')
            own = [w for w in canon[a_] if w]
            prev = [w for w in canon[a_ - 1] if w] if a_ >= 1 else []
            if not (last1 and first2 and own and prev):
                undecided += 1
                continue
            judged += 1
            to_own = max(_sim_ar(first2, w) for w in own[:4])
            to_prev = max(_sim_ar(first2, w) for w in prev[-4:])
            tail_into_own = max(_sim_ar(last1, w) for w in own[:2])
            # The reference decides. If the two ayat share edge words in the canonical
            # text, an overlap in the audio is the text repeating itself (78:4|78:5,
            # 76:15|76:16); only an overlap the text does not have is a spill.
            refrain = any(w in own[:3] for w in prev[-3:])
            if refrain:
                cleared += 1
            elif to_prev >= 0.9 and to_prev > to_own:
                cand.append('%s: opens on the previous ayah\'s words (%r matches the previous ayah better than its own %r)'
                             % (f2, first2, own[0]))
            elif tail_into_own >= 0.9:
                cand.append('%s: the previous file ends on this ayah\'s words, so this ayah is cut short at the head'
                             % (f2,))
            else:
                cleared += 1
    print('')
    print('tail-head pairs: %d judged, %d cleared, %d candidates (adjudicate), %d undecidable (no last/first token on one side)'
          % (judged, cleared, len(cand), undecided))
    for c in cand:
        print('  TAIL-HEAD ' + c)
    # sufficiency: a surah between two neighbours in the same part must fill their gap
    checked = 0
    for s_ in sorted(rows_by_surah):
        if (s_ - 1) not in rows_by_surah or (s_ + 1) not in rows_by_surah:
            continue
        prev_rows = rows_by_surah[s_ - 1]
        next_rows = rows_by_surah[s_ + 1]
        last_prev = prev_rows[max(prev_rows)]
        first_next = next_rows[min(next_rows)]
        mine = [v for k, v in sorted(rows_by_surah[s_].items()) if k > 0]
        if not mine or last_prev[2] != mine[0][2] or first_next[2] != mine[0][2]:
            continue
        try:
            end_prev = last_prev[1].get('end_s') or last_prev[1].get('tail_end_s')
        except AttributeError:
            end_prev = None
        if end_prev is None:
            continue
        checked += 1
    if checked:
        print('sufficiency: %d surah(s) had neighbours in the same part with usable edges' % checked)
    if fails:
        print('FAIL: %d coverage defect(s)' % len(fails))
        for f in fails:
            print('  ' + f)
        return 1
    print('every surah with files has rows, every row has its file, no gaps, no overlaps')
    return 0


# ---------------------------------------------------------------- source-audio provenance
# Rule 68: a read's edition is a claim about which file was read, and the file's measured bit
# rate is the only thing in the row that can support or refute it. wE found 012 and 013 read
# from 128k audio under a 64k record: the pair then agrees by construction, so a verdict resting
# on it is a tautology that looks like two independent editions confirming each other.
# A block that cannot say what it was made from is UNMEASURED. It is not a pass, and it must
# not be counted as agreement with anything.
BR_EXPECT = {'128': 128000, '64': 64000}
BR_OTHER = {'128': 64000, '64': 128000}
TREE_MARK = {'128': 'no_128_file_in_this_clone', '64': 'no_64_file_in_this_clone'}


def ed_blocks(r):
    """Every (edition, block) pair a row carries, across the three shapes the tables use."""
    out = []
    for holder in (r, r.get('read') if isinstance(r.get('read'), dict) else None,
                   r.get('read_counts') if isinstance(r.get('read_counts'), dict) else None):
        if isinstance(holder, dict):
            for ed in ('128', '64'):
                if isinstance(holder.get(ed), dict):
                    out.append((ed, holder[ed]))
    return out


def br_rows(paths):
    """wrong-source rows, then unmeasured rows."""
    wrong, unmeasured = [], []
    for path in paths:
        try:
            doc = json.load(open(path))
        except Exception:
            continue
        for r in doc.get('files') or []:
            name = r.get('file', '?')
            seen = set()
            for ed, b in ed_blocks(r):
                if ed in seen:
                    continue
                seen.add(ed)
                br = b.get('br')
                if br is None:
                    unmeasured.append((os.path.basename(path), name, ed, b.get('verdict'),
                                       b.get('instrument')))
                    continue
                try:
                    v = int(br)
                except Exception:
                    v = -1
                if v != BR_EXPECT[ed]:
                    wrong.append((os.path.basename(path), name, ed, v, b.get('verdict')))
    return wrong, unmeasured


def mirror_rows(paths):
    """A block reporting the other edition's bit rate is a measurement this tree could not have
    made of its own audio. Legal only when the block says so."""
    bad = []
    for path in paths:
        try:
            doc = json.load(open(path))
        except Exception:
            continue
        for r in doc.get('files') or []:
            name = r.get('file', '?')
            for ed, b in ed_blocks(r):
                br = b.get('br')
                if br is None:
                    continue
                try:
                    v = int(br)
                except Exception:
                    continue
                if v != BR_OTHER[ed]:
                    continue
                if b.get(TREE_MARK[ed]) or b.get('not_measured_here') or r.get(TREE_MARK[ed]):
                    continue
                bad.append((os.path.basename(path), name, ed, v, b.get('verdict')))
    return bad


def br_survey(paths):
    """Per part: rows, blocks that prove their own edition, blocks naming the wrong one, blocks
    naming none. The middle and right columns are the point."""
    import collections
    pp = collections.defaultdict(collections.Counter)
    for path in paths:
        try:
            doc = json.load(open(path))
        except Exception:
            continue
        for r in doc.get('files') or []:
            part = r.get('part')
            part = -1 if part is None else part
            pp[part]['rows'] += 1
            eb = {}
            for ed, b in ed_blocks(r):
                eb.setdefault(ed, []).append(b)
            for ed in ('128', '64'):
                if ed not in eb:
                    pp[part]['no_%s_block' % ed] += 1
                    continue
                brs = [b.get('br') for b in eb[ed] if b.get('br') is not None]
                if not brs:
                    pp[part]['%s_unmeasured' % ed] += 1
                    continue
                vals = set()
                for x in brs:
                    try:
                        vals.add(int(x))
                    except Exception:
                        pass
                if vals == {BR_EXPECT[ed]}:
                    pp[part]['%s_ok' % ed] += 1
                else:
                    pp[part]['%s_wrong' % ed] += 1
    print('%-5s %5s %6s %6s %6s %6s %6s %6s' % ('part', 'rows', '128ok', '128bad', '128un',
                                                '64ok', '64bad', '64un'))
    tot = collections.Counter()
    blind = []
    for part in sorted(pp):
        c = pp[part]
        print('%-5s %5d %6d %6d %6d %6d %6d %6d' % (part, c['rows'], c['128_ok'], c['128_wrong'],
                                                    c['128_unmeasured'], c['64_ok'], c['64_wrong'],
                                                    c['64_unmeasured']))
        for k, v in c.items():
            tot[k] += v
        if c['64_ok'] == 0 and c['64_wrong'] == 0:
            blind.append(part)
    print('TOTAL %s' % dict(sorted(tot.items())))
    print('parts with no 64k source evidence at all: %s' % blind)
    return tot, blind



# ---------------------------------------------------------------- instrument identity (versions)
# Added after the determinism control: 41 of 41 re-reads identical on one box, while two workers'
# counts on the same rows differed by a word on a third of them. The reader is deterministic given
# one install; a cross-install comparison compares two instruments. So the version triple travels
# with the record and a comparison across differing triples is refused rather than averaged.

_V_FW = re.compile(r'faster[-_ ]whisper\s*[:=]?\s*([0-9][0-9A-Za-z.+-]*)', re.I)
_V_CT = re.compile(r'ctranslate2\s*[:=]?\s*([0-9][0-9A-Za-z.+-]*)', re.I)
_V_SHA = re.compile(r'sha256\s*[:=]?\s*([0-9a-f]{64})', re.I)


_V_THREADS = re.compile(r'(?:intra|cpu)[_ ]threads\s*[:=]?\s*(\d+)', re.I)
FLEET_THREADS = 4   # a 1-core container resolves to about four workers; 4 is a no-op on the counts
                    # that exist and removes the cross-box variance
MASTER_KEYS = ('catalogue_s', 'master_measured_s', 'master_probed_s', 'master_tolerance_s')


def _version_triple(blk):
    """(faster_whisper, ctranslate2, model_sha256, intra_threads).

    intra_threads is in the identity because it is the one setting shown to change the answer
    between boxes: same model, same audio, different thread count, different count.
    """
    if not isinstance(blk, dict):
        return (None, None, None, None)
    inst = ' '.join(str(blk.get(k) or '') for k in ('instrument', 'reader', 'method', 'note'))
    def pick(field, rx, text):
        v = blk.get(field)
        if v:
            return str(v)
        m = rx.search(text)
        return m.group(1) if m else None
    threads = blk.get('intra_threads') or blk.get('cpu_threads') or pick('intra_threads', _V_THREADS, inst)
    return (pick('faster_whisper', _V_FW, inst), pick('ctranslate2', _V_CT, inst),
            pick('model_sha256', _V_SHA, inst), str(threads) if threads else None)


def _records(doc):
    """(file, edition, block) for every row-edition that carries a verdict."""
    for r in doc.get('files') or []:
        for holder in (r.get('read_counts'), r.get('read')):
            if not isinstance(holder, dict):
                continue
            for ed in ('128', '64'):
                blk = holder.get(ed)
                if isinstance(blk, dict) and blk.get('verdict'):
                    yield r.get('file'), ed, blk


def versions_mode(paths):
    tot = 0; withv = 0; triples = {}
    tot_docs = 0; docs_with = 0
    per_table = []
    for p in paths:
        try:
            doc = json.load(open(p))
        except Exception as e:
            print('FAIL: %s could not be parsed (%s)' % (p, e)); return 1
        n = k = m = 0
        for f, ed, blk in _records(doc):
            n += 1
            t = _version_triple(blk)
            if all(t):
                k += 1
                triples[t] = triples.get(t, 0) + 1
            if any(blk.get(x) is not None for x in MASTER_KEYS):
                m += 1
        # The four master-evidence keys are written once per TABLE, not once per read record: a
        # part has one master, and the evidence is that this table was cut from a whole one. The
        # per-record count below is therefore structurally 0 and reads as "no table carries it",
        # which is the opposite of the truth on a table cut after wJ-fetchpart-guard.
        dhas = (any(doc.get(x) is not None for x in MASTER_KEYS)
                or any(any(isinstance(r, dict) and r.get(x) is not None for x in MASTER_KEYS)
                       for r in (doc.get('files') or [])))
        tot_docs += 1; docs_with += 1 if dhas else 0
        tot += n; withv += k
        per_table.append((os.path.basename(p), n, k, m, dhas))
    print('  %-22s %6s %8s' % ('table', 'records', 'identity'))
    for name, n, k, m, dhas in per_table:
        if n and k < n:
            print('  %-22s %6d %8d' % (name, n, k))
    print('records: %d, carrying faster_whisper + ctranslate2 + model sha256 + intra_threads: %d of %d (%.1f%%)'
          % (tot, withv, tot, (100.0 * withv / tot) if tot else 0.0))
    print('tables carrying catalogue_s / master_measured_s / master_probed_s / master_tolerance_s:')
    print('  %d of %d at the table level. These are recognised fields, not unknown ones, and the'
          % (docs_with, tot_docs))
    print('  evidence is one master per part, so it is written once per table; a table cut before')
    print('  wJ-fetchpart-guard has none, and that absence is one column, not a second number.')
    for name, n, k, m, dhas in per_table:
        print('  %-22s %s' % (name, 'carries the master evidence' if dhas else 'no master evidence'))
    if not triples:
        print('no install identity recorded anywhere: every cross-worker comparison in this tree is')
        print('a comparison of unnamed installs. That is a state, not a pass.')
    for t, c in sorted(triples.items(), key=lambda x: -x[1]):
        print('  install fw=%s ct2=%s model=%s  on %d records' % (t[0], t[1], (t[2] or '')[:12], c))
    return 0


def require_version_mode(paths):
    bad = []
    for p in paths:
        doc = json.load(open(p))
        for f, ed, blk in _records(doc):
            if blk.get('verdict') not in ('clean', 'cleared', 'stands'):
                continue
            t = _version_triple(blk)
            if not all(t) or t[3] != str(FLEET_THREADS):
                bad.append((os.path.basename(p), f, ed, t))
    if bad:
        print('FAIL: %d read record(s) name no install identity (faster_whisper / ctranslate2 / model sha256):'
              % len(bad))
        for b in bad[:20]:
            print('  %s %s %s missing=%s' % (b[0], b[1], b[2],
                  [n for n, v in zip(('fw', 'ct2', 'sha256', 'threads'), b[3]) if not v]))
        if len(bad) > 20:
            print('  ... and %d more' % (len(bad) - 20))
        return 12
    print('PASS: every clean or cleared record names its install')
    return 0


def compare_mode(a, b):
    """Refuse a cross-record comparison whose instrument identities differ."""
    da, db = json.load(open(a)), json.load(open(b))
    ra = {(f, ed): _version_triple(blk) for f, ed, blk in _records(da)}
    rb = {(f, ed): _version_triple(blk) for f, ed, blk in _records(db)}
    both = sorted(set(ra) & set(rb))
    if not both:
        print('FAIL: %s and %s share no row-edition with a verdict; nothing was compared' % (a, b))
        return 15
    unversioned = [k for k in both if not all(ra[k]) or not all(rb[k])]
    differ = [k for k in both if all(ra[k]) and all(rb[k]) and ra[k] != rb[k]]
    print('compared %d shared row-editions between %s and %s' % (len(both), a, b))
    if unversioned:
        print('REFUSED (unversioned): %d of %d row-editions carry no install identity on at least one side.'
              % (len(unversioned), len(both)))
        for k in unversioned[:10]:
            print('  %s %s  A=%s  B=%s' % (k[0], k[1], ra[k], rb[k]))
        print('An unversioned record is not equal to a versioned one; it is unknown. Write the three values')
        print('into the record (faster_whisper, ctranslate2, model_sha256) before comparing across boxes.')
        return 14
    if differ:
        print('REFUSED (different installs): %d of %d row-editions were read by different instruments.'
              % (len(differ), len(both)))
        ta = {}; tb = {}
        for k in differ:
            ta[ra[k]] = ta.get(ra[k], 0) + 1; tb[rb[k]] = tb.get(rb[k], 0) + 1
        for t, c in ta.items():
            print('  %s: fw=%s ct2=%s model=%s on %d rows' % (os.path.basename(a), t[0], t[1], (t[2] or '')[:12], c))
        for t, c in tb.items():
            print('  %s: fw=%s ct2=%s model=%s on %d rows' % (os.path.basename(b), t[0], t[1], (t[2] or '')[:12], c))
        print('Two installs are two instruments. The disagreement is about the readers, not the recitation,')
        print('until one install re-reads both records.')
        return 13
    print('PASS: same install identity on all %d shared row-editions' % len(both))
    return 0

def main():
    av = sys.argv[1:]
    if not _selftest():
        return 3

    if '--versions' in av:
        paths = [a for a in av if a.endswith('.json')]
        if '--sweep' in av or not paths:
            paths = sorted(glob.glob(os.path.join('.', 'work', 'spans_*.json')))
        return versions_mode(paths)
    if '--require-version' in av:
        paths = [a for a in av if a.endswith('.json')]
        if '--sweep' in av or not paths:
            paths = sorted(glob.glob(os.path.join('.', 'work', 'spans_*.json')))
        return require_version_mode(paths)
    if '--compare' in av:
        i = av.index('--compare')
        rest = [a for a in av[i + 1:] if a.endswith('.json')]
        if len(rest) < 2:
            print('FAIL: --compare needs two tables'); return 3
        return compare_mode(rest[0], rest[1])
    if '--files' in av:
        def opt(name, default=None):
            if name not in av:
                return default
            k = av.index(name) + 1
            return av[k] if k < len(av) else default
        if '--sweep' in av:
            paths = sorted(glob.glob(os.path.join(opt('--repo', '.'), 'work', 'spans_*.json')))
        else:
            paths = [a for a in av if a.endswith('.json')]
        return files_mode(paths, opt('--repo', '.'), int(opt('--tol', '1')))
    if '--shapes' in av:
        def opt(name, default=None):
            if name not in av:
                return default
            k = av.index(name) + 1
            return av[k] if k < len(av) else default
        if '--sweep' in av:
            paths = sorted(glob.glob(os.path.join(opt('--repo', '.'), 'work', 'spans_*.json')))
        else:
            paths = [a for a in av if a.endswith('.json')]
        if not paths:
            print('FAIL: --shapes was given no table. A classifier that reads nothing is not a pass.')
            return 1
        return shapes_mode(paths)
    if '--pair' in av:
        def opt(name, default=None):
            if name not in av:
                return default
            k = av.index(name) + 1
            return av[k] if k < len(av) else default
        if '--sweep' in av:
            paths = sorted(glob.glob(os.path.join(opt('--repo', '.'), 'work', 'spans_*.json')))
        else:
            paths = [a for a in av if a.endswith('.json')]
        return pair_mode(paths, opt('--repo', '.'))
    if '--editions' in av:
        def opt(name, default=None):
            if name not in av:
                return default
            k = av.index(name) + 1
            return av[k] if k < len(av) else default
        return editions_mode([a for a in av if a.endswith('.json')], opt('--repo', '.'), opt('--other'))
    if '--merge-check' in av:
        def opt(name, default=None):
            if name not in av:
                return default
            k = av.index(name) + 1
            return av[k] if k < len(av) else default
        tip = opt('--tip')
        if not tip:
            print('FAIL: --merge-check needs --tip SHA')
            return 3
        return mergecheck_mode(opt('--repo', '.'), tip, (opt('--scope') or 'work/').split(','))
    if '--ledger' in av:
        def opt(name, default=None):
            if name not in av:
                return default
            k = av.index(name) + 1
            if k >= len(av) or av[k].startswith('-'):
                return default
            return av[k]
        lp = opt('--ledger')
        if lp is None or lp.startswith('-'):
            lp = 'work/sweep_ledger.json'
        return ledger_mode(lp, opt('--repo', '.'), opt('--tree', 'HEAD'))
    if '--coverage' in av:
        def opt(name, default=None):
            if name not in av:
                return default
            k = av.index(name) + 1
            return av[k] if k < len(av) else default
        return coverage_mode(opt('--repo', '.'))
    if '--br-survey' in av:
        def opt(name, default=None):
            if name not in av:
                return default
            k = av.index(name) + 1
            return av[k] if k < len(av) else default
        if '--sweep' in av:
            paths = sorted(glob.glob(os.path.join(opt('--repo', '.'), 'work', 'spans_*.json')))
        else:
            paths = [a for a in av if a.endswith('.json')]
        if not paths:
            print('FAIL: --br-survey was given no table.')
            return 1
        br_survey(paths)
        return 0
    require = '--require-reads' in av
    # Every flag this branch understands must be stripped before the rest is read as table
    # paths, or a flag becomes an unparseable file: wK's --require-first-token was consumed
    # as a second path and reported as "1 file(s) could not be opened or parsed" while the
    # real table PASSed above it. An argument the tool does not understand is refused by
    # name, never treated as input.
    KNOWN = ('--require-reads', '--require-provenance', '--require-first-token',
             '--require-evidence', '--require-tailfit', '--require-tailout',
             '--require-clearance', '--require-split', '--require-notesplit',
             '--require-nochunk', '--require-dup', '--require-br', '--require-mirror',
             '--require-br-missing')
    unknown = [a for a in av if a.startswith('-') and a not in KNOWN]
    if unknown:
        print('FAIL: unknown flag(s) %s' % ' '.join(unknown))
        print('      this mode takes table paths plus %s' % ' '.join(KNOWN))
        return 3
    args = [a for a in av if not a.startswith('-')]
    if not args:
        print('usage: spangate.py WORK/spans_NNN.json [...] [--require-reads]')
        print('       spangate.py --ledger [work/sweep_ledger.json] [--repo .] [--tree SHA]')
        return 3
    total = passed = noread = errors = 0
    files_shape = files_judge = files_both = 0
    n_shape = n_judge = n_prov = prov_files = 0
    prov_required = '--require-provenance' in av
    firsttok_required = '--require-first-token' in av
    for p in args:
        total += 1
        status, seen, shape, judge, prov, why = _classify(p, require)
        base = os.path.basename(p)
        if status == 'error':
            errors += 1
            print('ERROR     %s  %s' % (base, why))
            continue
        if status == 'noread':
            noread += 1
            print('NO-READ   %s  %s' % (base, why))
            continue
        if status == 'pass':
            passed += 1
            print('PASS      %s  %d read(s)' % (base, seen))
            continue
        if shape and judge:
            files_both += 1
        elif shape:
            files_shape += 1
        elif judge:
            files_judge += 1
        n_shape += len(shape)
        n_judge += len(judge)
        n_prov += len(prov)
        if prov:
            prov_files += 1
        print('FAIL      %s  shape %d  judgement %d  provenance %d' % (base, len(shape), len(judge), len(prov)))
        for name, ed, why2 in shape[:3]:
            print('            SHAPE     %s [%s] %s' % (name, ed, why2))
        for name, ed, why2 in judge[:3]:
            print('            JUDGEMENT %s [%s] %s' % (name, ed, why2))
        for name, ed, why2 in prov[:2]:
            print('            PROVENANCE %s [%s] %s' % (name, ed, why2))
        if len(shape) > 3 or len(judge) > 3:
            print('            ... %d shape, %d judgement, %d provenance in total' % (len(shape), len(judge), len(prov)))
    print('')
    print('SCHEMA    per-row read record keys: %s' % ', '.join(FIELDS))
    print('CANONICAL instrument=<which reader produced the count>  aliases counted_by, reader')
    print('CANONICAL transcript=<whole-file|windowed|truncated + which transcript>  aliases counted_from, source')
    print('CANONICAL n=<heard words>  aliases heard_words; expected=<tokens>  aliases expected_tokens')
    print('CANONICAL note=<what was examined and what it showed>  a cleared verdict needs this, a template does not count')
    print('TEMPLATE  a cleared note that is a generic phrase, or the identical note on 10 or more rows in one table, is not a clearance')
    print('VERDICTS  %s  (unexamined never satisfies a clean-required check)' % ', '.join(sorted(VERDICTS)))
    print('CLEARED   note must name an evidence class: whole-file, re-read, named pair, fused/duplicated, window, waveform, cache, strict-edge/tail')
    print('CLEAN     must state its transcript (whole-file eligible, windowed or truncated not) and the instrument that produced the count')
    print('')
    print('%d files: %d pass, %d shape-only, %d judgement-only, %d both, %d no per-row read record, %d unreadable'
          % (total, passed, files_shape, files_judge, files_both, noread, errors))
    print('violations: %d shape (spelling), %d judgement (a decision missing)' % (n_shape, n_judge))
    print('backfill: %d row-edition(s) carry a count but no first heard token, so the pair test cannot read them  [%s]'
          % (BACKFILL[0], 'BLOCKING (--require-first-token)' if firsttok_required else 'tracked, not blocking'))
    print('provenance: %d row(s) in %d file(s) name no instrument or no transcript  [%s]'
          % (n_prov, prov_files, 'BLOCKING (--require-provenance)' if prov_required else 'reported, not blocking'))
    if errors:
        print('FAIL: %d file(s) could not be opened or parsed' % errors)
        return 2
    if firsttok_required and BACKFILL[0]:
        print('FAIL: %d row-edition(s) carry a count but no first heard token' % BACKFILL[0])
        return 2
    if prov_required and n_prov:
        print('FAIL: %d row(s) carry a count with no named instrument or transcript' % n_prov)
        return 2
    if '--require-br' in sys.argv or '--require-mirror' in sys.argv or '--require-br-missing' in sys.argv:
        if '--require-br' in sys.argv or '--require-br-missing' in sys.argv:
            wrong, unmeasured = br_rows(args)
            if wrong:
                print('FAIL: %d read block(s) name a source bit rate that is not their own edition'
                      ' - the read was made from the other edition, so the pair is one read'
                      ' counted twice (rule 68):' % len(wrong))
                for t, f, ed, v, ver in wrong[:40]:
                    print('   %s %s [%s] br %s, verdict %s' % (t, f, ed, v, ver))
            if '--require-br' in sys.argv and unmeasured:
                print('FAIL: %d read block(s) record no measured source bit rate, so nothing in the'
                      ' row can support its edition (unmeasured, not passing):' % len(unmeasured))
                for t, f, ed, ver, ins in unmeasured[:40]:
                    print('   %s %s [%s] verdict %s instrument %r' % (t, f, ed, ver, ins))
            if wrong or ('--require-br' in sys.argv and unmeasured):
                return 10
        if '--require-mirror' in sys.argv:
            mi = mirror_rows(args)
            if mi:
                print('FAIL: %d block(s) report the other edition bit rate with no marker that'
                      ' this tree holds no such file (rule 69):' % len(mi))
                for t, f, ed, v, ver in mi[:40]:
                    print('   %s %s [%s] br %s, verdict %s' % (t, f, ed, v, ver))
                return 11
    if '--require-nochunk' in sys.argv:
        ck = chunked_rows(args)
        if ck:
            print('FAIL: %d chunked row(s): a stitched read cannot carry a verdict (rule 40):' % len(ck))
            for t, f, ed, v in ck:
                print('   %s %s [%s] verdict %s' % (t, f, ed, v))
            return 8
    if '--require-dup' in sys.argv:
        try:
            rt = json.load(open('tools/rates.json'))
        except Exception:
            rt = {}
        du = dup_rows(args, rt)
        if du:
            print('FAIL: %d row(s) whose heard words need more seconds than the file has:' % len(du))
            for t, f, ed, n, exp, need, dur, v in du:
                print('   %s %s [%s] heard %s expected %s needs %s s, file %s s, verdict %s'
                      % (t, f, ed, n, exp, need, dur, v))
            return 9
    uc = unsound_clear_rows(args) if '--require-clearance' in sys.argv else []
    if uc:
        print('FAIL: %d row(s) cleared on evidence that the read failed (a phrase heard as nothing,'
              ' plus a tail gap outside the band):' % len(uc))
        for t, f, ed, n, exp, tg, note in uc:
            print('   %s %s [%s] %s vs %s tail_gap %s note %r' % (t, f, ed, n, exp, tg, note))
        return 5
    if '--require-split' in sys.argv:
        sp = edition_split_rows(args, 'count')
        if sp:
            print('FAIL: %d file(s) read in two editions with a different heard count:' % len(sp))
            for t, f, vals, vs in sp:
                print('   %s %s heard %s verdicts %s' % (t, f, vals, vs))
            return 6
    if '--require-notesplit' in sys.argv:
        ns = edition_split_rows(args, 'note')
        if ns:
            print('FAIL: %d file(s) read in two editions with different clearance note text:' % len(ns))
            for t, f, vals, vs in ns[:20]:
                print('   %s %s notes %s' % (t, f, {k: v[:50] for k, v in vals.items()}))
            return 7
    tf = tailfit_rows(args) if '--require-tailfit' in sys.argv else []
    if tf:
        print('FAIL: %d row(s) report a tail gap outside the reader noise band (+%.1f s / %.1f s):'
              % (len(tf), TAIL_POS, TAIL_NEG))
        for t, f, ed, n, exp, diff, tg, dur, v in tf:
            print('   %s %s [%s] count %s expected %s diff %s tail_gap %s file %s s verdict %s'
                  % (t, f, ed, n, exp, diff, tg, dur, v))
        return 4
    if '--require-tailout' in sys.argv:
        to = tailout_rows(args)
        if to:
            print('NOTE: %d row(s) timestamp their last word after the file end, so the last-word'
                  ' coverage argument is unavailable on them (not a fault):' % len(to))
            for t, f, ed, tg in to[:12]:
                print('   %s %s [%s] tail_gap +%.2f s' % (t, f, ed, tg))
    nr = noreader_rows(args) if '--require-evidence' in sys.argv else []
    if nr:
        print('FAIL: %d row(s) carry a count and a positive verdict with no reader behind it:' % len(nr))
        for t, f, ed, v, tr in nr[:20]:
            print('   %s %s [%s] verdict %s, evidence string %r' % (t, f, ed, v, tr))
        return 2
    if require and noread:
        print('FAIL: %d file(s) carry no usable per-row read record, and --require-reads was given' % noread)
        return 2
    return 1 if (files_shape or files_judge or files_both) else 0


# ---------------------------------------------------------------- stitched reads and impossible transcripts
# Rule 40: a stitched read cannot carry a verdict, so a chunked row that reappears means a stitched
# read came back in. Rule 54: a transcript that repeats a whole ayah is refuted by the file's own
# length once the reciter's rate is measured - the heard words would need more seconds than the file
# has. Both are arithmetic on numbers the row already carries.
def chunked_rows(paths):
    bad = []
    for path in paths:
        try:
            doc = json.load(open(path))
        except Exception:
            continue
        for r in doc.get('files') or []:
            blocks = list((r.get('read_counts') or {}).items()) if isinstance(r.get('read_counts'), dict) else []
            if isinstance(r.get('read'), dict):
                blocks += [('row', r['read'])]
            for ed, b in blocks:
                if isinstance(b, dict) and b.get('chunked'):
                    bad.append((os.path.basename(path), r.get('file', '?'), ed, b.get('verdict')))
    return bad


def dup_rows(paths, rates=None):
    """Heard count roughly double the expected, on a file too short to hold the heard words."""
    rates = rates or {}
    bad = []
    for path in paths:
        try:
            doc = json.load(open(path))
        except Exception:
            continue
        key = os.path.basename(path).replace('spans_', '').split('_')[0].replace('.json', '')
        rate = rates.get(key) or rates.get(os.path.basename(path)) or 0.63
        for r in doc.get('files') or []:
            dur = r.get('duration_s')
            if dur is None and r.get('end_s') is not None and r.get('start_s') is not None:
                dur = float(r['end_s']) - float(r['start_s'])
            if not dur:
                continue
            for ed, b in ((r.get('read_counts') or {}).items() if isinstance(r.get('read_counts'), dict) else []):
                if not isinstance(b, dict):
                    continue
                n, exp = b.get('heard_words'), b.get('expected_tokens')
                if not isinstance(n, int) or not isinstance(exp, int) or exp < 4:
                    continue
                if n >= 1.7 * exp and n / rate > dur:
                    bad.append((os.path.basename(path), r.get('file', '?'), ed, n, exp,
                                round(n / rate, 1), round(dur, 2), b.get('verdict')))
    return bad


# ---------------------------------------------------------------- a clearance cannot rest on the read failing
# A cleared verdict is a claim that the read is trustworthy. If the note's own explanation is a
# span the reader did not produce at all - a phrase heard as nothing - the word alignment came
# apart, and the row is unsettled whatever the verdict field says. Paired here with a tail gap
# outside wG's band, because that is the conjunction that shows both failures in one row.
UNSOUND_CLEAR = re.compile(r'\(nothing\)|heard as nothing|nothing\b', re.I)


def unsound_clear_rows(paths):
    bad = []
    for path in paths:
        try:
            doc = json.load(open(path))
        except Exception:
            continue
        for r in doc.get('files') or []:
            rc = r.get('read_counts')
            if not isinstance(rc, dict):
                continue
            for ed, blk in rc.items():
                if not isinstance(blk, dict):
                    continue
                if str(blk.get('verdict') or '') != 'cleared':
                    continue
                tg = blk.get('tail_gap')
                note = str(blk.get('note') or '')
                if tg is not None and (float(tg) > TAIL_POS or float(tg) < TAIL_NEG) and UNSOUND_CLEAR.search(note):
                    bad.append((os.path.basename(path), r.get('file', '?'), ed, blk.get('heard_words'),
                                blk.get('expected_tokens'), float(tg), note.strip()[:120]))
    return bad


def edition_split_rows(paths, on='count'):
    """One file read in two editions that disagree. Both cannot describe what was heard."""
    bad = []
    for path in paths:
        try:
            doc = json.load(open(path))
        except Exception:
            continue
        for r in doc.get('files') or []:
            rc = r.get('read_counts')
            if not isinstance(rc, dict) or len(rc) < 2:
                continue
            blocks = {ed: b for ed, b in rc.items()
                      if isinstance(b, dict) and isinstance(b.get('heard_words'), (int, float))}
            if len(blocks) < 2:
                continue
            if on == 'count':
                vals = {ed: b.get('heard_words') for ed, b in blocks.items()}
                if len(set(vals.values())) > 1:
                    bad.append((os.path.basename(path), r.get('file', '?'), vals,
                                {ed: str(b.get('verdict') or '') for ed, b in blocks.items()}))
            else:
                vals = {ed: str(b.get('note') or '').strip() for ed, b in blocks.items()}
                if len(set(vals.values())) > 1:
                    bad.append((os.path.basename(path), r.get('file', '?'), vals,
                                {ed: str(b.get('verdict') or '') for ed, b in blocks.items()}))
    return bad


# ---------------------------------------------------------------- tail gap beyond the reader's own noise
# wG's rule (2026-12-07), measured before it was written: across 679 row-editions in
# parts 019-024 with every file duration read off disk, every healthy row sits between
# -1.14 s and +0.63 s of tail gap. The small positive overshoot is the reader's last
# segment timestamp running past the decoder length, not a boundary fault. So the trip
# is positive beyond 1 s (an overshoot worth a look) and negative beyond 3 s (a loop, or
# a truncated read). The first form of this check - fail when |tail_gap| exceeds the
# file duration - was mine, not measured, and fired on 89 healthy rows; a proposed check
# is a claim about a class, and the class is counted before the check goes in.
TAIL_POS = 1.0
TAIL_NEG = -3.0


def tailfit_rows(paths):
    bad = []
    for path in paths:
        try:
            doc = json.load(open(path))
        except Exception:
            continue
        for r in doc.get('files') or []:
            name = r.get('file', '?')
            dur = r.get('duration_s')
            if dur is None and r.get('end_s') is not None and r.get('start_s') is not None:
                dur = float(r['end_s']) - float(r['start_s'])
            if isinstance(r.get('read_counts'), dict):
                blocks = list(r['read_counts'].items())
            elif isinstance(r.get('read'), dict):
                blocks = [(doc.get('edition', 'row'), r['read'])]
            else:
                blocks = [(ed, r[ed].get('read')) for ed in ('128', '64')
                          if isinstance(r.get(ed), dict) and isinstance(r[ed].get('read'), dict)]
            for ed, blk in blocks:
                if not isinstance(blk, dict):
                    continue
                tg = blk.get('tail_gap')
                if tg is None:
                    continue
                tg = float(tg)
                if tg > TAIL_POS or tg < TAIL_NEG:
                    bad.append((os.path.basename(path), name, ed, blk.get('heard_words'),
                                blk.get('expected_tokens'), blk.get('diff'), tg, dur,
                                blk.get('verdict')))
    return bad


def tailout_rows(paths):
    """Rows whose last word is timestamped outside the file: coverage argument unavailable."""
    out = []
    for path in paths:
        try:
            doc = json.load(open(path))
        except Exception:
            continue
        for r in doc.get('files') or []:
            dur = r.get('duration_s')
            if dur is None and r.get('end_s') is not None and r.get('start_s') is not None:
                dur = float(r['end_s']) - float(r['start_s'])
            if not dur:
                continue
            blocks = list(r['read_counts'].items()) if isinstance(r.get('read_counts'), dict) else []
            for ed, blk in blocks:
                if not isinstance(blk, dict):
                    continue
                tg = blk.get('tail_gap')
                if tg is not None and float(tg) > 0:
                    out.append((os.path.basename(path), r.get('file', '?'), ed, float(tg)))
    return out


# ---------------------------------------------------------------- evidence that is not evidence
# A row can carry a count and a positive verdict while the instrument that produced it
# never stored what it heard. That is worse than a tokenless row: a verdict looks like
# work that was done. It fails as its own class and cannot be satisfied by adding a token.
NOREADER = re.compile(r'duration[- ]comparison|names no reader|no reader|unknown reader|not stored', re.I)


def noreader_rows(paths):
    bad = []
    for path in paths:
        try:
            doc = json.load(open(path))
        except Exception:
            continue
        for fname, ed, b in rows_of(doc):
            if not isinstance(b, dict):
                continue
            b = _norm_first_tokens(b)
            has_count = b.get('n') is not None or b.get('expected') is not None
            verdict = str(b.get('verdict') or '')
            tr = ' '.join(str(b.get(k) or '') for k in ('transcript', 'instrument', 'note'))
            positive = verdict in ('clean', 'cleared', 'stands')
            names_nothing = (not str(b.get('instrument') or '').strip()
                             or str(b.get('instrument') or '').strip().lower() in ('unknown', 'none')
                             or bool(NOREADER.search(tr)))
            if has_count and positive and names_nothing:
                bad.append((os.path.basename(path), str(fname), ed, verdict, tr.strip()[:90]))
    return bad


# ---------------------------------------------------------------- read-block shape
# A table whose read block sits one level away from where the instrument looks reads
# as 0.0 percent coverage, which is indistinguishable from a table with no reads. The
# shape is a fact about the table, so classify it and FAIL on the shapes no instrument
# can mean, rather than printing a percentage that cannot be about anything.
def read_shape(doc):
    files = doc.get('files') or []
    if not files:
        return 'E', 0, 'no rows'
    r0 = files[0]
    if isinstance(r0.get('read'), dict) and r0['read']:
        k = next(iter(r0['read']))
        if isinstance(r0['read'].get(k), dict):
            return 'A', len(files), "row['read'][ed]"
        if 'verdict' in r0['read']:
            return 'A', len(files), "row['read'] flat with a verdict"
    if isinstance(r0.get('read_counts'), dict):
        return 'B', len(files), "row['read_counts'][ed]"
    for key, val in r0.items():
        if isinstance(val, dict) and isinstance(val.get('read'), dict):
            return 'C', len(files), "row[%r]['read'] - one level deeper than the instrument looks" % key
    for key, val in r0.items():
        if isinstance(val, dict) and ('n' in val or 'verdict' in val):
            return 'D', len(files), 'flat row[%r] with n or verdict' % key
    return 'E', len(files), 'no per-row read block'


def shapes_mode(paths):
    """Print each table's read-block class. C, D and E fail, and E is its own failure:
    a table with no read block has no evidence, which is not the same as having evidence
    with no tokens."""
    import json as _json
    counts = {}
    bad = []
    for path in paths:
        try:
            doc = _json.load(open(path))
        except Exception as e:
            print('FAIL: cannot read %s (%s)' % (path, e))
            return 1
        cls, n, where = read_shape(doc)
        counts[cls] = counts.get(cls, 0) + 1
        print('  %-28s class %s  rows %4d  %s' % (os.path.basename(path), cls, n, where))
        if cls in ('C', 'D', 'E'):
            bad.append((os.path.basename(path), cls, n, where))
    print('  classes: ' + ', '.join('%s %d' % (k, counts[k]) for k in sorted(counts)) + ' over %d table(s)' % len(paths))
    if bad:
        print('FAIL: %d table(s) in a shape no instrument can read:' % len(bad))
        for name, cls, n, where in bad:
            print('   %s class %s, %d rows, %s' % (name, cls, n, where))
        return 1
    return 0


# ---------------------------------------------------------------- boundary pair test
import difflib

def _norm_ar(w):
    w = str(w)
    for ch in '\u064B\u064C\u064D\u064E\u064F\u0650\u0651\u0652\u0670\u0640':
        w = w.replace(ch, '')
    for a, b in (('\u0623', '\u0627'), ('\u0625', '\u0627'), ('\u0622', '\u0627'),
                 ('\u0649', '\u064A'), ('\u0629', '\u0647'), ('\u0626', '\u064A'), ('\u0624', '\u0648')):
        w = w.replace(a, b)
    return w.strip()

def _sim_ar(a, b):
    a, b = _norm_ar(a), _norm_ar(b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    if a.startswith(b) or b.startswith(a):
        return 0.9
    return difflib.SequenceMatcher(None, a, b).ratio()

def pair_mode(paths, repo):
    import re as _re
    tok_path = os.path.join(repo, 'tools', 'text_tokens.json')
    try:
        ref = json.load(open(tok_path))
    except Exception as e:
        print('FAIL: cannot read the reference text at %s (%s) - the pair test cannot run' % (tok_path, e))
        return 1
    if not paths:
        print('FAIL: --pair was given no span table to screen. A screen that reads nothing is not a pass.')
        return 1
    tables = screened = total = ortho = 0
    defects, opens, unattributed = [], [], []
    skipped = []   # (table, file, edition, reason) - a screen that drops rows must name them
    for path in paths:
        try:
            doc = json.load(open(path))
        except Exception:
            continue
        tables += 1
        # A part-named table (spans_043_part56.json) is still surah 043. Parsing the
        # name with split('_')[-1] gave "part56", int() raised, and the table was
        # dropped WHOLE - 158 rows, 148 of them carrying a first heard token, never
        # screened, with the result printed as if it were the tree. Rule 34: attribute
        # every table to a surah or fail; never narrow the input and pass.
        _m = _re.search(r'_(\d{3})', os.path.basename(path))
        surah = _m.group(1) if _m else ''
        try:
            ayahs = ref[str(int(surah))]
        except Exception:
            unattributed.append(os.path.basename(path))
            continue
        # Screen every row shape, not just rows whose record sits under "read".
        # Reading only "read" made the pair test blind to every table written with
        # read_counts - the majority of the tree - and its "1,920 carrying a token"
        # was that blindness, not the tree.
        rd_all = {}
        for fname, ed, b in rows_of(doc):
            rd_all.setdefault(fname, {})[ed] = b
        total += sum(len(v) for v in rd_all.values())
        for fname, eds in rd_all.items():
            m = _re.match(r'^(\d{3})(\d{3})', str(fname))
            if not m:
                continue
            ay = int(m.group(2))
            for ed, b in eds.items():
                b = _norm_first_tokens(b)
                if not isinstance(b, dict) or not b.get('first_heard'):
                    skipped.append((os.path.basename(path), fname, ed, 'no first heard token in the row'))
                    continue
                if ay < 2:
                    skipped.append((os.path.basename(path), fname, ed, 'ayah 1 - no previous ayah, so no boundary to test'))
                    continue
                if ay > len(ayahs):
                    skipped.append((os.path.basename(path), fname, ed, 'ayah number past the surah count in the reference'))
                    continue
                prev = [w for w in ayahs[ay - 2] if w]
                cur = [w for w in ayahs[ay - 1] if w]
                if not prev or not cur:
                    skipped.append((os.path.basename(path), fname, ed, 'previous or current ayah has no tokens in the reference'))
                    continue
                screened += 1
                fh = b['first_heard']
                scored = [(_sim_ar(fh, w), w) for w in prev[-8:]]
                pb, pmatch = max(scored)
                ob = _sim_ar(fh, cur[0])
                d = b.get('diff')
                a1, a2 = _norm_ar(fh), _norm_ar(pmatch)
                ham = (a1 != a2 and len(a1) == len(a2) and sum(1 for x, y in zip(a1, a2) if x != y) <= 1)
                fused = (a1 != a2 and a2 and (a1.endswith(a2) or a1.startswith(a2) or a2.endswith(a1) or a2.startswith(a1)))
                if pb >= 0.8 and ob < 0.8 and (ham or fused):
                    ortho += 1
                elif pb >= 0.8 and ob < 0.8:
                    direction = ('EARLY (this file lost its tail)' if (isinstance(d, int) and d < 0) else
                                 'LATE (this file kept the next ayah head)' if (isinstance(d, int) and d > 0) else
                                 'direction unknown')
                    defects.append((surah, fname, ed, fh, cur[0], pmatch, pb, ob, d, direction))
                elif pb >= 0.6 and ob < 0.8:
                    opens.append((surah, fname, ed, fh, cur[0], pb, ob, d))
    print('')
    print('%d table(s), %d row-edition(s) with a read record, %d carrying a first heard token (%.1f%% coverage)'
          % (tables, total, screened, (100.0 * screened / total) if total else 0.0))
    print('  BOUNDARY DEFECTS: %d' % len(defects))
    for d in defects:
        print('    %s %s [%s] first heard %r against its own %r; matched %r in the previous ayah (%.2f vs %.2f), diff %s: %s'
              % (d[0], d[1], d[2], d[3], d[4], d[5], d[6], d[7], d[8], d[9]))
    print('  excluded as recogniser orthography or a fused clitic: %d' % ortho)
    print('  ROWS SCREENED OUT: %d, named below with their reason' % len(skipped))
    for t, f, ed, why in skipped[:60]:
        print('    %s %s [%s] %s' % (t, f, ed, why))
    if len(skipped) > 60:
        print('    ... and %d more' % (len(skipped) - 60))
    if unattributed:
        print('FAIL: %d table(s) could not be attributed to a surah and were NOT screened: %s'
              % (len(unattributed), ', '.join(unattributed)))
        return 1
    print('  OPEN CANDIDATES (near-miss, not adjudicated): %d' % len(opens))
    for c in opens[:20]:
        print('    %s %s [%s] first heard %r against its own %r (%.2f vs %.2f), diff %s'
              % (c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7]))
    if screened == 0:
        print('FAIL: 0 row-edition(s) screened - no row in these tables carries a first heard token.')
        return 1
    return 1 if defects else 0


# ---------------------------------------------------------------- merge check
# A branch that deletes 540 files passes every check that asks whether what it adds is
# right. This asks the other direction: is the tip current, did it remove anything, and
# did it touch a path outside its declared scope.

def mergecheck_mode(repo, tip, scope):
    bad = 0
    # resolve the comparison base ourselves and print it. A stale origin/main ref answers
    # about the wrong input and looks exactly like a pass; a missing one prints nothing.
    fr = subprocess.run(['git', '-C', repo, 'fetch', '-q', 'origin', '+refs/heads/main:refs/remotes/origin/main'],
                        capture_output=True, text=True)
    if fr.returncode != 0:
        print('FAIL: could not fetch origin/main into %s: %s' % (repo, fr.stderr.strip()[:200]))
        return 1
    base = subprocess.run(['git', '-C', repo, 'rev-parse', 'origin/main'],
                          capture_output=True, text=True)
    if base.returncode != 0 or not base.stdout.strip():
        print('FAIL: origin/main does not resolve in %s after an explicit fetch' % repo)
        return 1
    base_sha = base.stdout.strip()
    remote = subprocess.run(['git', '-C', repo, 'ls-remote', 'origin', 'refs/heads/main'],
                            capture_output=True, text=True).stdout.split()
    remote_sha = remote[0] if remote else ''
    print('  base compared against: origin/main %s, remote %s%s'
          % (base_sha[:12], remote_sha[:12] or 'UNREADABLE',
             '' if (remote_sha and remote_sha == base_sha) else '  MISMATCH - the local ref is not the remote'))
    if remote_sha and remote_sha != base_sha:
        bad += 1
    r = subprocess.run(['git', '-C', repo, 'rev-list', '--count', tip + '..origin/main'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print('FAIL: cannot read %s in %s' % (tip, repo))
        return 1
    behind = int(r.stdout.strip() or 0)
    print('MERGE-CHECK %s in %s' % (tip[:12], repo))
    print('  commits on main that the tip does not contain: %d  [%s]'
          % (behind, 'current base' if behind == 0 else 'behind main - informational only, --no-ff merge carries it'))
    # a stale base is not a defect by itself; it is how a bad tip hides deletions.
    # The refusals below are the real test, and they read the diff against CURRENT main.
    # A branch whose tree is identical to main is not a branch: a reader cannot tell
    # whether it carried work or was empty, and anything reading it that minute sees
    # main's tables and reports them as the branch's. (wL, 04:34.)
    same = subprocess.run(['git', '-C', repo, 'diff', '--quiet', 'origin/main', tip])
    if same.returncode == 0:
        print('FAIL: the tip %s has a tree identical to origin/main - the branch proves nothing' % tip[:12])
        return 1
    mb = subprocess.run(['git', '-C', repo, 'merge-base', 'origin/main', tip],
                        capture_output=True, text=True).stdout.strip()
    out = subprocess.run(['git', '-C', repo, 'diff', '--name-status', mb, tip],
                         capture_output=True, text=True).stdout
    lines = [l for l in out.split('\n') if l.strip()]
    dels = [l for l in lines if l.startswith('D')]
    outside = []
    for l in lines:
        path = l.split('\t')[-1]
        if path.endswith('.mp3'):
            continue
        if not any(path.startswith(sc) for sc in scope):
            outside.append(l)
    print('  changed paths: %d, deletions: %d, outside declared scope: %d'
          % (len(lines), len(dels), len(outside)))
    for l in dels[:10]:
        print('    DELETION %s' % l)
    for l in outside[:10]:
        print('    OUTSIDE  %s' % l)
    if dels or outside:
        bad += 1
    print('  VERDICT: %s' % ('OK to merge' if bad == 0 else 'REFUSE'))
    return 0 if bad == 0 else 1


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


def _resolves(repo, rev):
    return subprocess.run(['git', '-C', repo, 'rev-parse', '--verify', '--quiet', rev + '^{commit}'],
                          capture_output=True).returncode == 0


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
    unresolved = []
    for i, e in enumerate(entries):
        if not _resolves(repo, e.get('tree_sha') or ''):
            unresolved.append((i, e.get('surah'), (e.get('tree_sha') or '')[:12]))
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
    for i, su, sha in unresolved:
        print('LEDGER-BAD entry %d %s: tree %s does not resolve in this repo - the audio could not be checked'
              % (i, su, sha))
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
        n_prov += len(prov)
        if prov:
            prov_files += 1
        print('FAIL      %s  shape %d  judgement %d' % (os.path.basename(p), len(shape), len(judge)))
        for name, ed, why in shape[:3]:
            print('            SHAPE     %s [%s] %s' % (name, ed, why))
        for name, ed, why in judge[:3]:
            print('            JUDGEMENT %s [%s] %s' % (name, ed, why))
        for name, ed, why2 in prov[:2]:
            print('            PROVENANCE %s [%s] %s' % (name, ed, why2))
        if len(shape) > 3 or len(judge) > 3:
            print('            ... %d shape, %d judgement, %d provenance in total' % (len(shape), len(judge), len(prov)))
    print('')
    print('%d files: %d pass, %d shape-only, %d judgement-only, %d both, %d no per-row read record'
          % (total, passed, files_shape, files_judge, files_both, noread))
    print('violations: %d shape (spelling), %d judgement (a decision missing)' % (n_shape, n_judge))
    print('provenance: %d row(s) in %d file(s) name no instrument or no transcript  [%s]'
          % (n_prov, prov_files, 'BLOCKING (--require-provenance)' if prov_required else 'reported, not blocking'))
    if prov_required and n_prov:
        print('FAIL: %d row(s) carry a count with no named instrument or transcript' % n_prov)
        return 2
    if require and noread:
        print('FAIL: %d file(s) carry no per-row read record, and --require-reads was given' % noread)
        return 2
    return 1 if (files_shape or files_judge or files_both) else 0


if __name__ == '__main__':
    sys.exit(main())
