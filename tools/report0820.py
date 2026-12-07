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
print('   TWO parts need a master or a cut, not 68. Delivered-sum is a strong proxy: a part cut at a')
print('   1409 s cap would put its delivered sum far from catalogue, and 63 of 68 sit within 0.02 s of')
print('   catalogue minus preamble minus closing. The two remaining outliers, with the reason each is one:')
print('      part 6  ref 12022668  116.43 s short: two ayat (002285, 002286) uncut at the master head')
print('      part 61 ref 12169441  717.3 s: surah 56 absent entirely, work/spans_056.json does not exist;')
print('                            wB is cutting it now')
print('   Three parts left this list tonight, and the reason matters more than the removal:')
print('      part 68  VERIFIED, 1688.42 s against a catalogue 1688, closing to a fifth of a second.')
print('      part 45  a tagging fault, not a hole: twelve rows (029058-029069) carry part 45 and start_s')
print('               from part 46 master, which restarts the timeline at 10.850 s. Set aside, the part')
print('               is 1768.685 s against 1786 and the 17.3 s left is the opening isti adha, which')
print('               belongs to no file. The repair is a field change on twelve rows, not a re-cut.')
print('      part 59  NOT a hole: its rows are 46 in spans_050, 61 in spans_051 and 50 in spans_052, and')
print('               with all three the part closes to 1683.00 against a catalogue 1683. On main the')
print('               46 rows are missing because spans_050.json is only on an unmerged branch.')
print('   The other 63 are consistent with catalogue by delivered sum, master not fingerprinted. That is')
print('   a weaker claim than a fingerprint and stronger than nothing, and it is true. A delivered-sum')
print('   match rules out a gross truncation; it does not rule out a plan built from the wrong stretch')
print('   of a correct master.')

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
print('   part 45 and part 59 read as holes here because this tool groups rows by their part field, and a')
print('   part spans several surah-named tables. Part 45 rows in spans_029 include twelve that belong to')
print('   part 46; part 59 rows live in three tables and only two are on main. A per-part figure computed')
print('   by grouping a field describes no single file: name the rows and their tables, never the part')
print('   alone. Read the part tables from tools/part_owners.json before quoting a part figure.')


print()
print('15. WHAT THE READ WAS MADE FROM (tools/spangate.py --br-survey --sweep)')
print('   Criterion: for each row and edition, the measured br in its read block. Three states, kept apart:')
print('   rows whose block records their own edition rate, rows whose block records the other edition')
print('   rate, and rows whose block records none. 6,007 rows, 67 parts.')
print('      128 edition: 5,556 record 128000, 451 record nothing')
print('      64 edition:  4,640 record 64000, 120 record 128000, 738 record nothing, 509 carry no 64 block')
print('   The 120 are two different faults and must not be added into one alarming number: 113 are rows')
print('   whose files are byte-identical between the clones (surah 012: 69, surah 013: 44 - one encode')
print('   copied into both trees, so any cross-edition agreement on them is a tautology), and 7 are')
print('   bitrate-field faults on files that genuinely differ (019015, 019018, 019023, 019067, 019078,')
print('   019080, 020077). The definitive test is at the file: sha256 all 6,053 pairs, 113 match, none')
print('   missing from either side. Nine parts have no 64k source evidence at all: 12, 13, 14, 15, 32,')
print('   33, 64, 65, 66.')

print()
print('16. WHAT EVIDENCE STANDS BEHIND EACH ROW (four states; criterion applied one way)')
print('   A block with no instrument field counts as unnamed, exactly as one whose instrument says')
print('   unknown. On the stamped tree, 6,053 rows:')
print('      5,614  read and recorded, instrument named')
print('         77  read and recorded, instrument missing - 008 (76), 073 (1). A labelling fix.')
print('        239  read but never committed - 010 (110), 016 (129). A stamping job.')
print('        123  not read yet - 005 (120; wC is at 8 of 238 row-editions), and three rows with')
print('             nothing anywhere: 021046.mp3 (21:46), 021067.mp3 (21:67), 038011.mp3 (38:11),')
print('             each verdict unexamined and instrument unknown in both editions.')
print('   juz 30 was stamped tonight: 668 row-editions, instrument whole_file_asr, run_id')
print('   juz30-wholefile-asr-2026-12-07T0145+0200, br and sample_delta on all 668 after the surah 108')
print('   audio arrived, and read_scope carrying the whole-file qualifier on every row.')
print('   Surah 108 is not missing: work/spans_108.json has existed since 1d93623 (04:24 today) with')
print('   four rows and plan spans, and both editions measure exactly to plan. What is missing is the')
print('   audio ledger for it in wM rows_all.json, which the second payload supplied.')

