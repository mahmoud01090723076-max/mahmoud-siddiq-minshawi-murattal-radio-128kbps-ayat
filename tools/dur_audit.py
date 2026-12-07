import json
import os
import glob
import re

MAP = json.load(open('/tmp/build/r128/tools/map.json'))


def dur(path, kbps):
    """CBR duration from the file size, which is what these editions are: 128k and 64k
    constant bitrate. Good to a few hundredths of a second on a 30-minute master, and it
    needs no decoder for six thousand files."""
    n = os.path.getsize(path)
    return n * 8.0 / (kbps * 1000.0)


def files_by_ayah(repo):
    out = {}
    for f in glob.glob(os.path.join(repo, '*.mp3')):
        m = re.match(r'^(\d{3})(\d{3})\.mp3$', os.path.basename(f))
        if m:
            out[(int(m.group(1)), int(m.group(2)))] = f
    return out


def in_part(part, key):
    return (part['s1'], part['a1']) <= key <= (part['s2'], part['a2'])


r128 = files_by_ayah('/tmp/build/r128')
r64 = files_by_ayah('/tmp/build/r64')
print('files: 128k %d, 64k %d' % (len(r128), len(r64)))
print('%4s %9s %10s %10s %8s %s' % ('part', 'catalogue', 'del 128k', 'del 64k', 'gap128', 'flag'))
bad = []
for part in MAP:
    cat = part.get('sec')
    d128 = sum(dur(p, 128) for k, p in r128.items() if in_part(part, k))
    d64 = sum(dur(p, 64) for k, p in r64.items() if in_part(part, k))
    gap = cat - d128 if cat else None
    flag = ''
    if not d128 and not d64:
        flag = 'no files'
    elif gap is not None and gap > 60:
        flag = 'GAP %0.1f s unexplained by preamble+closing' % gap
        bad.append((part['part'], cat, d128, d64, gap))
    print('%4d %9s %10.1f %10.1f %8s %s' % (part['part'], cat, d128, d64,
                                            ('%0.1f' % gap) if gap is not None else '-', flag))
print()
print('parts flagged: %d %s' % (len(bad), bad))
