"""Count flagged files and their classification across every spans file on a branch.

    python3 tools/adjudicate_report.py --ref origin/main [--json-out FILE]

A flag is counted once per read block that raised it, so the totals are per edition.

Classification form, recorded per block:

  per_file         the block's `adjudicated` map names the file and states a category
  block_assertion  the block states one category for all of its flags, and does not name them
                   one by one. Legal for legacy blocks; from tonight a block assertion must
                   also list the flagged file names inside the block.
  open             neither, so nobody has said what this flag is

Categories are keyword reads of the stated text: recogniser, boundary_fault, truncated_read,
source_gap, unclassified. The output is a count to check against the spans, not a verdict.
"""
import argparse, json, re, subprocess


def sh(c):
    return subprocess.run(c, shell=True, capture_output=True, text=True).stdout


def classify(text):
    """Read a category off a stated sentence. Negations are stripped first, because the common
    block assertion is "recogniser word-splits at a correct boundary; none truncated" and a
    plain keyword scan reads that as a boundary fault."""
    t = (text or '').lower()
    for neg in ('at a correct boundary', 'correct boundary', 'none truncated',
                'nothing truncated', 'not truncated', 'no boundary fault', '0 truncated',
                'no boundary', 'no quiet run', 'no legal boundary'):
        t = t.replace(neg, ' ')
    if 'source gap' in t: return 'source_gap'
    if 'repeat' in t: return 'reciter_repeat'
    if 'recognis' in t or 'recognizer' in t or 'heard' in t or 'mangl' in t or 'respell' in t \
       or 'cleared' in t or 'word-split' in t: return 'recogniser'
    if 'truncat' in t or 'stopped' in t or 'chunk' in t: return 'truncated_read'
    if 'boundary' in t or 'misjoin' in t or 'neighbour' in t or 'neighbor' in t: return 'boundary_fault'
    return 'unclassified'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ref', default='origin/main')
    ap.add_argument('--json-out')
    a = ap.parse_args()
    names = [n for n in sh('git ls-tree -r --name-only %s' % a.ref).split()
             if re.match(r'work/spans_.*\.json$', n)]
    totals, forms, rows = {}, {}, []
    for n in sorted(names):
        d = json.loads(sh('git show %s:%s' % (a.ref, n)) or '{}')
        blocks = [(k, v) for k, v in d.items() if k == 'read' or k.startswith('read_')]
        cats, openf, form_here = {}, [], []
        for k, v in blocks:
            if not isinstance(v, dict) or not v.get('flagged'):
                continue
            adj = v.get('adjudicated') or {}
            prose = ' '.join(str(v.get(x) or '') for x in ('flagged_note', 'method', 'note'))
            first = re.split(r'[;.]', prose.strip())[0] if prose.strip() else ''
            states_category = classify(first) != 'unclassified'
            named = [f for f in v['flagged'] if f.replace('.mp3', '') in prose]
            if adj:
                form = 'per_file'
            elif named and len(named) == len(v['flagged']):
                form = 'per_file_prose'
            elif states_category and not named:
                form = 'block_assertion'
            else:
                form = 'open'
            form_here.append((k, form))
            forms[form] = forms.get(form, 0) + 1
            block_cat = classify(first) if form == 'block_assertion' else None
            for f in v['flagged']:
                if f in adj:
                    c = classify(str(adj[f]))
                elif block_cat:
                    c = block_cat
                elif f.replace('.mp3', '') in prose:
                    stem = f.replace('.mp3', '')
                    for sent in re.split(r'[;.]', prose):
                        if stem in sent:
                            c = classify(sent)
                            break
                    else:
                        c = 'unclassified'
                else:
                    c = 'open'
                    openf.append((k, f))
                cats[c] = cats.get(c, 0) + 1
                totals[c] = totals.get(c, 0) + 1
        rows.append({'spans': n, 'surah': d.get('surah'), 'by_category': cats,
                     'forms': form_here, 'open': openf})
    out = {'totals': totals, 'block_forms': forms, 'files': rows}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if a.json_out:
        json.dump(out, open(a.json_out, 'w'), ensure_ascii=False, indent=1)


main()
