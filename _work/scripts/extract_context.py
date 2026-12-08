# -*- coding: utf-8 -*-
"""Extract top-frequency words + example sentences for contextual glossing."""
import os, re, json, collections

BASE = r'D:\Book\MarrBuffete\output'
TOP_N = 1200
EX_N = 2

# load wordmap canonical mapping (reuse logic: simple suffix strip won't match;
# instead recompute entries presence is hard -> approximate by surface token)
# We will gloss surface tokens; canonicalization handled at JS level anyway.
word_re = re.compile(r"[A-Za-z]+(?:['’][a-z]+)?")
freq = collections.Counter()
examples = collections.defaultdict(list)

STOP = set('''the a an and or but of to in on for with at by from as is are was were be been being
do does did have has had having i you he she it we they me him her us them my your his its our their
this that these those there here what which who whom whose when where why how all any both each few more most
other some such no nor not only own same so than too very can will just should now would could may might must
shall about into over after under again further then once out up down off'''.split())

def sentences(text):
    # join hard-wrapped lines into paragraphs first
    paras = re.split(r'\n\s*\n', text)
    for p in paras:
        p = ' '.join(p.split())
        if len(p) < 20:
            continue
        # split into sentences
        for s in re.split(r'(?<=[.!?])\s+(?=[A-Z“"])', p):
            s = s.strip()
            if 30 <= len(s) <= 400:
                yield s

for root, dirs, files in os.walk(BASE):
    dirs.sort()
    for fn in sorted(files):
        if not fn.endswith('.md') or fn == 'README.md':
            continue
        raw = open(os.path.join(root, fn), encoding='utf-8').read()
        body = re.sub(r'^#\s+.*\n', '', raw, count=1)
        body = re.sub(r'^\*Source:[^\n]*\*\n', '', body)
        for s in sentences(body):
            for w in word_re.findall(s):
                wl = w.lower().replace('’', "'")
                if wl in STOP or len(wl) < 3:
                    continue
                freq[wl] += 1
                if len(examples[wl]) < EX_N:
                    examples[wl].append(s)

PROPER = set('''warren buffett charlie munger berkshire omaha ben graham david dodd
sees sawyer gorat qwest blue chip national illinois rockford cornhusker lakeland
texas kansas cypress kerklings usx bb bpl wrg c w e j k'''.split())

# pick top N by frequency within a useful band, require >= 8 occurrences
cands = [(w, c) for w, c in freq.most_common()
         if c >= 8 and w not in PROPER and "'" not in w and c <= 3200]
cands = cands[:TOP_N]
print('candidates:', len(cands))

out = [{'w': w, 'freq': c, 'ex': examples[w]} for w, c in cands]
with open(r'D:\Book\MarrBuffete\ctx_words.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print('written ctx_words.json')

# examples for top 3000 tokens (1 sentence each) for tooltip context
ex_out = {}
for w, c in freq.most_common(3000):
    if w in STOP or "'" in w or len(w) < 3:
        continue
    if examples[w]:
        ex_out[w] = examples[w][0][:220]
with open(r'D:\Book\MarrBuffete\examples.json', 'w', encoding='utf-8') as f:
    json.dump(ex_out, f, ensure_ascii=False, separators=(',', ':'))
print('examples.json:', len(ex_out))
for w, c in cands[:20]:
    print(w, c)
