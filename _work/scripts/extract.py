# -*- coding: utf-8 -*-
"""Extract Buffett compilation PDF into per-document Markdown files."""
import pymupdf, re, os, glob, unicodedata

PDF = r'D:\Book\MarrBuffete\web_v31.pdf'
OUT = r'D:\Book\MarrBuffete\output'
INDRA = r'D:\Book\MarrBuffete\ocr_indra'

d = pymupdf.open(PDF)
N = d.page_count
pages = [d[i].get_text() for i in range(N)]

# overlay OCR text for image-only pages
for f in glob.glob(os.path.join(INDRA, 'p*.txt')):
    base = os.path.basename(f)
    idx = int(re.search(r'\d+', base).group())
    txt = open(f, encoding='utf-8').read()
    if txt.strip():
        pages[idx] = txt

def clean_page(t):
    lines = t.split('\n')
    out = []
    for ln in lines:
        s = ln.strip()
        if s == 'More Compilations':
            continue
        out.append(ln.rstrip())
    # collapse 3+ blank lines
    txt = '\n'.join(out)
    txt = re.sub(r'\n{3,}', '\n\n', txt)
    return txt.strip()

def slugify(s, maxlen=60):
    s = unicodedata.normalize('NFKD', s)
    s = re.sub(r'[^\w\s-]', '', s).strip()
    s = re.sub(r'[\s_]+', '-', s)
    return s[:maxlen].strip('-') or 'untitled'

def write_doc(folder, filename, page_idxs, header=''):
    os.makedirs(os.path.join(OUT, folder), exist_ok=True)
    parts = []
    for i in page_idxs:
        t = clean_page(pages[i])
        if t:
            parts.append(t)
    body = '\n\n'.join(parts)
    path = os.path.join(OUT, folder, filename)
    with open(path, 'w', encoding='utf-8') as fh:
        if header:
            fh.write(header.rstrip() + '\n\n')
        fh.write(body + '\n')
    return path

def first_lines(i, n=400):
    return ' '.join(pages[i].split())[:n]

MONTHS = r'(January|February|March|April|May|June|July|August|September|October|November|December)'
DATE_RE = re.compile(MONTHS + r'\s+\d{1,2}(?:st|nd|rd|th)?,?\s+(19\d\d|20\d\d)')

results = []

# ---------- 1. Partnership letters 1957-1970 : pages 7..158 ----------
starts = []
for i in range(7, 159):
    t = pages[i].strip()
    first = t.split('\n')[0].strip() if t else ''
    if re.match(r'^\d{4}\s+Letter\b', first) or first.upper().startswith('BUFFETT PARTNERSHIP'):
        starts.append(i)
starts.append(159)  # divider page ends section
print('partnership segments:', len(starts)-1, 'start pages:', starts[:-1])
for k in range(len(starts)-1):
    a, b = starts[k], starts[k+1]
    seg_pages = list(range(a, b))
    head = first_lines(a, 500)
    m = re.search(r'\b(19[5-6]\d)\s+Letter', head)
    if m:
        year = m.group(1); label = f'{year} Letter'
    else:
        m2 = DATE_RE.search(head)
        if m2:
            yr = m2.group(2)
            mon = m2.group(1)[:3]
            day = re.search(r'(\d{1,2})(?:st|nd|rd|th)?', head[m2.start():m2.start()+20]).group(1)
            label = f'{yr}-{mon}-{int(day):02d}'
            year = yr
        else:
            label = f'segment-{a}'; year = 'unknown'
    # slug from first meaningful heading
    hm = re.search(r'Letter\s*\n?\s*([A-Z][^\n]{3,60})', pages[a])
    slug = slugify(label)
    fname = f'{slug}.md'
    used = set()
    base = fname
    cnt = 2
    while fname in used or os.path.exists(os.path.join(OUT, '01-partnership-letters', fname)):
        fname = base.replace('.md', f'-{cnt}.md'); cnt += 1
    used.add(fname)
    hdr = f'# Buffett Partnership Letter — {label}\n\n*Source: web_v31.pdf, pages {a+1}-{b} (PDF page indices {a}-{b-1})*'
    p = write_doc('01-partnership-letters', fname, seg_pages, hdr)
    results.append((p, a, b, label))

