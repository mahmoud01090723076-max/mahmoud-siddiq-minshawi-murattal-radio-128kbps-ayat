"""Resolve a Minshawi part ref to a local master file.
GET /api/MediaService/GetVideoHlsUrl?videoRefno=<ref> -> response.video_url (master m3u8).
The master lists three program URLs; take the first variant. The audio inside is MP3 in 61
parts and AAC in 7; probe it and pick the container accordingly:
  mp3 audio -> remux to .mp3 with -c:a copy (no re-encode)
  aac audio -> remux to .m4a with -c:a copy (no re-encode)
Never transcodes. Cached at CACHE/<ref>.<ext>."""
import json,os,subprocess,urllib.request
API='https://api.misrquran.gov.eg/api/MediaService/GetVideoHlsUrl?videoRefno='
CACHE=os.environ.get('MINSHAWI_CACHE','/tmp/minshawi-parts')
H={'User-Agent':'curl/8.5.0'}
def _get(u,to=60):
    return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=to).read()
def variant_url(ref):
    j=json.loads(_get(API+str(ref)))
    mu=j['response']['video_url']          # response.video_url, not top level
    pl=_get(mu).decode()
    urls=[l.strip() for l in pl.splitlines() if l.strip().startswith('http')]
    if not urls: raise RuntimeError('no variant in master playlist')
    return urls[0]
def fetch(ref):
    os.makedirs(CACHE,exist_ok=True)
    for ext in ('mp3','m4a'):
        p=os.path.join(CACHE,f'{ref}.{ext}')
        if os.path.exists(p) and os.path.getsize(p)>1_000_000: return p
    var=variant_url(ref)
    pr=subprocess.run(['ffprobe','-v','error','-user_agent','curl/8.5.0','-select_streams','a:0','-show_entries','stream=codec_name','-of','csv=p=0',var],capture_output=True,text=True)
    codec=pr.stdout.strip().splitlines()[0] if pr.stdout.strip() else ''
    ext,cont=('mp3','mp3') if codec=='mp3' else ('m4a','mp4')
    out=os.path.join(CACHE,f'{ref}.{ext}')
    r=subprocess.run(['ffmpeg','-v','error','-user_agent','curl/8.5.0','-i',var,'-map','0:a:0','-c:a','copy','-f',cont,out,'-y'],capture_output=True,text=True)
    if r.returncode: raise RuntimeError('ffmpeg: '+r.stderr.strip()[-200:])
    return out
if __name__=='__main__':
    import sys; print(fetch(sys.argv[1]))
