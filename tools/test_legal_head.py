#!/usr/bin/env python3
"""Self-test for legal_head's window, both directions.

POSITIVE: an ayah whose heard head is its own first word with a recogniser spelling
difference must be legal. These are part 61's real blocks, which the old window rejected
because the window was longer than the reference and the ratio could not reach 0.7.

NEGATIVE: a block that opens on the PREVIOUS ayah's tail, or on a different ayah entirely,
must stay illegal. Sliding the window must not turn "the cut ran on" into a pass.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cut_surah as CS

POSITIVE = [
    ('056:005', ['وبسه', 'الجبال', 'بس', 'من'], CS.TEXT['56'][4]),
    ('056:008', ['فاصحاب', 'الميمنه', 'ما', 'اصحاب'], CS.TEXT['56'][7]),
    ('056:009', ['واصحاب', 'المشامه', 'ما', 'اصحاب'], CS.TEXT['56'][8]),
    ('056:016', ['متكئين', 'عليها', 'متقابلين', 'يطوف'], CS.TEXT['56'][15]),
    ('056:020', ['وفاكهه', 'كثير', 'مما', 'يتخيرون'], CS.TEXT['56'][19]),
    ('056:023', ['كامثال', 'اللقل', 'المكنون', 'على'], CS.TEXT['56'][22]),
    ('056:030', ['وظل', 'من', 'يحموم', 'وظل'], CS.TEXT['56'][29]),   # passed by substring before too
]
NEGATIVE = [
    ('049:011 tail against 049:012 head', CS.TEXT['49'][10][-4:], CS.TEXT['49'][11]),
    ('056:041 opening against 056:010 head', CS.TEXT['56'][40][:4], CS.TEXT['56'][9]),
    ('056:016 body against 056:005 head', CS.TEXT['56'][15][1:5], CS.TEXT['56'][4]),
]


TAIL_POSITIVE = [
    ("056:010", ["و", "السابقون", "السابقون"], CS.TEXT["56"][9]),
    ("056:033", ["لا", "مقطوعه", "ولا", "منوع"], CS.TEXT["56"][32]),
    ("056:046", ["يصرون", "علي", "الحيف", "العظيم"], CS.TEXT["56"][45]),
    ("056:047", ["ترابا", "وعظاما", "اانا", "لمبعوس"], CS.TEXT["56"][46]),
    ("056:066", ["اننا", "لمغرمون"], CS.TEXT["56"][65]),
]
TAIL_NEGATIVE = [
    ("049:012 opening against 049:011 tail", CS.TEXT["49"][11][:4], CS.TEXT["49"][10]),
    ("056:041 opening against 056:040 tail", CS.TEXT["56"][40][:4], CS.TEXT["56"][39]),
    ("056:016 opening against 056:015 tail", CS.TEXT["56"][15][:4], CS.TEXT["56"][14]),
]

def main():
    bad = []
    for name, blk, ref in POSITIVE:
        ok = CS.legal_head(blk, ref)
        print(f'POSITIVE {name} {"legal" if ok else "ILLEGAL"}   heard "{" ".join(blk)}" ref_first "{ref[0]}"')
        if not ok: bad.append(('positive', name))
    for name, blk, ref in NEGATIVE:
        ok = CS.legal_head(blk, ref)
        print(f'NEGATIVE {name} {"legal" if ok else "illegal"}   heard "{" ".join(blk)}" ref_first "{ref[0]}"')
        if ok: bad.append(('negative', name))
    for name, blk, ref in TAIL_POSITIVE:
        ok = CS.legal_end(blk, ref)
        print(f'POSITIVE tail {name} {"legal" if ok else "ILLEGAL"}   heard "{" ".join(blk)}" ref_last "{ref[-1]}"')
        if not ok: bad.append(('positive-tail', name))
    for name, blk, ref in TAIL_NEGATIVE:
        ok = CS.legal_end(blk, ref)
        print(f'NEGATIVE tail {name} {"LEGAL (BAD)" if ok else "illegal"}   heard "{" ".join(blk)}" ref_last "{ref[-1]}"')
        if ok: bad.append(('negative-tail', name))
    print('SELF-TEST', 'ok' if not bad else f'FAILED {bad}')
    return 0 if not bad else 1

# --- insertion positives for the n..n+2 window (gate: 8 rows, 16 row-editions) ---
def test_insertions():
    cases=[('012082','12',82,['واسال','اهل','الكتب']),
           ('013009','13',9,['عالم','الغيب','والشهاده']),
           ('013023','13',23,['جنات','تغري','من','تحتها'])]
    for name,s,a,blk in cases:
        ref=CS.TEXT[s][a-1]
        ok=CS.legal_head(blk,ref)
        print('POSITIVE insertion %s heard=%s ref=%s -> %s'%(name,blk[0],ref[0],ok))
        assert ok, name

def test_window_bound():
    # A window widened past n+2 would admit a spill: the four reference letters survive in
    # order with three letters inserted between them, so a 7-letter window scores 8/11=0.727
    # while every window of n..n+2 tops out at 0.6. legal_head must stay False: the bound is
    # a bound, not a hope.
    import difflib
    ref=['وسلم','الله','على']; h=list(CS._letters(['واسالام']))
    n=len(CS._letters(ref[:1]))
    def best(ws):
        b=0.0
        for w in ws:
            if len(h)<=w: b=max(b,difflib.SequenceMatcher(None,h,CS._letters(ref[:1])).ratio()); break
            for i in range(len(h)-w+1):
                b=max(b,difflib.SequenceMatcher(None,h[i:i+w],CS._letters(ref[:1])).ratio())
        return b
    wide=round(best((n,n+1,n+2,n+3,n+4)),3); bound=round(best((n,n+1,n+2)),3)
    ok=CS.legal_head(['واسالام'],ref)
    print('NEGATIVE window bound n=%d bound=%.3f wide=%.3f legal_head=%s'%(n,bound,wide,ok))
    assert wide>=0.7 and bound<0.7 and not ok

test_insertions(); test_window_bound()


def main2():
    test_insertions(); test_window_bound(); return 0


if __name__ == '__main__':
    rc = main()
    sys.exit(main2() if rc == 0 else rc)
