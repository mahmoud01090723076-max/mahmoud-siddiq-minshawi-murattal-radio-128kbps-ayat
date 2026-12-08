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

"""
--gate
------
Usage: python3 tools/coverage.py --gate [--against origin/main] [--other PATH] [--clone-edition 128|64] [--dump13 PATH]
       python3 tools/coverage.py --gate-codes         print this table and stop
       python3 tools/coverage.py --gate-codes-check   fail if this table and the codes in the source drift apart

Every line the gate prints starts with GATE and carries one code. The process exit code is the MOST SEVERE
failure code the run fired, by the class order in the table below - HARD, then COULD-NOT-CHECK, then CANDIDATE,
then NOTE - with ties broken by the lowest number. It used to be the first code set, which meant the lowest
number, and that hid every code above the first: exit 20 fires on every run because the population write always
happens, so a baseline breach on 41 or 42 printed FAIL and left the status reading 20. The run also prints one
line at the end naming every code it fired, because the status carries one and a reader needs all of them.
Notes and could-not-check lines never set the code.

Three classes, and the distinction is the point:

  HARD FAILURE     the tree is wrong and the run must not be treated as green.
  CANDIDATE        a pair for a windowed read, NOT a defect. Exit 32 is this class. A row whose
                   missing word sits at the neighbour head is a question to answer with a window,
                   never a verdict that a file is broken, and never grounds to re-cut.
  COULD-NOT-CHECK  the check could not run here (a reference that needs --other, a master not on
                   this box, an instrument that does not record the setting). Silence is not a pass.
  NOTE             recorded, never counted, never a failure.

Codes:
  3   HARD            a row-edition changed verdict with no new read behind it
  4   HARD            a row-edition lost a read the reference already had
  5   NOTE            a file that cannot be compared between the clones (missing in the other)
  6   NOTE            a row present in one clone and not the other, in the same table
  8   HARD            a file whose probed bitrate disagrees with the re-encode note that names it
  9   HARD            a verdict beside a re-encode note that disagrees with it
  10  HARD            an audio block recording a bitrate that is not its edition
  11  HARD            a table that differs between the clones
  12  HARD            a stored header count does not match the rows
  13  HARD            a positive verdict with no per-row count
  14  HARD            a row carries both read keys, or a table mixes them
  16  HARD            a pair appears twice or an ayah appears nowhere
  17  NOTE            a changed file whose duration is not end_s minus start_s (a declared re-cut is a note)
  18  HARD            a per-row count with no named instrument
  19  HARD            a table names one read-state key at the top and uses the other in its rows
  20  NOTE            a count at least 3 below the ayah token count (an over-count is a note)
  21  HARD            reset and gap accounting across a master boundary
  22  HARD            internal: a stamp-with-no-count row-edition that is not in the hollow class
  23  HARD            the tree transcribes with more than one vad_filter setting
  24  HARD            a key in the wrong block (read key in an audio block or the reverse)
  25  COULD-NOT-CHECK master integrity, decoded duration against the catalogue duration
  26  COULD-NOT-CHECK editions_identical, spans and sample counts between the two editions
  27  COULD-NOT-CHECK reference identity against the other clone (needs --other)
  28  HARD            an audio block whose recorded measurement cannot be verified
  29  HARD            a span table that does not parse
  30  HARD            a master_repeat_note and its row disagree
  31  COULD-NOT-CHECK reference provenance: a recorded sha that is not the committed reference
  32  CANDIDATE       seam candidates: a short row-edition whose missing word sits at the neighbour head. A CANDIDATE is a pair for a windowed read, NOT a defect
  33  NOTE            a note that calls a block stamped while the block carries its own read
  20  NOTE            a count at least 3 below the ayah token count. OPEN QUESTION, written down 8 December
                    2026 and not acted on: this code fires on EVERY run, because the population write always
                    happens. A code that is always on is not a condition but a standing fact, and a failure
                    code everyone learns to ignore is the same mechanism as a permanent COVER failure. Either
                    the 25 units are a permanent state of the corpus and 20 should not be a code at all, or the
                    write belongs outside the code space. Not changed tonight.
  34  NOTE            short counts without an explanation: a reader finding, closes no part and opens none
  41  HARD            a count correction that puts n below a heard count the row itself records (rule 196).
                    Carries a baseline: fails only above it, so the check passes on the day it is born
  42  HARD            a statement in a note that the row own numbers contradict (rule 197). Carries a
                    baseline, same rule
  35  HARD            a header whose clean count and flagged list do not add up to files_read
  36  COULD-NOT-CHECK condition_on_previous_text is not recorded, or differs between call sites
  37  HARD            a cleared row-edition cites neither a number nor an owner message id, so the
                    clearance is an assertion; boilerplate notes reused across rows are reported too

Known blind spot, with a fixture that passes: nothing in the gate opens a row's read_record. A row
can name a read file that is not in the tree and the gate accepts it, so read_record is a citation
the tree does not verify. That is deliberate for now, because the read files live outside the repos,
and it is written down here so a later reader does not mistake an unverified citation for provenance.
"""
import collections
import glob
import re as _re
_RE64 = _re.compile(r'[0-9a-f]{64}')
import json
import os
import sys


# ---- one definition of a hollow row-edition and of a stamp, used by the gate and by the report ----
GOOD_SET = ('clean', 'cleared', 'stands')
NO_INSTRUMENT = ('', 'unknown', 'none', 'n/a', 'null')
MASTER_TOL = 2.0   # seconds, the same guard fetchpart.py and cut_part.py apply to a master
# 'stamped' must match as a WORD: a note that says "a word-timestamped read of master 11483230" is a description
# of the read, not a stamp, and the bare substring convicted it - which opened part 18 and dropped the closed
# count 44 to 43 on a sentence. The claim being tested is "this block was stamped from the edition block".
STAMP_NOTE = _re.compile(r'\bstamped\b|copied from the edition block', _re.I)


def row_block(r, ed):
    b = r.get('read_counts') or r.get('read') or {}
    return b.get(ed)


def is_hollow(b):
    """A verdict with no count, no tokens/transcript and no named instrument is a claim, not a read."""
    cnt = b.get('n') if b.get('n') is not None else b.get('heard_words')
    tok = (b.get('expected') if b.get('expected') is not None else b.get('expected_tokens')) \
        or b.get('transcript') or b.get('first_heard') or b.get('counted')
    inst = b.get('instrument') or b.get('counted_by') or b.get('reader') or ''
    if str(inst).strip().lower() in NO_INSTRUMENT:
        inst = ''
    return (cnt is None) or (not tok) or (not inst)


def stamp_reason(b):
    """An instrument string does not launder a copied count: the note is the evidence."""
    note = b.get('note') if isinstance(b.get('note'), str) else ''
    inst = str(b.get('instrument') or b.get('counted_by') or b.get('reader') or '')
    if b.get('edition_block') is True:
        return 'edition_block flag'
    if STAMP_NOTE.search(note):
        return 'note says stamped'
    if b.get('previous_instrument'):
        return 'instrument replaced'
    if inst.strip() == 'whole_file_asr' and b.get('n') is None:
        return 'whole_file_asr with no per-row count'
    return None


_TOKSPAN = _re.compile(r'[\u0600-\u06FF]{2,}')
_RANGE = _re.compile(r'(\d+(?:\.\d+)?)\s*(?:-|to|\u2013)\s*(\d+(?:\.\d+)?)\s*s\b')


_FAILED = []


_SEVERITY = {'HARD': 0, 'COULD-NOT-CHECK': 1, 'CANDIDATE': 2, 'NOTE': 3}


def _severity_code(codes):
    """The most severe code among those a run fired, ties broken by the lowest number.

    The process exit status can carry one number, and a script reads the status while a person reads the output. The
    status therefore carries the worst thing that happened, not the first: exit 20 fires on every run because the
    population write always happens, and under first-wins it hid every code above it, so a baseline breach on 41 or
    42 printed FAIL and left the status reading 20. Severity is the class order the codes table already uses - HARD,
    then COULD-NOT-CHECK, then CANDIDATE, then NOTE.
    """
    return sorted(set(codes), key=lambda c: (_SEVERITY.get(_code_class(c), 9), c))[0]


def _fail(code, rc):
    """Record a failure code and keep the first one as the process code.

    The exit code can only carry one number, so a run that fires 20 and 42 reports 20. Every code fired is collected
    here and printed once at the end, because a check that fails without the run looking different is the failure
    mode the gate exists to prevent: a code above the first one set was invisible in the exit status before this.
    """
    _FAILED.append(code)
    return rc or code


def explained_short(r, b, deficit=None, ref=None):
    """A cleared row with a short count closes only when the reader's collapse is NAMED and independently checked.

    The owner accepted one part going 42 to 41 rather than a worker writing clean on a short count, and asked for a
    third state instead of a looser second one: cleared, count short, explained. It qualifies only when both hold -
    the collapse is named in the note by its tokens and its time range, and an independent check agrees (per-token
    duration against the median, or a windowed read hearing the interior in order). A cleared row that says "count
    short" with no name and no independent check is a rubber stamp, so the note is read mechanically rather than
    trusting the verdict word.

    A named fusion at a reference position is the second route to the same state, added on the owner's condition of
    8 December 2026, and it carries its own arithmetic instead of a time range.
    """
    # Second route, first in the code, the owner's condition of 8 December 2026: a named fusion at a reference
    # position stands in for the time range, because a fused word has no stretch of audio to name. A time range
    # proves WHERE the words went; the arithmetic proves HOW MANY, and the arithmetic is the one a fusion can
    # supply. So the fusions must account for the whole deficit exactly - a pair heard as one token accounts for
    # one - and a row that sits two short while naming one fusion stays unexplained.
    if isinstance(deficit, int) and deficit > 0 and fusion_accounted(b, ref) == deficit:
        return True
    note = b.get('note') if isinstance(b.get('note'), str) else ''
    if not note:
        return False
    toks = _TOKSPAN.findall(note)
    rng = _RANGE.search(note)
    if len(toks) < 2 or not rng:
        return False
    # an independent check: a per-token duration against the median, or a windowed read of the interior
    indep = any(k in b for k in ('s_per_word', 'per_token_s', 'median_s', 'window_s', 'window',
                                 'windowed_read', 'interior_in_order', 'windowed'))
    if not indep:
        indep = any(k in (r or {}) for k in ('s_per_word', 'per_token_s', 'windowed_read', 'window'))
    return bool(indep)


def _fold_ar(s):
    """Fold a token for comparison only: no diacritics, alef variants to alef, alef maqsura to ya, ta marbuta
    to ha, hamza dropped. The same folding asrblock.norm uses, so a fusion is judged on letters."""
    s = _re.sub(r'[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]', '', s)
    s = _re.sub(r'[\u0622\u0623\u0625\u0671]', '\u0627', s)
    return s.replace('\u0649', '\u064A').replace('\u0629', '\u0647').replace('\u0621', '')


def _edit1(a, b):
    """True when a and b are within one insertion, deletion or substitution of each other."""
    if abs(len(a) - len(b)) > 1:
        return False
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return prev[-1] <= 1


def fusion_claims(b, ref=None):
    """(tokens of deficit accounted for, reasons a claimed fusion is refused).

    A fusion is named as fusion_pairs: a list of {ref_positions: [i, j, ...], heard: token}, reference positions
    1-based and consecutive, the pair heard as one token. It accounts for len(ref_positions) - 1 tokens. It is
    refused, and the whole row accounts for nothing, when the positions are not consecutive, when the heard token
    is not in the row's own read, when a position falls outside the ayah, or when the heard token is not the
    concatenation of those reference tokens within one letter. A refused claim is recorded with its reason: a
    rejected fusion and no fusion claim are different facts, and only one of them needs a reader.
    """
    fps = b.get('fusion_pairs')
    if not isinstance(fps, list) or not fps:
        return 0, []
    heard = [_fold_ar(t) for t in (b.get('tokens') or []) if isinstance(t, str)]
    acc, reasons = 0, []
    for fp in fps:
        if not isinstance(fp, dict):
            reasons.append('a fusion entry that is not an object')
            continue
        pos = fp.get('ref_positions')
        h = fp.get('heard')
        if not isinstance(pos, list) or len(pos) < 2 or not isinstance(h, str):
            reasons.append('a fusion entry without two or more reference positions and a heard token')
            continue
        if not all(isinstance(p, int) for p in pos):
            reasons.append('reference positions %s that are not integers' % (pos,))
            continue
        if sorted(pos) != list(range(min(pos), min(pos) + len(pos))):
            reasons.append('reference positions %s that are not consecutive' % (pos,))
            continue
        if _fold_ar(h) not in heard:
            reasons.append('the heard token %s is not in the row own read' % h)
            continue
        if ref is None:
            reasons.append('no reference token list for this row, so %s cannot be checked' % h)
            continue
        if not all(1 <= p <= len(ref) for p in pos):
            reasons.append('reference positions %s outside an ayah of %d token(s)' % (pos, len(ref)))
            continue
        want = ''.join(_fold_ar(ref[p - 1]) for p in pos)
        if not _edit1(_fold_ar(h), want):
            reasons.append('the heard token %s is not %s within one letter' % (h, want))
            continue
        acc += len(pos) - 1
    if reasons:
        return 0, reasons
    return acc, []


def fusion_accounted(b, ref=None):
    return fusion_claims(b, ref)[0]


_CORR = _re.compile(r'n\s+corrected\s+from\s+(\d+)\s+to\s+(\d+)', _re.I)


def count_corrected(b):
    """(True, detail) when a row's n was brought into agreement with the row's own records, (False, reason) when a
    correction is claimed but the records do not now agree.

    The owner's split of 8 December 2026: a row whose deficit is covered after its count was corrected is not the
    same good news as a row the audio closed. The correction is an audio-neutral fact about the records, so it gets
    its own bucket rather than being added into a total that then reads as if the read had been checked. The claim
    is verified against the row rather than believed: n, n_tokens, the token list and the transcript text must all
    read the corrected number, or the correction is refused and the row keeps whatever other ground it has.
    """
    note = b.get('note') if isinstance(b.get('note'), str) else ''
    nc = b.get('n_correction')
    if isinstance(nc, dict) and isinstance(nc.get('to'), int):
        old, new = nc.get('from'), nc.get('to')
    else:
        m = _CORR.search(note)
        if not m:
            return False, None
        old, new = int(m.group(1)), int(m.group(2))
    n = b.get('n')
    ntok = b.get('n_tokens')
    toks = b.get('tokens')
    txt = b.get('transcript_text')
    why = []
    if n != new:
        why.append('n is %s and the note says the correction made it %s' % (n, new))
    if not isinstance(ntok, int) or ntok != n:
        why.append('n_tokens is %s against n %s' % (ntok, n))
    if not isinstance(toks, list) or len(toks) != n:
        why.append('the token list holds %s against n %s'
                   % (len(toks) if isinstance(toks, list) else 'no list', n))
    if not isinstance(txt, str) or len(txt.split()) != n:
        why.append('the transcript text holds %s word(s) against n %s'
                   % (len(txt.split()) if isinstance(txt, str) else 'no text', n))
    if why:
        return False, 'claimed and refused: ' + '; '.join(why)
    return True, ('n corrected from %d to %d, and n_tokens, the token list and the transcript text all read %d'
                  % (old, new, n))


_RX_DIFF = _re.compile(r'diff\s*(-?\d+)')
_RX_OF = _re.compile(r'heard tokens \d+-\d+ of (\d+)')


def correction_below_window(b):
    """(True, reason) when a count correction has put n below a heard count the row itself records.

    Rule 195, the owner's precedence: an audio measurement outranks a count correction, always. Where a row records
    a windowed read that heard more tokens than its corrected n, the correction has overruled the audio, and the
    disagreement is recorded rather than resolved by lowering the count.
    """
    w = b.get('windowed_n')
    we = b.get('windowed_expected')
    n = b.get('n')
    if not isinstance(w, int) or not isinstance(n, int):
        return False, None
    note = b.get('note') if isinstance(b.get('note'), str) else ''
    has_corr = isinstance(b.get('n_correction'), dict) or bool(_CORR.search(note))
    if not has_corr:
        # no correction, so nothing has overruled the audio: a whole-file count below a windowed count is the
        # ordinary under-hear that exit 34 exists for, not a precedence fault.
        return False, None
    if not isinstance(we, int) or we != w:
        # the windowed pass is not a clean stitch of the ayah (it heard %s against %s expected), so its count is not
        # a number of words heard and the comparison cannot be made. Could-not-check is its own answer.
        return False, ('not comparable: the windowed read heard %s against %s expected, so its count is not a count '
                       'of the ayah words and the correction cannot be tested against it' % (w, we))
    if n < w:
        return True, ('n is %d and the row own windowed read heard %d of %d in order, so the correction lowered the '
                      'count below what a window heard (rule 196: the audio outranks the correction)'
                      % (n, w, we))
    return False, None


def note_contradictions(b):
    """Statements in a row's note that its own numbers contradict, with the reason naming what was derived from what.

    Rule 196: a statement derived from a value is invalid when that value changes, whether or not anything
    recomputed it. A row that states diff -1 beside a count that is 10 above expected gives a reader two answers,
    and the reader will believe whichever one they meet first.
    """
    note = b.get('note') if isinstance(b.get('note'), str) else ''
    n, e = b.get('n'), b.get('expected')
    out = []
    if not note:
        return out
    # A note that corrects a stale figure has to quote it to say what it replaced, and a quoted old figure is not a
    # statement about this row. Strip quoted spans before reading, or the check reports the correction as the fault:
    # 003079[64]'s note opens "diff +10" and then quotes its own former "diff -1" in the sentence that explains it.
    note = _re.sub(r'"[^"]*"|\u201c[^\u201d]*\u201d|\u00ab[^\u00bb]*\u00bb', ' ', note)
    m = _RX_DIFF.search(note)
    if m and isinstance(n, int) and isinstance(e, int):
        claimed = int(m.group(1))
        if claimed != n - e:
            out.append('the note states diff %d, which is derived from n minus expected, and the row own n minus '
                       'expected is %d (n %d, expected %d)' % (claimed, n - e, n, e))
    m2 = _RX_OF.search(note)
    if m2 and isinstance(n, int):
        claimed = int(m2.group(1))
        if claimed != n:
            out.append('the note states %d heard tokens, which is derived from the count of the pass it describes, '
                       'and the row own n is %d' % (claimed, n))
    return out


def citation_in_fields(b):
    """What a row cites in its own fields, as a list. Empty means the clearance rests on nothing but prose.

    The check used to pass a row when its NOTE contained a digit. That tested whether a person had typed a number
    into a sentence, not whether the row carried evidence: on 8 December 2026 all 573 failing rows carried the
    instrument, the tail gap and the counts, and failed because their notes were written in words. A check that
    reads prose is testing the author, not the artifact (rule 199). The fields below are the three shapes an
    auditable citation takes, read where they actually live.
    """
    ev = []
    w = b.get('window_s') or b.get('window')
    if isinstance(w, (list, tuple)) and len(w) == 2 and all(isinstance(x, (int, float)) for x in w):
        ev.append('a window at %s-%s s' % (w[0], w[1]))
    if isinstance(b.get('windowed_n'), int) and isinstance(b.get('windowed_expected'), int):
        ev.append('a windowed read hearing %d of %d' % (b['windowed_n'], b['windowed_expected']))
    inst = b.get('instrument')
    if isinstance(inst, str) and len(inst) > 20 and any(ch.isdigit() for ch in inst):
        ev.append('an instrument naming its method and numbers')
    tg = b.get('tail_gap')
    if isinstance(tg, (int, float)):
        ev.append('a tail gap of %s s' % tg)
    if isinstance(b.get('tail_gap_note'), str) and any(ch.isdigit() for ch in b['tail_gap_note']):
        ev.append('a tail gap with its measurement')
    for k in ('head_ok', 'tail_ok', 'first_heard', 'last_heard', 'edge_verdict'):
        if b.get(k) not in (None, ''):
            ev.append('the edge words it compared')
            break
    for k in ('s_per_word', 'per_token_s', 'median_s', 'rms', 'peak_rms', 'voiced', 'unvoiced', 'peak'):
        if b.get(k) not in (None, ''):
            ev.append('a level or a per-token measurement (%s)' % k)
            break
    for k, v in b.items():
        if isinstance(v, str) and any(v[i:i+8].isdigit() for i in range(max(0, len(v)-7))):
            ev.append('an owner message id in %s' % k)
            break
    return ev


_BL = {}
_GATE_DONE = False
_ACCOUNTED = set()
_EVAL = {}
_OUT = None


def baseline_ratchet(baselines):
    """Problems with a baseline's own history: a raise without a stated reason, or a count with no commit.

    A baseline ratchets down. Lowering it is expected work and happens in the commit that closes the rows; raising
    it needs a stated reason in the entry itself, so that a reviewer meets the justification beside the number
    rather than in a commit message nobody opens. A baseline that only ever rises is a threshold pretending to be a
    measurement (rule 200).
    """
    bad = []
    for code, ent in sorted((baselines or {}).items(), key=lambda kv: str(kv[0])):
        if not str(code).isdigit() or not isinstance(ent, dict):
            continue
        hist = ent.get('history')
        if not isinstance(hist, list) or not hist:
            bad.append('%s carries no history, so nothing records how its baseline got to %s'
                       % (code, ent.get('count')))
            continue
        if not ent.get('set_in'):
            bad.append('%s records no commit it was set in' % code)
        prev = None
        for step in hist:
            if not isinstance(step, dict) or not isinstance(step.get('count'), int):
                bad.append('%s has a history step that is not a count' % code)
                continue
            if prev is not None and step['count'] > prev:
                if not (step.get('why') or '').strip():
                    bad.append('%s raised from %d to %d with no stated reason' % (code, prev, step['count']))
            if not step.get('set_in'):
                bad.append('%s has a history step with no commit' % code)
            prev = step['count']
        if hist and hist[-1]['count'] != ent.get('count'):
            bad.append('%s last history step says %s and its count says %s'
                       % (code, hist[-1]['count'], ent.get('count')))
    return bad


def _announced_set():
    """Codes that reported a verdict this run: a baseline word, a _ran call, a failure, or a line naming them."""
    got = set(_ACCOUNTED) | set(_FAILED)
    if _OUT is not None:
        for _ln in _OUT.getvalue().splitlines():
            _tk = _ln.split()
            for _i in range(len(_tk) - 1):
                if _tk[_i] == 'exit' and _tk[_i + 1].strip(':').isdigit():
                    got.add(int(_tk[_i + 1].strip(':')))
    return got


def _ran(code):
    """Record that a block reached its verdict, whether or not the verdict was a failure."""
    _ACCOUNTED.add(code)
    return code


def _baseline_fail(code, got, rc):
    """Set a code only when its count EXCEEDS its baseline; equal passes, below passes and asks for a ratchet."""
    state, base, delta = baseline_verdict(code, got, _BL)
    if state == 'fail':
        return _fail(code, rc)
    return rc


def _baseline_word(code, got):
    """The word to print beside a code's own line: FAIL only when it exceeds its baseline."""
    _ACCOUNTED.add(code)
    state, base, delta = baseline_verdict(code, got, _BL)
    if state == 'fail':
        return 'FAIL', '%d above a baseline of %d' % (delta, base)
    if state == 'below':
        return 'ok', '%d BELOW a baseline of %d - lower the baseline in its own commit' % (delta, base)
    if state == 'ok':
        return 'ok', 'at a baseline of %d' % base
    return 'not checked', 'no baseline for this code, so the count is not compared against anything'


def baseline_verdict(code, got, baselines):
    """('fail'|'ok'|'below'|'unchecked', baseline, delta) for a check that carries a baseline.

    A check born tonight cannot be held to zero without stopping every push on the day it is written, and a check
    held to nothing is not a check. The baseline is the count as of the commit that introduced it: the gate fails
    only above it, so the day-one state passes and every fixed row lowers the working number. A missing baseline is
    its own answer and not a pass, because a count with nothing to compare against has not been checked.
    """
    b = (baselines or {}).get(str(code))
    if not isinstance(b, dict) or not isinstance(b.get('count'), int):
        return 'unchecked', None, None
    base = b['count']
    if got > base:
        return 'fail', base, got - base
    if got < base:
        return 'below', base, base - got
    return 'ok', base, 0


BASELINE_SELFTEST = [
    ('a count equal to the baseline passes', 41, 1, {'41': {'count': 1}}, 'ok'),
    ('a count above the baseline fails', 41, 2, {'41': {'count': 1}}, 'fail'),
    ('a count below the baseline passes and asks for the baseline to be lowered', 41, 0, {'41': {'count': 1}}, 'below'),
    ('a code with no baseline is not checked, which is not a pass', 41, 0, {'42': {'count': 44}}, 'unchecked'),
]


def baseline_selftest():
    bad = []
    for label, code, got, bl, want in BASELINE_SELFTEST:
        state = baseline_verdict(code, got, bl)[0]
        if state != want:
            bad.append('%s: got %s, wanted %s' % (label, state, want))
    if bad:
        return False, '%d of %d case(s) wrong: %s' % (len(bad), len(BASELINE_SELFTEST), '; '.join(bad))
    return True, ('%d of %d cases matched: at the baseline passes, above it fails, below it passes and asks for the '
                  'baseline to come down, and a code with no baseline is not checked rather than passed'
                  % (len(BASELINE_SELFTEST), len(BASELINE_SELFTEST)))


def explained_grounds(b, ref=None, deficit=None):
    """The grounds on which a short row is explained, as a list, so the count can be split rather than summed.

    Three grounds, and a row can carry more than one:
      fusion            a named fusion whose reference positions and heard token check out accounts for the whole
                        deficit. A statement about the audio.
      count_correction  the row's n was brought into agreement with its own records and the deficit left over is
                        covered. A statement about the records.
      named_collapse    the note names the collapse by its tokens and its time range and an independent check sits
                        beside it. A statement about the audio, on the route that predates fusions.
    A total that adds these together says the audio closed rows it never touched, so the gate prints them apart.
    """
    g = []
    if isinstance(deficit, int) and deficit > 0 and fusion_accounted(b, ref) == deficit:
        g.append('fusion')
    if count_corrected(b)[0]:
        g.append('count_correction')
    if 'fusion' not in g and explained_short({}, b, deficit, ref):
        g.append('named_collapse')
    return g


EXIT34_SELFTEST = [
    # A fusion row whose named fusions account for the whole deficit leaves the list.
    ('a fusion row with matching arithmetic leaves the list',
     {'file': 'A.mp3'},
     {'verdict': 'cleared', 'n': 22, 'expected': 23, 'tokens': ['اظظلموا', 'انفسهم'],
      'fusion_pairs': [{'ref_positions': [11, 12], 'heard': 'اظظلموا'}],
      'note': 'heard اظظلموا where the ayah has اذ ظلموا at reference 11-12'},
     1, ['ا'] * 10 + ['اذ', 'ظلموا'], True),
    # A bare short count with nothing named stays on the list.
    ('a bare short count stays on the list',
     {'file': 'B.mp3'},
     {'verdict': 'cleared', 'n': 21, 'expected': 23, 'tokens': ['ان', 'الله'],
      'note': 'count short by 2, no collapse named'},
     2, ['ا'] * 23, False),
    # The case that matters most: a fusion is named but it does not cover the deficit, so the row stays.
    ('a row naming one fusion while two short stays on the list',
     {'file': 'C.mp3'},
     {'verdict': 'cleared', 'n': 13, 'expected': 15, 'tokens': ['تكحسنه', 'يضاعفها'],
      'fusion_pairs': [{'ref_positions': [8, 9], 'heard': 'تكحسنه'}],
      'note': 'heard تكحسنه for تك + حسنه at reference 8-9'},
     2, ['ا'] * 7 + ['تك', 'حسنه'] + ['ا'] * 6, False),
    # A refused claim is not the same fact as no claim: the row stays AND the refusal is recorded with a reason.
    ('a claimed fusion that is not the concatenation is refused with a reason',
     {'file': 'D.mp3'},
     {'verdict': 'cleared', 'n': 21, 'expected': 23, 'tokens': ['مبين', 'خسران'],
      'fusion_pairs': [{'ref_positions': [11, 12], 'heard': 'مبين'}],
      'note': 'claims مبين for two reference tokens at 11-12'},
     2, ['ا'] * 10 + ['اذ', 'ظلموا'], False),
]


