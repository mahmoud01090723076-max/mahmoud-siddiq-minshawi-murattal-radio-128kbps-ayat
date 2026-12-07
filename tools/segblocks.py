"""Split an audio region into speech blocks at quiet runs >= GAP seconds."""
import subprocess,math,array
TH=-45.0; WIN=0.01; GAP=0.8
# A speech island shorter than this is not a recitation unit. Part 15 has three of them -
# 326.23-326.31, 535.17-535.25 and 544.72-544.82 - and at a 0.45 s grid each became a block
# of its own, so the DP could use a hundredth of a second of breath as an ayah boundary and
# broke both ends of three ayat at 6:72-74. 0.20 s is well under the shortest real ayah end
# and well over a breath, so it removes the artefact without touching a real block.
MIN_BLOCK_S=0.20
def env(P,t0,t1,sr=48000):
    r=subprocess.run(['ffmpeg','-v','error','-ss',f'{t0:.3f}','-i',P,'-t',f'{t1-t0:.3f}','-ac','1','-ar',str(sr),'-f','s16le','-'],capture_output=True)
    a=array.array('h'); a.frombytes(r.stdout[:len(r.stdout)//2*2])
    w=int(sr*WIN); db=[]
    for i in range(0,len(a)-w,w):
        s=0
        for v in a[i:i+w]: s+=v*v
        db.append(10*math.log10(max(s/w,1)/32768**2+1e-12))
    return db
def blocks(P,t0,t1,gap=GAP):
    db=env(P,t0,t1); runs=[];i=0
    while i<len(db):
        j=i
        while j<len(db) and (db[j]<TH)==(db[i]<TH): j+=1
        runs.append((db[i]<TH,t0+i*WIN,t0+j*WIN,(j-i)*WIN,sum(db[i:j])/(j-i)))
        i=j
    out=[];cur=None
    for q,s,e,d,m in runs:
        if not q:
            if cur is None: cur=[s,e]
            else: cur[1]=e
        else:
            if cur is not None and d>=gap:
                out.append(tuple(cur)); cur=None
            elif cur is not None:
                cur[1]=e
    if cur: out.append(tuple(cur))
    return out,[r for r in runs if r[0] and r[3]>=gap]

def runs_of(P,t0,t1,sr=48000):
    """The envelope once: a list of (is_quiet, start, end, dur, mean)."""
    db=env(P,t0,t1,sr); runs=[];i=0
    while i<len(db):
        j=i
        while j<len(db) and (db[j]<TH)==(db[i]<TH): j+=1
        runs.append((db[i]<TH,t0+i*WIN,t0+j*WIN,(j-i)*WIN,sum(db[i:j])/(j-i)))
        i=j
    return runs

def blocks_from_runs(runs,gap=GAP):
    out=[];cur=None
    for q,s,e,d,m in runs:
        if not q:
            if cur is None: cur=[s,e]
            else: cur[1]=e
        else:
            if cur is not None and d>=gap:
                out.append(tuple(cur)); cur=None
            elif cur is not None:
                cur[1]=e
    if cur: out.append(tuple(cur))
    return merge_blips(out)

def merge_blips(out, floor=MIN_BLOCK_S):
    """Absorb a speech island shorter than the floor into its neighbour, so it is never a block.

    The island's own quiet gap is swallowed with it: two quiet runs on either side of a breath
    are one pause, not two boundary candidates. Nothing here invents audio; the merged block
    still starts and ends where measured speech does."""
    if not out: return out
    res=[]
    for b in out:
        if res and b[1]-b[0] < floor:
            res[-1]=(res[-1][0], b[1])
        elif res and res[-1][1]-res[-1][0] < floor:
            res[-1]=(res[-1][0], b[1])
        else:
            res.append(tuple(b))
    return res

def ensure_blocks(P,t0,t1,n_segments,gaps=(0.8,0.6,0.45,0.3,0.2,0.15)):
    """Split at the coarsest gap that yields at least one block per segment.

    Short surahs run their ayat together with pauses under the 0.8 s default, so one block
    can carry two or three ayat and the DP has fewer blocks than segments. The fallback
    only ever splits at a measured quiet run; the run's own midpoint stays the join. The
    gap sequence is tried coarse to fine so a part that is fine at 0.8 s is untouched."""
    runs=runs_of(P,t0,t1)
    out=blocks_from_runs(runs,gaps[0]); used=gaps[0]
    for g in gaps:
        cand=blocks_from_runs(runs,g)
        out,used=cand,g
        if len(cand)>=n_segments: break
    qr=[r for r in runs if r[0] and r[3]>=used]
    return out,qr,used
