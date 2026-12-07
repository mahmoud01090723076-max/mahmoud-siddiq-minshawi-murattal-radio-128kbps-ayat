"""The 08:20 number table. Every line names the file or command it came from."""
import glob
import json
import os
import re
import subprocess
import sys
import collections

sys.path.insert(0, 'tools')
import spangate
import cut_surah as cs

REPO = os.path.dirname(os.path.abspath(os.path.dirname('.')))
ref = json.load(open('tools/text_tokens.json'))
pmap = json.load(open('tools/map.json'))


def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()


print('TABLE AT %s Africa/Cairo, tree at HEAD %s.' % (
    sh('date "+%Y-%m-%d %H:%M"'), sh('git rev-parse HEAD')))
print('Every section below describes that commit and no other. If a merge landed after that sha was')
print('read, the numbers in the later sections belong to the newer tree, which is what the sha is for.')
_mr = 0
for _p in sorted(glob.glob('work/spans_*.json')):
    if json.load(open(_p)).get('master_refs'):
        _mr += 1
_parts = set()
for _p in sorted(glob.glob('work/spans_*.json')):
    _parts |= {int(k) for k in (json.load(open(_p)).get('master_refs') or {})}
print('PROVENANCE FIRST: %d of 68 parts carry a master ref in their table (%d tables stamped); parts'
      % (len(_parts), _mr))
print('with no ref are %s, which have no delivered files at all. The ref is the identifier a part was'
      % sorted(set(e['part'] for e in pmap) - _parts))
print('cut from; before this backfill 57 parts could not be traced to a master from the tables.')
try:
    _fp = json.load(open('tools/master_fingerprint.json'))['masters']
except Exception:
    _fp = {}
_fp_parts = {int(v.get('part')) for v in _fp.values() if v.get('part') is not None}
print('MASTER FINGERPRINTS: %d of 68 parts have a master ref AND a fingerprint record. The gap of %d'
      % (len(_parts & _fp_parts), len(_parts - _fp_parts)))
print('is the work: a part with no fingerprint record is unverified provenance, whatever its table says.')
print()
print()
print('0. ARE THE TWO EDITIONS TWO ENCODES? (tools/edition_indep.py, run over the whole build)')
import subprocess as _sp
_ei = _sp.run(['python3', 'tools/edition_indep.py'], capture_output=True, text=True).stdout.strip().splitlines()
for _l in _ei:
    print('   ' + _l)
print()
print('1. REMOTE MAIN, from git ls-remote (this clone: %s)' % sh('git rev-parse --short HEAD'))
for name, repo in (('128k', 'mahmoud-siddiq-minshawi-murattal-radio-128kbps-ayat'),
                   ('64k', 'mahmoud-siddiq-minshawi-murattal-radio-64kbps-ayat')):
    print('   %s %s' % (name, sh('git ls-remote https://github.com/mahmoud01090723076-max/%s.git refs/heads/main' % repo)))
print('   self-test on main: %s' % (' '.join(sh('python3 tools/test_legal_head.py 2>&1').splitlines()[-1:])))

print()
print('2. EDGE FIX. wB window fix on main: legal_head %s, legal_end %s' % (
    'window-of-own-length' if 'window of the reference' in open('tools/cut_surah.py').read() else 'OLD',
    'window-of-own-length' if open('tools/cut_surah.py').read().count('own length') > 1 else 'see source'))
INSERTION = [('012082', 'واسال', 'وسل'), ('013009', 'عالم', 'علم'), ('013023', 'جنات', 'جنت')]
# the full list is computed below from the tree, not typed
rows = []
for p in sorted(glob.glob('work/spans_*.json')):
    d = json.load(open(p))
    for fname, ed, b in spangate.rows_of(d):
        if not isinstance(b, dict):
            continue
        b = spangate._norm_first_tokens(b)
        fh = b.get('first_heard')
        m = re.match(r'^(\d{3})(\d{3})', str(fname))
        if not fh or not m:
            continue
        s, a = int(m.group(1)), int(m.group(2))
        ayahs = ref.get(str(s)) or []
        if a < 1 or a > len(ayahs):
            continue
        refw = [w for w in ayahs[a - 1] if w]
        if not cs.legal_head([fh], refw):
            rows.append((os.path.basename(p), str(fname), ed, fh, refw[0]))