def exit34_selftest():
    """The third state must accept a named fusion, refuse one that does not cover the deficit, and say why it
    refused a claim that is not a fusion at all.

    Two cases show the new path accepting and the old path refusing; the third shows the new path refusing, which
    is the case a fixture that only proves acceptance would miss. The fourth is the owner's point that a rejected
    claim and no claim are different facts: the row stays either way, but the refusal carries a reason.
    """
    bad = []
    for label, r, b, deficit, ref, want in EXIT34_SELFTEST:
        got = bool(explained_short(r, b, deficit, ref))
        if got != want:
            bad.append('%s: got %s, wanted %s' % (label, got, want))
    refused = [t for t in EXIT34_SELFTEST if t[0].startswith('a claimed fusion that is not')]
    if refused:
        label, r, b, deficit, ref, want = refused[0]
        acc, why = fusion_claims(b, ref)
        if acc != 0 or not why:
            bad.append('%s: accounted %d and gave %d reason(s), so a refused claim would read as a bare short '
                       'count' % (label, acc, len(why)))
    if bad:
        return False, '%d of %d case(s) wrong: %s' % (len(bad), len(EXIT34_SELFTEST), '; '.join(bad))
    return True, ('%d of %d cases matched: a fusion that covers the deficit leaves the list, a bare short count '
                  'stays, a row naming one fusion while two short stays, and a claim that is not the concatenation '
                  'is refused with a reason instead of passing as a bare short count'
                  % (len(EXIT34_SELFTEST), len(EXIT34_SELFTEST)))


GROUNDS_SELFTEST = [
    # 004040[64] on the tree of 8 December 2026: one fusion covers the deficit, and the n it covers was corrected
    # from 13 to 14 against the row's own records. Both grounds, and the row has to say so.
    ('a row carried by a fusion and a count correction reports both',
     {'n': 14, 'n_tokens': 14, 'expected': 15,
      'tokens': ['ان'] * 7 + ['تكحسنه'] + ['ان'] * 6,
      'transcript_text': ' '.join(['ان'] * 7 + ['تكحسنه'] + ['ان'] * 6),
      'fusion_pairs': [{'ref_positions': [8, 9], 'heard': 'تكحسنه'}],
      'note': 'n corrected from 13 to 14 on the row own records: n_tokens is 14, the token list is 14 tokens'},
     1, ['ا'] * 7 + ['تك', 'حسنه'] + ['ا'] * 6, ['fusion', 'count_correction']),
    # A fusion with no correction claim is one ground, not two.
    ('a fusion row with no correction claim reports one ground',
     {'n': 22, 'expected': 23, 'tokens': ['اظظلموا'],
      'fusion_pairs': [{'ref_positions': [11, 12], 'heard': 'اظظلموا'}],
      'note': 'heard اظظلموا where the ayah has اذ ظلموا'},
     1, ['ا'] * 10 + ['اذ', 'ظلموا'], ['fusion']),
    # The refusal: a correction is claimed but the row's own records still disagree, so the claim is not a ground.
    ('a claimed correction the records do not support is refused',
     {'n': 14, 'n_tokens': 13, 'expected': 15,
      'tokens': ['ان'] * 7 + ['تكحسنه'] + ['ان'] * 6,
      'transcript_text': ' '.join(['ان'] * 7 + ['تكحسنه'] + ['ان'] * 6),
      'fusion_pairs': [{'ref_positions': [8, 9], 'heard': 'تكحسنه'}],
      'note': 'n corrected from 13 to 14 on the row own records'},
     1, ['ا'] * 7 + ['تك', 'حسنه'] + ['ا'] * 6, ['fusion']),
]


def exit34_grounds_selftest():
    """The split must accept both grounds, report one where only one holds, and refuse a correction the row's own
    records do not support. A fixture that proved only the both-grounds case would let a claimed correction through
    as a records fact without the records."""
    bad = []
    for label, b, deficit, ref, want in GROUNDS_SELFTEST:
        got = explained_grounds(b, ref, deficit)
        if got != want:
            bad.append('%s: got %s, wanted %s' % (label, got, want))
    if bad:
        return False, '%d of %d case(s) wrong: %s' % (len(bad), len(GROUNDS_SELFTEST), '; '.join(bad))
    return True, ('%d of %d cases matched: a fusion plus a supported correction reports both grounds, a fusion '
                  'alone reports one, and a claimed correction the records contradict is refused'
                  % (len(GROUNDS_SELFTEST), len(GROUNDS_SELFTEST)))



def pair_verdict(prev, r):
    """Classify one adjacent pair. Only a pair that belongs to one master and one part can be a reset or a
    gap; everything else is a boundary or a could-not-check, and neither is a fault."""
    p_part, c_part = prev.get('part'), r.get('part')
    if p_part is not None and c_part is not None and p_part != c_part:
        return ('boundary', 'part %s -> %s' % (p_part, c_part))
    if not prev.get('master') or not r.get('master'):
        return ('unchecked', 'a row records no master, so the pair is on two timelines or an unknown one')
    if prev.get('master') != r.get('master'):
        return ('unchecked', 'two masters inside one part')
    if str(prev.get('file') or '').endswith('000.mp3'):
        return ('boundary', 'a basmala row to the first ayah of its surah')
    # a backwards boundary is a small negative overlap on one master: the next row starts before the
    # previous one ended. Seconds, not minutes. A start that merely goes backwards is the same fault seen
    # from the other side, so both are one test.
    if r['start_s'] < prev['end_s'] - 0.05:
        return ('reset', round(prev['end_s'] - r['start_s'], 3))
    if r['start_s'] - prev['end_s'] > 0.5:
        return ('gap', round(r['start_s'] - prev['end_s'], 3))
    return ('ok', None)


SELFTEST_PAIRS = [
    # the eight pairs that were reported as resets: each is a part boundary, end of one master to the
    # opening of the next after the isti'adha. Supplied as the tree records them, so the test is about
    # the classifier and not about this tree's completeness.
    ({'file': '002284.mp3', 'part': 5, 'master': 'm5', 'start_s': 1673.685, 'end_s': 1711.460},
     {'file': '002285.mp3', 'part': 6, 'master': 'm6', 'start_s': 11.710, 'end_s': 50.560}),
    ({'file': '005002.mp3', 'part': 11, 'master': 'm11', 'start_s': 1707.715, 'end_s': 1787.320},
     {'file': '005003.mp3', 'part': 12, 'master': 'm12', 'start_s': 11.605, 'end_s': 101.305}),
    ({'file': '005047.mp3', 'part': 12, 'master': 'm12', 'start_s': 1755.970, 'end_s': 1778.775},
     {'file': '005048.mp3', 'part': 13, 'master': 'm13', 'start_s': 11.245, 'end_s': 87.700}),
    ({'file': '005105.mp3', 'part': 13, 'master': 'm13', 'start_s': 1673.185, 'end_s': 1701.605},
     {'file': '005106.mp3', 'part': 14, 'master': 'm14', 'start_s': 12.190, 'end_s': 81.070}),
    ({'file': '008014.mp3', 'part': 33, 'master': 'm33', 'start_s': 1701.595, 'end_s': 1712.695},
     {'file': '008015.mp3', 'part': 34, 'master': 'm34', 'start_s': 11.740, 'end_s': 26.370}),
    ({'file': '014012.mp3', 'part': 30, 'master': 'm30', 'start_s': 1726.810, 'end_s': 1753.800},
     {'file': '014013.mp3', 'part': 31, 'master': 'm31', 'start_s': 10.860, 'end_s': 35.070}),
    ({'file': '015066.mp3', 'part': 31, 'master': 'm31', 'start_s': 1721.105, 'end_s': 1737.640},
     {'file': '015067.mp3', 'part': 32, 'master': 'm32', 'start_s': 11.350, 'end_s': 19.110}),
    ({'file': '029057.mp3', 'part': 45, 'master': '11483229', 'start_s': 1765.945, 'end_s': 1780.550},
     {'file': '029058.mp3', 'part': 46, 'master': '11483229', 'start_s': 10.850, 'end_s': 35.860}),
]


def exit21_selftest():
    """If the scoping breaks, this fails as a self-test instead of as eight reds nobody believes."""
    bad = []
    for prev, r in SELFTEST_PAIRS:
        kind, _ = pair_verdict(prev, r)
        if kind == 'reset':
            bad.append('%s -> %s called a reset' % (prev['file'], r['file']))
    real = ({'file': 'A.mp3', 'part': 18, 'master': 'm', 'start_s': 10.0, 'end_s': 101.5},
            {'file': 'B.mp3', 'part': 18, 'master': 'm', 'start_s': 100.0, 'end_s': 160.0})
    if pair_verdict(*real)[0] != 'reset':
        bad.append('a real backwards overlap inside one master was not called a reset')
    gap = ({'file': 'A.mp3', 'part': 18, 'master': 'm', 'start_s': 10.0, 'end_s': 100.0},
           {'file': 'B.mp3', 'part': 18, 'master': 'm', 'start_s': 110.04, 'end_s': 160.0})
    if pair_verdict(*gap)[0] != 'gap':
        bad.append('a 10 s gap inside one master was not called a gap')
    unk = ({'file': 'A.mp3', 'start_s': 1700.0, 'end_s': 1710.0},
           {'file': 'B.mp3', 'start_s': 11.0, 'end_s': 40.0})
    if pair_verdict(*unk)[0] != 'unchecked':
        bad.append('a pair with no master was not reported as could-not-check')
    if bad:
        return False, '%d self-test case(s) wrong: %s' % (len(bad), '; '.join(bad))
    return True, ('8 part-boundary pair(s) not called resets, a real overlap still called a reset, a 10 s gap '
                  'still called a gap, an unattributable pair still could-not-check')


def _sha(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def key_defects(repo):
    """A row may carry its read state under 'read' or under 'read_counts'. Both keys are read everywhere in
    this file, but a row that carries BOTH is a defect: one of the two is stale by construction, and a check
    that silently prefers one of them reports a number about the key, not about the row. Same for a table
    that mixes the two keys across its rows."""
    both, mixed = [], []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        name = os.path.basename(tbl)
        kinds = collections.Counter()
        for r in d.get('files') or []:
            a = isinstance(r.get('read_counts'), dict) and r.get('read_counts')
            b = isinstance(r.get('read'), dict) and r.get('read')
            if a and b:
                both.append((name, r.get('file')))
                kinds['both'] += 1
            elif a:
                kinds['read_counts'] += 1
            elif b:
                kinds['read'] += 1
        if kinds['both'] or (kinds['read'] and kinds['read_counts']):
            mixed.append((name, dict(kinds)))
    return both, mixed


def scan_row_editions(repo):
    """Every row-edition that carries a positive verdict, classified. Keyed by table."""
    out = {}
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        name = os.path.basename(tbl)
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        parts = set()
        for r in d.get('files') or []:
            if isinstance(r.get('part'), int):
                parts.add(r['part'])
        rec = {'parts': sorted(parts), 'hollow': collections.Counter(), 'stamp': collections.Counter(),
               'hollow_rows': [], 'stamp_rows': []}
        for r in d.get('files') or []:
            for ed in ('128', '64'):
                b = row_block(r, ed)
                if not isinstance(b, dict) or b.get('verdict') not in GOOD_SET:
                    continue
                if b.get('verdict_source') == 'inherited' and not carries_token_list(r, b):
                    # carried, and says so: excluded here by identity, so no count is ever subtracted from
                    # another count. Subtracting the inherited total from the stamped total zeroed the
                    # stamps that were never inherited, which is how 12 real stamps passed as green.
                    rec.setdefault('inherited', collections.Counter())[ed] += 1
                    continue
                cnt_b = b.get('n') if b.get('n') is not None else b.get('heard_words')
                tok_b = (b.get('expected') if b.get('expected') is not None else b.get('expected_tokens')) \
                    or b.get('transcript') or b.get('first_heard') or b.get('counted')
                if cnt_b is None or not tok_b:
                    rec['hollow'][ed] += 1
                    rec['hollow_rows'].append((r.get('file'), ed, b.get('verdict'), b.get('n')))
                inst_b = str(b.get('instrument') or b.get('counted_by') or b.get('reader') or '').strip().lower()
                if cnt_b is not None and inst_b in NO_INSTRUMENT:
                    rec.setdefault('noinst', collections.Counter())[ed] += 1
                    rec.setdefault('noinst_rows', []).append((r.get('file'), ed, b.get('verdict'), cnt_b))
                why = stamp_reason(b)
                if b.get('verdict_source') == 'inherited' and not carries_token_list(r, b):
                    why = None      # carried as inherited, printed as its own count, never as a pass
                elif b.get('verdict_source') == 'measured':
                    why = None      # a named earlier read with its verdict traced to it
                if why:
                    rec['stamp'][ed] += 1
                    rec['stamp_rows'].append((r.get('file'), ed, b.get('verdict'), b.get('n'), why))
        out[name] = rec
    return out



TOKEN_KEYS = ('tokens', 'token_list', 'words', 'transcript', 'transcript_text', 'read_tokens')


def carries_token_list(r, b):
    """A row-edition that carries a token list could have been measured, so it can never be marked
    inherited: the marker is for what this tree cannot measure, not for what nobody has measured yet."""
    for holder in (b or {}, r or {}):
        for k in TOKEN_KEYS:
            v = holder.get(k)
            if isinstance(v, (list, tuple)) and len(v) > 0:
                return True
            if isinstance(v, str) and len(v.strip()) > 0 and k in ('transcript', 'transcript_text'):
                return True
    return False


def verdict_sources(repo):
    """measured / inherited / unmarked over every row-edition that carries a positive verdict.
    verdict_source is required with no default: an unmarked row fails exactly as it did before, because
    a default would silently bless every unmarked row in the corpus."""
    out = {'measured': 0, 'inherited': 0, 'unmarked': 0, 'refused_inherited': []}
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        name = os.path.basename(tbl)
        for r in d.get('files') or []:
            for ed in ('128', '64'):
                b = row_block(r, ed)
                if not isinstance(b, dict) or b.get('verdict') not in GOOD_SET:
                    continue
                src = b.get('verdict_source')
                if src == 'inherited':
                    if carries_token_list(r, b):
                        out['refused_inherited'].append((name, r.get('file'), ed))
                    else:
                        out['inherited'] += 1
                elif src == 'measured':
                    out['measured'] += 1
                elif src is None and stamp_reason(b):
                    # only a row that would otherwise be counted as stamped is unmarked; a row with a real
                    # per-row count needs no marker
                    out['unmarked'] += 1
                elif src not in (None, 'measured', 'inherited'):
                    out['unmarked'] += 1
    return out


def part_stamps(repo, closed):
    """Of the closed parts, which rest on at least one stamped row-edition, and how many."""
    scan = scan_row_editions(repo)
    per = {}
    for name, rec in scan.items():
        for r in rec['stamp_rows']:
            pass
    # attribute by the row's own part, not the table's name
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        for r in d.get('files') or []:
            p = r.get('part')
            if p not in closed:
                continue
            for ed in ('128', '64'):
                b = row_block(r, ed)
                if not isinstance(b, dict) or b.get('verdict') not in GOOD_SET:
                    continue
                if stamp_reason(b):
                    per.setdefault(p, collections.Counter())[ed] += 1
    return per



GOOD = GOOD_SET
NEG_WORDS = {'waivered', 'waived', 'unresolved', 'unexamined', 'unsettled', 'pending', 'open'}


def load_counts(repo):
    path = os.path.join(repo, 'tools', 'ayah_counts.json')
    if not os.path.exists(path):
        raise FileNotFoundError(2, 'No such file', path)
    return json.load(open(path))['ayah_count']


_HELD_OVERRIDE = None
_HELD_TREE = None


def held_out(repo):
    """Parts held out of the closed count while a known audio fault stands.

    tools/held_out.json names them with the reason. A part held out is printed as held, not closed and
    not open, so the count cannot claim a part whose audio is known wrong - the same absence-reads-as-
    health failure this file exists to prevent."""
    # the override is this tree's tools/held_out.json, read from the --against ref. Lending it to another
    # repo compares a set held by one tree's list against a set held by another's, which is a false
    # comparison and worse than a gap: the other clone's own list is read instead.
    if _HELD_OVERRIDE is not None and os.path.abspath(repo) == os.path.abspath(_HELD_TREE):
        return _HELD_OVERRIDE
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
            if r is None or not os.path.exists(os.path.join(repo, k)):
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
                    # a positive verdict with nothing behind it, or one stamped from the edition block, is
                    # not a read: the closed test refuses both, so a part cannot close on a stamp at all
                    if is_hollow(blk) or stamp_reason(blk):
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


# read_*.json is a read summary per edition, and sweep_ledger.json logs measurements taken on one
# edition's tree with that tree's sha and the time it was measured: two editions cannot and should not
# match either one. Everything else in work/ must agree, or the editions are not the same build.
PER_EDITION_FILES = ('read_', 'sweep_ledger.json')
PER_EDITION_PATHS = ('/edition', '/entries[]/edition', '/entries[]/tree_sha', '/entries[]/measured_at',
                     '/read_by_edition/*/_source')


def _path_allowed(p, allowed):
    """Whether a leaf path is in the per-edition allowlist, matching a '*' for any dict key."""
    if p in allowed:
        return True
    parts = p.split('/')
    for i in range(1, len(parts)):
        if parts[i] == '[]':
            continue
        if '/'.join(parts[:i] + ['*'] + parts[i + 1:]) in allowed:
            return True
    return False


def _drop_paths(obj, allowed, path=''):
    """The same structure with the per-edition leaves removed, which is the projection parity compares."""
    if isinstance(obj, dict):
        return dict((k, _drop_paths(v, allowed, path + '/' + k)) for k, v in obj.items()
                    if not _path_allowed(path + '/' + k, allowed))
    if isinstance(obj, list):
        return [_drop_paths(x, allowed, path + '[]') for x in obj]
    return obj


def edition_change_digest(repo):
    """sha256 over the whole work record, with only the paths that cannot be identical left out.

    WHAT IT MEASURES, since the file's historical name says otherwise and a reader will believe the name: this is a
    WHOLE-RECORD CHANGE DETECTOR, not a comparator between the editions. It drops the files and paths that are
    per-edition by construction (read_, sweep_ledger.json, /edition, /entries[]/edition, /entries[]/tree_sha,
    /entries[]/measured_at, /read_by_edition/*/_source) and keeps everything else, including the per-edition read
    blocks. So a change to either edition's read moves it, and a digest rewrite is REQUIRED whenever either edition's
    read changes. That is not bookkeeping and the record should say so: a lane's digest bump after an n change is
    load-bearing, and the ownership rule that requires the bump is what stops a read change landing in one edition
    and nobody noticing.

    The coverage was established by measurement, not by reading the projection: bumping one row's 64 n by one in
    memory moves the digest, so the read blocks are inside it.

    Two consequences, both stated rather than implied. It is not a cross-edition comparator, so nobody may diff the
    128 digest against the 64 digest and read anything into the difference; the digests are equal today because the
    two work trees are equal, and that equality is exit 26's question, not this one's. And it deliberately overlaps
    exit 47: the digest catches any read change anywhere, while exit 47 catches the two editions disagreeing about
    the same ayah. Overlapping coverage is not redundancy when the two catch different failures - exit 47 needs a
    count in both editions to compare at all (5,989 rows), only 2,871 rows carry an n in both, and 3,614 carry no n
    anywhere, so a digest without the read blocks would leave n unwatched on every row exit 47 cannot compare.
    """
    import hashlib
    items = []
    for path in sorted(glob.glob(os.path.join(repo, 'work', '*'))):
        name = os.path.basename(path)
        if not os.path.isfile(path) or name.startswith('.'):
            continue
        if name.startswith(PER_EDITION_FILES):
            continue
        if not name.endswith('.json'):
            items.append((name, hashlib.sha256(open(path, 'rb').read()).hexdigest()))
            continue
        try:
            d = json.load(open(path))
        except Exception:
            items.append((name, 'unparseable'))
            continue
        d = _drop_paths(d, PER_EDITION_PATHS)
        items.append((name, hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False)
                                           .encode('utf-8')).hexdigest()))
    blob = '\n'.join('%s %s' % x for x in items)
    return hashlib.sha256(blob.encode('utf-8')).hexdigest(), len(items)


def edition_digest_read(repo):
    """The sha256 a repo has committed for its shared fields, or None when it has not committed one."""
    path = os.path.join(repo, 'work', '.edition-shared.sha256')
    if not os.path.exists(path):
        return None
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if line.startswith('sha256 '):
            return line.split()[1]
    return None


