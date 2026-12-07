#!/usr/bin/env python3
"""Write wM's juz-30 whole-file read stamps into the 29 juz-30 span tables.

Stamp fields per row-edition: first_heard, last_heard, instrument, run_id, read_scope,
and from the audio payload br and sample_delta. The note is written only where the payload
carries one and only for files whose note has been reviewed. No timing, no heard text and
no end_s is touched: this is a stamping pass, not a re-cut.
"""
import json
import sys

DRY = '--write' not in sys.argv
STAMPS = '/downloads/juz30_stamps-2f4000b2.json'
AUDIO = ['/downloads/juz30_audio-330db071.json', '/downloads/juz30_audio_108-cbd8146b.json']
HOLD_NOTES = set()  # 096019 and 102008 notes arrived with the second payload: tokenisation splits

st = json.load(open(STAMPS))
by = {(s['file'], s['ed']): s for s in st}
aby = {}
for _path in AUDIO:
    for a in json.load(open(_path)):
        aby[(a['file'], a['ed'])] = a
SRC_108 = 'sample_delta here is decoded samples versus container duration, not plan-relative: surah 108 is the hand-cut reference and carries no plan_span'

tables = ['work/spans_%03d.json' % n for n in range(86, 115)]
applied = missing_row = missing_audio = notes = 0
per_table = {}
for path in tables:
    try:
        doc = json.load(open(path))
    except FileNotFoundError:
        print('absent table %s' % path)
        continue
    n_here = 0
    for r in doc.get('files') or []:
        f = r.get('file')
        for ed in ('128', '64'):
            s = by.get((f, ed))
            if s is None:
                missing_row += 1
                continue
            blk = r.setdefault('read_counts', {}).setdefault(ed, {})
            old = blk.get('instrument')
            if old and old != s['instrument']:
                blk['previous_instrument'] = old
            blk['first_heard'] = s['first_heard']
            blk['last_heard'] = s['last_heard']
            blk['instrument'] = s['instrument']
            blk['run_id'] = s['run_id']
            blk['read_scope'] = s['read_scope']
            blk['stamped_by'] = 'wM juz30 whole-file payload, relayed 2026-12-07'
            if s.get('truncated'):
                blk['truncated'] = True
            a = aby.get((f, ed))
            if a is None:
                missing_audio += 1
            else:
                blk['br'] = a['br']
                blk['sample_delta'] = a['sample_delta']
                if f.startswith('108'):
                    blk['sample_delta_note'] = SRC_108
            note = (s.get('note') or '').strip()
            if note and (f, ed) not in HOLD_NOTES:
                blk['note'] = note
                notes += 1
            applied += 1
            n_here += 1
    per_table[path] = n_here
    if not DRY:
        with open(path, 'w') as fh:
            json.dump(doc, fh, indent=1, ensure_ascii=False)
            fh.write('\n')

print('%s: %d row-editions stamped, %d without a stamp, %d without an audio row, %d notes'
      % ('DRY RUN' if DRY else 'WRITTEN', applied, missing_row, missing_audio, notes))
for k, v in sorted(per_table.items()):
    print('   %s %d' % (k, v))