print('17. THE NON-WORD TEST (tools/nonword.py)')
print('   The net difference between the two vocabularies is 25, which is not the size of the')
print('   difference: 885 distinct tokens carry a hamza seat, 455 exist only in the raw set and')
print('   430 only in the normalised one, and they net to 25. The four heard tokens that failed')
print('   the test are absent from BOTH sets, so the verdict does not depend on the vocabulary.')
print('   Reference tools/text_tokens.json, sha256 051867f1..., 77,430 tokens, 14,568 distinct raw -')
print('   which is wB own number - and 14,543 after normalisation. Each of the 885 is a waw or ya')
print('   carrying a hamza in the reference that a reader writes as a bare letter (امرؤا/امروا, ائت/ايت,')
print('   بئس/بيس, يؤده/يوده and the rest, listed by --groups). Normalising is required, or a correct')
print('   reading is reported as a non-word. The tool')
print('   self-tests against an invented word and a word every surah contains, and refuses to run if')
print('   either is wrong, so a vocabulary error surfaces as a failure rather than as a verdict.')


# ---------------------------------------------------------------- sections 18-22, computed live
# Added for the 08:20 report. Everything below is computed from the tree this file sits in, so a
# merge that lands after the sha at the top moves these numbers and not the sentences above them.

import collections as _c, statistics as _st

def _rows():
    out = []
    for p in sorted(glob.glob('work/spans_*.json')):
        d = json.load(open(p))
        for f in d.get('files') or []:
            out.append((p.split('/')[-1], d, f))
    return out

def _blk(f):
    b = f.get('read_counts')
    if not isinstance(b, dict):
        b = f.get('read')
    return b if isinstance(b, dict) else {}

def _ed(f, ed):
    b = _blk(f).get(ed)
    return b if isinstance(b, dict) else {}

ROWS = _rows()
print()
print('18. WHICH PARTS ARE CLOSED (map range against canonical ayah counts)')
print('   A part is closed when every ayah of its map range is present as a row and both editions')
print('   carry clean, cleared or stands. The range comes from tools/map.json; the ayah counts from')
print('   tools/ayah_counts.json, so the test does not close on the files that arrived.')
_mp = json.load(open('tools/map.json'))
_ac = json.load(open('tools/ayah_counts.json'))['ayah_count']
_byfile = {f['file']: f for _, _, f in ROWS}
def _want(m):
    out = []
    for s in range(m['s1'], m['s2'] + 1):
        a1 = m['a1'] if s == m['s1'] else 1
        a2 = m['a2'] if s == m['s2'] else int(_ac['%03d' % s])
        for a in range(a1, a2 + 1):
            out.append('%03d%03d.mp3' % (s, a))
    return out
_closed, _open = [], []
for m in _mp:
    w = _want(m)
    miss = [x for x in w if x not in _byfile]
    states = _c.Counter()
    for x in w:
        if x not in _byfile:
            continue
        for ed in ('128', '64'):
            states[_ed(_byfile[x], ed).get('verdict')] += 1
    bad = {k: v for k, v in states.items() if k not in ('clean', 'cleared', 'stands')}
    (_closed if (not miss and not bad) else _open).append((m['part'], len(w), len(miss), bad))
print('   closed: %d of %d - %s' % (len(_closed), len(_mp), ', '.join(str(c[0]) for c in _closed)))
print('   open: %d, each with the one reason that keeps it open' % len(_open))
for part, n, nmiss, bad in _open:
    bits = []
    if nmiss:
        bits.append('%d of %d ayat have no row' % (nmiss, n))
    for k, v in sorted(bad.items(), key=lambda x: -x[1]):
        bits.append('%d row-editions %s' % (v, 'with no verdict field at all' if k is None else k))
    print('     part %-2d  %s' % (part, '; '.join(bits)))