def edition_digest_shape(repo):
    """Which shape the committed digest has, read from the history rather than taken on a lane's word.

    A wide change cannot put the digest in the same commit as every table it touched without breaking
    one-path-per-commit, so two shapes are allowed: the digest in the commit that changed the shared field, or a
    digest-only commit that is its immediate child. A digest two or more commits later is a lag, because between the
    change and the digest the tree says one thing and the record another. A digest that did not exist before its own
    commit cannot lag anything, and is recorded as introduced.
    """
    import subprocess

    def git(*a):
        r = subprocess.run(['git', '-C', repo] + list(a), capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None

    dig_path = 'work/.edition-shared.sha256'
    d = git('log', '-1', '--format=%H', '--', dig_path)
    if not d:
        return 'could-not-check', 'could-not-check: no commit in this history touches %s' % dig_path
    parent = git('rev-parse', '%s^' % d)
    if not parent:
        return 'could-not-check', 'could-not-check: %s has no parent in this history' % d[:12]
    had = git('ls-tree', '--name-only', parent, dig_path)

    def shared_in(a, b):
        out = []
        for f in (git('diff', '--name-only', a, b) or '').splitlines():
            f = f.strip()
            name = os.path.basename(f)
            if f.startswith('work/') and not name.startswith('.') and not name.startswith(PER_EDITION_FILES):
                out.append(f)
        return out

    if not had:
        return 'introduced', 'introduced at %s, the first commit to carry it' % d[:12]
    in_d = shared_in(parent, d)
    if in_d:
        return 'same commit', '%s carries the digest and the shared change together (%d path(s))' % (
            d[:12], len(in_d))
    # The digest may sit behind commits that change no shared field, because a commit that touches nothing the
    # digest covers cannot make it stale. Walk back through exactly those commits and find the change it answers.
    # The relation is the one the rule already tests, so this is the same comparison read to its end instead of
    # one hop: a documentation or per-edition commit in between is not a lag, and the hop count is reported.
    _cur, _hops, _between, _bound = parent, 0, [], 25
    while _cur and _hops < _bound:
        _prev = git('rev-parse', '%s^' % _cur)
        if not _prev:
            return 'noop', ('%s carries the digest and no commit back to the root of the history changed a shared '
                            'path, so nothing the digest covers moved and the value is the tree\'s own' % d[:12])
        _ch = shared_in(_prev, _cur)
        if _ch:
            return 'child commit', ('%s is the child of %s, which changed %d shared path(s), through %d commit(s) '
                                    'that changed none%s' % (d[:12], _cur[:12], len(_ch), _hops,
                                                             (' (%s)' % ', '.join(os.path.basename(x) for x in _between[:4])) if _between else ''))
        _between.append(_cur)
        _cur, _hops = _prev, _hops + 1
    return 'could-not-check', ('could-not-check: the digest is at %s and no shared-field change appears within %d '
                               'commits behind it, so this run cannot say which change it answers' % (d[:12], _bound))


def edition_digest_write(repo):
    """Write the committed digest from the tree as it stands, and say what it covers."""
    dig, n = edition_change_digest(repo)
    path = os.path.join(repo, 'work', '.edition-shared.sha256')
    open(path, 'w', encoding='utf-8').write(
        '# The shared fields of work/, as the gate projects them: every work file except the per-edition ones\n'
        '# (%s), with the per-edition field paths dropped (%s).\n'
        '# The editions must agree on this, so a change to a shared field is a change to both. Regenerate with:\n'
        '#   python3 tools/coverage.py --write-edition-digest\n'
        'sha256 %s files %d\n' % (', '.join(PER_EDITION_FILES), ', '.join(PER_EDITION_PATHS), dig, n))
    print('wrote work/.edition-shared.sha256: sha256 %s over %d work file(s)' % (dig, n))
    return 0


def _diff_paths(a, b, path='', out=None):
    """Every leaf path where two parsed work files disagree, in a shape the allowlist can name."""
    if out is None:
        out = []
    if len(out) > 4000:
        return out
    if type(a) is not type(b):
        out.append(path + ' (type)')
        return out
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(path + '/' + k + ' (one side)')
                continue
            _diff_paths(a[k], b[k], path + '/' + k, out)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append(path + ' (length %d vs %d)' % (len(a), len(b)))
        for x, y in zip(a, b):
            _diff_paths(x, y, path + '[]', out)
    elif a != b:
        out.append(path)
    return out


def edition_parity(repo, other, _out=None):
    """The two editions are two repositories with two histories, so no sha can ever match and the
    same-commit rule can never be satisfied - which is why 45 work files diverged and no line said so.
    Parity is about content: every work file must agree, apart from the files and fields that are
    per-edition by construction, and those are named here rather than assumed."""
    # every file in work/, not only the JSON: a record file that exists in one edition and not the other is
    # the same divergence as a table, and globbing *.json hid exactly that on the day exit 37 landed
    mine = {os.path.basename(p): p for p in glob.glob(os.path.join(repo, 'work', '*')) if os.path.isfile(p)}
    theirs = {os.path.basename(p): p for p in glob.glob(os.path.join(other, 'work', '*')) if os.path.isfile(p)}
    per_edition = sorted(f for f in mine if f.startswith(PER_EDITION_FILES))
    one_side = sorted(set(mine) ^ set(theirs))
    diffs = []
    for f in sorted(set(mine) & set(theirs)):
        if f.startswith(PER_EDITION_FILES):
            continue
        if not f.endswith('.json'):
            if open(mine[f], 'rb').read() != open(theirs[f], 'rb').read():
                diffs.append((f, ['byte content differs']))
            continue
        try:
            a = json.load(open(mine[f]))
            b = json.load(open(theirs[f]))
        except Exception as e:
            diffs.append((f, ['unparseable: %s' % e]))
            continue
        paths = [p for p in _diff_paths(a, b) if p not in PER_EDITION_PATHS]
        if paths:
            diffs.append((f, paths))
    print('GATE editions: %d work file(s) here, %d there, %d per-edition by construction and not compared '
          '(%s), %d per-edition field path(s) allowed'
          % (len(mine), len(theirs), len(per_edition), ', '.join(per_edition) or 'none',
             len(PER_EDITION_PATHS)))
    if one_side:
        print('GATE FAIL exit 11: %d file(s) exist in one edition and not the other: %s'
              % (len(one_side), one_side[:12]))
    if diffs:
        print('GATE FAIL exit 11: %d work file(s) differ between the editions after the per-edition fields '
              'are removed - the two editions are not the same build:' % len(diffs))
        for f, paths in diffs[:12]:
            print('   %-26s %4d differing path(s), first: %s' % (f, len(paths), ', '.join(paths[:3])))
        if len(diffs) > 12:
            print('   ... and %d more' % (len(diffs) - 12))
    if _out is not None:
        _out.append((one_side, diffs))
    if one_side or diffs:
        return 11
    print('GATE ok both editions carry the same work tree (%d file(s) compared)' % (len(mine) - len(per_edition)))
    return 0



def exit11_selftest():
    """A gate's own record must not be compared between clones, and a real divergence must still be caught.

    The exit 20 population is written by the gate itself. While it lived in work/ the first clone to gate
    rewrote it and the second clone then failed exit 11 on the first clone's output, which is the gate failing
    on itself. Moving it to build/gate/ fixes that only if the parity comparison stays honest about work
    files, so both halves are asserted here.
    """
    import tempfile
    import contextlib
    import io as _io
    bad = []
    with tempfile.TemporaryDirectory() as A, tempfile.TemporaryDirectory() as B:
        for d in (A, B):
            os.makedirs(os.path.join(d, 'work'))
            os.makedirs(os.path.join(d, 'build', 'gate'))
        json.dump({'files': []}, open(os.path.join(A, 'work', 'spans_001.json'), 'w'))
        json.dump({'files': []}, open(os.path.join(B, 'work', 'spans_001.json'), 'w'))
        json.dump({'units': [1, 2]}, open(os.path.join(A, 'build', 'gate', 'exit20_population.json'), 'w'))
        json.dump({'units': [1, 2, 3]}, open(os.path.join(B, 'build', 'gate', 'exit20_population.json'), 'w'))
        out = []
        with contextlib.redirect_stdout(_io.StringIO()):
            edition_parity(A, B, out)
        one_side, diffs = out[-1]
        if one_side or diffs:
            bad.append('a gate record under build/gate that differs between the editions was reported as a '
                       'divergence: %s %s' % (one_side, diffs))
        json.dump({'files': [{'file': 'x.mp3'}]}, open(os.path.join(B, 'work', 'spans_001.json'), 'w'))
        out2 = []
        with contextlib.redirect_stdout(_io.StringIO()):
            edition_parity(A, B, out2)
        one_side2, diffs2 = out2[-1]
        if not diffs2:
            bad.append('a changed work file was not reported, so the fix made the gate blind to a real '
                       'divergence')
    if bad:
        return False, '%d of 2 case(s) wrong: %s' % (len(bad), '; '.join(bad))
    return True, ('2 of 2 cases matched: a gate record under build/gate differing between the editions is not a '
                  'divergence, and a changed work file is still reported naming the path')



def tail_forms(b):
    """Is the audio after the last transcribed word accounted for by a record the gate can check?

    Three accepted forms: a chunked or windowed pass that covered the tail; a hallucination on a sustained tone,
    measured (span, f0 median and sd, spectral flatness, the ident template named); a repetition of the ayah's own
    text, measured with the repeated edges named. Returns (ok, reasons). A claim that does not carry its
    measurement is refused with its reason, because a refused claim and no claim are different facts and only one
    of them needs a reader.
    """
    if (b.get('chunked') is True) or ('window' in str(b.get('transcript') or '')) \
            or (b.get('covered_to_s') is not None):
        return True, []
    reasons = []
    hal = b.get('tail_hallucination')
    if isinstance(hal, dict):
        span = hal.get('span_s')
        f0m, f0sd = hal.get('f0_median_hz'), hal.get('f0_sd_hz')
        flat, tpl = hal.get('flatness'), hal.get('template')
        if not (isinstance(span, list) and len(span) == 2
                and all(isinstance(x, (int, float)) for x in span)):
            reasons.append('a hallucination record with no usable span')
        elif span[1] - span[0] <= 1.5:
            reasons.append('refused on length and not on evidence: the span is %.2f s, under the 1.5 s floor, '
                           'and a held tone of 1.2 s is still a held tone' % (span[1] - span[0]))
        elif not all(isinstance(x, (int, float)) for x in (f0m, f0sd)):
            reasons.append('a hallucination record with no f0 median and sd')
        elif f0sd > 6.0:
            reasons.append('a hallucination record whose f0 sd is %.1f Hz, so the tone is not held' % f0sd)
        elif not isinstance(flat, (int, float)) or flat > 0.05:
            reasons.append('a hallucination record with flatness %s, which is not a sustained tone' % flat)
        elif not isinstance(tpl, str) or not tpl.strip():
            reasons.append('a hallucination record that does not name the template')
        elif not isinstance(hal.get('instrument'), str) or not hal['instrument'].strip():
            reasons.append('a hallucination record with no instrument')
        else:
            return True, []
    rep = b.get('tail_repetition')
    if isinstance(rep, dict):
        span, edges = rep.get('span_s'), rep.get('edges')
        if not (isinstance(span, list) and len(span) == 2
                and all(isinstance(x, (int, float)) for x in span)):
            reasons.append('a repetition record with no usable span')
        elif span[1] - span[0] <= 1.5:
            reasons.append('refused on length and not on evidence: the span is %.2f s, under the 1.5 s floor'
                           % (span[1] - span[0]))
        elif not (isinstance(edges, list) and len(edges) >= 2
                  and all(isinstance(x, str) and x.strip() for x in edges)):
            reasons.append('a repetition record without both edges named')
        elif not isinstance(rep.get('instrument'), str) or not rep['instrument'].strip():
            reasons.append('a repetition record with no instrument')
        else:
            return True, []
    return False, reasons


TAIL_SELFTEST = [
    ('a measured hallucination on a held tone leaves the list',
     {'tail_gap': -9.0, 'tail_hallucination': {'span_s': [40.0, 49.0], 'f0_median_hz': 152.0,
      'f0_sd_hz': 1.4, 'flatness': 0.021, 'template': 'اشتركوا في القناة',
      'instrument': 'f0 and spectral flatness per 100 ms frame over the tail span'}}, True),
    ('a measured repetition with both edges named leaves the list',
     {'tail_gap': -9.0, 'tail_repetition': {'span_s': [40.0, 49.0], 'edges': ['مسلمون', 'مسلمون'],
      'instrument': 'windowed read of the tail span'}}, True),
    ('a hallucination claim with no measurement stays on the list',
     {'tail_gap': -9.0, 'tail_hallucination': {'span_s': [40.0, 49.0], 'template': 'اشتركوا في القناة'}}, False),
    ('a tail with nothing recorded stays on the list', {'tail_gap': -9.0}, False),
    ('a measured claim on a 1.2 s span is refused on length and says so',
     {'tail_gap': -9.0, 'tail_hallucination': {'span_s': [40.0, 41.2], 'f0_median_hz': 152.0,
      'f0_sd_hz': 1.4, 'flatness': 0.021, 'template': 'اشتركوا في القناة',
      'instrument': 'f0 and spectral flatness per 100 ms frame over the tail span'}}, False),
]


def exit38_selftest():
    """The third and fourth accepted forms must accept a measured record and refuse an unmeasured claim."""
    bad = []
    for label, b, want in TAIL_SELFTEST:
        got, why = tail_forms(b)
        if bool(got) != want:
            bad.append('%s: got %s, wanted %s' % (label, got, want))
        if want is False and not why and label.startswith('a hallucination claim'):
            bad.append('%s: refused with no reason recorded' % label)
        if label.startswith('a measured claim on a 1.2 s span') and not any('length' in r for r in why):
            bad.append('%s: the refusal does not say it was on length rather than on evidence' % label)
    if bad:
        return False, '%d of %d case(s) wrong: %s' % (len(bad), len(TAIL_SELFTEST), '; '.join(bad))
    return True, ('%d of %d cases matched: a measured hallucination on a held tone and a measured repetition with '
                  'both edges leave the list, while an unmeasured hallucination claim and a bare tail stay on it'
                  % (len(TAIL_SELFTEST), len(TAIL_SELFTEST)))


import contextlib as _ctxt
import io as _io


def gate(repo):
    global _BL, _GATE_DONE
    _GATE_DONE = False
    try:
        _BL = json.load(open(os.path.join(repo, 'tools', 'baselines.json')))
    except Exception:
        _BL = {}
    """Refuse a push that lowers a part's closed count or edits a verdict without a new read.

    --against <ref> is the tree the push is measured against (usually origin/main). Exit 2 when a part
    leaves the closed set, 3 when a row's verdict changed with no change to the block's instrument,
    transcript or note, 4 when a row disappeared or appeared under an existing part's range."""
    import subprocess
    global _HELD_OVERRIDE
    ref = sys.argv[sys.argv.index('--against') + 1] if '--against' in sys.argv else 'origin/main'

    # A table that does not parse is not a table: a conflict marker carried through a merge leaves a file
    # that every reader below would fail on, and one of those failures is how a broken main was caught at
    # 06:11 tonight rather than by a named line. This line names it.
    unparseable = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        try:
            json.load(open(tbl))
        except Exception as e:
            unparseable.append((os.path.basename(tbl), str(e)[:70]))
    if unparseable:
        print('GATE FAIL exit 29: %d span table(s) do not parse:' % len(unparseable))
        for n, e in unparseable[:8]:
            print('   %s: %s' % (n, e))
        early_fail.append(29)
    else:
        print('GATE ok exit 29: every span table parses (%d file(s))'
              % len(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))))

    early_fail = []
    retired = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        try:
            d = json.load(open(tbl))
        except Exception:
            continue
        if d.get('retired'):
            retired.append('%s (%d rows)' % (os.path.basename(tbl), len(d.get('files') or [])))
    if retired:
        print('GATE retired table(s), kept as record and not counted by any line below: %s'
              % ', '.join(retired))

    # A note that contradicts its own row is worse than no note: the note is what a future reader trusts and
    # the row is what the gate reads. So every row a master_repeat_note names has its stated count compared
    # against the row's own n, and a disagreement is a failure rather than a footnote.
    import re as _rx
    note_bad, note_ok = [], 0
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        note = d.get('master_repeat_note')
        if not isinstance(note, str) or not note.strip():
            continue
        rows = {r.get('file'): r for r in d.get('files') or []}
        claims = []
        for m in _rx.finditer(r'(\d{6})(?:\s+at\s+(128|64)k)?\s+reads\s+(\d+)\s+tokens', note):
            claims.append((m.group(1) + '.mp3', m.group(2), int(m.group(3)), 'reads %s tokens' % m.group(3)))
        for m in _rx.finditer(r'(\d{6})(?:\s+at\s+(128|64)k)?\s+carries a (\d+)-token surplus over its (\d+)-token ayah', note):
            claims.append((m.group(1) + '.mp3', m.group(2), int(m.group(3)) + int(m.group(4)),
                           'a %s-token surplus over %s' % (m.group(3), m.group(4))))
        for f, ed, stated, why in claims:
            r = rows.get(f)
            if r is None:
                continue          # named here but held by another table; that table's own note is checked there
            eds = [ed] if ed else ['128', '64']
            for e in eds:
                b = row_block(r, e) or {}
                n = b.get('n') if b.get('n') is not None else b.get('heard_words')
                if n is None:
                    note_bad.append((os.path.basename(tbl), f, e, stated, 'no count on the row'))
                elif int(n) != stated:
                    note_bad.append((os.path.basename(tbl), f, e, stated, 'row says %d (%s)' % (n, why)))
                else:
                    note_ok += 1
    if note_bad:
        print('GATE FAIL exit 30: %d row-edition(s) where a master_repeat_note and the row disagree:' % len(note_bad))
        for x in note_bad[:8]:
            print('   %-22s %s [%s] note says %d, %s' % x)
        early_fail.append(30)
    elif note_ok:
        print('GATE ok exit 30: every count a master_repeat_note states matches its row (%d row-edition(s))' % note_ok)
    # A header that states its own arithmetic must add up. The 64k copy of spans_053 said clean 56 of 63 files and
    # listed one flagged file: 56 + 1 is not 63, and the six missing names were rows that had been flagged and then
    # lost from the list, not rows that passed. Nothing caught it because every screen read the numbers it wanted
    # and none of them added two of the header's own fields together.
    _hb = []
    _hn = 0
    for _p in sorted(glob.glob('work/spans_*.json')):
        try:
            _d = json.load(open(_p))
        except Exception:
            continue
        for _ed in ('read_128', 'read_64'):
            _h = _d.get(_ed)
            if not isinstance(_h, dict):
                continue
            _fr, _cl, _fl = _h.get('files_read'), _h.get('clean'), _h.get('flagged')
            if not (isinstance(_fr, int) and isinstance(_cl, int) and isinstance(_fl, list)):
                continue
            _hn += 1
            if _cl + len(_fl) != _fr:
                _hb.append((os.path.basename(_p), _ed, _fr, _cl, len(_fl)))
    if _hb:
        print('GATE FAIL exit 35: %d header(s) state a clean count and a flagged list that do not add up to files_read:' % len(_hb))
        for _k, _ed, _fr, _cl, _nf in _hb[:20]:
            print('   %s %s: files_read %d, clean %d, flagged %d' % (_k, _ed, _fr, _cl, _nf))
        rc = _fail(35, rc)
    else:
        print('GATE ok exit 35: every header that states clean and flagged adds up to files_read (%d header(s))' % _hn)

    # A repeat note says an over-count on that row is the reciter's own repeat, faithfully cut. It must not
    # suppress a SHORT count - a repeat note cannot explain a missing word - so this prints the rows the
    # notes name and nothing else, for whoever builds the over-count screen to read.
    rep_rows = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        note = d.get('master_repeat_note')
        if isinstance(note, str) and note.strip():
            names = __import__('re').findall(r'\b\d{6}\b', note)
            rep_rows.append((os.path.basename(tbl), sorted(set(names))))
    if rep_rows:
        print('GATE note master_repeat_note: %s. An OVER-count on these rows is the reciter repeating a phrase '
              'and the cut keeping it; a short count on them is still a fault.'
              % '; '.join('%s names %s' % (n, ', '.join(v)) for n, v in rep_rows))

    def ref_json(name):
        """Read tools/<name> from the --against ref, not from the worktree. A gate assembled from a branch's
        rows and the worktree's maps measures two trees at once, and a branch worktree whose base predates a
        held-out entry reports a closed count no main can reproduce."""
        try:
            out = subprocess.run(['git', '-C', repo, 'show', '%s:tools/%s' % (ref, name)],
                                 capture_output=True, text=True)
            if out.returncode == 0 and out.stdout.strip():
                return json.loads(out.stdout), ref
        except Exception:
            pass
        path = os.path.join(repo, 'tools', name)
        if not os.path.exists(path):
            raise FileNotFoundError(2, 'No such file', path)
        return json.load(open(path)), 'worktree'

    try:
        counts_raw, src_counts = ref_json('ayah_counts.json')
        mp, src_map = ref_json('map.json')
        held_raw, src_held = ref_json('held_out.json')
    except FileNotFoundError as e:
        print('GATE cannot judge: %s is missing, so this branch predates the canonical counts and its'
              ' coverage cannot be computed. Rebase onto current main; this is a stale base, not a bad edit.' % e.filename)
        return 5
    counts = counts_raw['ayah_count']
    _HELD_OVERRIDE = held_raw.get('parts') or {}
    global _HELD_TREE
    _HELD_TREE = repo
    print('GATE maps: map.json from %s, ayah_counts.json from %s, held_out.json from %s (%d held part(s))'
          % (src_map, src_counts, src_held, len(_HELD_OVERRIDE)))
    # --other compares two working trees, so it means nothing unless both are checked out at main. Print
    # each clone's HEAD sha and say so when one is parked elsewhere: wJ's first pass compared a clone at
    # one commit against a clone at another and read the artefact as a repo disagreement.
    def _head(path):
        try:
            return subprocess.run(['git', '-C', path, 'rev-parse', '--short', 'HEAD'],
                                  capture_output=True, text=True).stdout.strip() or '?'
        except Exception:
            return '?'
    # whether this tree is behind its own main is a fact about this run, not about --other: a gate run on
    # a stale clone reports the base's faults as the branch's, so it is computed every time
    _parked = []
    _h1 = _head(repo)
    _others = [sys.argv[sys.argv.index('--other') + 1]] if '--other' in sys.argv else []
    for _p, _h in [(repo, _h1)] + [(o, _head(o)) for o in _others]:
        _m = subprocess.run(['git', '-C', _p, 'rev-parse', '--short', 'origin/main'],
                            capture_output=True, text=True).stdout.strip()
        # parked means main is not behind this HEAD: a branch that is ahead of main is a branch, not a
        # stale clone, and gating a branch is the normal use of this tool
        _anc = subprocess.run(['git', '-C', _p, 'merge-base', '--is-ancestor', 'origin/main', 'HEAD'],
                              capture_output=True).returncode == 0
        if _m and _m != _h and not _anc:
            _parked.append('%s at %s, origin/main %s' % (_p, _h, _m))
    if _parked:
        print('GATE warning this gate is running on a tree that is not at main: %s' % '; '.join(_parked))
    if '--other' in sys.argv:
        _o = _others[0]
        _h2 = _head(_o)
        print('GATE clones: this repo HEAD %s, %s HEAD %s' % (_h1, _o, _h2))

    now, _ = load_rows(repo)
    was, _ = load_rows(repo, ref)
    c_now, c_was = closed_set(repo, now, mp, counts), closed_set(repo, was, mp, counts)
    rc = 0
    for _c in early_fail:
        rc = rc or _c
    lost = sorted(c_was - c_now)
    if lost and _parked:
        print('GATE cannot judge the closed count: this tree is not at %s (%s), so a part it lacks may be '
              'the base\'s rather than a drop' % (ref, '; '.join(_parked)))
        lost = []
    if lost:
        print('GATE FAIL closed count dropped: %d -> %d, parts lost %s' % (len(c_was), len(c_now), lost))
        rc = 2
    else:
        print('GATE ok closed count %d -> %d' % (len(c_was), len(c_now)))
    # A comparison between two clones is a comparison between two positions as much as two trees. If the
    # clones stand at different commits, any difference is a fact about where they are standing, and a line
    # that reports it as a fault trains people to ignore it - then it misses the one real divergence. So
    # there are two states: different positions means byte-identity could not be checked and nothing is set;
    # same commit means a difference is a fault.
    _h_other = _head(_others[0]) if _others else None

    def _origin(p):
        return subprocess.run(['git', '-C', p, 'remote', 'get-url', 'origin'],
                              capture_output=True, text=True).stdout.strip()

    _two_editions = bool(_others) and _origin(repo) != _origin(_others[0])
    if _two_editions:
        _st11_ok, _st11_msg = exit11_selftest()
        print('GATE %s exit 11 self-test: %s' % ('ok' if _st11_ok else 'FAIL', _st11_msg))
        if not _st11_ok:
            rc = _fail(11, rc)
        rc = edition_parity(repo, _others[0]) or rc
    elif _others and _h_other and _h1 != _h_other:
        print('GATE clones at different positions, byte-identity could not be checked: this repo %s, %s %s. '
              'Nothing is set by this line; re-run when both are at the same commit.'
              % (_h1, _others[0], _h_other))
    elif '--other' in sys.argv and _parked:
        print('GATE cannot compare clones: %s' % '; '.join(_parked))
    elif '--other' in sys.argv:
        other = sys.argv[sys.argv.index('--other') + 1]
        _ran(5)
        try:
            o_counts = load_counts(other)
            o_rows, _ = load_rows(other)
            o_mp = json.load(open(os.path.join(other, 'tools', 'map.json')))
            c_other = closed_set(other, o_rows, o_mp, o_counts)
            _ran(6)
            if c_other != c_now:
                print('GATE FAIL the two clones disagree on the closed count: this repo %d, %s %d'
                      % (len(c_now), other, len(c_other)))
                print('   only here: %s | only there: %s'
                      % (sorted(c_now - c_other), sorted(c_other - c_now)))
                rc = _fail(6, rc)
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
                rc = _fail(11, rc)
            else:
                print('GATE ok every span table is byte-identical in both clones (%d tables)' % len(mine))
        except FileNotFoundError as e:
            print('GATE cannot compare clones: %s is missing in %s' % (e.filename, other))
            rc = _fail(5, rc)
    # a note that describes work the tree does not contain is worse than no note
    bad_audio = []
    no_owner = []
    note_unverified = []
    reenc_notes = 0
    note_files = 0
    note_no_owner = []
    import subprocess as _sp
    # which edition this clone holds, so a [64] claim is checked against the 64k clone's file and a
    # [128] claim against the 128k clone's. Without --other the local clone is used for both, which is
    # only correct when the clone holds the edition in question.
    other = sys.argv[sys.argv.index('--other') + 1] if '--other' in sys.argv else None
    clone_ed = None
    if '--clone-edition' in sys.argv:
        clone_ed = sys.argv[sys.argv.index('--clone-edition') + 1]
    # POSITIVE IDENTIFICATION, BEFORE ANY NAME LIST. A row that records its audio's sha256 or byte size
    # names a file the gate can check by content, and the pair that does it is audio_sha256/audio_bytes.
    # Older rows may record the size under audio_size, bytes or size; the migration is that a row is
    # identified by the NAME of the key and not by the shape of its value - the two screens below that
    # read a shape instead of a name produced 1,208 and 177 false mismatches. A row carrying none of these
    # names is UNIDENTIFIED, which is a state and not a fault, so it is counted and printed beside the
    # total rather than guessed at, and the population printed is the one on which the identification can
    # actually differ (rule 181's test applied to this screen).
    AUDIO_SHA_KEYS = ('audio_sha256', 'audio_sha', 'sha256_audio')
    AUDIO_SZ_KEYS = ('audio_bytes', 'audio_size', 'bytes', 'size')

    def audio_identity(r, ed):
        srcs = [r.get(ed) if isinstance(r.get(ed), dict) else {}]
        _rd0 = r.get('read_counts') or r.get('read') or {}
        srcs.append(_rd0.get(ed) if isinstance(_rd0.get(ed), dict) else {})
        sha = sz = None
        for src in srcs:
            for k, v in src.items():
                lk = k.lower()
                if 'ref' in lk or 'edge' in lk or 'read' in lk:
                    continue
                if lk in AUDIO_SHA_KEYS and isinstance(v, str) and _RE64.fullmatch(v):
                    sha = v
                if lk in AUDIO_SZ_KEYS and isinstance(v, int):
                    sz = v
        return sha, sz

    ident_ed = 0
    ident_sha = 0
    ident_sz = 0
    ed_total = 0
    probe_pairs = []
    for _tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        try:
            _d = json.load(open(_tbl))
        except Exception:
            continue
        if _d.get('retired'):
            continue
        for _r in _d.get('files') or []:
            _rd = _r.get('read_counts') or _r.get('read') or {}
            for ed in ('128', '64'):
                if not isinstance(_rd.get(ed), dict):
                    continue
                ed_total += 1
                sha, sz = audio_identity(_r, ed)
                if not sha and not sz:
                    continue
                ident_ed += 1
                if sha:
                    ident_sha += 1
                if sz:
                    ident_sz += 1
                if len(probe_pairs) < 24:
                    probe_pairs.append((_r['file'], ed, sha, sz))
    if ed_total - ident_ed:
        print('GATE positive identification: %d of %d row-edition(s) name their audio by sha256 or byte size '
              '(%d sha256, %d size); %d name neither, so those files cannot be told apart by content'
              % (ident_ed, ed_total, ident_sha, ident_sz, ed_total - ident_ed))
    else:
        print('GATE ok positive identification: every one of the %d row-edition(s) names its audio by sha256 '
              'and byte size, so no row falls back to a file-name list' % ed_total)
    if clone_ed is None:
        for name, ed0, sha, sz in probe_pairs:
            if clone_ed:
                break
            here = os.path.join(repo, name)
            if not os.path.exists(here):
                continue
            okid = True
            if sz and int(sz) != os.path.getsize(here):
                okid = False
            if okid and sha:
                import hashlib as _h2
                okid = _h2.sha256(open(here, 'rb').read()).hexdigest() == sha
            if okid:
                b0 = _sp.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                              'stream=bit_rate', '-of', 'csv=p=0', here], capture_output=True, text=True).stdout.strip()
                if b0 == '128000':
                    clone_ed = '128'
                elif b0 == '64000':
                    clone_ed = '64'
                if clone_ed:
                    print('GATE ok clone edition %s identified from %s [%s] by its own %s, not by a file name'
                          % (clone_ed, name, ed0, 'sha256' if sha else 'byte size'))
    if clone_ed is None:
        # the fallback, and it is a fallback: the three names below are a name blocklist, and a blocklist
        # is only as good as the files happening to exist. It stays for the case where no row carries an
        # identity, and the line above says how many rows that is.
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
        # the same fallback, for the --other case: a name blocklist, used only when no row carries an
        # audio identity, and reported as such by the positive-identification line above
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
        return (other is not None) or (clone_ed is not None and ed == clone_ed)
    import hashlib
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        note = str(d.get('edition_note') or '')
        if 're-encod' not in note and 'reencod' not in note:
            continue
        ed = '64' if '64k edition' in note else ('128' if '128k edition' in note else None)
        if ed is None:
            continue
        want_br = '64000' if ed == '64' else '128000'
        for r in d.get('files') or []:
            # the note names the edition it describes, so the file must be probed in the clone that owns
            # that edition. Probing this clone's file of the same name fails by construction.
            def probe(pth):
                if not os.path.exists(pth):
                    return None
                return _sp.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0',
                                '-show_entries', 'stream=bit_rate', '-of', 'csv=p=0', pth],
                               capture_output=True, text=True).stdout.strip() or None
            note_files += 1
            local = probe(os.path.join(repo, r['file']))
            if local is not None and local == want_br:
                continue
            elsewhere = probe(os.path.join(other, r['file'])) if other else None
            if elsewhere == want_br:
                continue
            if local is None and elsewhere is None:
                note_no_owner.append((r['file'], ed))
                continue
            # without --other the other edition's file cannot be reached. That is "could not check", and a
            # check that cannot establish a fault must never print one: it sends everyone chasing the file.
            if other is None and clone_ed and ed != clone_ed:
                note_unverified.append((r['file'], ed))
                continue
            bad_audio.append((r['file'], ed, local if local is not None else elsewhere, want_br))
    # where a row records the file's own sha256 and size, the file in that edition's clone must match:
    # a re-encode that merely probes at the right bitrate still fails this, and a clobbered file that
    # was never re-encoded fails it too
    bad_hash = []
    unchecked = 0
    unchecked_nosha = 0
    unchecked_noed = 0
    import re as _re
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        for r in d.get('files') or []:
            b = r.get('read_counts') or r.get('read') or {}
            for ed in ('128', '64'):
                blk = b.get(ed) if isinstance(b.get(ed), dict) else {}
                audio = r.get(ed) if isinstance(r.get(ed), dict) else {}
                want_sha = None
                want_sz = None
                for src in (audio, blk):
                    for k2, v2 in src.items():
                        # a 64-hex string is not automatically the AUDIO's digest: wG's edge stamp put
                        # edge_ref_sha256 on 1,222 blocks and this line then reported 1,208 files as not
                        # matching, because it compared each file against the REFERENCE's sha. The reference
                        # and the audio are different facts and the sixth false positive of the night came
                        # from a check that read a value's shape instead of its name.
                        if ('ref' in k2.lower() or 'edge' in k2.lower()
                                or 'read' in k2.lower()):
                            # a READ's sha and size are not the AUDIO's. wI's read_record
                            # provenance put read_record_len on 354 rows and this screen
                            # compared it to the mp3's size and reported 177 files as not
                            # matching. The name decides what a value is, not its shape.
                            continue
                        if isinstance(v2, str) and _re.fullmatch(r'[0-9a-f]{64}', v2):
                            want_sha = v2
                        if isinstance(v2, int) and ('byte' in k2.lower() or 'size' in k2.lower()):
                            want_sz = v2
                if not want_sha and not want_sz:
                    unchecked_nosha += 1
                    continue
                if not checkable(ed):
                    unchecked_noed += 1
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
    _ran(8)
    if bad_hash:
        print('GATE FAIL %d file(s) do not match the sha256/size their row records (%d row-editions could not be checked: %d record no sha, %d name an edition this clone does not hold):' % (len(bad_hash), unchecked_nosha + unchecked_noed, unchecked_nosha, unchecked_noed))
        for k, ed, got, want in bad_hash[:20]:
            print('   %s [%s] file has %s, row records %s' % (k, ed, got, want))
        rc = _fail(8, rc)
    else:
        print('GATE ok every row that records a sha256 or a size matches its file')
        print('GATE not checked %d row-edition(s): %d record no sha and no size, %d name an edition this '
              'clone does not hold and no --other was given' % (unchecked_nosha + unchecked_noed, unchecked_nosha, unchecked_noed))
    # a verdict with nothing behind it is a claim, not a measurement: no count, no tokens or transcript,
    # no named instrument. And an instrument string is not evidence when the note says the block's counts
    # were copied onto the row. Both are counted per row-edition and printed as a list that sums to its
    # own total, because a total nobody can re-derive is the fault this file exists to catch.
    scan = scan_row_editions(repo)
    dump13 = sys.argv[sys.argv.index('--dump13') + 1] if '--dump13' in sys.argv else None
    h_tot = collections.Counter()
    s_tot = collections.Counter()
    lines = []
    for name in sorted(scan):
        rec = scan[name]
        h = rec['hollow']
        st = rec['stamp']
        if not (h['128'] or h['64'] or st['128'] or st['64']):
            continue
        lines.append('   %-24s hollow %3d/%-3d stamped %3d/%-3d  = %3d hollow, %3d stamped'
                     % (name, h['128'], h['64'], st['128'], st['64'], h['128'] + h['64'], st['128'] + st['64']))
        h_tot['128'] += h['128']; h_tot['64'] += h['64']
        s_tot['128'] += st['128']; s_tot['64'] += st['64']
    n_h = h_tot['128'] + h_tot['64']
    n_s = s_tot['128'] + s_tot['64']
    if dump13:
        rec = scan.get(dump13)
        if rec is None:
            print('   no table %s' % dump13)
        else:
            tot = 0
            print('   %s: every row-edition this check counted (file, edition, verdict, n):' % dump13)
            for f, ed, v, n in rec['hollow_rows']:
                tot += 1
                print('     hollow  %s [%s] verdict %s n %s' % (f, ed, v, n))
            for f, ed, v, n, why in rec['stamp_rows']:
                tot += 1
                print('     stamped %s [%s] verdict %s n %s (%s)' % (f, ed, v, n, why))
            print('     sum for %s = %d' % (dump13, tot))
    # the lesser class: a per-row count with no named instrument. A count is evidence that a read happened;
    # the instrument is metadata. Where the counts vary row to row inside one block the count is a per-row
    # measurement and the instrument can be filled from the block with a note saying where it came from;
    # where they are uniform the count was copied and the row needs a read.
    ni_tot = collections.Counter()
    ni_lines = []
    for name in sorted(scan):
        rec = scan[name]
        ni = rec.get('noinst') or collections.Counter()
        if not (ni['128'] or ni['64']):
            continue
        for ed in ('128', '64'):
            if not ni[ed]:
                continue
            tbl_path = os.path.join(repo, 'work', name)
            d = json.load(open(tbl_path))
            cnts = []
            for r in d.get('files') or []:
                b = row_block(r, ed)
                if not isinstance(b, dict):
                    continue
                c = b.get('n') if b.get('n') is not None else b.get('heard_words')
                if c is not None:
                    cnts.append(c)
            shape = 'varying (%d distinct counts)' % len(set(cnts)) if len(set(cnts)) > 1 else 'uniform (%s)' % sorted(set(cnts))
            ni_lines.append('   %-24s [%s] %3d row-edition(s), block counts %s' % (name, ed, ni[ed], shape))
            ni_tot[ed] += ni[ed]
    n_ni = ni_tot['128'] + ni_tot['64']
    _ran(18)
    if n_ni:
        print('GATE FAIL exit 18: %d row-edition(s) carry a per-row count but no named instrument '
              '(%d at 128 + %d at 64); a count is evidence a read happened, an instrument is metadata:'
              % (n_ni, ni_tot['128'], ni_tot['64']))
        for line in ni_lines:
            print(line)
        rc = _fail(18, rc)
    vs = verdict_sources(repo)
    # inheritance is not the defect, concealment is: a row that says inherited and says why it could not be
    # measured is not making a false claim. The marker is refused where a token list exists, and the counts
    # print on every run, green included, so the number can never read as a pass.
    n_inh = vs['inherited']
    _ran(13)
    if vs['refused_inherited']:
        print('GATE FAIL exit 13b: %d row-edition(s) marked inherited while carrying a token list - they could '
              'have been measured, so the marker is refused:' % len(vs['refused_inherited']))
        for t, f, ed in vs['refused_inherited'][:10]:
            print('   %s %s [%s]' % (t, f, ed))
        rc = _fail(13, rc)
    print('GATE verdict sources: measured %d / inherited %d / unmarked %d%s'
          % (vs['measured'], n_inh, vs['unmarked'],
             '' if not n_inh else ' - inherited verdicts are carried, not counted as passes'))
    if n_h or n_s:
        print('GATE FAIL exit 13: %d row-edition(s) carry a positive verdict with no per-row count, '
              '%d carry a verdict stamped from an edition block (row-editions, both editions):' % (n_h, n_s))
        for line in lines:
            print(line)
        shown_rows = 0
        for name in sorted(scan):
            for f_, ed_, v_, n_, why_ in scan[name]['stamp_rows']:
                if shown_rows >= 20:
                    break
                print('   %-24s %s [%s] verdict %s n %s (%s)'
                      % (name, f_, ed_, v_, n_, why_))
                shown_rows += 1
        print('   sum hollow %d = %d at 128 + %d at 64; sum stamped %d = %d at 128 + %d at 64'
              % (n_h, h_tot['128'], h_tot['64'], n_s, s_tot['128'], s_tot['64']))
        print('   re-derive one table by hand: python3 tools/coverage.py --gate --dump13 %s'
              % (sorted(scan)[0] if not lines else lines[0].split()[0]))
        rc = _fail(13, rc)
    else:
        print('GATE ok every positive verdict carries a per-row count and a named instrument')

    # a stamp with no count is the quietest form of a claim: it says the row was handled without saying
    # what was found. It is counted in the hollow class above - hollow means no per-row count, whatever
    # the tokens and the instrument say - and printed here on its own line so the number is never implied.
    # Mechanism worth knowing when a writer sees it: three tables carry a top-level "read" summary object,
    # and a writer that reads the top-level key writes into that summary and leaves the rows hollow. A
    # top-level read object is a summary and is never writable.
    no_n = collections.Counter()
    no_n_unexam = collections.Counter()
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        for r in d.get('files') or []:
            for ed in ('128', '64'):
                b = row_block(r, ed)
                if not isinstance(b, dict):
                    continue
                cnt = b.get('n') if b.get('n') is not None else b.get('heard_words')
                if cnt is not None or not stamp_reason(b):
                    continue
                if b.get('verdict') in GOOD_SET:
                    no_n[ed] += 1
                else:
                    no_n_unexam[ed] += 1
    print('GATE stamps without a count: %d row-edition(s) carry a stamp and no per-row count '
          '(%d at 128 + %d at 64), all counted in the hollow class above; %d more carry a stamp and no '
          'count under a verdict that asserts nothing (unexamined)'
          % (sum(no_n.values()), no_n['128'], no_n['64'], sum(no_n_unexam.values())))
    _ran(22)
    if sum(no_n.values()) != n_h:
        print('GATE FAIL internal: %d stamp-with-no-count row-edition(s) are not in the hollow class - the '
              'gate disagrees with itself; this is not a fact about the tree'
              % (sum(no_n.values()) - n_h))
        rc = _fail(22, rc)
    both, mixed = key_defects(repo)
    _ran(14)
    if both or mixed:
        print('GATE FAIL exit 14: %d row(s) carry both read keys and %d table(s) mix them '
              '(one of the two records is stale by construction):' % (len(both), len(mixed)))
        for t, k in mixed:
            print('   %s %s' % (t, k))
        for t, f in both[:10]:
            print('   both keys on %s %s' % (t, f))
        rc = _fail(14, rc)
    else:
        print('GATE ok every row carries its read state under exactly one key')

    # the read-state key is a property of the row, not of the table: 41 tables key their rows read only,
    # 74 read_counts only, and two carry both. A header that names one key while its rows use the other
    # sends the next writer to the wrong field, so the header and its rows are compared directly. This is
    # a separate defect from a row carrying both keys.
    key_split = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        name = os.path.basename(tbl)
        # the key is compared by NAME, never by type: spans_016 and spans_027 carry a top-level "read"
        # that is a LIST of two edition blocks, and a type check would skip exactly the two tables whose
        # header holds a whole-table read block while every row records under read_counts
        top = 'read_counts' if 'read_counts' in d else ('read' if 'read' in d else None)
        row_keys = collections.Counter()
        for r in d.get('files') or []:
            if isinstance(r.get('read_counts'), dict) and isinstance(r.get('read'), dict):
                row_keys['both'] += 1
            elif isinstance(r.get('read_counts'), dict):
                row_keys['read_counts'] += 1
            elif isinstance(r.get('read'), dict):
                row_keys['read'] += 1
            else:
                row_keys['none'] += 1
        if top and not isinstance(d.get(top), dict):
            key_split.append((name, top, 'list-form header', dict(row_keys)))
        elif top and (row_keys['read_counts'] or row_keys['read']):
            main_key = 'read_counts' if row_keys['read_counts'] >= row_keys['read'] else 'read'
            if top != main_key:
                key_split.append((name, top, main_key, dict(row_keys)))
    _ran(19)
    if key_split:
        print('GATE FAIL exit 19: %d table(s) name one read-state key at the top and use the other in their '
              'rows. This is one convention inconsistency, not %d faults: the fix is a single normalisation '
              'done once with spanwrite read, because its header() reads a top-level "read" and a late '
              'rename could drop the 128k header:' % (len(key_split), len(key_split)))
        for name, top, main_key, rk in key_split[:40]:
            if main_key == 'list-form header':
                print('   %-26s top %s is a LIST of edition blocks, so a writer reading it gets a list; '
                      'the rows use a dict (%s)'
                      % (name, top, ', '.join('%d %s' % (v, k) for k, v in sorted(rk.items()) if k != 'none')))
            else:
                print('   %-26s top %s, rows %s (%s)' % (name, top, main_key,
                      ', '.join('%d %s' % (v, k) for k, v in sorted(rk.items()) if k != 'none')))
        rc = _fail(19, rc)
        _nokey = len([1 for t in glob.glob(os.path.join(repo, 'work', 'spans_*.json'))
                      if 'read_counts' not in json.load(open(t)) and 'read' not in json.load(open(t))])
        _agree = len([1 for t in glob.glob(os.path.join(repo, 'work', 'spans_*.json'))]) - len(key_split) - _nokey
        print('   of 116 tables: %d name a key that disagrees with their rows, %d agree, %d make no '
              'top-level key claim at all' % (len(key_split), _agree, _nokey))
    else:
        print('GATE ok every table names the same read-state key at the top as its rows use')

    # a header is a stamp, not evidence: recompute every count from the rows. Two clean conventions exist
    # in the tree - clean means the rows whose verdict is clean, or clean means every row the block did not
    # flag (clean + cleared) - so a header is judged against both and fails only when it matches neither.
    hdr_conv = collections.Counter()
    hdr_bad = []
    hdr_unverifiable = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        name = os.path.basename(tbl)
        rows = d.get('files') or []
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
                _lf = [d.get(k) for k in ('read_%s' % ed, 'read_counts', 'read')]
                if any(isinstance(x, list) for x in _lf):
                    hdr_unverifiable.append((name, ed, 'list-form header'))
                continue
            vs = []
            for r in rows:
                b = row_block(r, ed)
                vs.append(b.get('verdict') if isinstance(b, dict) else None)
            n_rows = len(rows)
            n_read = sum(1 for v in vs if v not in (None, 'unexamined'))
            cl = vs.count('clean')
            cc = sum(1 for v in vs if v in ('clean', 'cleared'))
            fr = h.get('files_read')
            ce = h.get('clean')
            bad = []
            if fr is not None and fr not in (n_read, n_rows):
                bad.append(('files_read', fr, n_read))
            # a header that carries its own verdict breakdown is judged against it exactly: the
            # clean-only/clean+cleared allowance let spans_057's clean 24 through because 24 also equalled
            # its own clean+cleared, while its rows said 17 clean, 7 cleared, 1 stands. A breakdown is a
            # count of each verdict, so each verdict is compared to the rows' count of that verdict.
            vd = h.get('verdicts')
            if isinstance(vd, dict) and vd:
                for vk, vv in vd.items():
                    if not isinstance(vv, int):
                        continue
                    got = vs.count(vk)
                    if vv != got:
                        bad.append(('verdicts.%s' % vk, vv, got))
                ce = None
            if ce is not None and ce not in (cl, cc):
                bad.append(('clean', ce, cl))
            if bad:
                for fld, stored, got in bad:
                    hdr_bad.append((name, ed, fld, stored, got, cc if fld == 'clean' else n_rows))
            else:
                if ce is not None:
                    hdr_conv['clean+cleared' if (ce == cc and cc != cl) else 'clean-only'] += 1
    if hdr_unverifiable:
        print('GATE %d header slot(s) could not be verified at all: %s'
              % (len(hdr_unverifiable), ', '.join('%s [%s] %s' % x for x in hdr_unverifiable[:6])))
    _ran(12)
    if hdr_bad:
        print('GATE FAIL exit 12: %d stored header count(s) do not match the rows (a header that carries '
              'its own verdict breakdown is compared verdict by verdict; otherwise clean-only or '
              'clean+cleared is allowed):' % len(hdr_bad))
        for t, ed, fld, stored, got, alt in hdr_bad[:20]:
            print('   %s [%s] %s stored %s, rows say %s (or %s under the other convention)'
                  % (t, ed, fld, stored, got, alt))
        rc = _fail(12, rc)
    else:
        print('GATE ok every stored header count that exists is reproducible from its rows '
              '(%d headers use clean-only, %d use clean+cleared)' % (hdr_conv['clean-only'], hdr_conv['clean+cleared']))
    # a block that records the other edition's bitrate is a contradiction on its face: the copied-block
    # fault wrote the 128k measurement into the 64 block, and no audio is needed to see it
    br_bad = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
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
    _ran(10)
    if br_bad:
        print('GATE FAIL %d block(s) record a bitrate that belongs to the other edition:' % len(br_bad))
        for k, ed, got, want in br_bad[:20]:
            print('   %s [%s] records br %s, the edition is %s' % (k, ed, got, want))
        rc = _fail(10, rc)
    # a classification field that contradicts a positive verdict fails the row: the waiver lived in a
    # different field from the verdict, so the verdict check never saw it
    NEG = NEG_WORDS
    contra = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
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
    _ran(9)
    if contra:
        print('GATE FAIL %d row-edition(s) carry a positive verdict beside a contradicting classification:' % len(contra))
        for k, ed, v, w in contra[:20]:
            print('   %s [%s] verdict %s beside %s' % (k, ed, v, w))
        rc = _fail(9, rc)
    if not bad_audio and not no_owner and (note_files - len(note_unverified)):
        print('GATE ok every re-encode note matches the file in the edition own clone (%d note(s) checked)'
              % (note_files - len(note_unverified)))
    elif not bad_audio and note_unverified:
        print('GATE nothing checked against a re-encode note: all %d note(s) name an edition this clone does '
              'not hold, so this line is silent, not green' % len(note_unverified))
    if no_owner:
        print('GATE ok %d block(s) carry a re-encode note and no such file exists in either clone (%s)'
              % (len(no_owner), ', '.join('%s [%s]' % (k, ed) for k, ed in no_owner[:6])))
    if bad_audio:
        print('GATE FAIL %d file(s) carry a re-encode note but the file is not that encode:' % len(bad_audio))
        for k, ed, got, want in bad_audio[:20]:
            print('   %s [%s] probes %s bps, the note says %s' % (k, ed, got, want))
        rc = _fail(8, rc)
    if note_unverified:
        print('GATE cannot check %d re-encode note(s): the edition they name is not in this clone and no '
              '--other was given (%s)' % (len(note_unverified),
                                          ', '.join('%s [%s]' % x for x in note_unverified[:6])))
    if note_no_owner:
        print('GATE ok %d file(s) named by a re-encode note exist in neither clone (%s)'
              % (len(note_no_owner), ', '.join('%s [%s]' % (k, ed) for k, ed in note_no_owner[:6])))
    if note_files - len(note_no_owner) - len(note_unverified) and not bad_audio:
        print('GATE ok every file named by a table re-encode note probes at the bitrate of the edition it names '
              '(%d file(s) checked, %d not checkable here)'
              % (note_files - len(note_no_owner) - len(note_unverified), len(note_unverified)))
    # a branch that touches audio is compared against the ref's file at the same path, not only against its
    # twin edition: two encodes of one wrong cut agree with each other by construction. The exact test is the
    # file's duration against the row's own end_s minus start_s; the second screen is duration per word,
    # which for this reciter sits between 1.2 and 1.5 seconds.
    aud_bad = []
    aud_moved = []
    aud_smell = []
    aud_absent = []
    aud_declared = []
    changed_audio = subprocess.run(['git', '-C', repo, 'diff', '--name-only', ref, '--', '*.mp3'],
                                   capture_output=True, text=True).stdout.split()
    rows_now, _ = load_rows(repo)
    rows_ref, _ = load_rows(repo, ref)
    for name in changed_audio:
        r = rows_now.get(os.path.basename(name))
        rr = rows_ref.get(os.path.basename(name))
        if not r and not rr:
            continue
        path = os.path.join(repo, os.path.basename(name))
        if not os.path.exists(path):
            aud_absent.append(os.path.basename(name))
            continue
        dur = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                              '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip()
        try:
            dur = float(dur)
        except (TypeError, ValueError):
            continue
        # the file must last the span its own row records, and it must last the span the REF row records:
        # a branch that re-cut a file and moved its own offsets to match is invisible to the first test.
        #
        # A DECLARED re-cut is the honest version of that and must be able to pass: a row carrying
        # declared_recut states the old span, the new end and the reason, so the second test is replaced by
        # a test against the declared new end. Without the field the second test stays exactly as it was, and
        # a declared re-cut whose file does not last its own row's span is still a red line. A check that
        # cannot pass the honest version of the thing it watches will be routed around, and the first person
        # to route around it will be someone in a hurry at four in the morning.
        dr = (r or {}).get('declared_recut')
        declared = isinstance(dr, dict) and dr.get('new_end_s') is not None and dr.get('reason')
        # The file must last the span ITS OWN PUSHED ROW records. It must not be compared against the ref
        # row's span: a re-cut changes the file and the row together by definition, so that comparison fails
        # every correct re-cut ever done and taxes the only repair there is. wD's line said the file lasts
        # 19.675 s while the ref row spans 9.625 s, and the line directly below it said every changed file
        # lasts its own row's span - the file and the row agreed, and the screen was reading the old row.
        # A file that does not last its own row's span is the defect class, and that test survives intact.
        try:
            own_span = float(r.get('end_s')) - float(r.get('start_s'))
        except (TypeError, ValueError):
            own_span = None
        if own_span is not None and abs(dur - own_span) > 0.02:
            aud_bad.append((os.path.basename(name), round(dur, 3), round(own_span, 3), 'its own row'))
        # a span that moved is worth a note, not a failure: it is what a re-cut looks like from here, and a
        # reader who sees the movement with the declared reason can tell a re-cut from a silent offset edit
        if rr:
            try:
                ref_span = float(rr.get('end_s')) - float(rr.get('start_s'))
            except (TypeError, ValueError):
                ref_span = None
            if own_span is not None and ref_span is not None and abs(own_span - ref_span) > 0.02:
                aud_moved.append((os.path.basename(name), round(ref_span, 3), round(own_span, 3),
                                  (dr.get('reason')[:120] if declared else None)))
        if declared and own_span is not None:
            try:
                dec_span = float(dr['new_end_s']) - float(dr.get('old_start_s', r.get('start_s')))
                if abs(dur - dec_span) <= 0.02:
                    aud_declared.append((os.path.basename(name), dr.get('old_start_s'),
                                         dr.get('old_end_s'), dr.get('new_end_s'), dr.get('reason')))
            except (TypeError, ValueError):
                pass
        words = (r or rr or {}).get('expected_tokens') or (r or rr or {}).get('read_words')
        if isinstance(words, int) and words > 0:
            ratio = dur / words
            if not (1.2 <= ratio <= 1.5):
                aud_smell.append((os.path.basename(name), round(ratio, 2), words))
    _ran(17)
    if aud_bad:
        print('GATE FAIL exit 17: %d changed file(s) whose duration is not the row own end_s minus start_s:'
              % len(aud_bad))
        for k, got, want, src in aud_bad[:20]:
            print('   %s lasts %.3f s, %s spans %.3f s' % (k, got, src, want))
        rc = _fail(17, rc)
    for k, o0, o1, n1, why in aud_declared:
        print('GATE note exit 17: %s is a declared re-cut - span %s -> %s became %s -> %s, and the file lasts '
              'the declared span. Reason given: %s' % (k, o0, o1, o0, n1, why[:160]))
    if aud_absent:
        print('GATE cannot check %d changed audio file(s): not present in this clone (%s)'
              % (len(aud_absent), ', '.join(aud_absent[:6])))
    elif changed_audio:
        print('GATE ok every changed audio file lasts the span its own row records (%d file(s))'
              % len(changed_audio))
    if aud_moved:
        print('GATE note exit 17: %d changed file(s) moved their span against the ref row - a re-cut looks like '
              'this, and a silent offset edit does too, so it is a note for a reader and not a failure: %s'
              % (len(aud_moved), '; '.join('%s %s -> %s%s' % (k, a, b, (' (declared: ' + why + ')') if why else '')
                                            for k, a, b, why in aud_moved[:6])))
    if aud_smell:
        print('GATE note %d changed file(s) outside 1.2-1.5 s per word (a smell, not a failure): %s'
              % (len(aud_smell), ', '.join('%s %.2f s/word' % (k, r) for k, r, w in aud_smell[:8])))

    # every ayah must appear exactly once across every table, as a (surah, ayah) pair. A part is not a
    # surah: the tables were built from parts of a broadcast, so a table named for one surah can hold
    # several, and a table that looks whole can be missing a run another table carries. Only this check
    # can see that.
    pairs = collections.defaultdict(list)
    multi = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        name = os.path.basename(tbl)
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        per = collections.Counter()
        for r in d.get('files') or []:
            f = str(r.get('file') or '')
            try:
                s_, a_ = int(f[:3]), int(f[3:6])
            except (ValueError, IndexError):
                continue
            per[s_] += 1
            pairs[(s_, a_)].append(name)
        if len(per) > 1:
            multi.append((name, dict(per)))
    dups = {k: v for k, v in pairs.items() if len(v) > 1}
    miss = []
    for s_ in range(1, 115):
        n = int(counts['%03d' % s_])
        for a_ in range(1, n + 1):
            if (s_, a_) not in pairs:
                miss.append('%03d%03d' % (s_, a_))
    basm = sorted({s_ for (s_, a_) in pairs if a_ == 0})
    print('GATE pairs: %d (surah, ayah) pairs = %d ayahs + %d basmala rows (000), one per surah except 001 and 009'
          % (len(pairs), sum(1 for (s_, a_) in pairs if a_ != 0), len(basm)))
    if multi:
        print('GATE note %d table(s) hold more than one surah (a part is not a surah): %s'
              % (len(multi), '; '.join('%s %s' % (n, sorted(c)) for n, c in multi[:6])))
    _ran(16)
    if dups or miss:
        print('GATE FAIL exit 16: %d pair(s) appear twice and %d ayah(s) appear nowhere:' % (len(dups), len(miss)))
        for k, v in list(dups.items())[:20]:
            print('   %03d%03d appears in %s' % (k[0], k[1], ', '.join(v)))
        for k in miss[:20]:
            print('   %s appears in no table' % k)
        rc = _fail(16, rc)
    else:
        print('GATE ok every ayah appears exactly once across every table, and no pair appears twice')

    # a repeated ayah is a row no text check can place: surah 55's refrain occurs 31 times and 56:74's
    # فسبح باسم ربك العظيم occurs again at 56:96, so a matcher resolving by best score alone can take the
    # later occurrence and jump. The gate cannot know how any matcher works, but it can say how much of
    # the build sits on a non-unique text, because those are exactly the rows where a plausible wrong
    # assignment hides. Reported as a census, not a failure: the discriminating evidence is the row's
    # position in its master, and the tables do not store transcript text to check it with.
    ttok = os.path.join(repo, 'tools', 'text_tokens.json')
    if os.path.exists(ttok):
        import re as _re2
        raw = json.load(open(ttok))
        ay = {}
        for s_, v_ in raw.items():
            if isinstance(v_, dict):
                for a_, t_ in v_.items():
                    ay[(int(s_), int(a_))] = t_
            else:
                for i_, t_ in enumerate(v_, 1):
                    ay[(int(s_), i_)] = t_

        def _norm(x):
            t = ' '.join(x) if isinstance(x, list) else str(x)
            t = _re2.sub('[\u064B-\u0652\u0670\u0640]', '', t)
            for a2, b2 in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ى', 'ي'), ('ة', 'ه')):
                t = t.replace(a2, b2)
            return ' '.join(t.split())
        seen_txt = collections.defaultdict(list)
        for k_, t_ in ay.items():
            seen_txt[_norm(t_)].append(k_)
        rep_txt = {t_: ks for t_, ks in seen_txt.items() if len(ks) > 1}
        rep_ayahs = {k_ for ks in rep_txt.values() for k_ in ks}
        on_rep = collections.Counter()
        n_on = 0
        for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
            d = json.load(open(tbl))
            if d.get('retired'):
                continue
            for r in d.get('files') or []:
                f = str(r.get('file') or '')
                try:
                    k_ = (int(f[:3]), int(f[3:6]))
                except (ValueError, IndexError):
                    continue
                if k_ in rep_ayahs:
                    n_on += 1
                    on_rep[os.path.basename(tbl)] += 1
        print('GATE repeated ayahs: %d ayah text(s) occur more than once, covering %d ayahs (the largest '
              'occurs %d times); %d row(s) sit on a non-unique text, in %d table(s)'
              % (len(rep_txt), len(rep_ayahs), max(len(v) for v in rep_txt.values()), n_on, len(on_rep)))
        if on_rep:
            print('   rows on a repeated ayah by table: %s'
                  % ', '.join('%s %d' % (t, c) for t, c in on_rep.most_common(12)))
    else:
        print('GATE repeated ayahs: tools/text_tokens.json is missing, so the repeated-ayah census could '
              'not run')

    # a key that lands in the wrong block is invisible to every name-based check: the name is right, the
    # block is wrong, and a reader that looks in the right block sees nothing. wI's --placement pass put 14
    # placement lines into the audio blocks as well as the read blocks, because every row carries 128 and 64
    # keys in both places. This compares the key sets, not the names.
    # only keys that have no meaning in an audio block: 'note' and 'read' are legitimate in both places,
    # and counting them made this line report 2728 rows, which is a line nobody can act on
    # Some tables legitimately keep heard_words, diff and expected_tokens in the audio block (spans_039 does
    # for all 39 rows), so this list holds only the keys that have no meaning in an audio block at all.
    READ_KEYS = {'placement', 'instrument', 'transcript', 'verdict', 'first_heard', 'last_heard',
                 'first_expected', 'last_expected'}
    # 'br' is recorded inside read blocks on 668 rows as the bitrate that was read, so it is not a signal;
    # these are the keys that have no meaning in a read block
    AUDIO_KEYS = {'sr', 'ch', 'samples', 'delta', 'samples_44100_plan', 'sample_rate', 'channels'}
    wrong = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        nm = os.path.basename(tbl)
        for r in d.get('files') or []:
            for ed in ('128', '64'):
                ab = r.get(ed)
                if isinstance(ab, dict):
                    bad = sorted(set(ab) & READ_KEYS)
                    if bad:
                        wrong.append((nm, r.get('file'), ed, 'audio block holds read key(s) %s' % ', '.join(bad)))
                for k in ('read_counts', 'read'):
                    v = r.get(k)
                    if isinstance(v, dict) and isinstance(v.get(ed), dict):
                        bad = sorted(set(v[ed]) & AUDIO_KEYS)
                        if bad:
                            wrong.append((nm, r.get('file'), ed, 'read block holds audio key(s) %s' % ', '.join(bad)))
    _ran(24)
    if wrong:
        print('GATE FAIL exit 24: %d row-edition(s) carry a key in the wrong block (the name is right, the '
              'block is not, so a reader of the right block sees nothing):' % len(wrong))
        for x in wrong[:10]:
            print('   %-24s %s [%s] %s' % x)
        rc = _fail(24, rc)
    else:
        print('GATE ok no read key sits in an audio block and no audio key in a read block')

    # two call sites that both transcribe and each pass their own arguments are a divergence waiting to
    # happen, and it happened: mainread.py passed no vad_filter (library default False) while another
    # reader passed True, and no line in the tree compared them. Every transcribe() call site is printed
    # with the vad_filter it passes, and two different answers is a failure, not a note.
    import re as _re3
    calls = []
    for f in sorted(glob.glob(os.path.join(repo, 'tools', '*.py'))):
        try:
            src = open(f, encoding='utf-8').read().splitlines()
        except Exception:
            continue
        for i, line in enumerate(src, 1):
            if line.strip().startswith('#') or 'def transcribe(' in line:
                continue
            if '_re3.search' in line or 'transcribe(' not in line:
                continue
            # only a call to the MODEL counts: readcheck.transcribe is this tree's own wrapper and the
            # wrapper is where the argument is decided
            if not _re3.search(r'\.transcribe\s*\(', line):
                continue
            m = _re3.search(r'vad_filter\s*=\s*(True|False)', line)
            mc = _re3.search(r'condition_on_previous_text\s*=\s*(True|False)', line)
            calls.append((os.path.basename(f), i, m.group(1) if m else 'not passed (library default)',
                          mc.group(1) if mc else 'not passed (library default True)'))
    if calls:
        vals = {c[2] for c in calls}
        print('GATE transcribe call sites: %s' % '; '.join('%s:%d %s' % (c[0], c[1], c[2]) for c in calls))
        # condition_on_previous_text decides whether a read LOOPS: it is what produced a repetition loop on
        # one of S2's files, where the read repeated an ayah's opening clause and never reached the last word.
        # Two reads of the same audio both labelled the same instrument, one on True and one on False, are not
        # the same instrument. Every call site is printed with it, and the rows are counted for whether their
        # instrument string names it at all - a row that does not is could-not-check on the loop question.
        copts = {c[3] for c in calls}
        print('GATE condition_on_previous_text at call sites: %s'
              % '; '.join('%s:%d %s' % (c[0], c[1], c[3]) for c in calls))
        named = 0
        unnamed = 0
        for _t in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
            _d = json.load(open(_t))
            if _d.get('retired'):
                continue
            for _r in _d.get('files') or []:
                for _e in ('128', '64'):
                    _b = ((_r.get('read_counts') or {}).get(_e) or (_r.get('read') or {}).get(_e) or {})
                    _i = str(_b.get('instrument') or '')
                    if not _i:
                        continue
                    if 'condition_on_previous_text' in _i:
                        named += 1
                    else:
                        unnamed += 1
        if len(copts) > 1:
            print('GATE FAIL exit 36: the tree transcribes with %d different condition_on_previous_text settings: '
                  '%s. A read that loops and a read that does not are not the same instrument, and a row '
                  'labelled whole_file_asr cannot tell them apart' % (len(copts), ' / '.join(sorted(copts))))
            rc = _fail(36, rc)
        else:
            print('GATE ok exit 36: every transcribe call site passes the same condition_on_previous_text (%s)'
                  % list(copts)[0])
        print('GATE exit 36 could-not-check: %d row-edition(s) name condition_on_previous_text in their instrument '
              'and %d do not, so on those the loop question is unrecorded - could-not-check, not a pass'
              % (named, unnamed))
        _ran(23)
        if len(vals) > 1:
            print('GATE FAIL exit 23: the tree transcribes with %d different vad_filter settings: %s. Two '
                  'readers that disagree produce reads that are not comparable, and no other line here '
                  'would see it' % (len(vals), ' / '.join(sorted(vals))))
            rc = _fail(23, rc)

    # wD found a count taken from a 160-character excerpt: 009040 read 33 where the ayah has 43, because
    # the excerpt stopped mid-ayah. The excerpt field itself is not in the tree, so the check cannot look
    # for it - but a count that stopped early is visible against the reference, whatever produced it.
    short = []
    over = []
    noted = []
    if os.path.exists(ttok):
        for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
            d = json.load(open(tbl))
            if d.get('retired'):
                continue
            name = os.path.basename(tbl)
            for r in d.get('files') or []:
                f = str(r.get('file') or '')
                try:
                    k_ = (int(f[:3]), int(f[3:6]))
                except (ValueError, IndexError):
                    continue
                ref_n = len(ay.get(k_) or [])
                if not ref_n:
                    continue
                for ed in ('128', '64'):
                    b = row_block(r, ed)
                    if not isinstance(b, dict) or b.get('verdict') not in GOOD_SET:
                        continue
                    cnt = b.get('n') if b.get('n') is not None else b.get('heard_words')
                    if isinstance(cnt, int) and cnt <= ref_n - 3:
                        short.append((name, f, ed, cnt, ref_n))
                    elif isinstance(cnt, int) and cnt - ref_n >= 3:
                        note = d.get('master_repeat_note') or ''
                        if isinstance(note, str) and note.strip() and (f in note or f.split('.')[0] in note):
                            noted.append((name, f, ed, cnt, ref_n, note.strip()[:150]))
                        else:
                            over.append((name, f, ed, cnt, ref_n))
        # exit 20's unit is the PAIR, not the row-edition. The 64k edition is built from the 128k, so a
        # 64k row's evidence is the 128k row's master check plus edition parity. A 64k row that is short
        # beside a 128k row that is not short is therefore not an independent deficit: it is a pair note.
        # A 128k row that is short beside a 64k row that is not is a master-edition deficit and it counts.
        # A short row whose twin is unchecked stays counted, because a 64k row cannot be closed by parity
        # alone while the 128k row beside it is unchecked.
        _cls_members, _cls_by_name = set(), {}
        for _cls_file, _cls_label in (('repeated_block_class.json', 'repeated-block'),
                                      ('read_covered_window_class.json', 'read-covered-window')):
            _cls_path = os.path.join(repo, 'work', _cls_file)
            if not os.path.exists(_cls_path):
                continue
            try:
                _cdoc = json.load(open(_cls_path))
                _names = set()
                for _m in (_cdoc.get('members') or []):
                    _key = (_m.get('table'), _m.get('file'))
                    _cls_members.add(_key)
                    _names.add(_key)
                _cls_by_name[_cls_label] = sorted(_names)
            except Exception as _e:
                print('GATE note exit 20: %s class file unreadable (%s)' % (_cls_label, _e))
        _excluded = [x for x in short if (x[0], x[1]) in _cls_members]
        short = [x for x in short if (x[0], x[1]) not in _cls_members]
        noted = [x for x in noted if (x[0], x[1]) not in _cls_members]
        over = [x for x in over if (x[0], x[1]) not in _cls_members]
        _cache = {}
        def _state(tblname, fname, ed):
            key = (tblname, fname)
            if key not in _cache:
                try:
                    dd = json.load(open(os.path.join(repo, 'work', tblname)))
                except Exception:
                    dd = {}
                _cache[key] = next((x for x in (dd.get('files') or [])
                                    if str(x.get('file')) == fname), None)
            rr = _cache[key]
            b = row_block(rr, ed) if isinstance(rr, dict) else None
            if not isinstance(b, dict) or not b:
                return 'unchecked'
            n_ = b.get('n') if b.get('n') is not None else b.get('heard_words')
            e_ = b.get('expected') if b.get('expected') is not None else b.get('expected_tokens')
            if b.get('verdict') not in GOOD_SET:
                return 'unchecked'
            if isinstance(n_, int) and isinstance(e_, int) and n_ <= e_ - 3:
                return 'short'
            if isinstance(n_, int) and isinstance(e_, int) and n_ < e_:
                return 'below-threshold'
            return 'positive'
        _byfile = collections.OrderedDict()
        for (nm_, f_, ed_, cnt_, ref_) in short:
            _byfile.setdefault((nm_, f_), []).append(ed_)
        _units, _notes, _open = [], [], []
        for (nm_, f_), eds_ in _byfile.items():
            s128_, s64_ = _state(nm_, f_, '128'), _state(nm_, f_, '64')
            if '128' in eds_ and '64' in eds_:
                unit_ = 'pair'
            elif '128' in eds_:
                if s64_ == 'positive':
                    unit_ = 'master'
                elif s64_ == 'unchecked':
                    unit_ = 'pair-open'
                else:
                    unit_ = 'pair'
            else:
                if s128_ == 'positive':
                    unit_ = '64-only'
                elif s128_ == 'unchecked':
                    unit_ = 'pair-open'
                else:
                    unit_ = 'pair'
            rec_ = {'unit': unit_, 'table': nm_, 'file': f_,
                    'editions_short': sorted(eds_), 'state_128': s128_, 'state_64': s64_}
            if unit_ == '64-only':
                _notes.append(rec_)
            elif unit_ == 'pair-open':
                rec_['unit'] = 'pair'
                rec_['open_on_unchecked_twin'] = True
                _open.append(rec_)
                _units.append(rec_)
            else:
                _units.append(rec_)
        try:
            _out = ['{',
                    ' "predicate": "the unit is the pair: a positive verdict in clean/cleared/stands with a count '
                    'at least 3 under the ayah token count from tools/text_tokens.json. A 64k row is carried as a '
                    'pair note when its 128k twin is not short, because the 64k edition is built from the 128k and '
                    'the twin is the evidence. A row whose twin is unchecked stays counted. Tables with '
                    'retired:true skipped, repeated-block class members excluded by class",',
                    ' "total": %d,' % len(_units),
                    ' "units": [']
            for _i, _r in enumerate(_units):
                _out.append('  ' + json.dumps(_r, ensure_ascii=False) + (',' if _i < len(_units) - 1 else ''))
            _out += [' ],', ' "pair_notes": [']
            for _i, _r in enumerate(_notes):
                _out.append('  ' + json.dumps(_r, ensure_ascii=False) + (',' if _i < len(_notes) - 1 else ''))
            _out += [' ],', ' "open_on_unchecked_twin": [']
            for _i, _r in enumerate(_open):
                _out.append('  ' + json.dumps(_r, ensure_ascii=False) + (',' if _i < len(_open) - 1 else ''))
            _out += [' ]', '}']
            _p20 = os.path.join(repo, 'build', 'gate')
            os.makedirs(_p20, exist_ok=True)
            open(os.path.join(_p20, 'exit20_population.json'), 'w').write('\n'.join(_out) + '\n')
            print('GATE exit 20 population written: build/gate/exit20_population.json (%d unit(s), %d pair note(s), '
                  '%d open, diffable row by row)' % (len(_units), len(_notes), len(_open)))
        except Exception as _e:
            print('GATE exit 20 population NOT written: %s' % _e)
        print('GATE %s exit 20: %d deficit unit(s) with the pair as the unit - %d pair(s) short in both '
              'editions, %d master-edition row(s) short beside a 64k twin that is not short; %d sixty-four-only '
              'row(s) carried as pair notes and not counted, %d unit(s) open on an unchecked twin'
              % (_baseline_word(20, len(_units))[0],
                 len(_units),
                 sum(1 for x in _units if x['unit'] == 'pair'),
                 sum(1 for x in _units if x['unit'] == 'master'),
                 len(_notes), len(_open)))
        for _cls_label, _names in sorted(_cls_by_name.items()):
            print('GATE exit 20 %s class: %d member(s) excluded from the count-against-reference screen by '
                  'class, not by exception list (%s)'
                  % (_cls_label, len(_names), ', '.join('%s %s' % (m[0], m[1]) for m in _names[:6]) or 'none'))
        for x in _units:
            print('   %-24s %s short in %s, twin 128 %s / 64 %s' % (x['table'], x['file'],
                  '+'.join(x['editions_short']), x['state_128'], x['state_64']))
        for x in _notes:
            print('   pair note %-20s %s short in %s, 128k twin %s' % (x['table'], x['file'],
                  '+'.join(x['editions_short']), x['state_128']))
        for x in _open:
            print('   open on an unchecked twin %-16s %s short in %s, twin 128 %s / 64 %s' % (x['table'], x['file'],
                  '+'.join(x['editions_short']), x['state_128'], x['state_64']))
        if noted:
            print('GATE noted, not counted, exit 20: %d over-count(s) sit on a row a table master_repeat_note '
                  'names as the reciter repeating a phrase and the cut keeping it:' % len(noted))
            for x in noted[:8]:
                print('   %-24s %s [%s] counts %d, the ayah has %d - note: %s' % x)
        if over:
            print('GATE note exit 20: %d row-edition(s) run 3 or more ABOVE the ayah token count and no repeat '
                  'note names them (%s) - a screen, not a failure'
                  % (len(over), ', '.join('%s [%s] %d/%d' % (x[1], x[2], x[3], x[4]) for x in over[:8])))

        if _units or _open:
            _w20, _d20 = _baseline_word(20, len(_units))
            print('GATE %s exit 20 status: %d deficit unit(s), %s' % (_w20, len(_units), _d20))
            rc = _baseline_fail(20, len(_units), rc)



    # exit 37: NO CLEARANCE WITHOUT A CITATION. A row may be cleared only if it names the evidence that
    # cleared it - a window with its range and what it returned, a word-list measurement with its numbers,
    # or an owner message with its id. A correct class asserted is indistinguishable from a wrong class
    # asserted, and a clearance with no citation is an assertion. The check is deliberately mechanical:
    # a citation counts when it carries a number (a window range, a count, a level) or an owner message id
    # (eight digits, the id the owner channel assigns), because those are the three shapes an auditable
    # citation takes. Boilerplate - the same note text reused across rows - is reported as a group, since a
    # sentence copied onto forty rows cites nothing on any of them.
    cleared_rows = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        nm = os.path.basename(tbl)
        for r in d.get('files') or []:
            f = str(r.get('file') or '')
            for ed in ('128', '64'):
                b = row_block(r, ed)
                if not isinstance(b, dict) or b.get('verdict') != 'cleared':
                    continue
                cite = b.get('note') or b.get('evidence') or b.get('citation') or r.get('note') or ''
                cite = cite if isinstance(cite, str) else str(cite)
                has_num = bool(any(ch.isdigit() for ch in cite))
                has_owner = bool(any(cite[i:i+8].isdigit() for i in range(max(0, len(cite)-7))))
                fields = citation_in_fields(b)
                cleared_rows.append((nm, f, ed, cite, has_num or has_owner or bool(fields),
                                     'prose' if (has_num or has_owner) else ('fields' if fields else ''), fields))
    nocite = [x for x in cleared_rows if not x[4]]
    by_prose = sum(1 for x in cleared_rows if x[5] == 'prose')
    by_fields = sum(1 for x in cleared_rows if x[5] == 'fields')
    groups = collections.Counter(x[3].strip() for x in cleared_rows if x[3].strip())
    boiler = [(t, n) for t, n in groups.most_common() if n >= 5]
    boiler_rows = sum(n for _t, n in boiler)
    print('GATE %s exit 37: clearance citation - %d row-edition(s) cleared with no citation anywhere, of %d '
          'cleared; %d cite in the note and %d cite in a field (window range, instrument with numbers, tail gap '
          'with its measurement, edge words, or an owner id)'
          % ('FAIL' if nocite else 'ok', len(nocite), len(cleared_rows), by_prose, by_fields))
    if boiler:
        print('   boilerplate: %d note text(s) reused on 5 or more cleared rows, covering %d row-edition(s); '
              'largest: %s'
              % (len(boiler), boiler_rows,
                 '; '.join('%d rows: %r' % (n, t[:110]) for t, n in boiler[:5])))
    if nocite:
        print('   first rows with no citation anywhere: %s'
              % '; '.join('%s %s @%s %r' % (x[0], x[1], x[2], x[3][:90]) for x in nocite[:8]))
        rc = _fail(37, rc)

    # exit 38: TAIL COVERAGE IS A PRECONDITION, NOT A NOTE BESIDE THE COUNT. A pass that stops before the end
    # of the audio has heard less than the file holds, so its count is a floor. The floor is not wrong about
    # what was heard; it is wrong as a claim about the ayah. The test reads the block's own tail_gap (seconds
    # between the last heard word and the end of the audio) and accepts the block only when it closes within
    # 1.5 s, or when the block records a windowed pass that reached the end. Nothing here decides whether the
    # audio is short: this is the precondition a positive verdict has to satisfy before anything else is read.
    _tail_bad, _tail_ok, _tail_nogap = [], 0, 0
    _tail_refused = []
    _int_bad, _int_ok, _int_noread = [], 0, 0
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d38 = json.load(open(tbl))
        if d38.get('retired'):
            continue
        for r38 in d38.get('files') or []:
            for ed in ('128', '64'):
                b38 = row_block(r38, ed)
                if not isinstance(b38, dict) or b38.get('verdict') not in GOOD_SET:
                    continue
                tg = b38.get('tail_gap')
                win, _why38 = tail_forms(b38)
                if isinstance(b38.get('tail_hallucination'), dict) or isinstance(b38.get('tail_repetition'), dict):
                    if not win and _why38:
                        _tail_refused.append((os.path.basename(tbl), r38.get('file'), ed, '; '.join(_why38)))
                if isinstance(tg, (int, float)):
                    if tg < -1.5 and not win:
                        _tail_bad.append((os.path.basename(tbl), r38.get('file'), ed, tg, b38.get('n'),
                                          b38.get('expected')))
                    else:
                        _tail_ok += 1
                else:
                    _tail_nogap += 1
                n38 = b38.get('n') if b38.get('n') is not None else b38.get('heard_words')
                e38 = b38.get('expected') if b38.get('expected') is not None else b38.get('expected_tokens')
                if isinstance(n38, int) and isinstance(e38, int) and n38 < e38:
                    if not win:
                        _int_bad.append((os.path.basename(tbl), r38.get('file'), ed, n38, e38, e38 - n38))
                    else:
                        _int_ok += 1
                elif isinstance(n38, int):
                    _int_noread += 1
    print('GATE %s exit 38: tail coverage - %d row-edition(s) carry a positive verdict on a pass that stops '
          'more than 1.5 s before the end of the audio with no windowed recovery recorded; %d close within '
          '1.5 s; %d record no tail_gap at all (could-not-check, not a pass)'
          % (_baseline_word(38, len(_tail_bad))[0], len(_tail_bad), _tail_ok, _tail_nogap))
    _EVAL[38] = len(_tail_bad) + _tail_ok + _tail_nogap
    if _tail_bad:
        print('   migration: %d row-edition(s) would move from a positive verdict to unexamined until a pass '
              'that reaches the end gives them a count' % len(_tail_bad))
        print('   first: %s' % '; '.join('%s %s [%s] tail_gap %.2f s, %s of %s' % x for x in _tail_bad[:8]))
        _w38, _d38 = _baseline_word(38, len(_tail_bad))
        print('GATE %s exit 38 status: %d row-edition(s), %s' % (_w38, len(_tail_bad), _d38))
        rc = _baseline_fail(38, len(_tail_bad), rc)
    if _tail_refused:
        print('GATE note exit 38: %d row-edition(s) claim a tail form the check refuses, and each stays on the list: '
              '%s' % (len(_tail_refused), '; '.join('%s %s [%s] %s' % x for x in _tail_refused[:6])))
    _st38_ok, _st38_msg = exit38_selftest()
    print('GATE %s exit 38 self-test: %s' % ('ok' if _st38_ok else 'FAIL', _st38_msg))
    if not _st38_ok:
        rc = _fail(38, rc)
    print('GATE %s exit 39: interior coverage - %d row-edition(s) carry a positive verdict and a count BELOW '
          'the ayah with a whole-file pass only, so words were missed mid-file and the count is a floor; %d '
          'short rows record a chunked or windowed pass; %d are not short'
          % (_baseline_word(39, len(_int_bad))[0], len(_int_bad), _int_ok, _int_noread))
    _EVAL[39] = len(_int_bad) + _int_ok + _int_noread
    if _int_bad:
        print('   migration: %d row-edition(s) would move to unexamined until a chunked pass covers the middle'
              % len(_int_bad))
        print('   first: %s' % '; '.join('%s %s [%s] %d of %d, %d short' % x for x in _int_bad[:8]))
        _w39, _d39 = _baseline_word(39, len(_int_bad))
        print('GATE %s exit 39 status: %d row-edition(s), %s' % (_w39, len(_int_bad), _d39))
        rc = _baseline_fail(39, len(_int_bad), rc)
    # exit 40: A READ WHOSE METHOD IS NOT RECORDED IS COULD-NOT-CHECK PROVENANCE, NOT A PASS. A block that says
    # "unknown" in its transcript field has not told the gate what produced the count, so the count cannot be
    # read as a claim about the audio. The rows are counted and left red; nothing is migrated to satisfy this,
    # because a row whose method is missing needs its method recorded, not its verdict changed.
    _meth_unknown, _meth_pos, _meth_seen = [], 0, 0
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d40 = json.load(open(tbl))
        if d40.get('retired'):
            continue
        for r40 in d40.get('files') or []:
            for ed in ('128', '64'):
                b40 = row_block(r40, ed)
                if not isinstance(b40, dict) or not b40:
                    continue
                _meth_seen += 1
                t40 = b40.get('transcript')
                if isinstance(t40, str) and t40.strip().lower() == 'unknown':
                    _meth_unknown.append((os.path.basename(tbl), r40.get('file'), ed, b40.get('verdict')))
                    if b40.get('verdict') in GOOD_SET:
                        _meth_pos += 1
    _EVAL[40] = _meth_seen
    print('GATE %s exit 40: read method not recorded - %d row-edition(s) name "unknown" as the method that '
          'produced their count; %d of them carry a positive verdict, %d carry no positive verdict and are '
          'could-not-check provenance' % (_baseline_word(40, len(_meth_unknown))[0], len(_meth_unknown), _meth_pos,
                                          len(_meth_unknown) - _meth_pos))
    if _meth_unknown:
        print('   no migration: a row whose method is missing needs the method recorded, not its verdict moved')
        print('   first: %s' % '; '.join('%s %s [%s] %s' % x for x in _meth_unknown[:8]))
        _w40, _d40 = _baseline_word(40, len(_meth_unknown))
        print('GATE %s exit 40 status: %d row-edition(s), %s' % (_w40, len(_meth_unknown), _d40))
        rc = _baseline_fail(40, len(_meth_unknown), rc)
    # exit 47: the cheapest detector for the one proven count defect class. The two editions read the same audio
    # independently, so a disagreement on n is a measurement neither reader can explain away, and finding it needs
    # no audio. Reported as a population with a baseline and never as a defect list: seven per cent of the corpus is
    # a work queue, and a gate that fails on a work queue is a gate people learn to ignore. A rise is a regression.
    _dis47 = []
    _mix47 = []
    _both47 = 0
    for _t47 in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        try:
            _d47 = json.load(open(_t47))
        except Exception:
            continue
        for _r47 in _d47.get('files') or []:
            _n47 = {}
            for _ed47 in ('128', '64'):
                _b47 = ((_r47.get('read_counts') or {}).get(_ed47)
                        or (_r47.get('read') or {}).get(_ed47) or {})
                # the FIELD is carried with the value: n and heard_words are two measures, so a comparison
                # between one edition's n and the other's heard_words is a field mismatch and not two reads of
                # the same audio disagreeing. Only like is compared with like here.
                for _f47 in ('n', 'heard_words'):
                    if isinstance(_b47.get(_f47), int):
                        _n47[_ed47] = (_f47, _b47[_f47])
                        break
            if len(_n47) == 2:
                if _n47['128'][0] != _n47['64'][0]:
                    _mix47.append((os.path.basename(_t47), _r47.get('file'), _n47['128'][0], _n47['64'][0]))
                else:
                    _both47 += 1
                    if _n47['128'][1] != _n47['64'][1]:
                        _dis47.append((os.path.basename(_t47), _r47.get('file'),
                                       _n47['128'][1], _n47['64'][1]))
    _EVAL[47] = _both47 + len(_mix47)
    _w47, _det47 = _baseline_word(47, len(_dis47))
    print('GATE %s exit 47: %d row(s) where the two editions read the same audio and disagree on n, of %d row(s) '
          'carrying a count in both editions (%.1f per cent) - a work queue, not a defect: %s'
          % (_w47, len(_dis47), _both47, (100.0 * len(_dis47) / _both47) if _both47 else 0.0, _det47))
    if _dis47:
        print('   first: %s' % '; '.join('%s %s 128 %d / 64 %d' % x for x in _dis47[:8]))
    if _mix47:
        print('GATE note exit 47: %d further row(s) carry n in one edition and heard_words in the other, so they are '
              'a field mismatch and not two reads of the same audio disagreeing - counted nowhere above, and named '
              'here so the two questions never merge into one number: %s'
              % (len(_mix47), '; '.join('%s %s 128 %s / 64 %s' % x for x in _mix47[:6])))
    rc = _baseline_fail(47, len(_dis47), rc)
    # exit 48: non-recitation audio in a published file, and the clearances that could never have found it. Two
    # populations kept apart on purpose: a file cleared by a rule that explains the discrepancy from the EDGES of the
    # artefact was looked at by a method that cannot see the thing, which is a different unknown from a file nobody
    # looked at at all. The first is a queue, the second is a gap, and one number for both would hide the queue.
    _edge48 = []
    for _t48 in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        try:
            _d48 = json.load(open(_t48))
        except Exception:
            continue
        for _r48 in _d48.get('files') or []:
            for _ed48 in ('128', '64'):
                _b48 = ((_r48.get('read_counts') or {}).get(_ed48)
                        or (_r48.get('read') or {}).get(_ed48) or {})
                if _b48.get('verdict') != 'cleared':
                    continue
                _n48 = _b48.get('note') or ''
                if _re.search(r'split or fused|recogniser split', _n48) and not _re.search(
                        r'narrow read|windowed|frame by frame|f0|flatness|rms|measured', _n48):
                    _edge48.append((os.path.basename(_t48), _r48.get('file'), _ed48, _b48.get('diff')))
    _pos48 = 0
    for _t48b in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        try:
            _d48b = json.load(open(_t48b))
        except Exception:
            continue
        for _r48b in _d48b.get('files') or []:
            for _ed48b in ('128', '64'):
                _b48b = ((_r48b.get('read_counts') or {}).get(_ed48b)
                         or (_r48b.get('read') or {}).get(_ed48b) or {})
                if _b48b.get('verdict') in GOOD_SET:
                    _pos48 += 1
    _scr48 = os.path.join(repo, 'work', 'screen_nonrecitation.json')
    _screened48 = set()
    if os.path.exists(_scr48):
        try:
            _screened48 = set((json.load(open(_scr48)).get('files') or {}))
        except Exception:
            _screened48 = set()
    _w48, _d48w = _baseline_word(48, len(_edge48))
    print('GATE %s exit 48: non-recitation - %d row-edition(s) over %d file(s) were cleared by a rule that explains '
          'the discrepancy from the edges of the file with no measurement of the stretch that produced it, which is a '
          'method that cannot see the thing it cleared: %s'
          % (_w48, len(_edge48), len(set(x[1] for x in _edge48)), _d48w))
    print('   could-not-check: %d of %d row-edition(s) with a positive verdict carry no non-recitation screen, so '
          'nothing here says whether non-recitation audio is in them. This line is not a pass.'
          % (_pos48 - len(_screened48), _pos48))
    if _edge48:
        print('   first: %s' % '; '.join('%s %s [%s] diff %s' % x for x in _edge48[:8]))
    rc = _baseline_fail(48, len(_edge48), rc)

    # exit 49: a published row that cannot name its source. Not a hole and not a deficit - a row that exists, is
    # counted and is published, and cannot be traced to the master it came from, so no boundary read can ever close
    # it. HARD rather than could-not-check: could-not-check implies somebody could check later, and here the record
    # itself is the obstruction. A master derivable from tools/map.json is a lookup and not a gap, and is counted
    # separately so the two never merge.
    try:
        _map49 = json.load(open(os.path.join(repo, 'tools', 'map.json')))
    except Exception:
        _map49 = []
    _refs49 = set(str(e.get('ref')) for e in _map49 if isinstance(e, dict) and e.get('ref'))
    _noname49, _bogus49, _deriv49 = [], [], 0
    for _t49 in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        try:
            _d49 = json.load(open(_t49))
        except Exception:
            continue
        for _r49 in _d49.get('files') or []:
            _f49 = _r49.get('file') or ''
            _part49, _master49 = _r49.get('part'), _r49.get('master')
            _ref49 = set()
            for _ed49 in ('128', '64'):
                _b49 = ((_r49.get('read_counts') or {}).get(_ed49)
                        or (_r49.get('read') or {}).get(_ed49) or {})
                if _b49.get('ref'):
                    _ref49.add(str(_b49['ref']))
            _named49 = _part49 is not None or bool(_master49) or bool(_ref49)
            if not _named49:
                _m = _re.match(r'(\d{3})(\d{3})', _f49)
                _derivable = False
                if _m:
                    _su, _ay = int(_m.group(1)), int(_m.group(2))
                    # a basmala file (NNN000) has no ayah of its own; it belongs to the part that holds the surah's
                    # first ayah, which is a lookup and not a gap
                    if _ay == 0:
                        _ay = 1
                    for _e49 in _map49:
                        if not isinstance(_e49, dict):
                            continue
                        if (_e49.get('s1'), _e49.get('a1')) <= (_su, _ay) <= (_e49.get('s2'), _e49.get('a2')):
                            _derivable = True
                            break
                if _derivable:
                    _deriv49 += 1
                else:
                    _noname49.append((os.path.basename(_t49), _f49))
                continue
            _bad49 = [x for x in (_ref49 | set([str(_master49)] if _master49 else [])) if x and x not in _refs49]
            if _bad49:
                _bogus49.append((os.path.basename(_t49), _f49, ','.join(sorted(_bad49))))
    _w49, _d49w = _baseline_word(49, len(_noname49) + len(_bogus49))
    print('GATE %s exit 49: %d published row(s) cannot name their source - %d with no master, part or ref at all '
          'and not placed by tools/map.json, %d naming a master the catalogue does not hold (the worse repair, '
          'because the record asserts a source that is not there): %s'
          % (_w49, len(_noname49) + len(_bogus49), len(_noname49), len(_bogus49), _d49w))
    print('   %d row(s) carry no master field but the catalogue places them, so they are a lookup and not a gap'
          % _deriv49)
    if _noname49 or _bogus49:
        print('   rows: %s' % '; '.join('%s %s' % (a, b) for a, b in _noname49[:12]))
    rc = _baseline_fail(49, len(_noname49) + len(_bogus49), rc)

    # exit 31: a gate protects the tree; nothing protects the reading. The pre-push hook refuses the unfixed
    # reference, but a worker can grade a whole surah range against that file and push no rows at all, which
    # is what happened to 086-114. So a table that names the reference it was graded against must name its
    # sha256, and that sha must be the committed file's. A table that names a reference file with no sha is
    # could-not-check, never a pass.
    import hashlib as _hl
    _refshas = {}
    for _p in ('data/quran-uthmani.json', 'tools/text_tokens.json'):
        _o = subprocess.run(['git', '-C', repo, 'show', '%s:%s' % (ref, _p)], capture_output=True)
        if _o.returncode == 0:
            _refshas[_p] = _hl.sha256(_o.stdout).hexdigest()
    _HEX = __import__('re').compile(r'^[0-9a-f]{64}$')
    _HEXIN = __import__('re').compile(r'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])')
    _rec, _bad, _named_nosha = [], [], []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        _found, _named = [], [False]

        def _scan(node, path=''):
            if isinstance(node, dict):
                for k, v in node.items():
                    _scan(v, '%s.%s' % (path, k) if path else str(k))
            elif isinstance(node, list):
                for v in node:
                    _scan(v, path)
            elif isinstance(node, str):
                t = node.strip()
                # only a REFERENCE sha counts here: a row's own sha256 is the audio file's digest, and
                # matching those would report 866 audio hashes as reference mismatches - a fault the check
                # cannot establish, which is the one thing this gate must never print
                _pth = path.lower()
                # a sha can be recorded two ways and both are records: as its own field, and inside the reference
                # sentence ("tools/text_tokens.json sha256 8a864b98..."), which is how spans_023 and spans_024 carry
                # it. Reading only the field shape reported those two as "a reference file with no sha256" - the same
                # disease as the audio check, one layer out: a value's shape read instead of its content.
                _m = _HEXIN.search(t.lower())
                _last = _pth.split('.')[-1]
                # decide by the field's own name, not by where the row sits: '.files.' in the path excluded every
                # row-level reference field, which is exactly where spans_023 and spans_024 keep theirs.
                if _m and ('ref' in _last or 'grade' in _last):
                    _found.append((path, _m.group(0)))
                elif 'quran-uthmani' in t or 'text_tokens' in t:
                    _named[0] = True

        _scan(d)
        for path, val in _found:
            ( _rec if val in _refshas.values() else _bad ).append((os.path.basename(tbl), path, val[:12]))
        if _named[0] and not _found:
            _named_nosha.append(os.path.basename(tbl))
    if _bad:
        print('GATE FAIL exit 31: %d recorded reference sha(s) are not the committed reference:' % len(_bad))
        for x in _bad[:8]:
            print('   %-24s %s records %s...' % x)
        rc = _fail(31, rc)
    print('GATE exit 31 reference provenance: %d sha(s) recorded, %d match the committed files (%s); %d table(s) '
          'name a reference file with no sha256, so what they were graded against cannot be established - '
          'could-not-check, not a pass%s'
          % (len(_rec) + len(_bad), len(_rec),
             ', '.join('%s %s' % (os.path.basename(p), s_[:8]) for p, s_ in _refshas.items()) or 'none readable',
             len(_named_nosha),
             (': ' + ', '.join(_named_nosha[:8])) if _named_nosha else ''))

    # exit 32, the owner's seam test (README 129), as three lines and no verdict. The first version of this
    # screen asked only whether the next file's count ran at or above its own reference, which is a count
    # screen and not the test: a seam test that matches substrings convicts the corpus for containing the
    # letters it is looking for - wG's first pass found الم inside المصير at the end of 024042 and called it a
    # defect, and المصير is that file's own last word. So a candidate here needs the MISSING WORD at the
    # neighbour's head as a whole token, or a consonant-skeleton prefix of three letters or more, and nothing
    # shorter. Everything else with a readable neighbour is a clean seam; no neighbour edge read is
    # could-not-check, and a could-not-check is not a pass.
    import re as _rx2

    def _skel(w):
        t = _rx2.sub('[\u0610-\u061A\u064B-\u065F\u06D6-\u06ED\u0640]', '', str(w or ''))
        for a_, b_ in (('\u0623', '\u0627'), ('\u0625', '\u0627'), ('\u0622', '\u0627'),
                       ('\u0671', '\u0627'), ('\u0649', '\u064A'), ('\u0629', '\u0647'),
                       ('\u0621', '')):
            t = t.replace(a_, b_)
        return t

    def _head_matches(missing, head):
        """Whole token first, then a shared consonant skeleton of three letters or more. Never a substring."""
        m, h = _skel(missing), _skel(head)
        if not m or not h:
            return False
        if m == h:
            return True
        # a word split by the seam leaves a FRAGMENT of itself at the head of the next file, so the head must
        # be a proper prefix of the missing word. The other direction is the trap wG hit: a three-letter
        # definite article would convict every word that begins with it - الم against المصير is not a defect,
        # المصير with only الم at the next file's head is.
        return len(h) >= 3 and len(h) < len(m) and m.startswith(h)

    _cand, _clean, _cnc, _count_screen = [], [], [], 0
    _conv_seen = {}
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        rows = sorted(d.get('files') or [], key=lambda r: str(r.get('file') or ''))
        for i, r in enumerate(rows):
            f = str(r.get('file') or '')
            try:
                k_ = (int(f[:3]), int(f[3:6]))
            except (ValueError, IndexError):
                continue
            toks = ay.get(k_) or []
            ref_n = len(toks)
            if not ref_n:
                continue
            nxt = rows[i + 1] if i + 1 < len(rows) else None
            for ed in ('128', '64'):
                b = row_block(r, ed)
                if not isinstance(b, dict) or b.get('verdict') not in GOOD_SET:
                    continue
                cnt = b.get('n') if b.get('n') is not None else b.get('heard_words')
                if not isinstance(cnt, int) or cnt >= ref_n:
                    continue
                if nxt is None:
                    _cnc.append((os.path.basename(tbl), f, ed, 'last row in the table'))
                    continue
                if r.get('part') is not None and nxt.get('part') is not None and r.get('part') != nxt.get('part'):
                    _cnc.append((os.path.basename(tbl), f, ed, 'neighbour sits in another part'))
                    continue
                nb = row_block(nxt, ed)
                nf = str(nxt.get('file') or '')
                if not isinstance(nb, dict):
                    _cnc.append((os.path.basename(tbl), f, ed, 'neighbour has no %s block' % ed))
                    continue
                # two naming conventions for the same four facts are in this tree: first_heard/last_heard with
                # first_expected/last_expected, and first/last with exp_first/exp_last. A screen that assumes one
                # reads "no edges" on the other's tables without saying so, which is how a screen manufactured a
                # false result twice tonight. Read both, and say which was found.
                def _edge(b):
                    if not isinstance(b, dict):
                        return {}
                    fh = b.get('first_heard') or b.get('first')
                    fe = b.get('first_expected') or b.get('exp_first')
                    lh = b.get('last_heard') or b.get('last')
                    le = b.get('last_expected') or b.get('exp_last')
                    conv = ('heard/expected' if b.get('first_heard') or b.get('last_heard')
                            else ('first/last/exp_' if b.get('first') or b.get('exp_first') else 'none'))
                    return {'first_heard': fh, 'first_expected': fe, 'last_heard': lh,
                            'last_expected': le, 'conv': conv}

                _nb_edge = _edge(nb)
                if _nb_edge.get('conv') not in ('none', None):
                    _conv_seen[_nb_edge['conv']] = _conv_seen.get(_nb_edge['conv'], 0) + 1
                head = _nb_edge.get('first_heard')
                head_ref = _nb_edge.get('first_expected')
                missing = toks[-1] if isinstance(toks, list) and toks else None
                if not head:
                    _cnc.append((os.path.basename(tbl), f, ed,
                                 'neighbour %s has no first heard word, so there is no head to test' % nf))
                    continue
                ncnt = nb.get('n') if nb.get('n') is not None else nb.get('heard_words')
                nref_n = len(ay.get((int(nf[:3]), int(nf[3:6]))) or []) if nf[:6].isdigit() else 0
                if isinstance(ncnt, int) and nref_n and ncnt > nref_n:
                    _count_screen += 1
                if missing and _head_matches(missing, head):
                    _cand.append((os.path.basename(tbl), f, ed,
                                  'missing %s sits at the head of %s as %s' % (missing, nf, head)))
                elif head_ref and _head_matches(head_ref, head):
                    _clean.append((os.path.basename(tbl), f, ed,
                                   'next %s opens on its own first word %s (heard %s)' % (nf, head_ref, head)))
                else:
                    _cnc.append((os.path.basename(tbl), f, ed,
                                 'next %s opens on %s where its reference opens on %s - neither the missing word nor its own'
                                 % (nf, head, head_ref)))
    print('GATE exit 32 seam candidates: %d short row-edition(s) where the missing word sits at the neighbour head as a '
          'whole token, or where the head is a proper prefix of the missing word of 3+ letters - a pair for a '
          'windowed read, not a defect' % len(_cand))
    for x in _cand[:8]:
        print('   %-24s %s [%s] %s' % x)
    print('GATE exit 32 clean seams: %d short row-edition(s) whose next file opens on its own reference first word, so '
          'nothing is missing and the finding is the reader' % len(_clean))
    for x in _clean[:5]:
        print('   %-24s %s [%s] %s' % x)
    print('GATE exit 32 could-not-check: %d pair(s) this screen cannot answer' % len(_cnc))
    print('GATE exit 32 edge words: read under both naming conventions - %s; a block carrying neither is '
          'could-not-check and not a clean edge'
          % (', '.join('%s in %d block(s)' % (k, v) for k, v in sorted(_conv_seen.items())) or 'none found'))
    for x in _cnc[:8]:
        print('   %-24s %s [%s] %s' % x)
    # a check that cannot fire is not a check: wG's substring case must come out FALSE, a word genuinely at the
    # neighbour's head must come out TRUE, and a two-letter overlap must not count as a match.
    _st = [('\u0627\u0644\u0645\u0635\u064A\u0631', '\u0627\u0644\u0645', True),
           ('\u0627\u0644\u0645', '\u0627\u0644\u0645\u0635\u064A\u0631', False),
           ('\u0627\u0644\u0645', '\u0627\u0644\u0645', True),
           ('\u0642\u0627\u0644\u0648\u0627', '\u0642\u0627\u0644', True),
           ('\u0645\u0646', '\u0645\u0646\u0627', False)]
    _bad = [w for w, h, want in _st if _head_matches(w, h) != want]
    if _bad:
        print('GATE FAIL exit 32 self-test: %d case(s) wrong, so the whole-token rule is not what this line says '
              'it is: %s' % (len(_bad), ', '.join(_bad)))
        rc = _fail(32, rc)
    else:
        print('GATE ok exit 32 self-test: a substring is not a head match (wG case), a word at the head is, a '
              'three-letter prefix is, and a two-letter overlap is not (%d case(s))' % len(_st))
    # order decides and score only confirms: a matcher that resolves by best score can take a later
    # occurrence of a repeated ayah and jump. This screen reads start_s within one master; it cannot catch
    # a jump whose cuts were re-timed afterwards, which is why it is a screen and not a proof.
    # A reset is only a reset inside one master's own timeline. Two rows on different parts sit on two
    # different masters: the outgoing end_s is near the end of one part (~1700-1790 s) and the incoming
    # start_s is where the next master opens after the isti'adha (~10.9-12.2 s). Comparing those two numbers
    # measures the distance between two timebases, not between two cuts, and eight of these were reported as
    # faults. So a pair is compared only when it is attributable to one master and one part; a pair that
    # cannot be attributed is could-not-check, which is its own line and never a red.
    resets, gaps, unchecked, boundaries = [], [], [], 0
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        name = os.path.basename(tbl)
        prev = None
        for r in d.get('files') or []:
            if not isinstance(r.get('start_s'), (int, float)):
                continue
            if prev is not None:
                kind, detail = pair_verdict(prev, r)
                if kind == 'boundary':
                    boundaries += 1
                elif kind == 'unchecked':
                    unchecked.append((name, prev['file'], r['file'], detail))
                elif kind == 'reset':
                    resets.append((name, prev['file'], r['file'], detail))
                elif kind == 'gap':
                    gaps.append((name, prev['file'], r['file'], detail))
            prev = r
    print('GATE %s exit 21: %d reset(s) and %d gap(s) over 0.5 s inside one master, %d part boundary(ies) '
          'excluded by construction, %d pair(s) could not be attributed to a master%s. A screen only: a '
          'jump whose cuts were re-timed after the matcher moved does not show here'
          % ('FAIL' if (resets or gaps) else 'ok', len(resets), len(gaps), boundaries, len(unchecked),
             (' (%s)' % '; '.join('%s %s->%s' % (x[0], x[1], x[2]) for x in resets[:8])) if resets else ''))
    for x in gaps:
        print('   gap   %-24s %s -> %s  %.3f s apart inside one master' % (x[0], x[1], x[2], x[3]))
    if unchecked:
        by = collections.Counter(x[0] for x in unchecked)
        print('   could-not-check %d pair(s) in %d table(s): %s%s'
              % (len(unchecked), len(by),
                 ', '.join('%s %d' % kv for kv in sorted(by.items(), key=lambda kv: -kv[1])[:6]),
                 (' (first: %s %s -> %s)' % unchecked[0][:3]) if unchecked else ''))
    st_ok, st_msg = exit21_selftest()
    print('GATE %s exit 21 self-test: %s' % ('ok' if st_ok else 'FAIL', st_msg))
    if resets or gaps or not st_ok:
        rc = _fail(21, rc)

    # An edition comparison must compare the CUTS, never the read counts. 059002 is 31 tokens at 64k
    # against 40 at 128k on the same audio: the 64k reader dropped a clause and still ended on the ayah's
    # last word, which is reader noise, not the editions diverging. A line that compares counts fails
    # forever on that noise, gets waived, and then cannot catch a real span divergence. So this compares
    # spans and sample counts only, and puts read-count differences in a separate non-blocking column.
    ed_div, ed_compared, ed_var, ed_uncomparable, ed_from_other = [], 0, [], [], 0
    other_rows = {}
    if _others:
        for _t in glob.glob(os.path.join(_others[0], 'work', 'spans_*.json')):
            try:
                _d = json.load(open(_t))
            except Exception:
                continue
            for _r in _d.get('files') or []:
                if isinstance(_r, dict) and _r.get('file'):
                    other_rows[_r['file']] = _r
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        name = os.path.basename(tbl)
        for r in d.get('files') or []:
            a, b = r.get('128'), r.get('64')
            if not isinstance(a, dict) or not isinstance(b, dict):
                continue
            if a.get('samples') is None or b.get('samples') is None:
                # A marker in one clone and a measured block in the other is a COMPLETE row: the marker is
                # a true statement about the clone that holds it, not a gap. Only a row with no measurement
                # in either clone is a gap. Reading one tree and calling the other's honesty a defect is the
                # same fault as the eight monotonicity resets.
                miss_ed = '128' if a.get('samples') is None else '64'
                other_row = other_rows.get(r.get('file'))
                ob = other_row.get(miss_ed) if isinstance(other_row, dict) else None
                if isinstance(ob, dict) and ob.get('samples') is not None:
                    ed_from_other += 1
                    continue
                ed_uncomparable.append((name, r.get('file'), '%sk' % miss_ed))
                continue
            ed_compared += 1
            for key in ('samples', 'start_s', 'end_s', 'plan_span'):
                va = a.get(key, r.get(key) if key in ('start_s', 'end_s', 'plan_span') else None)
                vb = b.get(key, r.get(key) if key in ('start_s', 'end_s', 'plan_span') else None)
                if va != vb:
                    ed_div.append((name, r.get('file'), key, va, vb))
            ra, rb = row_block(r, '128'), row_block(r, '64')
            if isinstance(ra, dict) and isinstance(rb, dict):
                ca = ra.get('n') if ra.get('n') is not None else ra.get('heard_words')
                cb = rb.get('n') if rb.get('n') is not None else rb.get('heard_words')
                if isinstance(ca, int) and isinstance(cb, int) and ca != cb:
                    ed_var.append((name, r.get('file'), ca, cb))
    print('GATE %s exit 26: editions_identical compares spans and sample counts only (%d row(s) with both '
          'edition blocks): %d divergence(s); %d row(s) could-not-check, a block is missing so there is '
          'nothing to compare. Reader variance is NOT a fault here: %d row(s) carry different read counts '
          'on the same audio, listed as variance only; %d row(s) carry the block in the other clone, which '
          'is complete and not counted against them'
          % ('FAIL' if ed_div else 'ok', ed_compared, len(ed_div), len(ed_uncomparable), len(ed_var), ed_from_other))
    if ed_uncomparable:
        print('   could-not-check exit 26: %s'
              % ', '.join('%s %s (%s block absent)' % x for x in ed_uncomparable[:8]))
    for x in ed_div[:10]:
        print('   divergence %-22s %s %s 128k=%r 64k=%r' % x)
    if ed_div:
        rc = _fail(26, rc)

    # exit 28: a block measured in the other clone is a record of someone else's measurement, and a record
    # is only evidence if it can be checked. It must name where it was measured and carry the sha256 of the
    # file it measured; the check resolves that sha against this clone's file, then the other clone's. That
    # is what makes copying the block into both clones honest instead of an unattributable claim - and it is
    # the difference from spans_050's "_source": "other repo", which named no clone and no file.
    prov_bad, prov_ok, prov_gone = [], 0, []
    other_repo2 = _others[0] if _others else None
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        name = os.path.basename(tbl)
        for r in d.get('files') or []:
            for ed in ('128', '64'):
                b = r.get(ed)
                if not isinstance(b, dict) or 'measured_in' not in b:
                    continue
                sha = b.get('sha256')
                if not sha:
                    prov_bad.append((name, r.get('file'), ed, 'names a clone it was measured in and carries no sha256'))
                    continue
                f = r.get('file')
                here = os.path.join(repo, f)
                there = os.path.join(other_repo2, f) if other_repo2 else None
                if os.path.exists(here) and _sha(here) == sha:
                    prov_ok += 1
                elif there and os.path.exists(there) and _sha(there) == sha:
                    prov_ok += 1
                elif not os.path.exists(here) and not (there and os.path.exists(there)):
                    prov_gone.append((name, f, ed))
                else:
                    prov_bad.append((name, f, ed, 'sha256 %s matches neither clone' % sha[:16]))
    if prov_bad:
        print('GATE FAIL exit 28: %d audio block(s) record a measurement that cannot be verified:' % len(prov_bad))
        for x in prov_bad[:8]:
            print('   %-24s %s [%s] %s' % x)
        rc = _fail(28, rc)
    else:
        print('GATE ok exit 28: every audio block that names where it was measured carries a sha256 that '
              'resolves to the file in one of the clones (%d block(s)); %d could-not-check, the file is in '
              'neither clone' % (prov_ok, len(prov_gone)))

    # exit 27: the reference must be the same file in both clones, and its sha printed. A count computed
    # against a reference one clone cannot regenerate is a count with no provenance: the two files sat at
    # different versions in the two repos for hours and every canonical number in one of them rested on a
    # file that clone did not hold. The same class as exit 26, and it should have existed from the start.
    other_repo = _others[0] if _others else None
    REF_FILES = ('tools/text_tokens.json', 'data/quran-uthmani.json')
    ref_shas, ref_bad, ref_missing = {}, [], []
    for rel in REF_FILES:
        mine_p = os.path.join(repo, rel)
        if not os.path.exists(mine_p):
            ref_missing.append(rel)
            continue
        a = _sha(mine_p)
        ref_shas[rel] = a
        if other_repo:
            other_p = os.path.join(other_repo, rel)
            if not os.path.exists(other_p):
                ref_bad.append((rel, a, 'absent'))
            else:
                b = _sha(other_p)
                if a != b:
                    ref_bad.append((rel, a, b))
    if not other_repo:
        print('GATE could-not-check exit 27: reference identity needs --other; this run compared nothing')
    elif ref_missing:
        print('GATE FAIL exit 27: reference file(s) missing from this clone: %s' % ', '.join(ref_missing))
        rc = _fail(27, rc)
    elif ref_bad:
        print('GATE FAIL exit 27: reference differs between the clones: %s'
              % '; '.join('%s %s vs %s' % x for x in ref_bad))
        rc = _fail(27, rc)
    else:
        print('GATE ok exit 27: reference byte-identical in both clones: %s'
              % ', '.join('%s %s' % (k, v[:16]) for k, v in sorted(ref_shas.items())))

    # The reference is an instrument, and the two ways to get it wrong are different: differing between the
    # clones (above) and being the wrong file in both (here). mktext.py run without --dagger-alif writes
    # 051867f1, which deletes the superscript alef instead of converting it, and two workers graded against
    # it tonight because nothing refused to READ it. The hook refuses to push it; this refuses to grade
    # against it, in the clone that holds it, whatever its size says.
    CANON_REF = {
        'tools/text_tokens.json':
            '8a864b98d0aee618f1623e8bd95998b242183b793b87314c6eb7e353e002fb4c',
        'data/quran-uthmani.json':
            '0df03e1d6da4fc8138208fec1688f2b416f0dd4ebbd514179f3e5e0fbaf4195f',
    }
    KNOWN_BAD = {'051867f19c18f5d7070cc9ef941a99f7a19ebf763060845569261c1d3987de00':
                 'the mktext output without --dagger-alif: the superscript alef is deleted, not converted, '
                 'so 9,418 of 83,161 words lose a letter'}
    ref_wrong = []
    for rel, want in CANON_REF.items():
        got = ref_shas.get(rel)
        if got and got != want:
            ref_wrong.append((rel, got, KNOWN_BAD.get(got)))
    if ref_wrong:
        print('GATE FAIL exit 27: %d reference file(s) are not the canonical reference:' % len(ref_wrong))
        for rel, got, why in ref_wrong:
            print('   %s sha256 %s%s' % (rel, got, (' - ' + why) if why else ''))
        rc = _fail(27, rc)

    # exit 33: a note that says a row is NOT a per-row read while the block carries per_row_read, a count and
    # both edge words is a contradiction, and it is worse than a plain stamp - a stamp is visibly a stamp, and a
    # stale note over a correct block reads as authoritative to whoever comes next. Reported, never rewritten:
    # the rows are their owners' and the notes are being asked for. 023092 and 023105 were the two that survived
    # the spans_023 merge this way.
    _stale = []
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        for r in d.get('files') or []:
            b_all = r.get('read_counts') or r.get('read') or {}
            for ed in ('128', '64'):
                b = b_all.get(ed)
                if not isinstance(b, dict):
                    continue
                note = b.get('note') if isinstance(b.get('note'), str) else ''
                says_not = bool(__import__('re').search(r'stamped from the edition block|not a per-row read', note, __import__('re').I))
                has_row = b.get('per_row_read') is True and (b.get('n') is not None or b.get('heard_words') is not None)
                has_edge = bool(b.get('first_heard') or b.get('first'))
                if says_not and has_row and has_edge:
                    _stale.append((os.path.basename(tbl), r.get('file'), ed))
    if _stale:
        print('GATE exit 33 stale note: %d row-edition(s) whose note says it is not a per-row read while the block '
              'carries per_row_read, a count and edge words - a note-versus-row contradiction, reported and not '
              'rewritten: %s' % (len(_stale), ', '.join('%s %s [%s]' % x for x in _stale[:8])))
    else:
        print('GATE ok exit 33: no note calls a block stamped while the block carries its own read, count and '
              'edge words (0 contradiction(s))')

    # exit 34: the owner's third state, as a census and not yet a gate on the closed count. A short count with a
    # positive verdict closes a part only when the collapse is named in the note by its tokens and its time range
    # AND an independent check agrees; everything else is a reader finding that has not been explained yet. Wiring
    # this into the closed count takes 43 to 0 on today's tree, which is a true statement about the notes and a
    # false one about the audio, so it is printed here for whoever owns the rows to close.
    _ex, _unex = [], []
    _refused34 = []
    _closed34, _below34, _notec34, _ncc34 = [], [], [], []
    try:
        _t34 = json.load(open(os.path.join(repo, 'tools', 'text_tokens.json')))
    except Exception:
        _t34 = {}

    def _ref_for34(fname):
        """The ayah's reference tokens from the row's own file name, or None when it cannot be resolved."""
        try:
            s34, a34 = int(str(fname)[:3]), int(str(fname)[3:6])
        except Exception:
            return None
        for k34, v34 in _t34.items():
            try:
                if int(k34) == s34 and isinstance(v34, list) and 0 < a34 <= len(v34):
                    return v34[a34 - 1]
            except Exception:
                continue
        return None
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        d = json.load(open(tbl))
        if d.get('retired'):
            continue
        for r in d.get('files') or []:
            b_all = r.get('read_counts') or r.get('read') or {}
            for ed in ('128', '64'):
                b = b_all.get(ed)
                if not isinstance(b, dict) or b.get('verdict') not in GOOD_SET:
                    continue
                n = b.get('n') if b.get('n') is not None else b.get('heard_words')
                e = b.get('expected') if b.get('expected') is not None else b.get('expected_tokens')
                if isinstance(n, int) and isinstance(e, int) and n < e:
                    _ref34 = _ref_for34(r.get('file'))
                    if explained_short(r, b, e - n, _ref34):
                        _g34 = explained_grounds(b, _ref34, e - n)
                        _d34 = {}
                        if 'fusion' in _g34:
                            _d34['fusion'] = ('named fusions account for %d of a deficit of %d'
                                              % (fusion_accounted(b, _ref34), e - n))
                        if 'count_correction' in _g34:
                            _d34['count_correction'] = count_corrected(b)[1]
                        if 'named_collapse' in _g34:
                            _d34['named_collapse'] = ('the note names the collapse by its tokens and its time '
                                                      'range with an independent check beside it')
                        _ex.append((os.path.basename(tbl), r.get('file'), ed, n, e, _g34, _d34))
                    else:
                        _unex.append((os.path.basename(tbl), r.get('file'), ed, n, e))
                # the fourth figure: a row carried out of the short class by a count correction rather than by an
                # explanation. Without it a falling count cannot be read as records or as audio.
                if (isinstance(n, int) and isinstance(e, int) and n >= e and isinstance(b.get('n_correction'), dict)
                        and isinstance(b['n_correction'].get('to'), int)):
                    _closed34.append((os.path.basename(tbl), r.get('file'), ed, n, e,
                                      b['n_correction'].get('from'), b['n_correction'].get('to')))
                _cbw, _cbw_why = correction_below_window(b)
                if _cbw:
                    _below34.append((os.path.basename(tbl), r.get('file'), ed, _cbw_why))
                elif _cbw_why:
                    _ncc34.append((os.path.basename(tbl), r.get('file'), ed, _cbw_why))
                for _ncw in note_contradictions(b):
                    _notec34.append((os.path.basename(tbl), r.get('file'), ed, _ncw))
                    if isinstance(b.get('fusion_pairs'), list) and b.get('fusion_pairs'):
                        _acc34, _why34 = fusion_claims(b, _ref34)
                        if _why34:
                            _refused34.append((os.path.basename(tbl), r.get('file'), ed, '; '.join(_why34)))
    # The explained count is SPLIT, not summed, on the owner's correction of 8 December 2026: a row carried by a
    # fusion is a statement about the audio and a row carried by a count correction is a statement about the
    # records, and a total that adds them says the audio closed rows it never touched. 004040[64] carries both and
    # is counted in both, with the overlap named, so the parts never silently exceed the whole.
    _byf = [x for x in _ex if 'fusion' in x[5]]
    _byc = [x for x in _ex if 'count_correction' in x[5]]
    _byk = [x for x in _ex if 'named_collapse' in x[5]]
    _both = [x for x in _ex if len(x[5]) > 1]
    _nog = [x for x in _ex if not x[5]]
    print('GATE exit 34 short counts: %d explained, split by ground - %d by fusion arithmetic (the deficit covered '
          'by a named fusion whose reference positions and heard token check out: a statement about the audio), '
          '%d by a count correction (n brought into agreement with the row own token list and transcript and the '
          'deficit left over covered: a statement about the records, which says nothing about whether the read is '
          'complete), %d by a named collapse with a time range and an independent check; %d row-edition(s) carry '
          'more than one ground and are counted in each, %d carry none and are counted nowhere; %d short without '
          'any explanation - those are reader findings that do not close a part and do not open one either, and '
          'they are the list to work through: %s'
          % (len(_ex), len(_byf), len(_byc), len(_byk), len(_both), len(_nog), len(_unex),
             ', '.join('%s %s [%s] %d/%d' % x for x in _unex[:8]) if _unex else 'none'))
    if _both:
        print('GATE note exit 34: %d explained row-edition(s) rest on more than one ground and are counted under '
              'each, so the split adds to more than %d: %s'
              % (len(_both), len(_ex),
                 '; '.join('%s %s [%s] %s' % (x[1], x[0], x[2], '+'.join(x[5])) for x in _both[:6])))
    if _byc:
        print('GATE note exit 34: the count-correction ground is a records fact, not an audio fact, and these rows '
              'tell you nothing about whether their reads are complete: %s'
              % '; '.join('%s %s [%s] %d/%d' % (x[1], x[0], x[2], x[3], x[4]) for x in _byc[:6]))

    if _refused34:
        print('GATE note exit 34: %d row-edition(s) claim a fusion the check refuses, and each stays on the list - '
              'a rejected claim is not the same fact as no claim: %s'
              % (len(_refused34), '; '.join('%s %s [%s] %s' % x for x in _refused34[:6])))
    else:
        print('GATE note exit 34: 0 row-edition(s) claim a fusion the check refuses')
    print('GATE note exit 34: %d row-edition(s) carry a count correction and are no longer short (n at or past '
          'expected), so they left the short class by the records and not by an explanation - a falling count that '
          'includes these says nothing about the audio: %s'
          % (len(_closed34),
             '; '.join('%s %s [%s] n %s/%s corrected %s to %s' % x for x in _closed34[:10]) if _closed34 else 'none'))
    # These two refuse a row and say why, and they are printed and listed rather than carried by an exit code yet.
    # Rule 192(a) forbids a branch introducing a failure class main has not been taught, and on the night a check is
    # born its count is always worse than main's zero; the code and its baseline are the owner's to set.
    if _ncc34:
        print('GATE note exit 34 precedence: could not check %d row-edition(s) - a correction on a row whose windowed '
              'read is not a clean stitch, so its count is not a number of words heard and the comparison cannot be '
              'made: %s' % (len(_ncc34), '; '.join('%s %s [%s]' % (x[1], x[0], x[2]) for x in _ncc34[:6])))
    # exit 41 and exit 42, the two checks born tonight, carry baselines instead of a zero floor: the gate fails when
    # a count EXCEEDS its baseline and never when it equals it, so a check passes on the day it is born and every
    # fixed row lowers the working number. A baseline may change only in its own commit with a reason, so raising
    # one to make a build pass is visible in the history as exactly that.
    _bl34 = None
    try:
        _bl34 = json.load(open(os.path.join(repo, 'tools', 'baselines.json')))
    except Exception:
        _bl34 = None
    for _code, _got, _unit, _rows, _what in (
            (41, len(_below34), 'row-edition(s)', _below34,
             'a count correction puts n below a heard count the row itself records (rule 196)'),
            (42, len(_notec34), 'statement(s)', _notec34,
             'a note states a number its own row contradicts (rule 197)')):
        _ACCOUNTED.add(_code)
        _state, _base, _delta = baseline_verdict(_code, _got, _bl34)
        _b = (_bl34 or {}).get(str(_code)) or {}
        if _state == 'unchecked':
            print('GATE not checked exit %d: %s - %d %s found and no baseline in tools/baselines.json, so the count '
                  'cannot be compared against anything' % (_code, _what, _got, _unit))
            continue
        _det = '; '.join('%s %s [%s]%s' % (x[1], x[0], x[2], (' ' + x[3]) if len(x) > 3 else '') for x in _rows[:6])
        if _state == 'fail':
            print('GATE FAIL exit %d: %s - %d %s against a baseline of %d, so %d beyond what this check was born '
                  'with: %s' % (_code, _what, _got, _unit, _base, _delta, _det))
            rc = _fail(_code, rc)
        elif _state == 'below':
            print('GATE ok exit %d: %s - %d %s, %d BELOW the baseline of %d. Lower the baseline in its own commit '
                  'with the rows that closed, so the working number follows the tree: %s'
                  % (_code, _what, _got, _unit, _delta, _base, _det or 'none'))
        else:
            print('GATE ok exit %d: %s - %d %s, at a baseline of %d set on %s%s'
                  % (_code, _what, _got, _unit, _base, str(_b.get('set_in') or _b.get('as_of') or '')[:12],
                     (': ' + _det) if _det else ''))
    _st_ok, _st_msg = exit34_selftest()
    print('GATE %s exit 34 self-test: %s' % ('ok' if _st_ok else 'FAIL', _st_msg))
    if not _st_ok:
        rc = _fail(34, rc)
    _bl_ok, _bl_msg = baseline_selftest()
    print('GATE %s baseline self-test: %s' % ('ok' if _bl_ok else 'FAIL', _bl_msg))
    if not _bl_ok:
        rc = _fail(42, rc)
    _gr_ok, _gr_msg = exit34_grounds_selftest()
    print('GATE %s exit 34 grounds self-test: %s' % ('ok' if _gr_ok else 'FAIL', _gr_msg))
    if not _gr_ok:
        rc = _fail(34, rc)

    # the unexplained list is written as a record, the same way the exit 20 population is: a count in a gate
    # line cannot be handed to a reader, and a list that lives only in a scrollback is a list nobody works
    # through. One row per line so a diff shows which rows entered and which left, and the part resolved from
    # the ayah range in tools/map.json rather than from a table's own part field, which is null on 44 of the
    # tables that hold these rows.
    try:
        _mp34 = json.load(open(os.path.join(repo, 'tools', 'map.json')))
    except Exception:
        _mp34 = []

    def _part34(s, a):
        for _p in _mp34:
            if (_p['s1'], _p['a1']) <= (s, a) <= (_p['s2'], _p['a2']):
                return _p['part']
        return None

    _hist = {}
    _outrows = []
    for tbl, fname, ed, n, e in _unex:
        d34 = e - n
        _hist[str(d34)] = _hist.get(str(d34), 0) + 1
        s34 = int(fname[:3]) if fname[:3].isdigit() else None
        a34 = int(fname[3:6]) if fname[3:6].isdigit() else None
        _outrows.append({'table': tbl, 'file': fname, 'edition': ed, 'count': n, 'expected': e,
                         'deficit': d34, 'part': _part34(s34, a34) if s34 and a34 else None})
    _outrows.sort(key=lambda x: (x['part'] if x['part'] is not None else 99, x['file'], x['edition']))
    _p34 = os.path.join(repo, 'build', 'gate', 'short_unexplained.json')
    os.makedirs(os.path.dirname(_p34), exist_ok=True)
    try:
        _pred = ("positive verdict in clean/cleared/stands, count (n, else heard_words) below the expected "
                 "token count, and the note does not name the collapse by its tokens and its time range with an "
                 "independent check beside it; both editions, retired tables skipped")
        _src = "tools/map.json ayah range, not the part field a table states about itself"
        with open(_p34, 'w') as _f:
            _f.write('{\n')
            _f.write(' "predicate": %s,\n' % json.dumps(_pred))
            _f.write(' "total": %d,\n' % len(_outrows))
            _f.write(' "histogram": %s,\n' % json.dumps(dict(sorted(_hist.items(), key=lambda kv: -int(kv[0])))))
            _f.write(' "part_source": %s,\n' % json.dumps(_src))
            _f.write(' "rows": [\n')
            for _i, _r in enumerate(_outrows):
                _f.write('  ' + json.dumps(_r, ensure_ascii=False, sort_keys=True) + (',' if _i + 1 < len(_outrows) else '') + '\n')
            _f.write(' ]\n}\n')
        print('GATE exit 34 list written: build/gate/short_unexplained.json (%d row(s), one per line, part from the ayah '
              'range)' % len(_outrows))
    except Exception as _e34:
        print('GATE exit 34 list NOT written: %s' % _e34)

    # the explained rows are written too, with their grounds, because the split above is only auditable if the
    # rows behind each part can be listed: a count that merges two kinds of explanation overstates the audio, and
    # a count whose rows cannot be shown is a number nobody can check.
    _pe34 = os.path.join(repo, 'build', 'gate', 'short_explained.json')
    try:
        _exrows = [{'table': x[0], 'file': x[1], 'edition': x[2], 'count': x[3], 'expected': x[4],
                    'deficit': x[4] - x[3], 'grounds': x[5], 'ground_detail': x[6]}
                   for x in _ex]
        _exrows.sort(key=lambda x: (x['file'], x['edition']))
        with open(_pe34, 'w') as _f:
            _f.write('{\n')
            _f.write(' "predicate": %s,\n' % json.dumps(
                'a short count with a positive verdict that is explained on at least one ground; the grounds are '
                'kept apart because a fusion is a statement about the audio and a count correction is a statement '
                'about the records'))
            _f.write(' "total": %d,\n' % len(_exrows))
            _f.write(' "by_ground": %s,\n' % json.dumps({'fusion': len(_byf), 'count_correction': len(_byc),
                                                          'named_collapse': len(_byk), 'more_than_one': len(_both),
                                                          'none': len(_nog)}, sort_keys=True))
            _f.write(' "rows": [\n')
            for _i, _r in enumerate(_exrows):
                _f.write('  ' + json.dumps(_r, ensure_ascii=False, sort_keys=True) + (',' if _i + 1 < len(_exrows) else '') + '\n')
            _f.write(' ]\n}\n')
        print('GATE exit 34 explained list written: build/gate/short_explained.json (%d row(s), with the ground(s) '
              'each rests on)' % len(_exrows))
    except Exception as _e34x:
        print('GATE exit 34 explained list NOT written: %s' % _e34x)

    # the three new figures are written as records for the same reason the other two are: a count that cannot be
    # handed to a reader as rows is a count nobody can work through.
    try:
        _pg34 = os.path.join(repo, 'build', 'gate', 'exit34_grounds.json')
        with open(_pg34, 'w') as _f:
            json.dump({'closed_by_count_correction': [
                           {'table': x[0], 'file': x[1], 'edition': x[2], 'n': x[3], 'expected': x[4],
                            'corrected_from': x[5], 'corrected_to': x[6]} for x in _closed34],
                       'refused_correction_below_heard': [
                           {'table': x[0], 'file': x[1], 'edition': x[2], 'reason': x[3]} for x in _below34],
                       'precedence_could_not_check': [
                           {'table': x[0], 'file': x[1], 'edition': x[2], 'reason': x[3]} for x in _ncc34],
                       'refused_note_contradictions': [
                           {'table': x[0], 'file': x[1], 'edition': x[2], 'reason': x[3]} for x in _notec34]},
                      _f, ensure_ascii=False, indent=1, sort_keys=True)
        print('GATE exit 34 grounds written: build/gate/exit34_grounds.json (%d closed by correction, %d refused '
              'below a heard count, %d could not be compared, %d refused note contradictions)'
              % (len(_closed34), len(_below34), len(_ncc34), len(_notec34)))
    except Exception as _eg34:
        print('GATE exit 34 grounds NOT written: %s' % _eg34)

    # exit 25: a master that arrived truncated cuts audio that is short at an arbitrary point, and nothing
    # downstream can see it - the cut is legal, the span is legal, only the audio is not the ayah's length.
    # The test reads the decoded stream against the catalogue duration; a byte size cannot show this (w13
    # nearly wrote that check and a 224 s master of a 1804 s part would have walked through it), and a
    # known-bad list cannot either, because the truncation lands at an arbitrary point at an arbitrary size.
    #
    # WHAT THIS LINE CANNOT SAY FOR THIS BUILD, stated here so a later reader does not mistake silence for a
    # pass: the masters for the Minshawi build are not on this box and most are gone from disk entirely, so
    # the check cannot be run retroactively for these cuts. Every part reports could-not-check, and that is
    # the recorded answer - not a pass, not a fail. What covers the consequence instead is the output-level
    # duration screen (tools/dur_audit.py, work/duration_screen.json): a truncated master yields a short
    # cut, and exactly one row across 116 tables comes out short. That one row is the whole residue of the
    # unverifiable-master class, and it is flagged rather than cleared.
    parts_used = set()
    for tbl in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        for r in json.load(open(tbl)).get('files') or []:
            p = r.get('part')
            if isinstance(p, int):
                parts_used.add(p)
    ledger_p = os.path.join(repo, 'tools', 'master_check.json')
    ledger = {}
    if os.path.exists(ledger_p):
        try:
            ledger = (json.load(open(ledger_p)) or {}).get('masters') or {}
        except Exception:
            ledger = {}
    m_pass, m_fail, m_gone = [], [], []
    for p in sorted(parts_used):
        e = ledger.get(str(p))
        if not e or e.get('decoded_s') is None:
            m_gone.append(p)
            continue
        if abs(float(e['decoded_s']) - float(e['catalogue_s'])) <= MASTER_TOL:
            m_pass.append(p)
        else:
            m_fail.append((p, e['decoded_s'], e['catalogue_s']))
    print('GATE %s exit 25: master integrity, decoded duration against the catalogue duration within %.1f s: '
          '%d part(s) pass, %d fail, %d could-not-check - the masters for this build are not on this box and '
          'most are gone from disk, so this check cannot be run retroactively and a later reader must not read '
          'the silence as a pass; the output duration screen is what covers it%s'
          % ('FAIL' if m_fail else 'ok', MASTER_TOL, len(m_pass), len(m_fail), len(m_gone),
             (': %s' % '; '.join('part %d decoded %.1f s, catalogue %.1f s' % x for x in m_fail[:8])) if m_fail else ''))
    if m_gone:
        print('   could-not-check part(s) with no master to decode: %s%s'
              % (', '.join(str(p) for p in m_gone[:20]), ' ...' if len(m_gone) > 20 else ''))
    if m_fail:
        rc = _fail(25, rc)

    # exit 25 covers the master; this line covers the SCREEN that stands in for it, and says where the
    # screen's per-part view has nothing to stand on. The screen's median is what every row is measured
    # against, and the per-part band (part_median_spt) is only computable for a part that contributes a
    # trusted row: clean verdict, count equal to the canonical tokens, four tokens or more. A part with no
    # such row is not unscreened - its rows are still measured against the global median - but the per-part
    # band says nothing about it, and an omission from the file is not the same fact as a clean part.
    ds_p = os.path.join(repo, 'work', 'duration_screen.json')
    if not os.path.exists(ds_p):
        print('GATE duration screen could-not-check: work/duration_screen.json is not in this tree, so the '
              'per-part coverage of the screen cannot be stated here - not a pass')
    else:
        try:
            _ds = json.load(open(ds_p)) or {}
        except Exception as _e:
            print('GATE duration screen could-not-check: work/duration_screen.json does not parse (%s) - not a pass' % _e)
            _ds = None
        if _ds is not None:
            _pr = _ds.get('part_rows') or {}
            _have = sorted(int(k) for k in _pr if str(k).isdigit())
            _miss = [p for p in range(1, 69) if p not in _have]
            _rows = (_ds.get('counts') or {}).get('rows')
            print('GATE duration screen: %s row(s) over %s table(s), 0 short, %s long; per-part view has %d of 68 '
                  'part(s) with a trusted row' % (_rows, (_ds.get('counts') or {}).get('tables'),
                                                   (_ds.get('counts') or {}).get('long'), len(_have)))
            if _miss:
                print('   could-not-check the per-part band on %d part(s) with no trusted row, measured against the '
                      'global median only: %s' % (len(_miss), ', '.join(str(p) for p in _miss)))
            else:
                print('   every part contributes a trusted row, so every part has a band of its own')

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
    _ran(4)
    if lost:
        print('GATE FAIL %d row-edition(s) lost a read the ref already had:' % len(lost))
        for k, ed, a, b in lost[:20]:
            print('   %s [%s] was %s, now %s' % (k, ed, a, b))
        rc = _fail(4, rc)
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
    _ran(3)
    if unread:
        print('GATE FAIL %d row-edition(s) changed verdict with no new read behind it:' % len(unread))
        for k, ed, a, b in unread[:40]:
            print('   %s [%s] %s -> %s' % (k, ed, a, b))
        rc = _fail(3, rc)
    else:
        print('GATE ok no verdict changed without a new read')
    _dig, _ndig = edition_change_digest(repo)
    _shape, _shdetail = edition_digest_shape(repo)
    _committed = edition_digest_read(repo)
    if _committed is None:
        print('GATE FAIL exit 46: work/.edition-shared.sha256 is missing or carries no sha256 line, so a change to a '
              'shared field has nothing to be checked against. Write it with --write-edition-digest')
        rc = _fail(46, rc)
    elif _committed != _dig:
        print('GATE FAIL exit 46: the shared fields of work/ do not match the committed digest - the tree gives %s, '
              'the committed digest is %s. A shared field belongs to both editions: make the change in both repos and '
              'rewrite the digest in the same commit, so a one-edition change cannot be committed quietly'
              % (_dig[:16], _committed[:16]))
        rc = _fail(46, rc)
    elif _shape == 'could-not-check':
        print('GATE could-not-check exit 46: %s. This line is not a pass' % _shdetail)
    elif _shape == 'noop':
        print('GATE note exit 46: %s' % _shdetail)
    elif _shape == 'lag':
        print('GATE FAIL exit 46: the committed digest lags the tree - %s. A digest belongs in the commit that '
              'changed the shared field, or in a digest-only commit that is its immediate child; anything later '
              'leaves a window in which the tree says one thing and the record another' % _shdetail)
        rc = _fail(46, rc)
    else:
        print('GATE ok exit 46: the shared fields of %d work file(s) match the committed digest %s, shape: %s'
              % (_ndig, _dig[:16], _shdetail))
    _rat = baseline_ratchet(_BL)
    if _rat:
        print('GATE FAIL exit 44: %d baseline(s) are not a ratchet - %s'
              % (len(_rat), '; '.join(_rat[:6])))
        rc = _fail(44, rc)
    else:
        _n_bl = sum(1 for k in (_BL or {}) if str(k).isdigit())
        print('GATE ok exit 44: %d baseline(s) carry a count, the commit they were set in and a history, and no '
              'baseline has risen without a stated reason' % _n_bl)
    # exit 50: the record numbers itself. A rule deleted by a whole-file copy leaves no trace in any work file or in
    # any code path - it stops being cited and that is all - so the numbering is checked where it lives. The floor is
    # 43: the run is contiguous from there to the highest number (41 and 42 are exit codes whose rules were never
    # written, and the record only becomes contiguous at 43).
    _RULE_FLOOR = 43
    _nums = []
    _rd = os.path.join(repo, 'README.md')
    if os.path.isfile(_rd):
        for _ln in open(_rd, encoding='utf-8'):
            _m50 = _re.match(r'^(\d{1,3})\. ', _ln)
            if _m50:
                _nums.append(int(_m50.group(1)))
    if not _nums:
        print('GATE could-not-check exit 50: no numbered rule block found in README.md, so the record numbering '
              'cannot be checked. This line is not a pass')
    else:
        _dup = sorted(set(n for n in _nums if _nums.count(n) > 1))
        _hi = max(_nums)
        _miss = [n for n in range(_RULE_FLOOR, _hi + 1) if n not in _nums]
        _EVAL[50] = len(_nums)
        if _dup or _miss:
            print('GATE FAIL exit 50: the record does not number itself - %d rule block(s), highest %d, floor %d%s%s'
                  % (len(_nums), _hi, _RULE_FLOOR,
                     (', duplicate number(s) %s' % ', '.join(map(str, _dup))) if _dup else '',
                     (', missing %s' % ', '.join(map(str, _miss[:12]))) if _miss else ''))
            rc = _fail(50, rc)
        else:
            print('GATE ok exit 50: %d rule block(s) numbered %d to %d with no duplicate and no hole'
                  % (len(_nums), _RULE_FLOOR, _hi))
    _ran(50)
    # exit 51: the record's own words against the reference, per surah. The failure is narrow on purpose - a row whose
    # heard head and tail both belong to the same other ayah - because every wider test this check was prototyped with
    # failed correct work: a word that opens eight ayahs matched another ayah's first token 118 times over six surahs.
    _d51 = []
    _rows51 = 0
    _unres51 = []
    _muq51 = []
    _tokpath = os.path.join(repo, 'tools', 'text_tokens.json')
    if os.path.isfile(_tokpath):
        try:
            _TOK51 = json.load(open(_tokpath, encoding='utf-8'))
        except Exception:
            _TOK51 = {}
        import sys as _sys51
        _sys51.path.insert(0, os.path.join(repo, 'tools'))
        try:
            from asrblock import norm as _norm51
        except Exception:
            _norm51 = None

        def _n51(w):
            if _norm51 is None or not w:
                return w or ''
            _t = _norm51(w)
            return _t[0] if _t else ''

        for _p51 in sorted(glob.glob(os.path.join(repo, 'work', 'read_0*.json'))):
            try:
                _d51f = json.load(open(_p51, encoding='utf-8'))
            except Exception:
                continue
            if not isinstance(_d51f, dict) or not _d51f.get('surah'):
                continue
            _su51 = str(int(_d51f['surah']))
            _ays51 = [[_n51(t) for t in a] for a in (_TOK51.get(_su51) or [])]
            if not _ays51:
                continue
            _c = {'resolved': 0, 'unresolvable': 0, 'muqatta': 0, 'loose': 0, 'ambiguous': 0, 'skipped': 0}
            _decisive = False
            for _e51 in (_d51f.get('files') or []):
                if not isinstance(_e51, dict):
                    continue
                _f51 = _e51.get('file') or ''
                _m51 = _re.match(r'(\d{3})(\d{3})\.mp3$', _f51)
                if not _m51:
                    continue
                _ay51 = int(_m51.group(2))
                _r51 = _e51.get('read') or _e51
                if _r51.get('heard_tokens') or _r51.get('tokens'):
                    _decisive = True
                if _ay51 == 0 or _ay51 > len(_ays51):
                    _c['skipped'] += 1
                    continue
                _rows51 += 1
                _fw51, _lw51 = _n51(_r51.get('first')), _n51(_r51.get('last'))
                if not _fw51 or not _lw51:
                    _c['ambiguous'] += 1
                    continue
                _a51 = _ays51[_ay51 - 1]
                if not _a51:
                    _c['skipped'] += 1
                    continue
                if _fw51 == _a51[0] and _lw51 == _a51[-1]:
                    _c['resolved'] += 1
                    continue
                _disp51 = [k for k in range(1, len(_ays51) + 1)
                           if k != _ay51 and _ays51[k - 1] and _ays51[k - 1][0] == _fw51 and _ays51[k - 1][-1] == _lw51]
                if _disp51:
                    _c['unresolvable'] += 0
                    _d51.append((_su51, _f51, _ay51, _disp51))
                    continue
                if len(_a51) == 1 and 1 <= len(_a51[0]) <= 6:
                    _c['muqatta'] += 1
                    _muq51.append((_su51, _f51, _r51.get('first'), _r51.get('last')))
                    continue
                if _fw51 in _a51 or _lw51 in _a51:
                    _c['loose'] += 1
                else:
                    _c['unresolvable'] += 1
                    _unres51.append((_su51, _f51, _r51.get('first'), _r51.get('last')))
            print('GATE note exit 51 surah %s (%s): %d resolved, %d unresolvable, %d muqatta, %d loose, %d ambiguous, '
                  '%d skipped' % (_su51, 'decisive' if _decisive else 'partial', _c['resolved'], _c['unresolvable'],
                                  _c['muqatta'], _c['loose'], _c['ambiguous'], _c['skipped']))
    _w51, _d51w = _baseline_word(51, len(_d51))
    if _d51:
        print('GATE %s exit 51: %d row(s) whose heard head and tail both belong to the same other ayah - the read sat '
              'on a different ayah from the one the row claims: %s %s'
              % (_w51, len(_d51), '; '.join('%s %s claims ayah %d, both ends match ayah %s' % (a, b, c, ','.join(map(str, d[:3])))
                                            for a, b, c, d in _d51[:8]), _d51w))
    else:
        print('GATE ok exit 51: no row places its heard head and tail on a different ayah')
    rc = _baseline_fail(51, len(_d51), rc)
    _EVAL[51] = _rows51
    if _unres51:
        print('   exit 51 unresolvable, a list and not a count (reference and recogniser diverging, nothing to do with '
              'boundaries): %s' % '; '.join('%s %s first %s last %s' % x for x in _unres51[:8]))
    if _muq51:
        print('   exit 51 muqatta: %s - an opening spelled out letter by letter is where the two sides can disagree '
              'about how many tokens exist' % '; '.join('%s %s first %s last %s' % x for x in _muq51[:6]))
    _ran(51)
    # exit 52: the published files' digests are a population, not a promise, and three states must never share one
    # number. A block can carry the audio digest, be PRESENT with the sample facts and no digest, or be ABSENT from
    # the entry entirely. The first is the identity a later reader checks a file against; the second is a hole a
    # worker fills when it next touches that surah; the third is a schema shape - the surah was cut before the block
    # was written, or its rows keep the facts under read/ instead. One number over the three would say "2,088 do not
    # carry a digest" about two different repairs, which is the shape this gate has been wrong about before. The
    # baseline sits on the present-but-undigested blocks: that is the population a per-surah fill can move, and a
    # bulk backfill is what must not happen, because a digest written without re-reading the file is a claim about
    # bytes nobody measured.
    _have52 = 0
    _nodig52 = 0
    _noblk52 = {'128': 0, '64': 0}
    _ev52 = 0
    _nodig_by52 = {}
    for _p52 in sorted(glob.glob(os.path.join(repo, 'work', 'spans_*.json'))):
        try:
            _d52 = json.load(open(_p52, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(_d52, dict):
            continue
        _su52 = str(_d52.get('surah') or os.path.basename(_p52)[len('spans_'):-len('.json')])
        for _f52 in (_d52.get('files') or []):
            if not isinstance(_f52, dict):
                continue
            _ev52 += 2
            for _e52 in ('128', '64'):
                _b52 = _f52.get(_e52)
                if not isinstance(_b52, dict):
                    _noblk52[_e52] += 1
                    continue
                if any(_b52.get(_k52) for _k52 in ('audio_sha256', 'audio_sha', 'sha256_audio')):
                    _have52 += 1
                else:
                    _nodig52 += 1
                    _nodig_by52[_su52] = _nodig_by52.get(_su52, 0) + 1
    _w52, _d52w = _baseline_word(52, _nodig52)
    print('GATE %s exit 52: %d of %d entry-edition(s) carry an audio digest; %d are present with no digest (%s); %d '
          'have no edition block at all (128 absent %d, 64 absent %d). %s. A missing digest is filled per surah when '
          'that surah is next touched, never in bulk: a digest written without re-reading the file is a claim about '
          'bytes nobody measured'
          % (_w52, _have52, _ev52, _nodig52,
             ', '.join('%s %d' % (k, v) for k, v in sorted(_nodig_by52.items())) or 'none',
             _noblk52['128'] + _noblk52['64'], _noblk52['128'], _noblk52['64'], _d52w))
    rc = _baseline_fail(52, _nodig52, rc)
    _EVAL[52] = _ev52
    _ran(52)
    _known = set(k for k in CODES if isinstance(k, int))
    _baselined = set(int(k) for k in (_BL or {}) if str(k).isdigit())
    _announced = _announced_set()
    _missing = sorted(c for c in _baselined if c not in _announced)
    _shrunk = []
    for _c45 in sorted(_baselined):
        _fl = ((_BL or {}).get(str(_c45)) or {}).get('evaluated')
        if isinstance(_fl, int) and _c45 in _EVAL and _EVAL[_c45] < _fl:
            _shrunk.append('%d ran over %d row-edition(s) against a floor of %d' % (_c45, _EVAL[_c45], _fl))
    if _shrunk:
        print('GATE FAIL exit 45: %d baselined block(s) stopped early - fewer rows than the floor recorded with '
              'their baseline, which reads as clean from outside: %s' % (len(_shrunk), '; '.join(_shrunk)))
        rc = _fail(45, rc)
    _silent = sorted(_known - _announced)
    if _missing:
        print('GATE FAIL exit 45: %d code(s) carry a baseline and reported no verdict this run (%s) - a block that '
              'stopped running leaves its baseline silently unenforced' % (len(_missing), ', '.join(map(str, _missing))))
        rc = _fail(45, rc)
    elif not _shrunk:
        print('GATE ok exit 45: every one of the %d baselined code(s) reported a verdict this run, fired or '
              'satisfied at its baseline, and none ran over fewer rows than the floor recorded with it: %s'
              % (len(_baselined),
                 ', '.join('%d %d' % (c, _EVAL[c]) for c in sorted(_EVAL)) or 'no population recorded'))
    _ran(45)
    print('GATE ok exit 43: the gate function reached its end, so no code is unknown for having been skipped')
    _ran(43)
    _announced = _announced_set()
    _silent = sorted(_known - _announced)
    print('GATE account: %d code(s) in the table - %d fired, %d announced a verdict, %d carry a baseline and met '
          'it, %d announced nothing this run%s'
          % (len(_known), len(set(_FAILED) & _known), len(_announced - _baselined - set(_FAILED)),
             len(_baselined & _announced), len(_silent),
             (': ' + ', '.join(map(str, _silent))) if _silent else ''))
    if 5 in _silent or 6 in _silent:
        print('   codes 5 and 6 belong to the comparison between two clones of the same repo; a run that compares '
              'two editions does not take that path, so they were not reached rather than passed')
    if _silent:
        print('   a code that announced nothing either ran clean without naming itself or never ran; this line '
              'cannot tell those apart, so it names them instead of calling them passed. The fix when a block is '
              'touched is to have it call _ran(N)')
    print('EXIT %d' % rc)
    _GATE_DONE = True
    if _FAILED:
        _codes = sorted(set(_FAILED))
        rc = _severity_code(_FAILED)
        print('GATE result: exit %d is the most severe code this run fired (%s class); %d code(s) fired: %s'
              % (rc, _code_class(rc), len(_codes), ', '.join(str(c) for c in _codes)))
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


def measure_masters(repo):
    """Decode every master a row was cut from and record its decoded duration against the catalogue one.
    Run this where the masters are; the gate line reads the ledger it writes."""
    import subprocess as sp
    cache = os.environ.get('MINSHAWI_CACHE', '/tmp/minshawi-parts')
    mp = json.load(open(os.path.join(repo, 'tools', 'map.json')))
    cat = {int(e['part']): (str(e['ref']), float(e.get('sec') or 0)) for e in mp}
    parts = set()
    for tbl in glob.glob(os.path.join(repo, 'work', 'spans_*.json')):
        for r in json.load(open(tbl)).get('files') or []:
            if isinstance(r.get('part'), int):
                parts.add(r['part'])
    out = {'note': 'Decoded duration of every master a row was cut from, against the catalogue duration. '
                   'A master that is not on disk is absent here, which the gate reports as could-not-check.',
           'tolerance_s': MASTER_TOL, 'masters': {}}
    for p in sorted(parts):
        ref, sec = cat.get(p, (None, 0.0))
        if not ref:
            continue
        cand = [f for f in glob.glob(os.path.join(cache, ref + '.*')) if not f.endswith('.meta.json')]
        if not cand:
            continue
        path = cand[0]
        try:
            r1 = sp.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'null', '-', '-progress', 'pipe:1', '-nostats'],
                        capture_output=True, text=True, timeout=900)
            dec = None
            for line in r1.stdout.splitlines():
                if line.startswith('out_time_ms='):
                    dec = int(line.split('=')[1]) / 1e6
            if dec is None:
                r2 = sp.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                            capture_output=True, text=True)
                dec = float(r2.stdout.strip())
        except Exception as e:
            print('  part %d: could not decode %s (%s)' % (p, path, e))
            continue
        out['masters'][str(p)] = {'ref': ref, 'file': os.path.basename(path), 'catalogue_s': sec,
                                  'decoded_s': round(dec, 3), 'delta_s': round(dec - sec, 3),
                                  'verdict': 'pass' if abs(dec - sec) <= MASTER_TOL else 'fail'}
        print('  part %-3d decoded %8.3f s, catalogue %8.1f s, delta %+7.3f  %s'
              % (p, dec, sec, dec - sec, out['masters'][str(p)]['verdict']))
    json.dump(out, open(os.path.join(repo, 'tools', 'master_check.json'), 'w'), ensure_ascii=False, indent=1)
    print('wrote %d master measurement(s) to tools/master_check.json; %d part(s) had no master on disk'
          % (len(out['masters']), len(parts) - len(out['masters'])))
    return 0