# ---------- 2. Unpublished Berkshire letters 1969-1976 : pages 160..187 ----------
ustarts = [i for i in range(160, 188) if re.search(r'Berkshire Hathaway Letter (19\d\d)', pages[i])]
ustarts.append(188)
print('unpublished segments:', len(ustarts)-1, ustarts[:-1])
for k in range(len(ustarts)-1):
    a, b = ustarts[k], ustarts[k+1]
    yr = re.search(r'Berkshire Hathaway Letter (19\d\d)', pages[a]).group(1)
    fname = f'{yr}-letter.md'
    hdr = f'# Berkshire Hathaway Letter {yr} (unpublished compilation)\n\n*Source: web_v31.pdf, PDF page indices {a}-{b-1}*'
    p = write_doc('02-berkshire-unpublished-letters', fname, list(range(a, b)), hdr)
    results.append((p, a, b, f'Berkshire {yr}'))

# ---------- 3. Published Berkshire letters 1977-2022 : pages 188..1219 ----------
text = ''
page_of_pos = []
pos = 0
for i in range(188, 1219):  # page 1219 is the transcripts divider
    page_of_pos.append((pos, i))
    text += pages[i] + '\n'
    pos = len(text)

# (page 1219 divider excluded above)

sal = re.compile(r'To the (?:Stock|Share)holders of Berkshire Hathaway Inc\.\s*:')
matches = list(sal.finditer(text))
print('berkshire salutation matches:', len(matches))
# Each letter's masthead "BERKSHIRE HATHAWAY INC." + date sits immediately
# before the salutation; pull the boundary back to include it in the new letter.
raw_starts = []
for m in matches:
    s = m.start()
    window = text[max(0, s-400):s]
    idx = window.rfind('BERKSHIRE HATHAWAY INC.')
    if idx != -1:
        cand = max(0, s-400) + idx
        between = text[cand:s]
        # masthead block must not contain signature words; otherwise it's a
        # running footer and we keep the boundary at the salutation
        if 'Chairman' not in between and 'Warren E. Buffett' not in between:
            s = cand
    raw_starts.append(s)
bounds = raw_starts + [len(text)]
letters = []
for k in range(len(matches)):
    seg = text[bounds[k]:bounds[k+1]]
    # find start page
    start_page = None
    for ppos, pi in page_of_pos:
        if ppos <= bounds[k]:
            start_page = pi
        else:
            break
    letters.append((bounds[k], bounds[k+1], start_page, seg))

def seg_year(seg):
    # Berkshire letters are signed in Feb/Mar of the year AFTER the fiscal
    # year they report, so signature_year - 1 is the reliable label.
    # signature = date shortly before 'Chairman of the Board'
    sig_iter = list(re.finditer(MONTHS + r'\s+\d{1,2}(?:st|nd|rd|th)?,?\s+(19\d\d|20\d\d)', seg))
    chair_iter = list(re.finditer(r'Chairman of the Board', seg))
    for cm in reversed(chair_iter):
        for sm in reversed(sig_iter):
            if sm.start() < cm.start() and cm.start() - sm.end() < 200:
                return str(int(sm.group(2)) - 1)
    if sig_iter:
        return str(int(sig_iter[-1].group(2)) - 1)
    head = ' '.join(seg.split())[:2000]
    m = re.search(r'(?:net worth|earnings|book value|gain|loss|increase|decrease)[^.]{0,80}?\b(19[7-9]\d|20[0-2]\d)\b', head, re.I)
    if m:
        return m.group(1)
    m = re.search(r'(?:in|during|of)\s+(19[7-9]\d|20[0-2]\d)\b', head)
    if m:
        return m.group(1)
    return None

# For each segment we need page ranges: map char offsets to page indices
# rebuild with explicit page spans
def offset_to_page(off):
    # binary search
    lo, hi = 0, len(page_of_pos)-1
    ans = page_of_pos[0][1]
    while lo <= hi:
        mid = (lo+hi)//2
        if page_of_pos[mid][0] <= off:
            ans = page_of_pos[mid][1]; lo = mid+1
        else:
            hi = mid-1
    return ans

# Letters are strictly ordered FY1977..FY2022 with FY2020 absent from this
# compilation (45 segments). Assign years by ordinal position.
year_seq = [str(y) for y in range(1977, 2020)] + ['2021', '2022']
assert len(year_seq) == len(letters), (len(year_seq), len(letters))