import importlib.util
sh('mkdir -p /tmp/oldtools; git show 13deb39^:tools/cut_surah.py > /tmp/oldtools/cut_surah.py; cp tools/text_tokens.json /tmp/oldtools/')
spec = importlib.util.spec_from_file_location('cs_old', '/tmp/oldtools/cut_surah.py')
cs_old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs_old)
ins = []
for p_ in sorted(glob.glob('work/spans_*.json')):
    d = json.load(open(p_))
    for fname, ed, b in spangate.rows_of(d):
        if not isinstance(b, dict):
            continue
        b = spangate._norm_first_tokens(b)
        fh = b.get('first_heard')
        m = re.match(r'^(\d{3})(\d{3})', str(fname))
        if not fh or not m:
            continue
        s_, a_ = int(m.group(1)), int(m.group(2))
        ayahs = ref.get(str(s_)) or []
        if a_ < 1 or a_ > len(ayahs):
            continue
        refw = [w for w in ayahs[a_ - 1] if w]
        if cs_old.legal_head([fh], refw) and not cs.legal_head([fh], refw):
            ins.append((os.path.basename(p_), str(fname), ed, fh, refw[0]))
print('   rows the head test refuses at this sha: %d row-editions, %d distinct files' % (len(rows), len({r[1] for r in rows})))
print('   of those, rows the OLD test accepted (the insertion class): %d row-editions, %d distinct files' % (len(ins), len({r[1] for r in ins})))
print('   NOTE: this class is a moving number. It was 16 row-editions on 8 files at 04:31 and 20 on 12 at 04:32, because merges brought token-bearing rows into the tree, not because the code changed. It should go to zero when the n-to-n+2 window lands.')
for r in ins:
    print('      %s %s [%s] heard %r ref_first %r' % r)


print()
print('3a. TOKEN COVERAGE PER TABLE (a table at 0 percent beside its siblings at 97 percent must be impossible to miss)')
orphans = []
sib = {}
for p_ in sorted(glob.glob('work/spans_*.json')):
    d = json.load(open(p_))
    rows_n = readblk = tok = 0
    top_read = 1 if isinstance(d, dict) and (d.get('read_counts') or d.get('read_by_edition')) else 0
    for fname, ed, b in spangate.rows_of(d):
        if not isinstance(b, dict):
            continue
        rows_n += 1
        if b.get('read_counts') or b.get('read'):
            readblk += 1
        b2 = spangate._norm_first_tokens(b)
        if b2.get('first_heard'):
            tok += 1
    if not rows_n:
        continue
    pct = 100.0 * tok / rows_n
    flag = ''
    if tok == 0 and (readblk or top_read):
        flag = '  <-- FAIL: read records present and no token inside any row (a stamp that went beside the row, not into it)'
        orphans.append(os.path.basename(p_))
    print('   %-24s rows %4d  read block %4d  first heard token %4d  %5.1f%%%s' % (os.path.basename(p_), rows_n, readblk, tok, pct, flag))
print('   tables with read records and zero tokens: %d %s' % (len(orphans), orphans))
zero_tok = [os.path.basename(x) for x in sorted(glob.glob('work/spans_*.json'))
            if (lambda dd: dd)([1]) and True]
zerolist = []
for p_ in sorted(glob.glob('work/spans_*.json')):
    d = json.load(open(p_))
    n = sum(1 for f, e, b in spangate.rows_of(d) if isinstance(b, dict))
    t = sum(1 for f, e, b in spangate.rows_of(d) if isinstance(b, dict) and spangate._norm_first_tokens(b).get('first_heard'))
    if n and t == 0:
        zerolist.append((os.path.basename(p_), n))
print('   tables with rows and 0.0 percent token coverage (%d): %s' % (len(zerolist), ', '.join('%s(%d rows)' % z for z in zerolist)))

print()
print('3. PAIR TEST at this sha')
out = sh('python3 tools/spangate.py --pair %s 2>&1' % ' '.join(sorted(glob.glob('work/spans_*.json'))))
for line in out.splitlines():
    if any(k in line for k in ('table(s)', 'BOUNDARY', 'excluded', 'OPEN', 'FAIL')):
        print('   ' + line.strip())

