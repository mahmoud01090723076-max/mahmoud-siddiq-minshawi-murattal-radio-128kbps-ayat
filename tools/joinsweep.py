"""Join sweep: every seam between consecutive delivered files, measured on the
delivered audio itself (decoded gapless, so A's last sample and B's first sample
are adjacent in the master).

For each seam: width and depth of the quiet run at the recorded cut, then the
longest and deepest quiet run within +/-SIDE seconds, with the speech duration
between them (a short speech bridge means a pause inside the same ayah; a long
one means the next ayah's boundary).

  python3 joinsweep.py --repo ~/audit/128 --json out.json [--surahs 86-114]
"""
import json,os,sys,glob,argparse,subprocess
import numpy as np
from concurrent.futures import ThreadPoolExecutor
WIN=0.01; TH=-45.0; SR=48000; S=480; SIDE=6.0
HERE=os.path.dirname(os.path.abspath(__file__))
MAP=None            # set from --map in main(); tools/map.json by default
_TT=None
_PM=None
def part_map():
    """Exact (surah,ayah) -> part map, from map.json plus text_tokens.json.

    A range test is wrong for a part that carries a single surah: the s1 test then swallows the
    following parts' ayat of the same surah (parts 2-5, 7, 9, 10, 12, 13, 15, 17, 18, 21-23, 25,
    27, 32, 44 in map.json). Three seams were misclassified by it: 028088 to 029000 was excluded
    as a part boundary when both files are in part 45 and contiguous, and two real part boundaries
    were measured as if contiguous."""
    global _PM
    if _PM is not None: return _PM
    m={}
    for p in MAP:
        for S_ in range(p['s1'], p['s2']+1):
            lo = p['a1'] if S_==p['s1'] else 1
            hi = p['a2'] if S_==p['s2'] else (len(_TT[str(S_)]) if _TT else p['a2'])
            for A_ in range(lo, hi+1): m[(S_,A_)]=p['part']
    _PM=m
    return m
def part_of(S_,A):
    return part_map().get((S_, 1 if A==0 else A))
