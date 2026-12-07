#!/usr/bin/env python3
"""spotagg.py - aggregate the spot-check regrades: per table, grade movements, pass-line crossings, verdict moves.

Both ladders are applied to the same transcript, so the only difference between 'old' and 'new' is the
ladder form (token by token vs joined run with the seat fold), never the read.
"""
import glob, json, sys
sys.path.insert(0, '/tmp/r64/tools'); sys.path.insert(0, '/tmp/vo')
import cut_surah as CS
from ladder import rung
from rederive import best_run, toks, muqatta_form

FAIL = {'below-threshold', 'no-heard'}
ok = lambda g: g not in FAIL
tot = dict(rows=0, gm=0, cross=0, vm=0, down=0)
for p in sorted(glob.glob('/tmp/vo/spot_*.json')):
    rows = json.load(open(p))
    gm = cross = vm = down = 0
    for x in rows:
        t = toks(x['tokens'])
        surah = str(int(x['file'][:3]))
        exp = CS.BASMALA if x['ayah'] == 0 else CS.TEXT[surah][x['ayah'] - 1]
        of, ofn = rung(t[:1], exp[:1])
        ol, oln = rung(t[-1:], exp[-1:])
        # rule 152 in its two-condition form, exactly as write_edges applies it
        raw0 = (CS.BASMALA if x['ayah'] == 0 else CS.TEXT[surah][x['ayah'] - 1])[0]
        allow = bool(muqatta_form(raw0))
        nf, nfn, _ = best_run(t, exp[0], 'start', allow_letters=allow)
        nl, nln, _ = best_run(t, exp[-1], 'end', allow_letters=allow)
        old, new = [ofn, oln], [nfn, nln]
        vold = 'clean' if (x['diff'] == 0 and ok(old[0]) and ok(old[1])) else 'cleared'
        vnew = 'clean' if (x['diff'] == 0 and ok(new[0]) and ok(new[1])) else 'cleared'
        gm += old != new
        cross += (ok(old[0]), ok(old[1])) != (ok(new[0]), ok(new[1]))
        vm += vold != vnew
        down += any(ok(o) and not ok(n) for o, n in zip(old, new))
        if vold != vnew or any(ok(o) and not ok(n) for o, n in zip(old, new)):
            print('   %-14s %-3s %s -> %s  diff %+d  %s -> %s' % (x['file'], x['edition'], old, new, x['diff'], vold, vnew))
    print('%-22s rows %3d | grades %2d | crossings %d | verdicts %d | downward %d'
          % (p.split('spot_')[1][:-5], len(rows), gm, cross, vm, down))
    for k, v in (('rows', len(rows)), ('gm', gm), ('cross', cross), ('vm', vm), ('down', down)):
        tot[k] += v
print('TOTAL', tot)