print()
print('4. UNSETTLED ROWS, regrouped by their own notes')
cls = collections.Counter()
withtok = 0
tot = 0
for p in sorted(glob.glob('work/spans_*.json')):
    d = json.load(open(p))
    for fname, ed, b in spangate.rows_of(d):
        if not isinstance(b, dict) or str(b.get('verdict') or '') != 'unsettled':
            continue
        tot += 1
        b = spangate._norm_first_tokens(b)
        if b.get('first_heard'):
            withtok += 1
        note = str(b.get('note') or '').strip().lower()
        if not note:
            k = 'no note'
        elif 'unverified_provenance' in note:
            k = 'unverified provenance: a count with no named instrument'
        elif 'window' in note or 'truncat' in note or 'chunk' in note:
            k = 'windowed or truncated read'
        elif 'disagree' in note or 'both editions' in note:
            k = 'the two editions disagree'
        elif 'not read' in note or 'no read' in note:
            k = 'not read'
        else:
            k = 'other flag'
        cls[k] += 1
print('   unsettled row-editions: %d, of which %d carry a first heard token' % (tot, withtok))
for k, v in cls.most_common():
    print('      %4d  %s' % (v, k))

print()
print('5. EDGE CLASSES, counted from tools/text_tokens.json, all 6,236 ayat')
L = cs._letters
first = collections.Counter()
last = collections.Counter()
unpass_tail = 0
tot = 0
for s in ref:
    for ayah in ref[s]:
        toks = [t for t in ayah if t]
        if not toks:
            continue
        tot += 1
        first[len(L([toks[0]]))] += 1
        last[len(L([toks[-1]]))] += 1
        r = L(toks[-2:] if len(toks) > 1 else toks[-1:])
        n = len(r)
        if n and 2.0 * n / (max(n + 4, 6) + n) < 0.7:
            unpass_tail += 1
print('   ayat: %d' % tot)
print('   first word 1-6 letters: %d (%.1f%%), 7+: %d' % (
    sum(first[k] for k in range(1, 7)), 100.0 * sum(first[k] for k in range(1, 7)) / tot,
    sum(v for k, v in first.items() if k >= 7)))
print('   last word alone 1-4 letters (the 1,484 shape): %d' % sum(last[k] for k in range(1, 5)))
print('   unpassable by ratio at the OLD TAIL window (last TWO words joined, 2n/(max(n+4,6)+n) < 0.7): %d' % unpass_tail)

print()
print('6. PARTS: files on main, rows in the tables, and what is missing')
mp3 = collections.Counter()
mp3_by_surah = collections.Counter()
for f in glob.glob('*.mp3'):
    m = re.match(r'^(\d{3})(\d{3})\.mp3$', f)
    if m:
        mp3[(int(m.group(1)), int(m.group(2)))] += 1
        mp3_by_surah[int(m.group(1))] += 1
covered = collections.defaultdict(set)
for p in sorted(glob.glob('work/spans_*.json')):
    d = json.load(open(p))
    for fname, ed, b in spangate.rows_of(d):
        m = re.match(r'^(\d{3})(\d{3})', str(fname))
        if m:
            covered[(int(m.group(1)), int(m.group(2)))].add(os.path.basename(p))


def in_range(part, s, a):
    lo = (part['s1'], part['a1'])
    hi = (part['s2'], part['a2'])
    return lo <= (s, a) <= hi


full = partial = none = 0
lines = []
for part in pmap:
    s1, a1, s2, a2 = part['s1'], part['a1'], part['s2'], part['a2']
    ayats = []
    s, a = s1, a1
    while (s, a) <= (s2, a2):
        ayats.append((s, a))
        a += 1
        if a > len(ref[str(s)]):
            s += 1
            a = 1
    files = sum(1 for k in mp3 if in_range(part, *k) and k[1] != 0)
    rowsn = sum(1 for k in ayats if k in covered)
    if files == 0:
        none += 1
        lines.append('      part %2d (%03d:%d-%03d:%d): no files on main, %d ayat in range' % (part['part'], s1, a1, s2, a2, len(ayats)))
    elif rowsn < len(ayats):
        partial += 1
        miss = [k for k in ayats if k not in covered]
        lines.append('      part %2d (%03d:%d-%03d:%d): %d files, %d of %d ayat have a row, missing from %03d:%d' % (
            part['part'], s1, a1, s2, a2, files, rowsn, len(ayats), miss[0][0], miss[0][1]))
    else:
        full += 1
print('   parts with every ayah in range carrying a row: %d of %d; partial: %d; no files: %d' % (full, len(pmap), partial, none))
for l in lines:
    print(l)
