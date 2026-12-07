"""Serial ASR of a block with retry. Returns normalized tokens."""
import subprocess,os,re,tempfile,time
_norm_re=re.compile(r'[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]')
def norm(s):
    s=s.replace('\ufeff','')
    s=_norm_re.sub('',s)
    s=re.sub(r'[\u0622\u0623\u0625\u0671]','\u0627',s)
    s=s.replace('\u0649','\u064A').replace('\u0629','\u0647').replace('\u0621','')
    # Persian/Urdu letter shapes: same letter, different code point. Left unfolded they
    # score zero against the Uthmani text and can steal or split an ayah.
    s=s.replace('\u06CC','\u064A').replace('\u06D2','\u064A')   # farsi yeh, yeh barree
    s=s.replace('\u06A9','\u0643')                                  # keheh
    s=s.replace('\u06C1','\u0647').replace('\u06C0','\u0647').replace('\u06C2','\u0647')  # heh goal/yeh above/heh hamza above
    return [w for w in re.split(r'\s+',s) if w]
CPU_THREADS = 4   # pinned on purpose; see the note below
class ASR:
    def __init__(self,model='small',cpu_threads=CPU_THREADS):
        from faster_whisper import WhisperModel
        # ctranslate2 resolves cpu_threads=0 (the default) to a thread count it derives
        # itself, and it does not honour the container's cgroup: measured on a box where
        # nproc, os.cpu_count() and sched_getaffinity all said 1, a two-second decode ran
        # at a peak of 5 threads. The number it picks varies by host even between identical
        # CPU models (6 on one Xeon 6975P-C, 5 on others), and thread count changes
        # floating-point reduction order, which flips near-ties deterministically per host.
        # So a count taken unpinned is comparable to nothing, not even to itself on another
        # box. The value 4 is a choice, not a measurement: what matters is that it is the
        # same everywhere. Record it in every instrument string alongside faster_whisper,
        # ctranslate2, the weights hash and the CPU model.
        self.m=WhisperModel(model,device='cpu',compute_type='int8',cpu_threads=cpu_threads)
        self.cpu_threads=cpu_threads
    def block(self,P,t0,t1,retries=2):
        last=None
        for k in range(retries+1):
            wav=tempfile.mktemp(suffix='.wav')
            subprocess.run(['ffmpeg','-v','error','-ss',f'{t0:.3f}','-i',P,'-t',f'{max(0.2,t1-t0):.3f}','-ac','1','-ar','16000',wav,'-y'],capture_output=True)
            try:
                segs,info=self.m.transcribe(wav,language='ar',vad_filter=False, condition_on_previous_text=False)
                txt=' '.join(s.text.strip() for s in segs).strip()
                os.unlink(wav)
                if txt: return norm(txt),txt
                last='empty'
            except Exception as e:
                last=str(e)[:120]
                try: os.unlink(wav)
                except: pass
            time.sleep(1.5*(k+1))
        return [],('FAILED:'+str(last))