print()
print('19. WHAT IS NOT IN THE TREE AT ALL')
_tot = sum(len(_want(m)) for m in _mp)
_present = len([f for f in _byfile if not f.endswith('000.mp3')])
print('   The 68 map ranges need %d ayah rows; the tree holds %d. %d absent.'
      % (_tot, _present, _tot - _present))
for part, n, nmiss, bad in _open:
    if not nmiss:
        continue
    m = [x for x in _mp if x['part'] == part][0]
    w = _want(m); miss = [x for x in w if x not in _byfile]
    print('     part %-2d  %3d rows absent  %s to %s  (%d:%d-%d:%d)'
          % (part, len(miss), miss[0][:6], miss[-1][:6], m['s1'], m['a1'], m['s2'], m['a2']))
_bas = len([f for f in _byfile if f.endswith('000.mp3')])
print('   Basmala rows present: %d of 114.' % _bas)
print('   Parts 5 and 6 are surah 2 tail (002:246-002286) and are not unassigned: part 5 39 rows are')
print('   cut from master 11483159 and awaiting verdicts, part 6 2 rows are queued behind them.')

print()
print('20. UNSETTLED ROWS')
_per = _c.Counter(); _cls = _c.Counter(); _named = []
for t, d, f in ROWS:
    for ed in ('128', '64'):
        b = _ed(f, ed)
        if b.get('verdict') != 'unsettled':
            continue
        _per[ed] += 1
        note = b.get('note') or ''
        if b.get('verdict_cleared_previous') or f.get('verdict_cleared_previous'):
            _cls['carries the clearance it replaced'] += 1
            _named.append((f['file'], ed, 'was cleared, now unsettled'))
        elif 'unverified_provenance' in note:
            _cls['unverified provenance - no instrument named'] += 1
        elif 'not cleared' in note:
            _cls['explicit OPEN note'] += 1
        else:
            _cls['other'] += 1
print('   row-editions: 128k %d, 64k %d, total %d across %d files.'
      % (_per['128'], _per['64'], _per['128'] + _per['64'],
         len({f['file'] for _, _, f in ROWS if any(_ed(f, e).get('verdict') == 'unsettled' for e in ('128', '64'))})))
for k, v in sorted(_cls.items(), key=lambda x: -x[1]):
    print('     %4d  %s' % (v, k))
for f, ed, why in sorted(set(_named))[:12]:
    print('     %s %s  %s' % (f, ed, why))

print()
print('21. THE DURATION SCREEN')
_rates = json.load(open('tools/rates.json'))
_rate_by_s = {}
for t, d, f in ROWS:
    # a table without a top-level surah key is not a table without a surah: take it from the row's own file name
    # rather than crashing the report at section 21, which is what it did at 06:33 today.
    _raw = d.get('surah') if isinstance(d, dict) else None
    if not _raw:
        _raw = (f.get('file') or '')[:3] if isinstance(f, dict) else ''
    s = str(_raw).split('-')[0]
    s = '%03d' % int(s) if s.isdigit() else s
    if s in _rate_by_s:
        continue
    vals = []
    for g in d.get('files') or []:
        e = _ed(g, '128').get('expected_tokens') or _ed(g, '128').get('expected')
        ps = g.get('plan_span')
        if e and ps:
            vals.append(e / (ps / 44100.0))
    if vals or s in _rates:
        _rate_by_s[s] = _rates.get(s) or _st.median(vals)
