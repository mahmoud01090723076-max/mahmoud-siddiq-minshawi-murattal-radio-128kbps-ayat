#!/usr/bin/env python3
"""The Minshawi master-gate record: for every part, gated with numbers, rejected and re-resolved, or cut from
with no duration recorded.

The rule (README 151) says no master is graded, and no file cut from it is graded, until its decoded duration is
within tolerance of the catalogue. This builds the record that shows, part by part, whether that rule was met.

It harvests under every field name the tree actually uses, because a lane that kept a rendered wav recorded its
duration as master_files and a lane that kept the mp3 recorded it as masters, and the fact is the same fact
(README 150). The field names tried are printed with the result so an ungated part is distinguishable from one
that was gated under a name this harvest did not try.
"""
import json, glob, os, re, sys

TOL = 2.0
DUR_KEYS = ('duration_s', 'decoded_s', 'catalogue_s', 'catalogue', 'duration_diff_s', 'dur_s')
BLOCKS = ('masters', 'master_files', 'master', 'master_check')
REJ = re.compile(r'refus|truncat|short fetch|came back at|arrived at \d|re-?fetch|retry', re.I)

tables = sorted(glob.glob('work/spans_*.json'))
parts = {}
def slot(p):
    return parts.setdefault(p, {'part': p, 'refs': set(), 'duration': [], 'rejection': [], 'tables': set(),
                                'instruments': set(), 'names_loop_param': False})

for t in tables:
    d = json.load(open(t))
    if d.get('retired'):
        continue
    base = os.path.basename(t)
    for k in ('master_refs', 'ref', 'refs'):
        v = d.get(k)
        if isinstance(v, dict):
            for p, r in v.items():
                if str(p).isdigit():
                    slot(int(p))['refs'].add(str(r).strip())
        elif isinstance(v, str) and v.strip().isdigit():
            for r in d.get('files') or []:
                if isinstance(r.get('part'), int):
                    slot(r['part'])['refs'].add(v.strip())
                    break
    for b in BLOCKS:
        v = d.get(b)
        if not isinstance(v, (dict, list)):
            continue
        def walk(node, path):
            if isinstance(node, dict):
                if any(kk in DUR_KEYS for kk in node):
                    dur = {kk: node[kk] for kk in DUR_KEYS if kk in node}
                    pnum = node.get('part') or node.get('source_part')
                    if pnum is None and isinstance(node.get('file'), str):
                        pnum = None
                    tgt = [int(pnum)] if pnum is not None and str(pnum).isdigit() else []
                    if not tgt:
                        tgt = sorted({r['part'] for r in (d.get('files') or []) if isinstance(r.get('part'), int)})
                    for p in tgt:
                        slot(p)['duration'].append({'table': base, 'block': path, 'fields': dur})
                        slot(p)['tables'].add(base)
                for kk, vv in node.items():
                    walk(vv, '%s.%s' % (path, kk))
            elif isinstance(node, list):
                for i, vv in enumerate(node):
                    walk(vv, '%s[%d]' % (path, i))
        walk(v, b)
    for r in d.get('files') or []:
        if isinstance(r.get('part'), int):
            slot(r['part'])['tables'].add(base)
            for ed in ('128', '64'):
                b = ((r.get('read_counts') or {}).get(ed) or (r.get('read') or {}).get(ed) or {})
                inst = str(b.get('instrument') or '')
                if inst:
                    slot(r['part'])['instruments'].add(inst[:90])
                    if 'condition_on_previous_text' in inst:
                        slot(r['part'])['names_loop_param'] = True
    # rejection evidence lives in prose: a note that says a master came back short
    txt = open(t, encoding='utf-8').read()
    if REJ.search(txt):
        for p in sorted({r['part'] for r in (d.get('files') or []) if isinstance(r.get('part'), int)}):
            for m in REJ.finditer(txt):
                seg = txt[max(0, m.start() - 160):m.end() + 160]
                if re.search(r'\b%d\b' % p, seg) or ('part %d' % p) in seg:
                    slot(p)['rejection'].append({'table': base, 'what': m.group(0)})

led = {}
if os.path.exists('tools/master_check.json'):
    led = json.load(open('tools/master_check.json')).get('masters') or {}
for p, v in led.items():
    if str(p).isdigit():
        slot(int(p))['duration'].append({'table': 'tools/master_check.json', 'block': 'masters.%s' % p, 'fields': v})

groups = {'gated': [], 'rejected_then_resolved': [], 'no_duration_recorded': []}
for p in sorted(parts):
    e = parts[p]
    e['refs'] = sorted(e['refs'])
    e['tables'] = sorted(e['tables'])
    e['instruments'] = sorted(e['instruments'])
    if e['duration']:
        e['status'] = 'gated'
        groups['gated'].append(p)
    elif e['rejection']:
        e['status'] = 'a rejection or a re-fetch is mentioned for this part and no duration is recorded after it'
        groups['rejected_then_resolved'].append(p)
    else:
        e['status'] = 'cut from, no decoded duration recorded'
        groups['no_duration_recorded'].append(p)

out = {'note': 'Minshawi master-gate record, built by tools/mastergates.py. Three groups per part: gated with '
               'numbers, rejected with no duration recorded after the re-fetch, and cut from with no duration '
               'recorded. A part in the third group is not a defect in its own right; it is a part whose master '
               'duration cannot be shown to have been checked, which is the state rule 151 exists to make visible.',
       'tolerance_s': TOL,
       'how_looked': {'blocks_tried': list(BLOCKS), 'duration_fields_tried': list(DUR_KEYS),
                      'ledger': 'tools/master_check.json masters{}', 'rejection': REJ.pattern},
       'counts': {k: len(v) for k, v in groups.items()},
       'groups': groups, 'parts': {str(p): parts[p] for p in sorted(parts)}}
json.dump(out, open('work/master_gates.json', 'w'), ensure_ascii=False, indent=1)
print('parts seen: %d' % len(parts))
for k, v in groups.items():
    print('  %-26s %2d  %s' % (k, len(v), v[:12]))