def env(path):
    r=subprocess.run(['ffmpeg','-v','error','-i',path,'-ac','1','-ar',str(SR),'-f','s16le','-'],capture_output=True)
    a=np.frombuffer(r.stdout[:len(r.stdout)//2*2],dtype='<i2').astype(np.float32)
    n=(len(a)//S)*S
    if n==0: return np.zeros(0)
    x=a[:n].reshape(-1,S).astype(np.float64)
    return 10*np.log10(np.maximum((x*x).mean(axis=1),1.0)/32768.0**2+1e-12)
def qruns(db):
    q=db<TH
    if not q.any(): return []
    d=np.diff(q.astype(np.int8))
    st=list(np.where(d==1)[0]+1); en=list(np.where(d==-1)[0]+1)
    if q[0]: st=[0]+st
    if q[-1]: en=en+[len(q)]
    return list(zip(st,en))
def seam(dbA,dbB):
    K=int(SIDE/WIN)
    ta=dbA[-K:] if len(dbA)>=K else dbA
    hb=dbB[:K] if len(dbB)>=K else dbB
    w=np.concatenate([ta,hb]); J=len(ta)
    rs=qruns(w); out=dict(window_truncated=(len(dbA)<K or len(dbB)<K))
    jr=None
    for r in rs:
        if r[0]<=J-1 and J<=r[1]-1: jr=r; break
    if jr is None:
        out.update(junction=False,width=0.0,depth=None,
                   db_before=round(float(w[max(0,J-1)]),1),db_after=round(float(w[min(len(w)-1,J)]),1))
    else:
        out.update(junction=True,width=round((jr[1]-jr[0])*WIN,3),depth=round(float(w[jr[0]:jr[1]].min()),1),
                   depth_mean=round(float(w[jr[0]:jr[1]].mean()),1),
                   run_start=round((jr[0]-J)*WIN,3),run_end=round((jr[1]-J)*WIN,3))
    alts=[]
    for r in rs:
        if jr is not None and r==jr: continue
        wi=(r[1]-r[0])*WIN; dep=float(w[r[0]:r[1]].min())
        if jr is None: bridge=0.0
        elif r[0]>=jr[1]: bridge=sum(1 for k in range(jr[1],r[0]) if w[k]>=TH)*WIN
        else: bridge=sum(1 for k in range(r[1],jr[0]) if w[k]>=TH)*WIN
        alts.append(dict(width=round(wi,3),depth=round(dep,1),dist=round(min(abs(r[0]-J),abs(r[1]-J))*WIN,3),
                         bridge_s=round(bridge,2),at_edge=bool(r[0]<=0 or r[1]>=len(w))))
    alts.sort(key=lambda a:-a['width'])
    out['alts']=alts[:3]
    if alts:
        b=alts[0]; out.update(best_width=b['width'],best_depth=b['depth'],best_dist=b['dist'],
                               best_bridge=b['bridge_s'],best_at_edge=b['at_edge'])
    return out
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--repo',required=True); ap.add_argument('--surahs'); ap.add_argument('--json')
    ap.add_argument('--workers',type=int,default=8)
    ap.add_argument('--map',help='map.json for part boundaries; defaults to the one beside this script')
    ap.add_argument('--tokens',help='text_tokens.json for exact ayah ranges; defaults to the one beside this script')
    a=ap.parse_args()
    global MAP
    MAP=json.load(open(a.map or os.path.join(HERE,'map.json')))
    global _TT
    tp=a.tokens or os.path.join(HERE,'text_tokens.json')
    if os.path.exists(tp): _TT=json.load(open(tp))
    lo,hi=(1,114)
    if a.surahs:
        x=a.surahs.split('-'); lo,hi=int(x[0]),int(x[-1])
    files=[]
    for f in sorted(glob.glob(os.path.join(a.repo,'*.mp3'))):
        b=os.path.basename(f)
        if len(b)==10 and b[3:6].isdigit() and b[:3].isdigit(): files.append((int(b[:3]),int(b[3:6]),f))
    files=[t for t in files if lo<=t[0]<=hi]
    print('files',len(files),'surahs',len(set(t[0] for t in files)),file=sys.stderr)
    with ThreadPoolExecutor(a.workers) as ex:
        envs=dict(zip([t[2] for t in files],ex.map(lambda t: env(t[2]),files)))
    rows=[]
    for i in range(len(files)-1):
        s1,a1,f1=files[i]; s2,a2,f2=files[i+1]
        p1,p2=part_of(s1,a1),part_of(s2,a2)
        cls='same_surah' if s2==s1 else ('next_surah' if s2==s1+1 else 'gap_missing_surahs')
        rec=dict(surah=s1,ayah=a1,file=os.path.basename(f1),next=os.path.basename(f2),
                 part=p1,next_part=p2,cls=cls)
        if cls=='gap_missing_surahs':
            rec['measured']=False; rec['why']='surahs %d..%d not delivered'%(s1+1,s2-1)
        elif p1!=p2:
            rec['measured']=False; rec['why']='part boundary %d->%d'%(p1,p2)
        else:
            rec['measured']=True; rec.update(seam(envs[f1],envs[f2]))
        rows.append(rec)
    if a.json: json.dump(rows,open(a.json,'w'),ensure_ascii=False,indent=1)
    ins=[r for r in rows if r['measured']]
    ws=sorted(r['width'] for r in ins if r.get('width',0)>0)
    dep=sorted(r['depth'] for r in ins if r.get('depth') is not None)
    print('seams',len(rows),'| measured',len(ins),
          '| part-boundary excluded',sum(1 for r in rows if not r['measured'] and r['cls']!='gap_missing_surahs'),
          '| gap excluded',sum(1 for r in rows if r['cls']=='gap_missing_surahs'))
    print('junction width  min %.2f p10 %.2f median %.2f p90 %.2f max %.2f'%(ws[0],ws[len(ws)//10],ws[len(ws)//2],ws[9*len(ws)//10],ws[-1]))
    print('junction depth  min %.1f median %.1f max %.1f'%(dep[0],dep[len(dep)//2],dep[-1]))
    hard=[r for r in ins if r.get('width',0)==0]
    print('HARD no quiet run at the cut:',len(hard))
    for r in hard[:15]: print('   ',r['file'],'->',r['next'],'db',r.get('db_before'),r.get('db_after'))
    thin=[r for r in ins if 0<r['width']<0.25]
    print('THIN <0.25 s:',len(thin))
    for r in thin[:15]: print('   ',r['file'],'->',r['next'],r['width'])
    near=[r for r in ins if r.get('best_width') and r['width']>0 and r['best_width']-r['width']>=0.4 and r['best_width']>=1.5*r['width']]
    print('NEARBY better (>=+0.40 s and >=1.5x):',len(near))
    for r in sorted(near,key=lambda r:-(r['best_width']-r['width']))[:15]:
        print('    %s->%s  w %.2f d %.1f | best %.2f d %.1f at %+.2f s, speech between %.2f s'%(
            r['file'],r['next'],r['width'],r['depth'],r['best_width'],r['best_depth'],r['best_dist'],r['best_bridge']))
main()