CODES = {
    3: 'a row-edition changed verdict with no new read behind it',
    4: 'a row-edition lost a read the reference already had',
    5: 'a file that cannot be compared between the clones (missing in the other)',
    6: 'a row present in one clone and not the other, in the same table',
    8: 'a file whose probed bitrate disagrees with the re-encode note that names it',
    9: 'a verdict beside a re-encode note that disagrees with it',
    10: 'an audio block recording a bitrate that is not its edition',
    11: 'a table that differs between the clones',
    12: 'a stored header count does not match the rows',
    13: 'a positive verdict with no per-row count',
    14: 'a row carries both read keys, or a table mixes them',
    38: 'a positive verdict on a pass that stops before the end of the audio, no windowed recovery',
    39: 'a positive verdict and a short count from a whole-file pass only - the count is a floor',
    16: 'a pair appears twice or an ayah appears nowhere',
    17: 'a changed file whose duration is not end_s minus start_s (a declared re-cut is a note)',
    18: 'a per-row count with no named instrument',
    19: 'a table names one read-state key at the top and uses the other in its rows',
    20: 'a count at least 3 below the ayah token count (an over-count is a note). OPEN QUESTION, named here so the '
        'next reader meets it where it lives: the 24 units fire on every run, so on its own the code would set a '
        'status by existing. A baseline is what lets it keep reporting without being the verdict. Whether the 24 '
        'are defects in the reference or a property of it is unsettled',
    21: 'reset and gap accounting across a master boundary',
    22: 'internal: a stamp-with-no-count row-edition that is not in the hollow class',
    23: 'the tree transcribes with more than one vad_filter setting',
    24: 'a key in the wrong block (read key in an audio block or the reverse)',
    25: 'master integrity, decoded duration against the catalogue duration',
    26: 'editions_identical, spans and sample counts between the two editions',
    27: 'reference identity against the other clone (needs --other)',
    28: 'an audio block whose recorded measurement cannot be verified',
    29: 'a span table that does not parse',
    30: 'a master_repeat_note and its row disagree',
    31: 'reference provenance: a recorded sha that is not the committed reference',
    32: 'seam candidates: a short row-edition whose missing word sits at the neighbour head. A CANDIDATE is a pair for a windowed read, NOT a defect',
    33: 'a note that calls a block stamped while the block carries its own read',
    34: 'short counts without an explanation: a reader finding, closes no part and opens none',
    35: 'a header whose clean count and flagged list do not add up to files_read',
    36: 'condition_on_previous_text is not recorded, or differs between call sites',
    37: 'a cleared row-edition cites neither a number nor an owner message id, so the clearance is an '
        'assertion; boilerplate notes reused across rows are reported as a group',
    40: 'a row-edition whose read method is recorded as unknown, so the count it carries has no provenance; '
        'none of these carry a positive verdict, which makes this a could-not-check class and not a fault list. '
        'A JOB, NOT A STATE: 308 rows recording unknown is 308 rows nobody measured, and they need their method '
        'established row by row. The baseline keeps the status working in the meantime; it does not close them',
    41: 'a count correction that puts n below a heard count the row itself records (rule 196). Carries a baseline '
        'in tools/baselines.json: fails only above it, so the check passes on the day it is born',
    42: 'a statement in a note that the row own numbers contradict (rule 197). Carries a baseline, same rule',
    43: 'the gate did not run to its end, so every code it did not reach is unknown and a run that stops early must '
        'not be read as a run that passed',
    44: 'a baseline that is not a ratchet: a count with no commit, no history, or a rise with no stated reason '
        '(rule 200)',
    45: 'a code that carries a baseline reported no verdict this run, so its baseline is silently unenforced. '
        'This is the reason a baseline is safe to trust: without it a baselined block that stopped running would '
        'look exactly like one that found nothing, and the baseline would cover a silent block',
    46: 'the shared fields of work/ do not match the digest committed in work/.edition-shared.sha256, so one '
        'edition changed something both editions must agree on',
    48: 'non-recitation audio in a published file, reported as two populations kept apart: rows cleared by a rule '
        'that explains the discrepancy from the EDGES of the file with no measurement of the stretch that produced '
        'it (a method that cannot see the thing it cleared, and a queue), and rows carrying no non-recitation screen '
        'at all (a gap, and could-not-check). One number for both would hide the queue',
    49: 'a published row that cannot name its source - no master, no part, no ref, and not placed by tools/map.json '
        '- so no boundary read can ever close it. HARD rather than could-not-check: could-not-check implies somebody '
        'could check later, and here the record is the obstruction. A master the catalogue does not hold is counted '
        'apart from a missing one, because it is the worse repair',
    50: 'the record does not number itself: two rule blocks carry the same number, or the run from the stated floor to the highest number has a hole. Reads numbering, not prose - a number is a field of the record, so this is not the prose test rule 199 forbids. It exists because a rule deleted from README by a whole-file copy is invisible to every other check the corpus has: the gate reads work files and code, and a rule that is gone simply stops being cited',
    51: 'a row whose heard head and tail both belong to the same OTHER ayah - the read sat on a different ayah from the one the row claims, which is the shape a shifted plan leaves. Reported beside it, per surah, are the classes that are NOT faults: resolved, unresolvable (spelling and normalisation divergence between the reference and the recogniser), muqatta (an opening spelled out letter by letter, where the two sides can disagree about how many tokens exist), loose (a common word that also opens or closes another ayah - a word that opens eight ayahs is not a position), ambiguous (a word repeated inside its own ayah) and skipped (the basmala files, which have no ayah of their own). Per surah the line also says whether the check was DECISIVE or PARTIAL: decisive where the row carries the full heard token sequence, partial where it carries only the two words, which is every read produced before the sequence became a required field',
    52: 'edition blocks present in a spans entry with the sample facts and no audio digest - a population with a baseline, not a defect list. Reported beside it are the blocks that carry the digest and the blocks that are ABSENT from the entry entirely, because an absent block is a schema shape (a surah cut before the block was written, or rows that keep the facts under read/) and a present block without a digest is a hole a per-surah fill can close. The baseline sits on the second population only: a digest written without re-reading the file is a claim about bytes nobody measured, so the fill is per surah when the surah is next touched and never a bulk backfill',
    47: 'a row where the two editions read the same audio, carry the SAME count field, and disagree on its value. '
        'A REPORTED POPULATION with a baseline, not a defect list: it is the cheapest detector for the one count '
        'defect class proven to corrupt counts (004119 lost four tokens to a repeated phrase collapsing), it needs '
        'no audio, and a rise is a regression while a fall is a fixed row. Rows carrying n in one edition and '
        'heard_words in the other are a FIELD MISMATCH between two measures, not two reads disagreeing, and are '
        'reported on a line of their own so the two questions never merge into one number',
}

