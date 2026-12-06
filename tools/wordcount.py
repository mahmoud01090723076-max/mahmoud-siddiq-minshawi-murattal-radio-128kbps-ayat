#!/usr/bin/env python3
"""Word-count reconciliation for whole-file reads.

The instrument: a whole-file ASR read can pass every edge check (opens on its own
first word, ends on its own last word, last word end at the last speech end, no
neighbour words) and still have dropped an interior run of words. The transcript's
word count against the ayah's expected token count is what catches that, because a
dropped run moves the count by the length of the run.

Reference counts come from tools/text_tokens.json, the same ASR-normalised token
lists the pipeline cuts against, so both sides are in one normalisation.

Calibration (086-114, 334 files x 2 editions, every boundary independently audited):
  diff 0     : 288 / 293
  diff -1    :  17 /  15   (recogniser fused two words: "وما ادراكم الطارق", "ملقارعه")
  diff +1    :  25 /  22   (recogniser split one word: "يا ليتني", "لا ترون")
  diff +2    :   3 /   3   (107005's documented head repeat; two split pairs)
  diff +3    :   1 /   1   (114006's documented closing line)
  diff <= -2 :   0 /   0   <- the shoulder. Nothing verified-clean ever reaches it.
So a dropped run of two or more words lands outside the whole observed range.

Usage:
  python3 wordcount.py --reads p67.read.json p68.read.json --tokens tools/text_tokens.json \
      [--repo /path/to/edition] [--surahs 86-114] [--flag -2] [--overrides overrides.json] [--json out.json]

Exit status 1 if any file is flagged (missing words) or unread.
"""
import json,argparse,sys,os,glob
from collections import Counter,defaultdict

# Surahs whose first ayah is the disjoint letters. Whisper hears them as letter names or
# noise, so their token count is not a word count and the reconciliation cannot judge them;
# readcheck exempts the same ayahs for the same reason.
MUQ_SURAHS={2,3,7,10,11,12,13,14,15,19,20,26,27,28,29,30,31,32,36,38,40,41,42,43,44,45,46,50,68}

def load_reads(paths):
    R={}
    for p in paths:
        d=json.load(open(p))
        for k,v in d.items():
            if isinstance(v,dict) and 'heard' in v:
                R[k]=v            # later files win: a re-cut's read supersedes the old one
    return R

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--reads',nargs='+',required=True)
    ap.add_argument('--tokens',required=True)
    ap.add_argument('--repo',action='append',default=[],help='edition dir to check every mp3 has a read')
    ap.add_argument('--surahs',help='lo-hi')
    ap.add_argument('--flag',type=int,default=-2,help='missing-word threshold (default -2: calibrated shoulder)')
    ap.add_argument('--extra',type=int,default=4,help='extra-word threshold (default +4: above any observed split)')
    ap.add_argument('--overrides',help='JSON {file: reason} of documented content overrides to report, not flag')
    ap.add_argument('--json')
    a=ap.parse_args()
    TT=json.load(open(a.tokens))
    BAS=4                              # بسم الله الرحمن الرحيم
    R=load_reads(a.reads)
    ov=json.load(open(a.overrides)) if a.overrides else {}
    ov={k[:-4] if k.endswith('.mp3') else k:v for k,v in ov.items()}
    lo,hi=(1,114)
    if a.surahs:
        x=a.surahs.split('-'); lo,hi=int(x[0]),int(x[-1])
    rows=[]
    for k,v in R.items():
        ed,f=k.split('/')
        f=f[:-4] if f.endswith('.mp3') else f      # read keys carry the stem
        S,A=int(f[:3]),int(f[3:6])
        if not (lo<=S<=hi): continue
        exp=BAS if A==0 else len(TT[str(S)][A-1])
        heard=(v.get('heard') or '').split()
        muq=(A==1 and S in MUQ_SURAHS)
        rows.append(dict(ed=ed,file=f,surah=S,ayah=A,exp=exp,heard=len(heard),diff=len(heard)-exp,
                         muqatta=muq,truncated=bool(v.get('truncated')),text=v.get('heard') or ''))
    rows.sort(key=lambda r:(r['ed'],r['file']))
    unread=[]
    for repo in a.repo:
        ed=os.path.basename(repo.rstrip('/'))
        have={r['file'] for r in rows if r['ed']==ed}
        for f in sorted(glob.glob(os.path.join(repo,'*.mp3'))):
            b=os.path.basename(f)
            if len(b)==10 and b[3:6].isdigit() and lo<=int(b[:3])<=hi and b[:-4] not in have:
                unread.append(f'{ed}/{b}')
    flagged=[r for r in rows if r['diff']<=a.flag and not r['muqatta']]
    extra=[r for r in rows if r['diff']>=a.extra and r['file'] not in ov and not r['muqatta']]
    muq=[r for r in rows if r['muqatta'] and (r['diff']<=a.flag or r['diff']>=a.extra)]
    print('read records in range: %d (%s)'%(len(rows),', '.join('%s %d'%(e,sum(1 for r in rows if r['ed']==e)) for e in sorted({r['ed'] for r in rows}))))
    for ed in sorted({r['ed'] for r in rows}):
        c=Counter(r['diff'] for r in rows if r['ed']==ed)
        print('%s diff histogram: %s'%(ed,'  '.join('%+d:%d'%(d,c[d]) for d in sorted(c))))
    print('files with no stored read: %d%s'%(len(unread),(' -> '+', '.join(unread[:8])) if unread else ''))
    print('MISSING WORDS (diff <= %d): %d'%(a.flag,len(flagged)))
    for r in flagged:
        print('  %s/%s diff %+d (expected %d, heard %d)%s | %s'%(r['ed'],r['file'],r['diff'],r['exp'],r['heard'],
              ' [read flagged truncated]' if r['truncated'] else '',r['text'][:110]))
    print('EXTRA WORDS (diff >= %d, not a documented override): %d'%(a.extra,len(extra)))
    for r in extra:
        print('  %s/%s diff %+d | %s'%(r['ed'],r['file'],r['diff'],r['text'][:110]))
    if muq:
        print('muqatta openings, counted but never judged: %d'%len(muq))
        for r in muq[:10]: print('  %s/%s diff %+d (expected %d, heard %d)'%(r['ed'],r['file'],r['diff'],r['exp'],r['heard']))
    if ov:
        print('documented overrides seen:')
        for r in rows:
            if r['file'] in ov and r['ed']==sorted({x['ed'] for x in rows})[0]:
                print('  %s diff %+d -> %s'%(r['file'],r['diff'],ov[r['file']]))
    if a.json: json.dump(rows,open(a.json,'w'),ensure_ascii=False,indent=1)
    return 1 if (flagged or unread) else 0

if __name__=='__main__':
    sys.exit(main())