used_years = {}
for k,(s,e,sp,seg) in enumerate(letters):
    yr = year_seq[k]
    # clean segment text: drop running headers and excess blanks
    seg_clean = '\n'.join(ln for ln in seg.split('\n') if ln.strip() != 'More Compilations')
    body = re.sub(r'\n{3,}', '\n\n', seg_clean).strip()
    cnt = used_years.get(yr, 0) + 1
    used_years[yr] = cnt
    fname = f'{yr}-letter.md' if cnt == 1 else f'{yr}-letter-{cnt}.md'
    hdr = f'# Berkshire Hathaway Shareholder Letter — FY{yr}\n\n*Source: web_v31.pdf, PDF page indices {offset_to_page(s)}-{offset_to_page(e-1) if e-1 < len(text) else 1219}*'
    p = write_doc('03-berkshire-shareholder-letters', fname, [], hdr + '\n' + body)
    results.append((p, offset_to_page(s), offset_to_page(min(e-1,len(text)-1)), f'Berkshire letter {yr}'))

# ---------- 4. Annual meeting transcripts 1994-2020 : pages 1220..4435 ----------
# segment boundaries: pages containing 'Session - YYYY Meeting' header OR 2020 parts
theads = []
for i in range(1220, 4436):
    t = pages[i]
    if re.search(r'(?:Morning|Afternoon)\s+Session\s*-\s*(?:19|20)\d\d\s+Meeting', t):
        yr = re.search(r'(?:19|20)\d\d', t[t.find('Session'):t.find('Session')+60]).group()
        theads.append((i, yr))
# group consecutive same-year segments
segs = []
cur_year = None; cur_start = None
for i, yr in theads:
    if yr != cur_year:
        if cur_year is not None:
            segs.append((cur_year, cur_start, prev_end))
        cur_year = yr; cur_start = i
    prev_end = i
segs.append((cur_year, cur_start, 4435))
# fix: segment end = next segment's first header page - 1
fixed = []
for k,(yr,s,e) in enumerate(segs):
    # find next header page after s
    nxt = 4436
    for i2,y2 in theads:
        if i2 > s:
            nxt = i2; break
    # but afternoon header is mid-year; we merged same year already so 'segs' entries are per-year runs
    fixed.append((yr,s,e))
# Actually simpler: per-year runs where each year has AM page then PM page; boundaries = year changes
runs = []
cur = None
for i, yr in theads:
    if cur is None or cur[0] != yr:
        if cur: runs.append(cur)
        cur = [yr, i, i]
    else:
        cur[2] = i
if cur: runs.append(cur)
# each run: start=first header page, but previous year's content ends at page before this run's first header
# run covers from its first header page to page before next run's first header
for k,(yr,s,lasthead) in enumerate(runs):
    end = (runs[k+1][1]-1) if k+1 < len(runs) else 4435
    fname = f'{yr}-annual-meeting.md'
    hdr = f'# Berkshire Hathaway Annual Meeting Transcript {yr}\n\n*Source: web_v31.pdf, PDF page indices {s}-{end}*'
    p = write_doc('04-annual-meeting-transcripts', fname, list(range(s, end+1)), hdr)
    results.append((p, s, end, f'Meeting {yr}'))

# ---------- 5. 2020 virtual meeting : 4386..4435 ----------
p = write_doc('04-annual-meeting-transcripts', '2020-annual-meeting-virtual.md',
              list(range(4386, 4436)),
              '# Berkshire Hathaway 2020 Annual Meeting (Virtual) — Full Transcript\n\n*Source: web_v31.pdf, PDF page indices 4386-4435*')
results.append((p, 4386, 4435, 'Meeting 2020 virtual'))

# ---------- 6. Op-eds / articles : 4437..4509 ----------
ops = [
    (4437, 4438, 'The-Security-I-Like-Best-1951'),
    (4439, 4439, 'A-Letter-to-the-Editor-Real-Estate-Acquisitions-1962'),
    (4440, 4451, 'How-Inflation-Swindles-the-Equity-Investor-1977'),
    (4452, 4454, 'You-Pay-a-Very-High-Price-for-a-Cheery-Consensus-1979'),
    (4455, 4455, 'What-We-Can-Learn-from-Phil-Fisher-1987'),
    (4456, 4458, 'Early-Fears-about-Index-Futures-1987'),
    (4459, 4471, 'The-Bill-and-Warren-Show-1998'),
    (4472, 4479, 'Mr-Buffett-on-the-Stock-Market-1999'),
    (4480, 4480, 'What-I-Learned-in-Business-School-2001'),
    (4481, 4489, 'Warren-Buffett-on-the-Stock-Market-2001'),
    (4490, 4495, 'Americas-Growing-Trade-Deficit-2003'),
    (4496, 4498, 'Billionaire-Shares-2007'),
    (4499, 4500, 'Buy-American-I-Am-2008'),
    (4501, 4503, 'Our-Country-has-Faced-Far-Worse-Travails-2009'),
    (4504, 4505, 'Rating-Agencies-Still-Under-the-Spotlight-2010'),
    (4506, 4507, 'The-50-Billion-Decision-2012'),
    (4508, 4509, 'The-Genius-of-America-2018'),
]
for a,b,slug in ops:
    head = first_lines(a, 200)
    # extract title+date for header
    hdr = f'# {slug.replace("-"," ")}\n\n*Source: web_v31.pdf, PDF page indices {a}-{b}*'
    p = write_doc('05-op-eds-articles', slug + '.md', list(range(a,b+1)), hdr)
    results.append((p, a, b, slug))

