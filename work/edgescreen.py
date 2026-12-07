#!/usr/bin/env python3
# ANALYSIS ONLY - not part of any publish, gate or cut path. Nothing outside work/ imports this file
# (checked by rg over the tree; the only other mention is README prose).
# What it does: Head and tail acoustic screen: voiced audio at a file edge that does not look like the reciter (rms, spectral flatness, spectral centroid against the file's own middle-frame baseline).
"""Head and tail acoustic screen: voiced audio at a file's edges that does not look like the reciter.

The recogniser is not the instrument here. It produced the same phrase over two different pieces of
audio at two file tails, so a phrase cannot tell us what is there. This measures the audio instead.

For each file: decode 16 kHz mono, frame at 50 ms with no overlap, and per frame compute rms, spectral
flatness (geometric over arithmetic mean of the magnitude spectrum) and spectral centroid. The file's
own middle frames give the baseline for what the reciter sounds like in that recording - median and
median absolute deviation - so the test is relative to the file, not to a corpus-wide constant. A head
or tail frame is flagged when it is voiced (rms above the file's own speech floor) and its flatness or
centroid sits more than 3 MAD from the file's speech median. A region is reported when the flagged
frames in the first or last WINDOW seconds add up to at least MIN_SEC.

This says "voiced audio at the edge that is not the reciter", nothing about what it is.

Usage: edgescreen.py FILE... [--window 3.0] [--min-sec 1.0] [--json OUT]
"""
import argparse, json, subprocess, sys
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('files', nargs='+')
ap.add_argument('--window', type=float, default=3.0)
ap.add_argument('--min-sec', type=float, default=1.0)
ap.add_argument('--json', default=None)
a = ap.parse_args()
SR, HOP = 16000, 800


def frames(path):
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR),
                                      '-f', 'f32le', '-'], capture_output=True).stdout,
                      dtype=np.float32).astype(np.float64)
    n = len(x) // HOP
    if n < 4:
        return None
    rms, flat, cent = [], [], []
    win = np.hanning(HOP)
    for i in range(n):
        f = x[i * HOP:(i + 1) * HOP] * win
        r = float(np.sqrt((f ** 2).mean()))
        m = np.abs(np.fft.rfft(f)) + 1e-12
        flat.append(float(np.exp(np.log(m).mean()) / m.mean()))
        cent.append(float((m * np.arange(len(m))).sum() / m.sum()))
        rms.append(r)
    return np.array(rms), np.array(flat), np.array(cent)


def med_mad(v):
    m = np.median(v)
    return m, float(np.median(np.abs(v - m))) + 1e-9


def screen(path, window=3.0, min_sec=1.0):
    r = frames(path)
    if r is None:
        return {'file': path, 'error': 'too short'}
    rms, flat, cent = r
    dur = len(rms) * HOP / SR
    floor = float(np.percentile(rms, 70)) * 0.3
    mid = slice(int(len(rms) * 0.2), int(len(rms) * 0.8))
    sp = rms[mid] > floor
    if sp.sum() < 10:
        return {'file': path, 'error': 'no speech baseline'}
    fm, fd = med_mad(flat[mid][sp])
    cm, cd = med_mad(cent[mid][sp])
    out = {'file': path, 'dur': round(dur, 3), 'speech_floor': round(floor, 4),
           'flat_med': round(fm, 5), 'cent_med': round(cm, 1), 'edges': []}
    for name, sl in (('head', slice(0, int(window * SR / HOP))),
                     ('tail', slice(max(0, len(rms) - int(window * SR / HOP)), len(rms)))):
        idx = range(sl.start, sl.stop)
        flag = [i for i in idx if rms[i] > floor and
                (abs(flat[i] - fm) > 3 * fd or abs(cent[i] - cm) > 3 * cd)]
        secs = len(flag) * HOP / SR
        if secs >= min_sec:
            out['edges'].append({'where': name, 'flagged_s': round(secs, 2),
                                 'from_s': round(flag[0] * HOP / SR, 2),
                                 'to_s': round((flag[-1] + 1) * HOP / SR, 2),
                                 'mean_rms': round(float(rms[flag].mean()), 4),
                                 'mean_flat': round(float(flat[flag].mean()), 5),
                                 'mean_cent': round(float(cent[flag].mean()), 1)})
    return out


res = [screen(f, a.window, a.min_sec) for f in a.files]
for r in res:
    if 'error' in r:
        print('%-28s ERROR %s' % (r['file'].split('/')[-1], r['error']))
    elif r['edges']:
        for e in r['edges']:
            print('%-16s %-4s %5.2f s  %.2f-%.2f  rms %.4f flat %.5f cent %.0f'
                  % (r['file'].split('/')[-1], e['where'], e['flagged_s'], e['from_s'], e['to_s'],
                     e['mean_rms'], e['mean_flat'], e['mean_cent']))
    else:
        print('%-28s clean' % r['file'].split('/')[-1])
if a.json:
    json.dump(res, open(a.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