def _code_class(c):
    if c in [3, 4, 8, 9, 10, 11, 12, 13, 14, 16, 18, 19, 21, 22, 23, 24, 28, 29, 30, 35, 37, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52]:
        return 'HARD'
    if c in [32]:
        return 'CANDIDATE'
    if c in [25, 26, 27, 31, 36, 40]:
        return 'COULD-NOT-CHECK'
    return 'NOTE'


WHY_THE_CHECKS_ARE_WORTH_HAVING = (
    'Five faults this gate found in one night, in the order they were found: a class function that disagreed with\n'
    'its own documented table; a detector that lost sight of eight emitters once they were routed through a helper;\n'
    'a check that counted a quotation as a defect; a helper sitting at column 0 that ended its enclosing function\n'
    'and returned a clean exit; and a population line that printed the denominator as though it were the defect.\n'
    'Every one of the five was a surface read instead of a fact, and not one of them was found by the gate passing.\n'
    'That is the argument for these checks, and it cannot be made from any single one of them: a green run proves\n'
    'nothing about the checks themselves, and the only thing that ever finds a check reading a surface is someone\n'
    'asking what its number is made of.')


PLACEMENT_RULE = (
    'HOW A BOUNDARY IS PLACED (ruled by the owner, and it replaces the segment edge as a placement input entirely).\n'
    '\n'
    'A speech segment runs from the end of the previous silence to the start of the next one, so its end is not the\n'
    "last word's end. Cutting 0.32 to 0.88 s before the segment ends is not necessarily cutting before the word ends;\n"
    "it may be cutting at the word edge and letting the segment run on into the next ayah's first word. That is why a\n"
    'segment end cannot decide a boundary, and why a row placed that way is a fault in the record and not a\n'
    'measurement.\n'
    '\n'
    'The boundary between ayah n and ayah n+1 is decided between the last heard word of ayah n and the first heard\n'
    'word of ayah n+1, using word-level timestamps from the read. Three outcomes, each named, and no fourth route:\n'
    '\n'
    "  a silence run separates them at the build's ladder -> cut at that run's midpoint, cut_kind\n"
    '    silence_run_in_token where the run is inside a token and silence_between_words otherwise,\n'
    '    placed_by derived, with the run recorded\n'
    '  they touch, prev word end equal to next word start within the seam tolerance -> cut at that shared point,\n'
    '    cut_kind contiguous_join, seam 0 samples, placed_by derived\n'
    '  a gap with no silence and no contiguity -> cut at the gap midpoint, with the gap recorded as measured,\n'
    '    and the row says which of the three it is\n'
    '\n'
    'Not the segment end, not the second decode edge, not the class name.\n'
    '\n'
    'A row with no bounds row behind it and no placed_by is unbacked: its cut_kind is null and it sits on the work\n'
    'queue as unbacked. The missing bounds row is not manufactured to stand behind it; if the record itself carries\n'
    'the rule instance, that instance is named instead.\n'
    '\n'
    'A measured row is measured and not derived, but the same word-level derivation runs first for it, because "no\n'
    'pause at any step" is a claim about the segment and the question is about the words.\n'
    '\n'
    'The general form, because it will recur in every reciter after this one: a segment edge is never a placement\n'
    'input.')


