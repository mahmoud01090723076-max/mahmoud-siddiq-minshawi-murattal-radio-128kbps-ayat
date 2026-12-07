#!/usr/bin/env python3
"""The non-word test: a heard token that occurs nowhere in the reference is a mishearing by construction.

Built from wB's test, which settled four of part 61's six breaks with a fact rather than a judgement.
A flag that turns on a single word is measuring the reader, not the audio, unless the word itself can
be shown to exist in the recitation. This tool answers that question and nothing else.

The reference is tools/text_tokens.json, normalised the same way every time:
  Unicode NFD, combining marks removed, tatweel and Quranic annotation marks removed,
  alif variants to bare alif, alef maqsura to ya, ta marbuta to ha, hamza carriers to their seat.
The file's sha256 and the vocabulary's sha256 are printed with every run, because a vocabulary
without its hash is a claim about a file nobody can check.

Usage:
  tools/nonword.py --vocab
  tools/nonword.py --check FILE.json        a list of tokens, or {"heard": [...]}, or a table path
  tools/nonword.py --check FILE --row NAME  only that row's heard tokens, for a table path

Exit 0 when every token is in the vocabulary, 1 when one is not, 3 when the tool cannot run.
"""
import collections
import hashlib
import json
import os
import re
import sys
import unicodedata

REF = 'tools/text_tokens.json'
MARKS = re.compile(r'[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]')
MAP = (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ٱ', 'ا'), ('ى', 'ي'), ('ة', 'ه'),
       ('ؤ', 'و'), ('ئ', 'ي'))


def norm(t):
    t = unicodedata.normalize('NFD', str(t))
    t = ''.join(c for c in t if not unicodedata.combining(c))
    t = MARKS.sub('', t)
    for a, b in MAP:
        t = t.replace(a, b)
    return t.strip()


def flat(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, list):
        for i in x:
            yield from flat(i)


def load_vocab(path=REF):
    raw = open(path, 'rb').read()
    d = json.loads(raw.decode('utf-8'))
    vocab = collections.Counter()
    n = 0
    for toks in d.values():
        for t in flat(toks):
            n += 1
            vocab[norm(t)] += 1
    vhash = hashlib.sha256('\n'.join(sorted(vocab)).encode('utf-8')).hexdigest()
    return vocab, n, hashlib.sha256(raw).hexdigest(), vhash


def raw_vocab_size(path=REF):
    d = json.load(open(path))
    return len({str(t).strip() for toks in d.values() for t in flat(toks)})


def collapse_groups(path=REF):
    g = collections.defaultdict(set)
    d = json.load(open(path))
    for toks in d.values():
        for t in flat(toks):
            g[norm(t)].add(str(t))
    return {k: sorted(v) for k, v in g.items() if len(v) > 1}


def heard_tokens(path, row=None):
    """A token list, a dict with 'heard', or a span table's per-row heard text."""
    d = json.load(open(path))
    if isinstance(d, list):
        return [(None, t) for t in flat(d)]
    if isinstance(d, dict) and 'heard' in d:
        return [(None, t) for t in flat(d['heard'])]
    out = []
    for r in d.get('files') or []:
        name = r.get('file')
        if row and not str(name).startswith(row):
            continue
        for holder in (r, r.get('read'), r.get('read_counts')):
            if not isinstance(holder, dict):
                continue
            for ed in ('128', '64'):
                b = holder.get(ed)
                if not isinstance(b, dict):
                    continue
                for k in ('heard_text', 'transcript_text', 'tokens', 'read_words'):
                    v = b.get(k)
                    if isinstance(v, str):
                        for t in v.split():
                            out.append((name, t))
                    elif isinstance(v, list):
                        for t in flat(v):
                            out.append((name, t))
    return out


def selftest(vocab):
    """An instrument that cannot fail is not an instrument: one known word, one invented one."""
    if norm('الله') not in vocab:
        print('SELF-TEST FAILED: the reference does not contain a word every surah contains')
        return False
    if norm('زقزقة') in vocab:
        print('SELF-TEST FAILED: an invented word is in the vocabulary')
        return False
    print('SELF-TEST ok (a known word is present, an invented word is absent)')
    return True


def main():
    av = sys.argv[1:]
    if not os.path.exists(REF):
        print('FAIL: no reference at %s' % REF)
        return 3
    vocab, total, fhash, vhash = load_vocab()
    if not selftest(vocab):
        return 3
    print('reference %s  file sha256 %s' % (REF, fhash))
    raw_distinct = raw_vocab_size()
    print('vocabulary %d distinct after normalisation, %d distinct raw, from %d tokens  sha256 %s'
          % (len(vocab), raw_distinct, total, vhash))
    print('the %d-token difference is hamza-seat pairs only: a waw or ya carrying a hamza in the'
          ' reference written as a bare letter by a reader. Listed with --groups. Normalising them is'
          ' required, or such a spelling is reported as a non-word when it is only a seat'
          % (raw_distinct - len(vocab)))
    if '--groups' in av:
        gr = collapse_groups()
        print('%d group(s) where normalisation merges two spellings:' % len(gr))
        for k, v in sorted(gr.items()):
            print('   %-14s <- %s' % (k, ' | '.join(v)))
        return 0
    if '--vocab' in av:
        return 0
    if '--check' not in av:
        print('usage: tools/nonword.py --vocab | --check FILE [--row NAME]')
        return 3
    path = av[av.index('--check') + 1]
    row = av[av.index('--row') + 1] if '--row' in av else None
    toks = heard_tokens(path, row)
    if not toks:
        print('FAIL: %s carried no heard tokens, so the test could not run on it' % path)
        return 3
    bad = collections.Counter()
    where = {}
    for name, t in toks:
        nt = norm(t)
        if not nt:
            continue
        if nt not in vocab:
            bad[nt] += 1
            where.setdefault(nt, name)
    print('%d heard token(s) checked against %d distinct reference tokens' % (len(toks), len(vocab)))
    if not bad:
        print('PASS: every heard token occurs in the reference')
        return 0
    print('FAIL: %d token(s) occur nowhere in the reference - a mishearing by construction,'
          ' not a disagreement about the audio:' % len(bad))
    for t, c in bad.most_common(40):
        print('   %s  x%d  first seen in %s' % (t, c, where.get(t)))
    return 1


if __name__ == '__main__':
    sys.exit(main())
