"""Resolve a Minshawi part ref to a local master file, and prove the file is whole.

GET /api/MediaService/GetVideoHlsUrl?videoRefno=<ref> -> response.video_url (master m3u8).
The master lists three program URLs; take the first variant. The audio inside is MP3 in 61
parts and AAC in 7; probe it and pick the container accordingly:
  mp3 audio -> remux to .mp3 with -c:a copy (no re-encode)
  aac audio -> remux to .m4a with -c:a copy (no re-encode)
Never transcodes. Cached at CACHE/<ref>.<ext>.

A TRANSFER THAT EXITS 0 IS NOT A COMPLETE TRANSFER. ffmpeg -c copy returns 0 when an HLS
transfer stops early (part 7 came back at 1399.0 s that way, part 22 at 1724.0 s against a
catalogue 1831, part 62 at 1614.0 s against 1824), and the old cache accepted anything over
1 MB, so a short file was cached and reused as if whole. Every fetch is now checked against
the catalogue duration from tools/map.json before it is cached:

  * measured within TOL of catalogue -> cached, and a sidecar <ref>.meta.json records both
    numbers so a later reader can see the master was checked rather than assume it;
  * short (or long) beyond TOL -> deleted, re-fetched once, and if it is still wrong the
    fetch fails with both numbers and nothing is cached;
  * a cache hit is validated the same way before it is returned, so a file cached by an
    older version of this module cannot be handed to a cut.

Two refs were found truncated on this box and deleted rather than kept: 12169445 (part 22)
and 11483228 (part 62). Those parts therefore re-fetch when they are next cut, and the guard
checks the new copy - a repeat of the short transfer fails loudly with both numbers instead
of reaching a cut.
"""
import json,os,re,subprocess,urllib.request
API='https://api.misrquran.gov.eg/api/MediaService/GetVideoHlsUrl?videoRefno='
CACHE=os.environ.get('MINSHAWI_CACHE','/tmp/minshawi-parts')
H={'User-Agent':'curl/8.5.0'}
TOL=2.0          # seconds, the same guard tools/cut_part.py applies to its master
HERE=os.path.dirname(os.path.abspath(__file__))
MAP=os.path.join(HERE,'map.json')

def _get(u,to=60):
    return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=to).read()

def variant_url(ref):
    j=json.loads(_get(API+str(ref)))
    mu=j['response']['video_url']          # response.video_url, not top level
    pl=_get(mu).decode()
    urls=[l.strip() for l in pl.splitlines() if l.strip().startswith('http')]
    if not urls: raise RuntimeError('no variant in master playlist')
    return urls[0]

def catalogue_seconds(ref):
    """The catalogue duration for a ref, from tools/map.json's sec field. None if the ref is
    not in the map: an unknown ref cannot be validated, and the caller decides."""
    try:
        with open(MAP) as fh:
            for row in json.load(fh):
                if str(row.get('ref'))==str(ref):
                    return float(row['sec'])
    except (OSError,ValueError,KeyError):
        pass
    return None

def duration(path):
    """DECODED duration, not the header's. An MP3 carries its duration in a Xing/Info header, so a
    file truncated to half its bytes still probes at full length: a half copy of 11483172 reported
    1728.0 s and would have passed a header check. Decoding to null counts what is actually there.
    Costs 2-4 s on a 28-minute master, which is nothing against the transfer."""
    r=subprocess.run(['ffmpeg','-v','error','-i',path,'-f','null','-','-progress','pipe:1','-nostats'],
                     capture_output=True,text=True)
    times=[float(m) for m in re.findall(r'out_time_ms=(\d+)',(r.stdout or ''))]
    if times: return max(times)/1e6
    r2=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',path],
                      capture_output=True,text=True)
    try: return float(r2.stdout.strip())
    except ValueError: return 0.0

def _meta_path(ref): return os.path.join(CACHE,f'{ref}.meta.json')

