"""Are the two editions two encodes, or one encode in two directories?

Byte size is the discriminator: a real 64k encode of the same audio is about half the bytes of its
128k twin, while a copied file is identical to the byte. ffprobe bit_rate confirms it on the copies.
This matters because every argument that rests on "the editions agree" is unavailable on a part
where both directories hold one encode.
"""
import collections, json, os, subprocess, sys

A = '/tmp/build/r128'
B = '/tmp/build/r64'


def part_of(mapping, s, a):
    for e in mapping:
        if e['s1'] <= s <= e['s2']:
            if s == e['s1'] and a < e['a1']:
                continue
            if s == e['s2'] and e['a2'] and a > e['a2']:
                continue
            return e['part']
    return None


def bit_rate(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=bit_rate',
                        '-of', 'csv=p=0', path], capture_output=True, text=True)
    return r.stdout.strip()


def main():
    mapping = json.load(open(os.path.join(A, 'tools', 'map.json')))
    files = sorted(f for f in os.listdir(A) if f.endswith('.mp3'))
    same, half, other = [], 0, 0
    per = collections.defaultdict(lambda: collections.Counter())
    for f in files:
        pb = os.path.join(B, f)
        if not os.path.exists(pb):
            per[part_of(mapping, int(f[:3]), int(f[3:6]))]['missing'] += 1
            continue
        sa, sb = os.path.getsize(os.path.join(A, f)), os.path.getsize(pb)
        p = part_of(mapping, int(f[:3]), int(f[3:6]))
        if sa == sb:
            same.append(f); per[p]['identical'] += 1
        elif 0.4 < sb / sa < 0.6:
            half += 1; per[p]['half'] += 1
        else:
            other += 1; per[p]['other'] += 1
    print('files %d: identical byte size %d, half size %d, other %d' % (len(files), len(same), half, other))
    one = [p for p, c in per.items() if c['identical'] and not c['half']]
    real = [p for p, c in per.items() if c['half'] and not c['identical']]
    mixed = [p for p, c in per.items() if c['identical'] and c['half']]
    print('parts: %d with a real 64k encode, %d holding one encode in both directories %s, %d mixed %s'
          % (len(real), len(one), sorted(one, key=str), len(mixed), sorted(mixed, key=str)))
    for f in same[:3] + same[-2:]:
        print('   %s %s bytes both, 64k dir bit_rate %s' % (f, os.path.getsize(os.path.join(A, f)),
                                                           bit_rate(os.path.join(B, f))))
    print('   edition independence is unavailable on the parts named above; any claim resting on the')
    print('   editions agreeing does not hold there. Duration agreeing to the millisecond is expected')
    print('   either way, because duration comes from the cut plan and both editions share it; that is')
    print('   why duration agreement is not the test and byte size is.')
    print('   The copied files are being re-encoded and re-read, so this condition is temporary: surahs')
    print('   012 and 013 carry provisional 64k verdicts until those reads are redone. When the byte sizes')
    print('   separate, this section says so and the independence argument becomes available again.')


if __name__ == '__main__':
    main()