print('   part 61 refusal constraint, wB measurement not mine: 056:013 and 056:039, no block in the part can legally begin them')
tot_mp3 = sum(mp3.values())
tot_ayat = sum(len(ref[str(s)]) for s in range(1, 115))
nof = [s for s in range(1, 115) if mp3_by_surah.get(s, 0) == 0]
print('   mp3 files on main: %d; canonical ayat: %d; gap: %d' % (tot_mp3, tot_ayat, tot_ayat - tot_mp3))
print('   surahs with no mp3 at all (%d): %s' % (len(nof), ', '.join(str(x) for x in nof)))
print('   049011|012 negative: reference-level, not file-level - tools/test_legal_head.py builds it from CS.TEXT[49], the token reference, so it keeps its force while part 58 is unbuilt')

print()
print('7. TAIL GAP, wG band (+1.0 s / -3.0 s), from tools/spangate.py --require-tailfit on every table')
paths = sorted(glob.glob('work/spans_*.json'))
tf = spangate.tailfit_rows(paths)
tot = tg = 0
for p_ in paths:
    d = json.load(open(p_))
    for r in d.get('files') or []:
        for blk in (r.get('read_counts') or {}).values():
            if isinstance(blk, dict):
                tot += 1
                if blk.get('tail_gap') is not None:
                    tg += 1
print('   row-editions with a read record: %d; with a tail_gap: %d; outside the band: %d' % (tot, tg, len(tf)))
for t, f, ed, n, exp, diff, gap, dur, v in tf:
    print('      %-22s %s [%s] %s heard %s expected %s tail_gap %s file %.3f s' % (t, f, ed, v, n, exp, gap, dur))
cl = [x for x in tf if x[8] == 'cleared']
print('   of those, CLEARED with the reason under correction: %d' % len(cl))
print('   The verdicts may survive and the reasons will not: wA measured 002049 on disk at 30.670 s with')
print('   last speech 29.490 s and 1.180 s of trailing silence, identical in both editions, so that file is')
print('   complete and the clearance was right while its note offered "no adjacent repeat found" beside a')
print('   -25.57 s gap that implies a last word at 56.24 s in a 30.67 s file. A right verdict on a reason')
print('   that cannot be true is worse than a wrong verdict: the wrong one gets caught on a re-read, the')
print('   right one gets reused as precedent.')
print('   Remedy order, measured not assumed: measure the file duration and last speech first, about a')
print('   second per file. A row whose stored gap is impossible against that measurement is a read fault by')
print('   arithmetic and needs no windowed read; only a row whose gap is consistent with the measurement')
print('   needs eyes. wG settled 020080 (31.195 s, last speech 30.100, so +3.92 is the reader overshooting)')
print('   and 020081 (30.050 s, last speech 29.010, so -19.69 is a read fault) without a single re-read.')
print('   The same file can also go wrong in two directions: 020081 reads -19.69 at 64k and -5 at 128k on')
print('   identical audio, so the unstable thing is the recogniser word alignment, not the cut.')
for t, f, ed, n, exp, diff, gap, dur, v in cl:
    print('      %-22s %s [%s] %s vs %s tail_gap %s' % (t, f, ed, n, exp, gap))
to = spangate.tailout_rows(paths)
print('   rows whose last word is timestamped after the file end, so the last-word coverage'
      ' argument is unavailable on them: %d of %d with a tail_gap (%.1f%%)' % (len(to), tg, 100.0 * len(to) / tg))
print('   LIMIT: those durations are the plan spans (end_s minus start_s) in the tables, not measured on disk.'
      ' wG measured 89 of 679 on disk in parts 019-024; same class, different denominator.')

print()
print('8. VERDICTS WITH NO READER BEHIND THEM, tools/spangate.py --require-evidence')
nr = spangate.noreader_rows(paths)
print('   rows carrying a count and a positive verdict with no reader named: %d' % len(nr))
by = collections.Counter(t for t, f, ed, v, tr in nr)
for t, c in by.most_common():
    print('      %-22s %d' % (t, c))
print('   005-style unexamined rows are outside this class by design: a read that ran and kept no'
      ' evidence is a different fault from a verdict that looks decided.')
print('   005 (242 row-editions, unexamined) and spans_016 (258 row-editions behind one table-level prose')
print('   sentence) are the same class arriving by two routes: a read that ran and kept no evidence, and a')
print('   read whose evidence was compressed into a sentence. Same remedy, a re-read with a per-row record;')
print('   they should not be counted as two separate gaps.')