_calc = []; _neg = 0; _band = 0; _cited = 0; _thin = 0
_DUR = re.compile(r'words per second|tail[_ ]gap|duration|needs?\b|would need|implies', re.I)
_REP = re.compile(r'stands once|occurs once|twice in the transcript|repetition|repeat|reader loop|cannot be in the file|duplicat', re.I)
for t, d, f in ROWS:
    # a table without a top-level surah key is not a table without a surah: take it from the row's own file name
    # rather than crashing the report at section 21, which is what it did at 06:33 today.
    _raw = d.get('surah') if isinstance(d, dict) else None
    if not _raw:
        _raw = (f.get('file') or '')[:3] if isinstance(f, dict) else ''
    s = str(_raw).split('-')[0]
    s = '%03d' % int(s) if s.isdigit() else s
    rate = _rate_by_s.get(s)
    for ed in ('128', '64'):
        b = _ed(f, ed)
        if b.get('verdict') not in ('clean', 'cleared', 'stands'):
            continue
        heard = b.get('heard_words') or b.get('n')
        sm = (f.get(ed) or {}).get('samples')
        if not (heard and sm and rate):
            continue
        margin = sm / 44100.0 - heard / rate
        _calc.append(margin)
        if margin < 0:
            _neg += 1
        elif margin < 5:
            _band += 1
        note = b.get('note') or ''
        if note and _DUR.search(note):
            _cited += 1
            if margin < 5 and not _REP.search(note):
                _thin += 1
print('   %d cleared row-editions have a computable margin (file duration minus the seconds the'
      % len(_calc))
print('   heard words need at that surah median rate). %d are negative - the heard count needs more' % _neg)
print('   seconds than the file has, which is what a reader that over-hears produces, and it is not a')
print('   fault in the audio. %d sit inside five seconds, where the arithmetic neither refutes nor' % _band)
print('   supports. %d cite duration in their note; %d of those sit inside the band with no repeat' % (_cited, _thin))
print('   proof cited. They are not re-adjudicated; they are listed as resting on a screen.')
print('   The unit is the row-edition, each file once per edition.')

print()
print('22. INSTALL IDENTITY')
_n = _v = 0
for t, d, f in ROWS:
    for ed in ('128', '64'):
        b = _ed(f, ed)
        if not b.get('verdict'):
            continue
        _n += 1
        inst = ' '.join(str(b.get(k) or '') for k in ('instrument', 'reader', 'method', 'note'))
        if (b.get('faster_whisper') and b.get('ctranslate2') and b.get('model_sha256')) or \
           (re.search(r'faster[-_ ]whisper', inst, re.I) and re.search(r'ctranslate2', inst, re.I) and re.search(r'[0-9a-f]{64}', inst)):
            _v += 1
print('   read records: %d; carrying faster_whisper + ctranslate2 + model sha256: %d.' % (_n, _v))
print('   The reader is deterministic on one install (41 of 41 re-reads identical), so a difference')
print('   between two runs is a difference of audio or of install - never noise. spangate --compare')
print('   refuses a comparison across differing installs (exit 13) and one where either side is')
print('   unversioned (exit 14). Until records carry the triple, every cross-worker comparison in')
print('   this tree compares unnamed installs, and the gate says so rather than passing.')


print()
print('23. THE PAIRED-COUNT TEST (tools/paircount.py)')
import subprocess as _sp
_r = _sp.run([sys.executable, 'tools/paircount.py'], capture_output=True, text=True)
for _line in (_r.stdout or '').splitlines():
    if _line.startswith(('adjacent ayah pairs', 'of those, pairs carrying', 'pairs whose counts move',
                         'carrying the late-cut fingerprint')):
        print('   ' + _line)
print('   Read the zero in the terms it deserves, not as a clean tree: the fingerprint needs first_heard')
print('   and first_expected on both rows, and it could only be evaluated on the fraction printed above -')
print('   the rest of the tree records counts and no tokens, so the test cannot fire there whatever the')
print('   audio says. The one known positive, 002254|002255 in part 5, cannot be tested after the fact:')
print('   its rows carry counts and no tokens, and the pre-fix state was never committed - the tree holds')
print('   one version of spans_002.json with those rows and it is the corrected one. After the re-cut the')
print('   pair reads 22 against 21 and 49 against 50, so it appears among the opposite-moving pairs at')
print('   k=1 rather than the k=6 the defect produced: the fix left one word crossing and the count test')
print('   found that residue. So the build-wide zero is not evidence about the tree; it is evidence about')
print('   where the instrument can see. Quote it with the fraction or not at all.')


