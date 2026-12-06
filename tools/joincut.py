"""Place a cut at the midpoint of the measured quiet run that lies inside the gap two
blocks leave, so a cut can never land inside speech. Envelope: 10 ms RMS windows at 48 kHz
from the master. Candidates are the maximal runs below TH that fall entirely within the
gap; the longest wins, tie-broken by the lowest mean level. If the gap holds no run, the
join is refused rather than moved somewhere else."""
import subprocess,math,array,sys,json
TH=-45.0
def env(P,t0,dur,sr=48000,win=0.01):
    r=subprocess.run(['ffmpeg','-v','error','-ss',f'{t0:.3f}','-i',P,'-t',f'{dur:.3f}','-ac','1','-ar',str(sr),'-f','s16le','-'],capture_output=True)
    a=array.array('h'); a.frombytes(r.stdout[:len(r.stdout)//2*2])
    w=int(sr*win); db=[]
    for i in range(0,len(a)-w,w):
        s=0
        for v in a[i:i+w]: s+=v*v
        db.append(10*math.log10(max(s/w,1)/32768**2+1e-12))
    return db,t0,win
def quiet_runs(db,t0,win):
    runs=[];i=0
    while i<len(db):
        j=i
        while j<len(db) and (db[j]<TH)==(db[i]<TH): j+=1
        if db[i]<TH: runs.append({'start':t0+i*win,'end':t0+j*win,'dur':(j-i)*win,'mean':sum(db[i:j])/(j-i),'min':min(db[i:j])})
        i=j
    return runs
def pick(P,hint,gap=None,win=2.0,min_dur=0.15,pad=0.02):
    """gap=(end of the previous block, start of the next block). Candidates are confined to
    it: a quieter dip inside a speech block is not a candidate, however low its mean."""
    if gap:
        lo,hi=max(0.0,gap[0]-pad),gap[1]+pad
    else:
        lo,hi=max(0.0,hint-win),hint+win
    if hi-lo<min_dur: return None
    db,t0,w=env(P,lo,(hi-lo))
    runs=[r for r in quiet_runs(db,t0,w) if r['dur']>=min_dur and r['start']>=lo-1e-6 and r['end']<=hi+1e-6]
    if not runs: return None
    runs.sort(key=lambda r:(-r['dur'],r['mean']))
    r=runs[0]; r['mid']=round((r['start']+r['end'])/2,3); r['n_candidates']=len(runs)
    return r
if __name__=='__main__':
    P=sys.argv[1]; hints=[float(x) for x in sys.argv[2:]]
    for h in hints:
        r=pick(P,h)
        print(h, '->', (f"mid {r['mid']:.3f} run {r['start']:.2f}-{r['end']:.2f} {r['dur']:.2f}s mean {r['mean']:.1f} min {r['min']:.1f} candidates {r['n_candidates']}" if r else 'NO QUIET RUN'))