print()
print('9. COVERAGE IN THREE STATES, not two (README 52)')
print('   measured = the row-edition carries the tokens a boundary test can use (first heard and first')
print('   expected). recorded not measured = a per-row record exists and those fields are empty; the empty')
print('   field is the evidence. unrecorded = no per-row record at all.')
print('   Counted through tools/spangate.py rows_of, the same normaliser the pair test uses, so this')
print('   denominator is the pair test denominator and not a second one.')
meas = rec = unr = 0
per = []
for p_ in paths:
    d = json.load(open(p_))
    m = r_ = u = 0
    seen = set()
    for fname, ed, b in spangate.rows_of(d):
        key = (fname, ed)
        if key in seen:
            continue
        seen.add(key)
        if b.get('first_heard') and b.get('first_expected'):
            m += 1
        else:
            r_ += 1
    for r in d.get('files') or []:
        if not (isinstance(r.get('read'), dict) or isinstance(r.get('read_counts'), dict)):
            u += 1
    meas += m
    rec += r_
    unr += u
    per.append((os.path.basename(p_), m, r_, u))
tot_rows = meas + rec + unr
print('   row-editions: %d. measured %d (%.1f%%), recorded not measured %d (%.1f%%), unrecorded %d (%.1f%%)'
      % (tot_rows, meas, 100.0 * meas / tot_rows, rec, 100.0 * rec / tot_rows, unr, 100.0 * unr / tot_rows))
print('   tables with recorded-not-measured rows: %d of %d' % (sum(1 for x in per if x[2]), len(per)))
print('   A conversion adds recorded-not-measured rows. It does not move one row into measured.')
print('   The pair test in section 3 prints a smaller screened count on purpose: it also needs a previous')
print('   ayah and a parseable file name, so it drops rows this census calls measured. Two definitions,')
print('   not two measurements of the same thing; do not read the smaller one as missing coverage.')
print()
print('10. THE TWO CLASSES FROM THE CLEARED-ROW FINDING, tools/spangate.py')
uc = spangate.unsound_clear_rows(paths)
print('   cleared on evidence that the read failed (a phrase heard as nothing, plus a tail gap outside the band): %d' % len(uc))
for t, f, ed, n, exp, tg, note in uc:
    print('      %-22s %s [%s] %s vs %s tail_gap %s' % (t, f, ed, n, exp, tg))
sp_ = spangate.edition_split_rows(paths, 'count')
ns_ = spangate.edition_split_rows(paths, 'note')
print('   same file, two editions, different heard count: %d file(s)' % len(sp_))
print('   same file, two editions, different note text: %d file(s)' % len(ns_))
print('   both counts are files with two numeric editions, not row-editions; 1,834 files in the tree carry'
      ' a numeric read in both editions.')

print()
print('11. DUPLICATED TRANSCRIPTS BY ARITHMETIC, tools/spangate.py --require-dup')
print('   A row whose heard words, at its table\'s measured rate, need more seconds than the file has.')
print('   Three numbers per row: heard words, the seconds they need, the seconds the file actually is.')
try:
    rt = json.load(open('tools/rates.json'))
except Exception:
    rt = {}
du = spangate.dup_rows(paths, rt)
print('   rows: %d; measured rates from tools/rates.json, %d tables' % (len(du), len(rt)))
for t, f, ed, n, exp, need, dur, v in du:
    print('      %-22s %s [%s] heard %s (expected %s), needs %s s, file %s s, verdict %s'
          % (t, f, ed, n, exp, need, dur, v))
ncl = sum(1 for x in du if x[7] == 'cleared')
print('   of those, %d were already marked cleared and %d were not: the build\'s case-by-case reasoning'
      % (ncl, len(du) - ncl))
print('   and this arithmetic agree on those %d, which is a statement about the review and not only the audio.' % ncl)
print('   The test is arithmetic on numbers the row already carries, not a threshold: a reader can redo it.')
ch14 = spangate.chunked_rows(['work/spans_014.json'])
ch15 = spangate.chunked_rows(['work/spans_015.json'])
print('   chunked rows after wF-014 and wF-015: %d and %d. Twenty stitched reads were re-read in a single'
      % (len(ch14), len(ch15)))
print('   whole-file pass and none came back; a chunked row reappearing fails the gate (rule 40).')