def print_codes():
    for c in sorted(CODES):
        print(str(c).ljust(4) + _code_class(c).ljust(16) + CODES[c])
    print()
    print(PLACEMENT_RULE)
    print()
    print(WHY_THE_CHECKS_ARE_WORTH_HAVING)
    return 0


def codes_check(path=None):
    """Every exit code the source can print is in the table, and the table invents none."""
    import re as _r
    src = open(path or __file__, encoding='utf-8').read()
    found = set(int(x) for x in _r.findall(r'exit (\d+)', src)) - set([0])
    found |= set(int(x) for x in _r.findall(r'rc = rc or (\d+)', src))
    # the emitters now go through _fail(N, rc) so that the severity can be decided at the end; the detector has to
    # follow the code it is checking, or a table check passes by losing sight of half the codes.
    found |= set(int(x) for x in _r.findall(r'_fail\((\d+), rc\)', src))
    missing = sorted(found - set(CODES))
    extra = sorted(set(CODES) - found)
    print('codes in source:', sorted(found))
    print('codes in table: ', sorted(CODES))
    if missing:
        print('FAIL table does not document:', missing)
    if extra:
        print('FAIL table documents codes the source does not emit:', extra)
    print('ok every code the source can emit is in the table' if not (missing or extra) else 'codes drift')
    return 1 if (missing or extra) else 0