# ---------- 7. Misc letters & notes : 4511..4564 ----------
misc = [
    (4511, 4513, 'walter-schloss-letters', 'Walter Schloss Letters (1975, 1994) — scanned, OCR by Indra'),
    (4514, 4526, 'the-superinvestors-of-graham-and-doddsville-1984', 'The Superinvestors of Graham-and-Doddsville (1984) — scanned, OCR by Indra'),
    (4527, 4530, 'jeff-raikes-to-warren-buffett-1997', 'Email: Jeff Raikes to Warren Buffett re Microsoft and Life (8/17/1997)'),
    (4531, 4531, 'warren-buffett-response-to-jeff-raikes-1997', 'Email: Warren Buffett response to Jeff Raikes (8/21/1997)'),
    (4532, 4541, 'berkshire-hathaway-an-owners-manual-1999', "Berkshire Hathaway Inc. An Owner's Manual (Jan 1999)"),
    (4542, 4542, 'foreword-poor-charlies-almanack', "Foreword: Poor Charlie's Almanack"),
    (4543, 4543, 'letter-to-leon-cooperman-2007', 'Letter to Leon Cooperman on Henry Singleton and Loew\'s (11/23/2007)'),
    (4544, 4544, 'letter-to-leon-cooperman-2018', 'Letter to Leon Cooperman on Omega hedge fund conversion (7/23/2018)'),
    (4545, 4545, 'foreword-security-analysis-6th-ed', 'Foreword: Security Analysis (6th Ed.)'),
    (4546, 4549, 'letter-to-henry-paulson-2008', 'Letter to Henry Paulson on TARP (Oct 2008) — scanned, OCR by Indra'),
    (4550, 4564, 'berkshire-past-present-and-future', 'Berkshire — Past, Present and Future'),
]
for a,b,slug,title in misc:
    hdr = f'# {title}\n\n*Source: web_v31.pdf, PDF page indices {a}-{b}*'
    p = write_doc('06-misc-letters-and-notes', slug + '.md', list(range(a,b+1)), hdr)
    results.append((p, a, b, slug))

# ---------- 8. Charlie Rose interviews : 4566..4838 ----------
crose = [
    (4566, 4582, 'warren-buffett-with-bill-and-melinda-gates-2006'),
    (4583, 4603, 'warren-buffett-pt1-2006'),
    (4604, 4624, 'warren-buffett-pt2-2006'),
    (4625, 4644, 'warren-buffett-the-gift-2006'),
    (4645, 4665, 'warren-buffett-2007'),
    (4666, 4682, 'warren-buffett-2008'),
    (4683, 4706, 'warren-buffett-2009'),
    (4707, 4721, 'the-600-billion-challenge-2010'),
    (4722, 4741, 'warren-buffett-2011-aug'),
    (4742, 4756, 'warren-buffett-2011-sep'),
    (4757, 4779, 'tap-dancing-to-work-2012'),
    (4780, 4796, 'warren-howard-g-and-howard-w-buffett-2013'),
    (4797, 4805, 'remembering-don-keough-2015'),
    (4806, 4821, 'the-giving-pledge-2015'),
    (4822, 4838, 'bill-gates-and-warren-buffett-2017'),
]
for a,b,slug in crose:
    hdr = f'# Charlie Rose Interview — {slug}\n\n*Source: web_v31.pdf, PDF page indices {a}-{b}*'
    p = write_doc('07-charlie-rose-interviews', slug + '.md', list(range(a,b+1)), hdr)
    results.append((p, a, b, slug))

# ---------- front matter ----------
p = write_doc('00-front-matter', '00-front-matter.md', list(range(0,7)),
              '# Warren Buffett Through the Years — Front Matter\n\n*Source: web_v31.pdf, PDF page indices 0-6*')
results.append((p,0,6,'front matter'))

print('\nDONE. Files written:', len(results))
for r in results[:10]:
    print(r[0])