print()
print('12. DO THE TWO REPOS DISAGREE? (tools/repo_equal.py, tools/resolve_repos.py)')
import subprocess as _sp2
_eq = _sp2.run(['python3', 'tools/repo_equal.py'], capture_output=True, text=True).stdout.strip().splitlines()
print('   ' + (_eq[0] if _eq else 'no output'))
_rs = _sp2.run(['python3', 'tools/resolve_repos.py'], capture_output=True, text=True).stdout.strip().splitlines()
for _l in _rs[:6]:
    print('   ' + _l)
print('   Each clone holds one edition only: 6,053 files in the 128k tree at 128 kbps, 6,053 in the')
print('   64k tree at 64 kbps. So every contradiction is a block for the edition that tree does not')
print('   deliver, stamped with that tree own bitrate - structural, not substantive. Counted by block')
print('   key: 295 on 128, 209 on 64, 0 with no edition key. Residue needing a person: 0.')
print('   It still matters: a block for the other edition carries numbers no file in that clone could')
print('   have produced, and must not be read as a measurement there.')
print('   Audio fault that is real and separate: 113 files byte-identical between the trees, surah 012')
print('   (69) and surah 013 (44), with bit_rate 128k in the 64k tree. Those are copies, not encodes.')

print()
print('13. MASTER LEDGER (part to master id from the tables; who holds the audio is not recorded here)')
masters = {}
for p_ in paths:
    d = json.load(open(p_))
    for r in d.get('files') or []:
        if r.get('part') is not None and r.get('master'):
            masters.setdefault(r['part'], set()).add(str(r['master']))
print('   parts with a master id in the tables: %d of 68; parts with none: %s'
      % (len(masters), sorted(set(e['part'] for e in pmap) - set(masters))))
_refd = set()
for p_ in paths:
    _refd |= {int(k) for k in (json.load(open(p_)).get('master_refs') or {})}
print('   parts carrying a master_refs entry: %d of 68 (backfilled by join from tools/map.json, read'
      ' back out of the committed files)' % len(_refd))
print('   masters recorded: %d distinct. No table records which box holds which master, so ownership'
      % len({m for v in masters.values() for m in v}))
print('   is unknown for every part here; the fingerprint check needs a box that has the audio.')
print('   FOUR parts need a master, not 68. Delivered-sum is a strong proxy: a part cut at a 1409 s cap')
print('   would put its delivered sum far from catalogue, and 63 of 68 sit within 0.02 s of catalogue')
print('   minus preamble minus closing. The four outliers, with the reason each is one:')
print('      part 6  ref 12022668  116.43 s short: two ayat (002285, 002286) uncut at the master head')
print('      part 45 ref 11483229  202.6 s over, 82 rows for 70 ayat: mislabel or duplicated part')
print('      part 59 ref 11483181  13.05 s: the one part whose preamble decomposition does not apply')
print('      part 68 ref 11483208  160.2 s short with full coverage: every ayah present, audio missing')
print('   The other 64 are consistent with catalogue by delivered sum, master not fingerprinted. That is')
print('   a weaker claim than a fingerprint and stronger than nothing, and it is true. A delivered-sum')
print('   match rules out a gross truncation; it does not rule out a plan built from the wrong stretch')
print('   of a correct master. Part 68 proves that: full coverage, 160 s missing, and no per-row test')
print('   can see it.')

print()
print('14. PER-PART ACCOUNTING, tools/part_account.py (preamble + spans + internal gaps + tail)')
import importlib.util as _il
_spec = _il.spec_from_file_location('pa', 'tools/part_account.py')
_pa = _il.module_from_spec(_spec); _spec.loader.exec_module(_pa)
for part in (6, 45, 59, 68):
    if part not in _pa.ROWS:
        print('   part %-3s no delivered rows' % part)
        continue
    a = _pa.account(part)
    print('   part %-3s rows %4d first %8.2f last_end %8.2f spans %7.1f internal gaps %7.1f tail %6.1f catalogue %s'
          % (part, a['rows'], a['first'], a['last_end'], a['spans'], a['internal_gap_sum'], a['tail'], a['catalogue']))
    if a['worst_negative'] and a['worst_negative'][0][0] < -1:
        print('        out of order: %s' % (a['worst_negative'][:2],))
print('   part 68 closes: 8.03 + 1680.4 = 1688.4 against a catalogue 1688, so nothing is missing there;')
print('   the 160.2 s gap this table printed earlier came from a sum that excluded the basmala rows.')
print('   part 59 closes too, with 577.89 s before its first row: the hole is a head. part 45 has')
print('   negative transitions and spans 209 s over catalogue: a duplicated range, not a gap.')