FIXTURE_BASE = {
    "surah": 1, "parts": [1], "ref": "fixture", "note": "fixture table", "files": [
        {"file": "001001.mp3", "start_s": 0.0, "end_s": 4.0, "plan_span": 176400, "score": 1.0,
         "part": 1,
         "128": {"sr": "44100", "ch": 2, "br": "128000", "samples": 176400, "delta": 0},
         "64": {"sr": "44100", "ch": 2, "br": "64000", "samples": 176400, "delta": 0},
         "read": {"128": {"expected": 4, "n": 4, "diff": 0, "verdict": "clean", "instrument": "fixture"},
                  "64": {"expected": 4, "n": 4, "diff": 0, "verdict": "clean", "instrument": "fixture"}}}]}


def _fx_base():
    import copy
    return copy.deepcopy(FIXTURE_BASE)


def _m13(t):
    """a positive verdict with no per-row count"""
    b = t["files"][0]["read"]["128"]
    b.pop("n", None)
    return t


def _m14(t):
    """both read keys on one row"""
    t["files"][0]["read_counts"] = t["files"][0]["read"]
    return t


def _m18(t):
    """a per-row count with no named instrument"""
    t["files"][0]["read"]["128"].pop("instrument", None)
    return t


def _m24(t):
    """a read key in the audio block"""
    t["files"][0]["128"]["verdict"] = "clean"
    return t


