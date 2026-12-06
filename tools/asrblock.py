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
class ASR:
    def __init__(self,model='small'):
        from faster_whisper import WhisperModel
        self.m=WhisperModel(model,device='cpu',compute_type='int8')
    def block(self,P,t0,t1,retries=2):
        last=None
        for k in range(retries+1):
            wav=tempfile.mktemp(suffix='.wav')
            subprocess.run(['ffmpeg','-v','error','-ss',f'{t0:.3f}','-i',P,'-t',f'{max(0.2,t1-t0):.3f}','-ac','1','-ar','16000',wav,'-y'],capture_output=True)
            try:
                segs,info=self.m.transcribe(wav,language='ar',vad_filter=False)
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