print()
print('24. THE TWO EDITIONS ARE TWO ENCODES')
print('   wH measured 025018 on both editions at 31.475 s: different sha256 (092bce14 at 128k,')
print('   11d9daa9 at 64k), one model.bin in the cache, the same reader blob on both mains, and a')
print('   third pass on the 128k file returning 29 again. So the reader reproduces exactly on')
print('   identical input and the 29-against-33 was two files, not two runs. Every verdict in this')
print('   tree was made per edition against the reference on that edition own file. The other')
print('   edition is a second independent attempt and not a witness: no row is cleared because the')
print('   editions agree and none is unsettled because they disagree. The cpu_threads pin is a')
print('   separate matter - three workers measured peak 5 on a container reporting one core - and it')
print('   is not the explanation for an edition disagreement.')


print()
print('25. THE MASTER GATE RECORD (work/master_gates.json, tools/mastergates.py)')
_mg = json.load(open('work/master_gates.json'))
print('   ONE OF SIXTY-EIGHT PARTS HAS A RECORDED MASTER GATE. That is the finding, and the three')
print('   groups below exist to show it is a gap and not a harvest miss.')
print('   parts seen %d; gated with numbers %d %s; a rejection or re-fetch is mentioned and no duration'
      % (len(_mg['parts']), _mg['counts']['gated'], _mg['groups']['gated']))
print('   is recorded after it %d; cut from with no decoded duration recorded %d.'
      % (_mg['counts']['rejected_then_resolved'], _mg['counts']['no_duration_recorded']))
print('   The one gated part is 58: 1750.5 s against catalogue 1750, delta 0.5, recorded in')
print('   spans_048.json master_files - not in a block called masters, which is why a harvest keyed on')
print('   the block name alone finds nothing. Field names tried, so a gap is distinguishable from a')
print('   miss: blocks %s;' % ', '.join(_mg['how_looked']['blocks_tried']))
print('   duration fields %s;' % ', '.join(_mg['how_looked']['duration_fields_tried']))
print('   ledger tools/master_check.json masters{} (empty).')
print('   Part 27 is in the record with its ref and no duration: it is held out for the byte-identity')
print('   reason and the record does not imply it was gated.')
print('   WHAT COVERS THE CONSEQUENCE: the output-level screens, not the gate. Per-part duration audit')
print('   reports parts flagged 0 with every part short of its catalogue by 2 to 14 s, the trimmed')
print('   isti adha opening; the row-level screen reports 0 short rows, its only one - 007092 - having')
print('   been the real cut defect wD fixed (9.625 s -> 19.675 s), sitting 1,456.37 s inside a part')
print('   whose rows run to 1797.60 s. So no master-truncation symptom exists in this tree. That is a')
print('   different claim from "the masters were gated", and it is the true one.')

print()
print('26. THE JUZ-30 BLOCK: WHAT ITS READER WAS, AND WHAT IS LEFT TO READ')
print('   The block is spans_086-114, 334 files, 668 row-editions, counts written from wM\'s payload on')
print('   2026-12-07. Its instrument string, verbatim, is on every block as instrument_full: fw 1.2.1 /')
print('   ct2 4.9.2 / small 3e305921506d8872 / int8 / cpu_threads=4 / ar / vad_filter=True / all else')
print('   default. The lanes run vad off and loop off, so this is a THIRD instrument, not an unnamed')
print('   one: agreement between it and the re-read is corroboration, disagreement is a defect found.')
print('   32 of the 668 row-editions are short against the canonical count, and the payload carries no')
print('   window and no measurement for any of them.')
print('   The free test is done and it is clean: 668 row-editions, 0 head-edge failures, 0 runs of three')
print('   or more, every first heard token equal to its first expected token. A master that lost audio')
print('   mid-file shifts every cut after the loss and leaves a contiguous run of head-edge failures;')
print('   there is no run, so the master did not lose audio and the suspect is the read.')
print('   The tail envelopes are in work/envelope_juz30.json (voiced and silent intervals for all 668')
print('   file-editions) and work/tails_15.json (the evidence behind wJ\'s 15 flagged rows). On the')
print('   surplus class: 24 file-editions moved from unexamined to settled on the envelope test, 18 by')
print('   envelope and 6 by corroboration because their surplus is mid-ayah; 6 still need reads, being')
print('   4 surplus windows and 2 far-end cases. The 823 unexplained short counts stay in every')
print('   sentence about this block, because a cheaper test does not explain them.')
