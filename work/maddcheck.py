#!/usr/bin/env python3
# ANALYSIS ONLY - not part of any publish, gate or cut path. Nothing outside work/ imports this file
# (checked by rg over the tree; the only other mention is README prose).
# What it does: Classifies a stretch from the signal alone: held madd (f0 spread <= 12 Hz over >= 0.4 s), recitation (f0 moving tens of Hz inside half a second), or neither. Its negative result is that a splice at the reciter's own pitch is the same acoustic object as a held madd.
"""Tell a held madd from recitation from something that is neither, from the signal alone.

A transcript cannot do this: Whisper writes «اشتركوا في القناة» over a held madd, and the madd is the
reciter. The discriminator is the fundamental: recitation moves f0 tens of hertz inside half a second,
a madd holds it inside a few hertz for a second or more, and a foreign recording - an announcement, a
sting, a music bed - does neither at a reciter's pitch.

Per 40 ms frame: rms, f0 by autocorrelation (with an octave guard against the half/double errors that
a plain argmax makes), and spectral flatness. A region is then classified by the f0 spread over its
voiced frames:
  madd         spread <= 12 Hz and at least 0.4 s of voiced frames
  recitation   spread >= 40 Hz
  other        in between - the class that needs a human ear

Usage: maddcheck.py FILE [--start S --end S] [--json]
"""
import argparse, json, subprocess
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('file')
ap.add_argument('--start', type=float, default=None)
ap.add_argument('--end', type=float, default=None)
ap.add_argument('--json', action='store_true')
a = ap.parse_args()
SR, FRAME = 16000, 0.04
HOP = int(SR * FRAME)


def load(p, t0=None, t1=None):
    cmd = ['ffmpeg', '-v', 'error']
    if t0 is not None:
        cmd += ['-ss', '%.3f' % t0]
    cmd += ['-i', p]
    if t0 is not None and t1 is not None:
        cmd += ['-t', '%.3f' % (t1 - t0)]
    cmd += ['-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, dtype=np.float32).astype(np.float64)


def frames(x):
    out = []
    win = np.hanning(HOP)
    for i in range(len(x) // HOP):
        f = x[i * HOP:(i + 1) * HOP]
        r = float(np.sqrt((f ** 2).mean()))
        fc = f - f.mean()
        ac = np.correlate(fc, fc, 'full')[len(fc) - 1:]
        lo, hi = int(SR / 400), int(SR / 70)
        f0 = None
        if hi < len(ac) and ac[0] > 0:
            k = lo + int(np.argmax(ac[lo:hi]))
            if ac[k] > 0.3 * ac[0]:
                f0 = SR / k
                # octave guard: prefer the highest lag whose correlation is close to the peak
                for kk in range(k, min(hi, 2 * k)):
                    if ac[kk] > 0.85 * ac[k]:
                        f0 = SR / kk
                        break
        m = np.abs(np.fft.rfft(f * win)) + 1e-12
        out.append((r, f0, float(np.exp(np.log(m).mean()) / m.mean()), i * FRAME))
    return out


def classify(path, t0=None, t1=None, voiced=0.005):
    x = load(path, t0, t1)
    fr = frames(x)
    v = [(f0, t) for r, f0, fl, t in fr if f0 and r > voiced]
    if len(v) < 10:
        return {'file': path, 'class': 'no_voiced_audio', 'voiced_s': round(len(v) * FRAME, 2)}
    f0s = np.array([p for p, _ in v])
    med = float(np.median(f0s))
    keep = np.abs(f0s - med) < 0.35 * med
    f0s = f0s[keep]
    spread = float(f0s.max() - f0s.min()) if len(f0s) else 0.0
    dur = len(v) * FRAME
    if spread <= 12 and dur >= 0.4:
        c = 'madd'
    elif spread >= 40:
        c = 'recitation'
    else:
        c = 'other'
    return {'file': path, 'start': t0, 'end': t1, 'class': c,
            'f0_median': round(med, 1), 'f0_spread': round(spread, 1),
            'voiced_s': round(dur, 2),
            'flatness_median': round(float(np.median([fl for r, f0, fl, t in fr if r > voiced])), 4),
            'rms_median': round(float(np.median([r for r, f0, fl, t in fr if r > voiced])), 4)}


r = classify(a.file, a.start, a.end)
if a.json:
    print(json.dumps(r, ensure_ascii=False))
else:
    print('%-44s %-12s f0 %.1f spread %.1f Hz voiced %.2f s flat %.4f rms %.4f'
          % (a.file.split('/')[-1], r['class'], r.get('f0_median', 0), r.get('f0_spread', 0),
             r.get('voiced_s', 0), r.get('flatness_median', 0), r.get('rms_median', 0)))