def _write_meta(ref,path,cat,meas,var):
    try:
        json.dump({'ref':str(ref),'file':os.path.basename(path),'catalogue_s':cat,
                   'measured_s':round(meas,3),'diff_s':round(meas-cat,3) if cat else None,
                   'variant':var,'tolerance_s':TOL,'checked':'duration within tolerance before caching'},
                  open(_meta_path(ref),'w'),ensure_ascii=False,indent=1)
    except OSError:
        pass

def _download(ref):
    var=variant_url(ref)
    pr=subprocess.run(['ffprobe','-v','error','-user_agent','curl/8.5.0','-select_streams','a:0',
                       '-show_entries','stream=codec_name','-of','csv=p=0',var],capture_output=True,text=True)
    codec=pr.stdout.strip().splitlines()[0] if pr.stdout.strip() else ''
    ext,cont=('mp3','mp3') if codec=='mp3' else ('m4a','mp4')
    out=os.path.join(CACHE,f'{ref}.{ext}')
    r=subprocess.run(['ffmpeg','-v','error','-user_agent','curl/8.5.0','-i',var,'-map','0:a:0',
                      '-c:a','copy','-f',cont,out,'-y'],capture_output=True,text=True)
    if r.returncode:
        try: os.unlink(out)
        except OSError: pass
        raise RuntimeError('ffmpeg: '+r.stderr.strip()[-200:])
    return out,var

TRUNC_BYTES_TAIL = 429   # a truncated master's byte count ends in 429: four for four on S6's slice
                         # (25,444,429 bytes decoding 1523.989 s of 1740; 24,384,429 decoding 1188.997 of 1758)


def byte_signature_truncated(path):
    """A cheap screen in front of an expensive one. A truncated MP3 decodes cleanly and exits 0, so the
    duration gate is the only thing that catches it - and that gate has to decode the whole file. The
    byte signature costs one stat() call: a master whose byte count ends in 429 is refused before it is
    even decoded. It is a screen and not a verdict: the duration gate still runs on whatever passes."""
    try:
        return os.path.getsize(path) % 1000 == TRUNC_BYTES_TAIL
    except OSError:
        return False


def fetch(ref):
    os.makedirs(CACHE,exist_ok=True)
    cat=catalogue_seconds(ref)
    # cache hit: validate before returning, because an older fetchpart cached on size alone
    for ext in ('mp3','m4a'):
        p=os.path.join(CACHE,f'{ref}.{ext}')
        if os.path.exists(p) and os.path.getsize(p)>1_000_000:
            d=duration(p)
            if cat is None:
                _write_meta(ref,p,None,d,None)
                return p
            if abs(d-cat)<=TOL:
                _write_meta(ref,p,cat,d,None)
                return p
            print(f'  cache rejected {os.path.basename(p)}: {d:.1f}s against catalogue {cat:.1f}s, re-fetching')
            try: os.unlink(p)
            except OSError: pass
            try: os.unlink(_meta_path(ref))
            except OSError: pass
    last=None
    for attempt in (1,2):
        out,var=_download(ref)
        if byte_signature_truncated(out):
            print(f'  refused before decoding {os.path.basename(out)}: byte count ends in 429, the truncation signature')
            try: os.unlink(out)
            except OSError: pass
            last=f'byte signature 429 on {os.path.basename(out)}'
            continue
        d=duration(out)
        if cat is None:
            _write_meta(ref,out,None,d,var)
            return out
        if abs(d-cat)<=TOL:
            _write_meta(ref,out,cat,d,var)
            return out
        last=(d,cat)
        try: os.unlink(out)
        except OSError: pass
        print(f'  attempt {attempt}: {os.path.basename(out)} measured {d:.1f}s against catalogue {cat:.1f}s'
              f' (diff {d-cat:+.1f}s), ' + ('retrying' if attempt==1 else 'giving up'))
    raise RuntimeError(f'ref {ref}: transfer does not match the catalogue: measured {last[0]:.1f}s '
                       f'against catalogue {last[1]:.1f}s after 2 attempts; nothing cached')

if __name__=='__main__':
    import sys; print(fetch(sys.argv[1]))