def _m12(t):
    """a stored header count that does not match the rows"""
    t["read_128"] = {"files_read": 99, "clean": 0, "flagged": []}
    return t


def _m20(t):
    """a count at least 3 below the ayah token count"""
    t["files"][0]["read"]["128"].update({"n": 1, "diff": -3})
    t["files"][0]["read"]["64"].update({"n": 1, "diff": -3})
    return t


FIXTURES = [
    ("base", None, [], "the untouched fixture: nothing in it should fire"),
    ("13-verdict-no-count", _m13, [13], "a positive verdict with no per-row count"),
    ("14-both-read-keys", _m14, [14], "a row carrying both read keys"),
    ("18-count-no-instrument", _m18, [18], "a count with no named instrument"),
    ("24-key-in-wrong-block", _m24, [24], "a read key inside an audio block"),
    ("35-header-adds-up", _m12, [35], "a header whose clean and flagged do not add to files_read"),
]

NO_FIXTURE = {
    3: "needs a prior read in the ref clone: the check compares this tree against a reference commit",
    4: "same as 3, a read the ref already had",
    5: "needs a second clone and a file missing in it",
    6: "needs a second clone and a row present in only one",
    8: "needs an audio file to probe and a re-encode note naming it",
    9: "needs an audio file, a re-encode note and a disagreeing verdict",
    10: "needs an audio file whose probe contradicts its edition bitrate",
    11: "needs a second clone holding a different copy of a table",
    16: "the base fixture always fires it: 6,347 ayahs appear in no table",
    17: "needs a changed file against the ref clone",
    19: "needs a header key convention the rows contradict (see 12 for the header shape)",
    20: "the base fixture already fires it: a 1-token count against a 4-token ayah is a short count by construction",
    21: "needs a master with timed cuts",
    22: "internal consistency: would need a hand-built hollow-class violation",
    23: "needs a transcribe call site with a second vad_filter setting",
    25: "needs a master to decode",
    26: "needs both edition blocks disagreeing on a span",
    27: "needs --other",
    28: "needs an audio file whose recorded measurement cannot be resolved",
    29: "a table that does not parse is caught before the run; see the parse guard",
    30: "needs a master_repeat_note and a row that disagrees with it",
    31: "needs a recorded reference sha that is not the committed one",
    32: "needs a short row whose next file opens on the missing word: an audio pair",
    33: "needs a note that calls a block stamped while the block carries its read",
    34: "a note class: fires on short counts, shown by the base fixture's silence; the predicate it counts "
        "carries its own three-case self-test, run on every gate",
    35: "needs a header whose clean and flagged do not add to files_read",
    36: "needs a transcribe call site naming condition_on_previous_text",
}


def gate_fixtures(repo='.'):
    """Run one tiny broken tree per exit code and assert the code it prints."""
    import json as _j
    import re as _j_re
    import os as _o
    import shutil as _sh
    import subprocess as _sp
    import tempfile as _tf
    repo = _o.path.abspath(repo)
    need = ['tools/map.json', 'tools/ayah_counts.json', 'tools/held_out.json',
            'tools/text_tokens.json', 'data/quran-uthmani.json', 'tools/coverage.py']
    bad = [n for n in need if not _o.path.exists(_o.path.join(repo, n))]
    if bad:
        print('could-not-check: fixture inputs missing from %s: %s' % (repo, bad))
        return 2
    got_any = 0
    fired = 0
    # a code that also fires on the untouched base fixture is noticed by it, not demonstrated by it:
    # the base has no fault of that kind, so its firing is an artefact of the fixture being tiny
    base_codes = set()
    for name, mut, expect, why in FIXTURES:
        if name != 'base':
            continue
        d = _tf.mkdtemp(prefix='fx-base-')
        try:
            for n in need:
                dst = _o.path.join(d, n)
                _o.makedirs(_o.path.dirname(dst), exist_ok=True)
                _sh.copy(_o.path.join(repo, n), dst)
            _o.makedirs(_o.path.join(d, 'work'), exist_ok=True)
            _j.dump(_fx_base(), open(_o.path.join(d, 'work/spans_001.json'), 'w'), ensure_ascii=False)
            out = _sp.run(['python3', 'tools/coverage.py', '--gate', '--against', 'HEAD'],
                          cwd=d, capture_output=True, text=True).stdout
            base_codes = set(int(x) for x in _j_re.findall(r'^GATE FAIL exit (\d+)', out, _j_re.M))
        finally:
            _sh.rmtree(d, ignore_errors=True)
    demo, noticed = set(), set()
    for name, mut, expect, why in FIXTURES:
        d = _tf.mkdtemp(prefix='fx-')
        try:
            for n in need:
                dst = _o.path.join(d, n)
                _o.makedirs(_o.path.dirname(dst), exist_ok=True)
                _sh.copy(_o.path.join(repo, n), dst)
            t = _fx_base()
            if mut:
                t = mut(t)
            _j.dump(t, open(_o.path.join(d, 'work/spans_001.json'), 'w'),
                    ensure_ascii=False) if _o.makedirs(_o.path.join(d, 'work'), exist_ok=True) is None else None
            out = _sp.run(['python3', 'tools/coverage.py', '--gate', '--against', 'HEAD'],
                          cwd=d, capture_output=True, text=True).stdout
            codes = set(int(x) for x in _j_re.findall(r'^GATE FAIL exit (\d+)', out, _j_re.M))
            shown = codes - base_codes
            got_any += 1
            ok = set(expect) <= shown if expect else not (codes & set([12, 13, 14, 18, 24]))
            fired += 1 if ok else 0
            if ok:
                demo |= set(expect) & shown
            noticed |= (set(expect) & base_codes)
            print('%-24s expected %-12s got %-20s %s  (%s)'
                  % (name, sorted(expect) or 'none', sorted(codes) or 'none',
                     'ok' if ok else 'MISMATCH', why))
        finally:
            _sh.rmtree(d, ignore_errors=True)
    print('fixtures: %d run, %d matched, %d mismatched' % (got_any, fired, got_any - fired))
    seen = set()
    for c in sorted(NO_FIXTURE):
        if c in seen:
            continue
        seen.add(c)
        print('%-3d no fixture: %s' % (c, NO_FIXTURE[c]))
    print('codes demonstrated by their own fixture: %s' % sorted(demo))
    print('codes noticed but not demonstrated (they also fire on the base fixture): %s' % sorted(noticed))
    print('codes with a fixture that did not demonstrate it: %s'
          % sorted(set(c for _, _, e, _ in FIXTURES for c in e) - demo))
    print('codes with no fixture: %d, listed above' % len(NO_FIXTURE))
    return 0 if got_any == fired else 1


def main():
    repo = '.'
    if '--repo' in sys.argv:
        repo = sys.argv[sys.argv.index('--repo') + 1]
    if '--gate-fixtures' in sys.argv:
        _r = sys.argv[sys.argv.index('--repo') + 1] if '--repo' in sys.argv else '.'
        return gate_fixtures(_r)
    if '--write-edition-digest' in sys.argv:
        return edition_digest_write(repo)
    if '--gate-codes-check' in sys.argv:
        return codes_check()
    if '--gate-codes' in sys.argv:
        return print_codes()
    if '--gate' in sys.argv:
        global _OUT
        _buf = _io.StringIO()
        _real = sys.stdout

        class _Tee(object):
            def __init__(self, real, buf):
                self.real, self.buf = real, buf

            def write(self, t):
                self.buf.write(t)
                return self.real.write(t)

            def flush(self):
                self.real.flush()

        _OUT = _buf
        try:
            with _ctxt.redirect_stdout(_Tee(_real, _buf)):
                _grc = gate(repo)
        finally:
            _OUT = None
        if not _GATE_DONE:
            print('GATE FAIL exit 43: the gate function did not run to its end, so every code it did not reach is '
                  'unknown and a run that stops early must not be read as a run that passed')
            return 43
        return _grc
    if '--measure-masters' in sys.argv:
        return measure_masters(repo)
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
    nofile_parts = set()
    for m in mp:
        want = []
        for s in range(m['s1'], m['s2'] + 1):
            a1 = m['a1'] if s == m['s1'] else 1
            a2 = m['a2'] if s == m['s2'] else int(counts['%03d' % s])
            want += ['%03d%03d.mp3' % (s, a) for a in range(a1, a2 + 1)]
        present = [k for k in want if k in rows]
        bad = {ed: sum(1 for k in present if verdict(k, ed) not in good) for ed in ('128', '64')}
        nofile = [k for k in present if not os.path.exists(os.path.join(repo, k))]
        if nofile:
            tot['nofile'] += len(nofile)
            nofile_parts.add(m['part'])
        is_closed = len(present) == len(want) and bad['128'] == 0 and bad['64'] == 0 and not nofile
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
    pst = part_stamps(repo, set(closed))
    st_tot = collections.Counter()
    for p, c in pst.items():
        st_tot['128'] += c['128']; st_tot['64'] += c['64']
    print('closed parts with stamped row-editions: %d of %d (parts %s) - the closed test itself refuses a '
          'stamped row-edition, so this is structural, not a reported number'
          % (len(pst), len(closed), sorted(pst)))
    print('closed: %s' % closed)
    print('ayahs: map wants %d, %d present as rows, %d with no row' % (tot['want'], tot['present'], tot['want'] - tot['present']))
    print('rows with no audio file in this repo: %d (parts %s) - a row is not an ayah until its file exists'
          % (tot['nofile'], sorted(nofile_parts)))
    print('span tables read: %d, holding %d rows' % (len(tables), sum(tables.values())))
    print('tables not named spans_NNN.json: %s'
          % [t for t in sorted(tables) if not (t.startswith('spans_') and t[6:9].isdigit() and t[9:] == '.json')])
    return 0


if __name__ == '__main__':
    sys.exit(main())
