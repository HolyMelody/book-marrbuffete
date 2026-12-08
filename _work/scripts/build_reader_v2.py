# -*- coding: utf-8 -*-
"""Build multi-file static HTML reader for the Buffett corpus.
Inline annotations: important words / proper nouns get a Chinese gloss in
parentheses at their FIRST occurrence in each document. No JS dictionary.
Output: reader/index.html + reader/css/style.css + pages/...
"""
import os, re, json, glob, html, csv

BASE = r'D:\Book\MarrBuffete\output'
WORK = r'D:\Book\MarrBuffete\_work'
OUT = r'D:\Book\MarrBuffete\reader'

# ---------- 1. corpus ----------
docs = []
for root, dirs, files in os.walk(BASE):
    dirs.sort()
    for fn in sorted(files):
        if not fn.endswith('.md') or fn == 'README.md':
            continue
        path = os.path.join(root, fn)
        rel = os.path.relpath(path, BASE)
        folder = rel.split(os.sep)[0]
        raw = open(path, encoding='utf-8').read()
        m = re.search(r'^#\s+(.+)$', raw, re.M)
        title = m.group(1).strip() if m else fn[:-3]
        body = re.sub(r'^#\s+.*\n', '', raw, count=1)
        body = re.sub(r'^\*Source:[^\n]*\*\n', '', body)
        docs.append((folder, rel, title, body.strip()))
print('docs:', len(docs))

# ---------- 2. annotation lexicon ----------
# 2a. corpus-specific contextual glosses (1200 words, AI-written)
ctx = {}
for p in glob.glob(os.path.join(WORK, 'summaries', 'ctx_glosses_*.json')):
    try:
        ctx.update(json.load(open(p, encoding='utf-8')))
    except Exception as e:
        print('ctx parse fail:', p, e)
print('ctx glosses:', len(ctx))

# 2a-ii. difficulty filter: drop basic-level words (zk/gk/CET4/CET6/KY/TEM/SAT tags
# or very high corpus frequency). Keep advanced-tagged, untagged, and domain terms.
BASIC_TAGS = {'zk', 'gk', 'cet4', 'cet6', 'ky', 'tem4', 'tem8', 'sat'}
KEEP_ALWAYS = {
 # insurance / investing jargon whose corpus meaning differs from the basic word
 'float','underwriting','underwrite','underwriter','premiums','premium','reserves',
 'reserve','surplus','ceding','cedant','facultative','treaty','treaties','retrocession',
 'reinsurance','annuity','annuitant','mortality','morbidity','lapse','lapses',
 'persistency','incurred','superfund','asbestos','subrogation','salvage','commutation',
 'statutory','runoff','investable','policyholder','policyholders','duration',
 'convexity','immunization','callable','puttable','convertible','warrant','warrants',
 'syndicate','spread','spreads','yield','yields','curve','inversion','basis',
 'default','defaults','delinquency','restructuring','bankruptcy','covenant','covenants',
 'indenture','trustee','servicer','escrow','earnout','spinoff','proxy','tender',
 'acquisition','acquisitions','merger','mergers','accretion','accretive','dilutive',
 'dilution','multiple','multiples','goodwill','intangible','intangibles','depreciation',
 'amortization','depletion','moat','moats','franchise','franchises','recurring','churn',
 'workout','workouts','arbitrage','retention',
 # core finance terms worth glossing even at CET level (context-specific senses)
 'securities','bond','bonds','equities','dividend','dividends','leverage','derivative',
 'derivatives','futures','collateral','solvency','liquidation','repurchase','buyback',
 'dilution','accretive','deferred','amortized','impairment','writeoff','writedown',
 'earnings','revenues','margin','margins','yield','valuation','portfolio','hedge',
 'hedging','notional','counterparty','settlement','annuity','experience','exposure',
 'frequency','severity','peril','perils','losses','loss','claims','claim','actuary',
 'actuarial','mortality','lapse','persistency','ceded','assumed','retro','retroactive',
 'prospective','reinsurance','underwriting','float','surplus','reserves','premium',
 'premiums','policy','policies','insured','insurer','indemnity','liability','deductible',
 'coinsurance','reinsurance','catastrophe','catastrophes','aggregate','attachment',
 'quota','facultative','treaty','treaties','cedant','reinsurer','retrocession','captive',
 'sidecar','ILS','catbond','mortgage','mortgages','delinquency','foreclosure','shortsale',
 'loan','loans','lending','borrower','borrowers','credit','credits','default','defaults',
 'chargeoff','nonperforming','restructuring','bankruptcy','debtor','creditor','priority',
 'lien','covenant','indenture','trustee','servicer','remittance','escrow','title',
 'earnout','spin-off','tracking','poison','pill','proxy','contest','activist','tender',
 'offer','acquisition','acquisitions','merger','mergers','synergy','synergies','accretion',
 'accretive','dilutive','dilution','multiple','multiples','p/e','book','net','goodwill',
 'intangible','intangibles','write-off','write-down','impairment','mark-to-market',
 'depreciation','amortization','depletion','capex','working','receivables','payables',
 'inventory','cashflow','runoff','run-off','statutory','gaap','ebitda','free','present',
 'discounted','net','irr','hurdle','compounding','compound','compounder','moat','moats',
 'economic','network','switching','pricing','power','brand','franchise','recurring',
 'subscription','retention','lifetime','unit','economics','scale','economies','scope',
 'marginal','incremental','operating','gross','combined','expense','ratio','ratios',
 'pure','exposure','tail','skew','investable','policyholder','policyholders','annuitant',
 'mortality','morbidity','lapse','lapses','persistency','ceding','retrocession','superfund',
 'asbestos','pollution','environmental','salvage','subrogation','commutation','discount',
 'yield','yields','duration','convexity','immunization','callable','puttable','convertible',
 'warrant','warrants','rights','offering','seasoned','private','placement','syndicate',
 'spread','spreads','curve','inversion','basis','libor','sofr','federal','reserve',
 'discount','window','lender','borrower','credit','credits','default','defaults',
 'delinquency','charge-off','nonperforming','restructuring','bankruptcy','chapter',
 'liquidation','priority','lien','covenant','indenture','trustee','servicer','remittance',
 'escrow','title','earnout','spin-off','tracking','poison','pill','proxy','contest',
 'activist','tender','offer','acquisition','acquisitions','merger','mergers','synergy',
 'synergies','accretion','accretive','dilutive','dilution','multiple','multiples','p/e',
 'book','net','goodwill','intangible','intangibles','write-off','write-down','impairment',
 'mark-to-market','depreciation','amortization','depletion','capex','working','receivables',
 'payables','inventory','cashflow','runoff','run-off','statutory','gaap','ebitda','free',
 'present','discounted','net','irr','hurdle','compounding','compound','compounder','moat',
 'moats','economic','network','switching','pricing','power','brand','franchise','recurring',
 'subscription','retention','lifetime','unit','economics','scale','economies','scope',
 'marginal','incremental','operating','gross','combined','expense','ratio','ratios','pure',
 'exposure','tail','skew','investable','policyholder','policyholders','annuitant','mortality',
 'morbidity','lapse','lapses','persistency','ceding','retrocession','superfund','asbestos',
 'pollution','environmental','salvage','subrogation','commutation','discount','yield',
 'yields','duration','convexity','immunization','callable','puttable','convertible',
 'warrant','warrants','rights','offering','seasoned','private','placement','syndicate',
 'spread','spreads','curve','inversion','basis','libor','sofr','federal','reserve',
 'discount','window','lender','borrower','credit','credits','default','defaults',
 'delinquency','charge-off','nonperforming','restructuring','bankruptcy','chapter',
 'liquidation','priority','lien','covenant','indenture','trustee','servicer','remittance',
 'escrow','title','earnout','spin-off','tracking','poison','pill','proxy','contest',
 'activist','tender','offer','acquisition','acquisitions','merger','mergers','synergy',
 'synergies','accretion','accretive','dilutive','dilution','multiple','multiples','p/e',
 'book','net','goodwill','intangible','intangibles','write-off','write-down','impairment',
 'mark-to-market','depreciation','amortization','depletion','capex','working','receivables',
 'payables','inventory','cashflow','runoff','run-off','statutory','gaap','ebitda','free',
 'present','discounted','net','irr','hurdle','compounding','compound','compounder','moat',
 'moats','economic','network','switching','pricing','power','brand','franchise','recurring',
 'subscription','retention','lifetime','unit','economics','scale','economies','scope',
 'marginal','incremental','operating','gross','combined','expense','ratio','ratios','pure',
 'exposure','tail','skew',
}
_need = set(ctx)
_ew = {}
_ecsv = os.path.join(WORK, 'data', 'ecdict_test.csv')
if os.path.exists(_ecsv):
    with open(_ecsv, encoding='utf-8', errors='replace', newline='') as _f:
        _r = csv.reader(_f); next(_r, None)
        for _row in _r:
            if len(_row) > 9 and _row[0].strip().lower() in _need:
                _ew[_row[0].strip().lower()] = (_row[7], _row[9])
_kept = {}
for w, g in ctx.items():
    if w in KEEP_ALWAYS:
        _kept[w] = g; continue
    tg, fr = _ew.get(w, ('', ''))
    tags = set(tg.split())
    if tags and (tags & BASIC_TAGS):
        continue
    try:
        if fr and int(fr) <= 2500:
            continue
    except ValueError:
        pass
    _kept[w] = g
ctx = _kept
print('annotatable words after filter:', len(ctx))

# 2b. proper nouns / names -> short Chinese gloss for inline notes
PROPER = {
 'warren':'沃伦·巴菲特','buffett':'巴菲特','berkshire':'伯克希尔','hathaway':'哈撒韦',
 'charlie':'查理·芒格','munger':'芒格','omaha':'奥马哈','coke':'可口可乐','coca':'可口可乐',
 'cola':'可乐','dow':'道琼斯','schloss':'沃尔特·施洛斯','ajit':'阿吉特·贾恩',
 'gates':'比尔·盖茨','graham':'本杰明·格雷厄姆','ben':'本杰明·格雷厄姆',
 'walter':'沃尔特·施洛斯','greg':'格雷格·阿贝尔','clayton':'克莱顿',
 'scott':'斯科特','don':'唐','geico':'GEICO保险','china':'中国','america':'美国',
 'nebraska':'内布拉斯加州','california':'加利福尼亚州','york':'纽约',
 'fisher':'菲利普·费雪','dodd':'戴维·多德','bezos':'杰夫·贝索斯','ballmer':'鲍尔默',
 'howard':'霍华德','walmart':'沃尔玛','apple':'苹果公司','marmon':'马蒙集团',
 'lubrizol':'路博润','heinz':'亨氏','iscar':'以色列ISCAR刀具','netjets':'公务机公司NetJets',
 'bnsf':'BNSF铁路','burlington':'伯灵顿','disney':'迪士尼','walt':'沃尔特·迪士尼',
 'rose':'玫瑰；Charlie Rose（人名）','bill':'账单；比尔（人名）',
 'jobs':'工作；乔布斯（人名）','national':'国家；公司名成分','general':'大体；公司名成分',
 'wall':'墙；Wall Street成分','express':'快车；公司名成分','states':'州；美国各州',
 'zone':'区域；领域',"see's":'See\'s糖果公司',
}

# 2c. multi-word phrases -> gloss (matched before single words)
PHRASES = {
 'berkshire hathaway':'伯克希尔·哈撒韦','warren buffett':'沃伦·巴菲特',
 'charlie munger':'查理·芒格','margin of safety':'安全边际',
 'intrinsic value':'内在价值','owner earnings':'所有者盈余',
 'circle of competence':'能力圈','wall street':'华尔街','new york':'纽约',
 'mr. market':'市场先生·格雷厄姆的人格化比喻','blue chip':'蓝筹优质股',
 'net-net':'净流动资产折价股','net net':'净流动资产折价股',
 'cigar butt':'雪茄头股·便宜但没前途的股票','national indemnity':'国民赔偿保险公司',
 'precision castparts':'精密铸件公司','pilot flying j':'Pilot旅行中心',
 'burlington northern':'伯灵顿北方铁路','dow jones':'道琼斯','subprime':'次级贷款',
 'lollapalooza':'多重优势叠加效应','american express':'美国运通',
 'coca-cola':'可口可乐','coca cola':'可口可乐','general electric':'通用电气',
 'walt disney':'华特·迪士尼','blue chip stamps':'蓝筹印花公司',
 'illinois national bank':'伊利诺伊国民银行','nebraska furniture mart':'内布拉斯加家具商城',
 'economic moat':'护城河','economic moats':'护城河',
}

# ANNOT: word(lower) -> gloss ; PROPER overrides ctx
ANNOT = {}
for w, g in ctx.items():
    g = str(g).strip()
    if not g:
        continue
    # strip ALL inner parentheticals (latin or chinese) - they'd nest inside （）
    g = re.sub(r'[（(][^（）()]*[)）]', '', g)
    # strip latin letters inside each sense (e.g. "years ago 数年前" -> "数年前")
    senses = []
    for p in re.split(r'[；;]', g):
        p = re.sub(r'[A-Za-z]+', '', p)
        p = re.sub(r'[\s，,。\.\-—]+', ' ', p).strip(' ，,。.;；')
        if p and not re.search(r'[A-Za-z]', p):
            senses.append(p)
    g = '；'.join(senses[:2])
    if len(g) > 42:
        g = g[:42].rsplit('；', 1)[0].rsplit('，', 1)[0] + '…'
    if g:
        ANNOT[w] = g
for w, g in PROPER.items():
    ANNOT[w] = re.sub(r'[（(][^（）()]*[)）]', '', g).strip('；;，, ') or g

# phrase list sorted longest-first, with compiled regexes
PHRASE_ITEMS = sorted(PHRASES.items(), key=lambda kv: -len(kv[0]))
PHRASE_RES = []
for phr, gl in PHRASE_ITEMS:
    pat = (r'(?<![A-Za-z])' + r'\s+'.join(re.escape(w) for w in phr.split())
           + r'(?![A-Za-z])')
    PHRASE_RES.append((re.compile(pat, re.I), phr, gl))

WORD_RX = re.compile(r"[A-Za-z]+(?:['’][a-z]+)?")

def _cands(lw):
    yield lw
    if lw.endswith("'s") and len(lw) > 3:
        yield lw[:-2]
    if lw.endswith('s') and len(lw) > 3:
        yield lw[:-1]

def annotate(t, used, budget):
    """Insert （gloss） after first occurrence of annotated items in escaped text t.
    budget = {'n','cap'} for vocab words; {'pn','pcap'} for proper nouns/phrases."""
    spans = []  # protected ranges (phrase matches + their glosses)
    matches = []
    for rx, key, gl in PHRASE_RES:
        if key in used:
            continue
        m = rx.search(t)
        if not m:
            continue
        j = m.start() - 1
        while j >= 0 and t[j] == ' ':
            j -= 1
        if j >= 0 and t[j] == '(':
            continue
        matches.append((m.start(), m.end(), key, gl))
        used.add(key)
    matches.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    kept, last_end = [], -1
    for s, e, k, g in matches:
        if s >= last_end:
            kept.append((s, e, k, g)); last_end = e
    for s, e, key, gl in sorted(kept, key=lambda x: -x[0]):
        if budget['pn'] >= budget['pcap']:
            break
        ins = '（' + gl + '）'
        t = t[:e] + ins + t[e:]
        spans.append((s, e + len(ins)))
        budget['pn'] += 1
    # single words (skip words inside already-annotated phrases)
    out, pos = [], 0
    for m in WORD_RX.finditer(t):
        if any(a <= m.start() < b for a, b in spans):
            continue
        lw = m.group(0).lower().replace('’', "'")
        key = None
        for cand in _cands(lw):
            if cand in ANNOT:
                key = cand
                break
        if key is None or key in used:
            continue
        is_prop = key in PROPER
        if is_prop and budget['pn'] >= budget['pcap']:
            continue
        if not is_prop and budget['n'] >= budget['cap']:
            break
        j = m.start() - 1
        while j >= 0 and t[j] == ' ':
            j -= 1
        if j >= 0 and t[j] in '(<':
            continue
        out.append(t[pos:m.end()])
        out.append('（' + ANNOT[key] + '）')
        pos = m.end()
        used.add(key)
        if is_prop:
            budget['pn'] += 1
        else:
            budget['n'] += 1
    out.append(t[pos:])
    return ''.join(out)

# ---------- 3. per-doc Chinese study guides ----------
SUMM = {}
for p in glob.glob(os.path.join(WORK, 'summaries', 'doc_summaries_*.json')):
    try:
        SUMM.update(json.load(open(p, encoding='utf-8')))
    except Exception as e:
        print('summary parse fail:', p, e)
print('summaries loaded:', len(SUMM))

# ---------- 4. assets ----------
os.makedirs(os.path.join(OUT, 'css'), exist_ok=True)
os.makedirs(os.path.join(OUT, 'pages'), exist_ok=True)

CSS = r'''
:root{
  --bg:#f7f3ec; --paper:#fffdf8; --ink:#2e2a24; --ink2:#5c554a;
  --accent:#9a6b2f; --accent2:#c8a06a; --line:#e8dfd0;
}
*{box-sizing:border-box}
html{font-size:17px}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:Georgia,"Times New Roman","Songti SC","SimSun",serif;}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}

.layout{display:flex;min-height:100vh}
#sidebar{width:280px;flex:0 0 280px;background:#f1eadd;
  border-right:1px solid var(--line);overflow-y:auto;padding:20px 14px;
  position:sticky;top:0;height:100vh;font-family:"Segoe UI","Microsoft YaHei",sans-serif;}
#sidebar .brand{font-size:15px;font-weight:700;color:var(--accent);margin:0 6px 4px}
#sidebar .brand small{display:block;font-weight:400;color:#a08c6d;font-size:11px;margin-top:2px}
.nav-folder{font-size:12px;font-weight:700;color:#8a7452;letter-spacing:.08em;
  margin:18px 8px 6px;text-transform:uppercase}
.nav-item{display:block;padding:4px 10px;border-radius:6px;color:var(--ink2);
  font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.nav-item:hover{background:#e7dcc8;text-decoration:none}
.nav-item.cur{background:#e0d2b8;color:var(--accent);font-weight:600}
#main{flex:1;min-width:0}
.page-wrap{max-width:760px;margin:0 auto;padding:48px 32px 140px}

/* ---------- doc typography ---------- */
.doc{margin-bottom:72px;padding-bottom:40px;border-bottom:1px solid var(--line)}
.doc:last-child{border-bottom:none}
.doc-kicker{font-family:"Segoe UI","Microsoft YaHei",sans-serif;font-size:12px;
  letter-spacing:.15em;color:var(--accent2);text-transform:uppercase;margin-bottom:8px}
.doc-title{font-size:1.7rem;line-height:1.35;margin:0 0 6px;color:#3a3128}
.doc-file{font-family:Consolas,monospace;font-size:11px;color:#b3a181;margin-bottom:26px}
.doc p{font-size:1.02rem;line-height:1.95;margin:0 0 1.05em;
  text-align:justify;text-indent:2em;orphans:3;widows:3}
.doc p.noindent{text-indent:0}
.doc p.sig{text-indent:0;text-align:right;font-style:italic;color:var(--ink2)}
.doc h3{font-size:1.15rem;color:var(--accent);margin:1.8em 0 .7em;
  padding-left:.6em;border-left:3px solid var(--accent2)}
.doc h4{font-size:1.05rem;color:#6b5a3e;margin:1.4em 0 .5em}
.doc h5,.doc h6{font-size:.98rem;color:#6b5a3e;margin:1.3em 0 .5em;font-weight:700}
.doc blockquote{margin:1.2em 0;padding:.8em 1.4em;background:var(--paper);
  border-left:3px solid var(--accent2);color:var(--ink2);font-style:italic;
  text-indent:0}
.doc blockquote p{text-indent:0}
.doc ul,.doc ol{margin:.6em 0 1em 2.2em;padding:0}
.doc li{line-height:1.9;margin-bottom:.3em}
.doc .table{font-family:Consolas,monospace;font-size:.78rem;line-height:1.5;
  background:var(--paper);border:1px solid var(--line);border-radius:6px;
  padding:14px 16px;overflow-x:auto;white-space:pre;margin:1em 0;text-indent:0}
.doc hr{border:none;border-top:1px solid var(--line);margin:2em 0}
.doc-body>p.lead::first-letter{float:left;font-size:3.3em;
  line-height:.82;padding:6px 10px 0 0;color:var(--accent);
  font-family:Georgia,"Times New Roman",serif;font-weight:700}
.doc-body>p.lead{margin-top:.4em}
.doc em{font-style:italic}
.doc ol{list-style:decimal;margin-left:1.4em}
.doc ul{list-style:disc;margin-left:1.4em}
.doc li::marker{color:var(--accent2)}
.doc li{padding-left:4px}

/* ---------- header bar ---------- */
#topbar{position:sticky;top:0;z-index:40;background:rgba(247,243,236,.92);
  backdrop-filter:blur(6px);border-bottom:1px solid var(--line);
  display:flex;align-items:center;gap:10px;padding:8px 16px;
  font-family:"Segoe UI","Microsoft YaHei",sans-serif;font-size:13px}
#topbar .sp{flex:1}
#topbar button,#topbar a.btn{font-size:12px;padding:4px 12px;border:1px solid var(--line);
  background:#fff;border-radius:14px;cursor:pointer;color:var(--ink2)}
#topbar button:hover,#topbar a.btn:hover{border-color:var(--accent);color:var(--accent);text-decoration:none}
#topbar .pos{color:#a08c6d;font-size:12px}

/* ---------- 中文导读 ---------- */
.guide{background:linear-gradient(180deg,#fdf8ec,#fbf1d9);
  border:1px solid #ecd9a8;border-radius:12px;padding:18px 22px;
  margin:0 0 32px;font-family:"Segoe UI","Microsoft YaHei",sans-serif}
.guide-t{font-size:12px;font-weight:700;color:var(--accent);letter-spacing:.12em;margin-bottom:8px}
.guide-s{font-size:14px;line-height:1.9;color:#4a4033;margin:0 0 6px}
.guide-h{font-size:12px;font-weight:700;color:#8a7452;margin:12px 0 4px;letter-spacing:.06em}
.guide-c{margin:0 0 4px 1.2em;padding:0;font-size:13.5px;color:#4a4033}
.guide-c li{margin-bottom:3px;line-height:1.75}
.gp{font-size:13px;margin:5px 0;line-height:1.65;color:#5c554a}
.gp b{color:var(--accent);font-weight:600;margin-right:8px}
.idx-card .ds{color:#7a6a4f;font-size:12.5px;margin-top:6px;line-height:1.6}

/* ---------- index page ---------- */
.idx-wrap{max-width:860px;margin:0 auto;padding:60px 28px 100px}
.hero{text-align:center;margin-bottom:44px}
.hero .kick{font-family:"Segoe UI","Microsoft YaHei",sans-serif;font-size:12px;
  letter-spacing:.35em;color:var(--accent2);text-transform:uppercase}
.hero h1{font-size:3rem;color:#3a3128;margin:10px 0 8px;letter-spacing:.02em}
.hero .sub{color:#8a7452;font-size:15px}
.hero .rule{width:120px;border-top:2px solid var(--accent2);margin:22px auto 0}
.sec-t{font-family:"Segoe UI","Microsoft YaHei",sans-serif;font-size:13px;font-weight:700;
  color:var(--accent);letter-spacing:.15em;margin:40px 0 16px;
  display:flex;align-items:center;gap:14px}
.sec-t::after{content:"";flex:1;height:1px;background:var(--line)}
.wisdom{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.wisdom-card{background:var(--paper);border:1px solid var(--line);border-radius:12px;
  padding:18px 20px}
.wisdom-card .en{font-style:italic;font-size:15.5px;line-height:1.7;color:#3a3128;margin:0 0 8px}
.wisdom-card .cn{font-family:"Segoe UI","Microsoft YaHei",sans-serif;font-size:13px;
  color:#7a6a4f;line-height:1.7}
.wisdom-card .tag{font-family:"Segoe UI","Microsoft YaHei",sans-serif;font-size:11px;
  color:var(--accent2);margin-top:8px;letter-spacing:.05em}
.idx-card{display:block;background:var(--paper);border:1px solid var(--line);
  border-radius:14px;padding:20px 24px;margin-bottom:14px;color:var(--ink);
  transition:box-shadow .2s,transform .2s}
.idx-card:hover{box-shadow:0 6px 24px rgba(120,90,40,.12);transform:translateY(-1px);text-decoration:none}
.idx-card .t{font-size:1.15rem;font-weight:700;color:var(--accent)}
.idx-card .d{color:#8a7452;font-size:13px;margin-top:4px}
.idx-card .n{float:right;color:#b3a181;font-size:13px;margin-top:4px}
.hint{background:#fdf6e3;border:1px solid #ecd9a8;border-radius:10px;
  padding:12px 16px;font-size:13px;color:#7a6335;margin-top:30px;line-height:1.7}
@media(max-width:860px){#sidebar{display:none}.wisdom{grid-template-columns:1fr}}
'''
with open(os.path.join(OUT, 'css', 'style.css'), 'w', encoding='utf-8') as f:
    f.write(CSS)

# ---------- 5. markdown -> html ----------
SIG_RX = re.compile(r"^[A-Z][A-Za-z0-9 .,'&()\-]*$")
def is_sig(txt):
    """Heuristic: letter closing/signature lines like 'Warren E. Buffett'."""
    if not txt or len(txt) > 70:
        return False
    words = txt.split()
    if not (2 <= len(words) <= 7):
        return False
    if re.search(r'[!?;:,]', txt):
        return False
    for w in words:
        w = w.strip('.,')
        if not re.fullmatch(r"([A-Z]\.|[A-Z][a-z]+|[A-Z]{2,}|&|of|the|and|-+)", w):
            return False
    return ('.' in txt) or len(words) >= 3

def inline_md(t):
    """Render *italic* / _italic_ / **bold** on already-escaped, annotated text."""
    t = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'(?<![\w*])\*([^*\n]+)\*(?![\w*])', r'<em>\1</em>', t)
    t = re.sub(r'(?<![\w_])_([^_\n]+)_(?![\w_])', r'<em>\1</em>', t)
    return t

def md_to_html(text, used, budget):
    t = html.escape(text, quote=False)
    lines = t.split('\n')
    out, para, lst = [], [], None
    first_p = [True]
    def flush_p():
        nonlocal para
        if para:
            txt = ' '.join(para)
            cls = ''
            if is_sig(txt):
                cls = ' class="sig"'
            elif first_p[0] and len(txt) > 60:
                cls = ' class="lead"'
                first_p[0] = False
            out.append('<p' + cls + '>' + inline_md(annotate(txt, used, budget)) + '</p>'); para = []
    def flush_l():
        nonlocal lst
        if lst:
            out.append('</%s>' % lst[0]); lst = None
    for ln in lines:
        s = ln.strip()
        if not s:
            flush_p(); flush_l(); continue
        hm = re.match(r'^(#{1,6})\s+(.*)', s)
        if hm:
            flush_p(); flush_l()
            lvl = len(hm.group(1))
            tag = 'h' + str(min(lvl + 1, 6))
            out.append(f'<{tag}>' + hm.group(2) + f'</{tag}>'); continue
        if s.startswith('> '):
            flush_p(); flush_l()
            out.append('<blockquote><p>' + inline_md(annotate(s[2:], used, budget)) + '</p></blockquote>'); continue
        m = re.match(r'^[-*]\s+(.*)', s)
        if m:
            flush_p()
            if not lst or lst[0] != 'ul':
                flush_l(); out.append('<ul>'); lst = ('ul',)
            out.append('<li>' + inline_md(annotate(m.group(1), used, budget)) + '</li>'); continue
        m = re.match(r'^(\d+)[.)]\s+(.*)', s)
        if m:
            flush_p()
            if not lst or lst[0] != 'ol':
                flush_l()
                num = int(m.group(1))
                out.append(f'<ol start="{num}">' if num != 1 else '<ol>')
                lst = ('ol',)
            out.append('<li>' + inline_md(annotate(m.group(2), used, budget)) + '</li>'); continue
        # table-ish line: many pipes
        if s.count('|') >= 3:
            flush_p(); flush_l()
            out.append('<div class="table">' + s + '</div>'); continue
        if re.match(r'^-{3,}$', s):
            flush_p(); flush_l(); out.append('<hr>'); continue
        para.append(s)
    flush_p(); flush_l()
    return '<div class="doc-body">\n' + '\n'.join(out) + '\n</div>'

folder_names = {
 '00-front-matter': ('front', '封面与目录', '原 PDF 的封面与总目录'),
 '01-partnership-letters': ('partnership', '合伙基金信件 1957–1969', 'Buffett Partnership 年报与合伙人信件，共 32 封 + 1956 合伙协议'),
 '02-berkshire-shareholder-letters': ('berkshire', '伯克希尔股东信 1970–2025', 'Berkshire Hathaway 股东年度信，巴菲特最核心的文集，共 58 封'),
 '04-annual-meeting-transcripts': ('meetings', '股东大会实录 1994–2020', '巴菲特与查理·芒格回答股东提问的完整实录，口语化、最好读'),
 '05-op-eds-articles': ('oped', '专栏文章', 'GEICO、通胀、指数期货等少见文章与访谈精选'),
 '06-misc-letters-and-notes': ('misc', '其他书信与文章', 'Superinvestors、Owner\'s Manual、致 Paulson 信等；non-buffett/ 为 Chace、Munger 署名文件'),
 '07-charlie-rose-interviews': ('crose', 'Charlie Rose 访谈', '2006–2017 年电视访谈实录，对话体最易读'),
}
folder_order = list(folder_names.keys())

by_folder = {f: [] for f in folder_order}
for d in docs:
    by_folder.setdefault(d[0], []).append(d)

def safe_name(s):
    s = re.sub(r'[^A-Za-z0-9]+', '-', s).strip('-')
    return s[:80] or 'doc'

def shell(title, fname, sidebar_inner, topbar_pos, body_inner, depth='../'):
    return f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} · 巴菲特文集</title>
<link rel="stylesheet" href="{depth}css/style.css">
</head><body>
<div class="layout">
<aside id="sidebar">
<div class="brand">📖 巴菲特文集<small>重要词汇已内嵌中文注释</small></div>
{sidebar_inner}
</aside>
<div id="main">
<div id="topbar">
<a class="btn" href="{depth}index.html">☰ 目录</a>
<span class="pos">{html.escape(topbar_pos)}</span>
<span class="sp"></span>
<span style="color:#b3a181;font-size:12px">字号</span>
<button onclick="document.documentElement.style.fontSize='16px'">A−</button>
<button onclick="document.documentElement.style.fontSize='18px'">A＋</button>
</div>
<div class="page-wrap">
{body_inner}
</div>
</div>
</div>
</body></html>'''

def other_folders_nav(current_slug, depth):
    out = []
    for fid, (fslug, ft, fd) in folder_names.items():
        if fslug == current_slug:
            continue
        if by_folder.get(fid):
            out.append(f'<a class="nav-item" href="{depth}pages/{fslug}.html">{html.escape(ft)}</a>')
    return ''.join(out)

for folder in folder_order:
    slug, fname, fdesc = folder_names[folder]
    fdocs = by_folder.get(folder, [])
    if not fdocs:
        continue
    fdir = os.path.join(OUT, 'pages', slug)
    os.makedirs(fdir, exist_ok=True)

    # ---- folder index page ----
    cards = []
    for idx, (fo, rel, title, body) in enumerate(fdocs, 1):
        fn = f'{idx:02d}-{safe_name(rel.split(os.sep)[-1][:-3])}.html'
        summ = SUMM.get(rel.replace(os.sep, '/'), {})
        ds = ''
        if summ.get('summary'):
            snip = str(summ['summary'])[:90]
            ds = f'<div class="ds">{html.escape(snip)}{"…" if len(str(summ["summary"]))>90 else ""}</div>'
        cards.append(f'<a class="idx-card" href="{slug}/{fn}">'
                     f'<div class="t">{html.escape(title)}</div>'
                     f'<div class="d">{html.escape(rel.split(os.sep)[-1][:-3])}</div>'
                     + ds + '</a>')
    nav_items = ''.join(
        f'<a class="nav-item" href="{slug}/{idx:02d}-{safe_name(rel.split(os.sep)[-1][:-3])}.html">'
        f'{html.escape(rel.split(os.sep)[-1][:-3])}</a>'
        for idx, (fo, rel, title, body) in enumerate(fdocs, 1))
    side = ('<a class="nav-item" href="../index.html" style="margin-bottom:8px">← 返回总目录</a>'
            f'<div class="nav-folder">{html.escape(fname)}（{len(fdocs)} 篇）</div>'
            + nav_items
            + '<div class="nav-folder">其他分册</div>' + other_folders_nav(slug, '../'))
    idx_body = (f'<div class="doc-kicker">{html.escape(fname)}</div>'
                f'<h2 class="doc-title" style="font-size:1.9rem">{html.escape(fname)}</h2>'
                f'<p style="text-indent:0;color:#8a7452;margin-bottom:28px">{html.escape(fdesc)} · 共 {len(fdocs)} 篇，点击下方条目阅读</p>'
                + '\n'.join(cards))
    page = shell(fname, fname, side, fname, idx_body)
    with open(os.path.join(OUT, 'pages', slug + '.html'), 'w', encoding='utf-8') as f:
        f.write(page)

    # ---- one page per doc ----
    for idx, (fo, rel, title, body) in enumerate(fdocs, 1):
        fn = f'{idx:02d}-{safe_name(rel.split(os.sep)[-1][:-3])}.html'
        prev_fn = f'{idx-1:02d}-{safe_name(fdocs[idx-2][1].split(os.sep)[-1][:-3])}.html' if idx > 1 else None
        next_fn = f'{idx+1:02d}-{safe_name(fdocs[idx][1].split(os.sep)[-1][:-3])}.html' if idx < len(fdocs) else None
        short = rel.split(os.sep)[-1][:-3]
        pn = []
        if prev_fn:
            pn.append(f'<a class="btn" href="{prev_fn}">← 上一篇</a>')
        pn.append(f'<a class="btn" href="../{slug}.html">本册目录</a>')
        if next_fn:
            pn.append(f'<a class="btn" href="{next_fn}">下一篇 →</a>')
        nav_items = ''.join(
            f'<a class="nav-item{" cur" if j==idx else ""}" href="{j:02d}-{safe_name(fdocs[j-1][1].split(os.sep)[-1][:-3])}.html">'
            f'{html.escape(fdocs[j-1][1].split(os.sep)[-1][:-3])}</a>'
            for j in range(1, len(fdocs)+1))
        side = ('<a class="nav-item" href="../../index.html" style="margin-bottom:8px">← 总目录</a>'
                f'<a class="nav-item" href="../{slug}.html" style="margin-bottom:8px">← {html.escape(fname)}</a>'
                f'<div class="nav-folder">{html.escape(fname)}（{idx}/{len(fdocs)}）</div>'
                + nav_items
                + '<div class="nav-folder">其他分册</div>' + other_folders_nav(slug, '../../'))
        skey = rel.replace(os.sep, '/')
        s = SUMM.get(skey)
        guide = ''
        if s:
            core = ''.join(f'<li>{html.escape(str(c))}</li>' for c in s.get('core', []))
            phr = ''.join(
                f'<div class="gp"><b>{html.escape(str(p.get("en","")))}</b>'
                f'<span>{html.escape(str(p.get("cn","")))}</span></div>'
                for p in s.get('phrases', []) if isinstance(p, dict))
            guide = ('<div class="guide"><div class="guide-t">📖 中文导读</div>'
                     f'<p class="guide-s">{html.escape(str(s.get("summary","")))}</p>'
                     + (f'<div class="guide-h">核心观点</div><ul class="guide-c">{core}</ul>' if core else '')
                     + (f'<div class="guide-h">好词好句</div>{phr}' if phr else '')
                     + '</div>')
        used = set()
        nchar = len(body)
        cap = 12 if nchar < 120000 else (20 if nchar < 300000 else 35)
        budget = {'n': 0, 'cap': cap, 'pn': 0, 'pcap': 20}
        yr = re.search(r'(?:19|20)\d{2}', short)
        doc_file = html.escape(rel) + (f' · {yr.group(0)} 年' if yr else '')
        body_html = ('<section class="doc">'
                     f'<div class="doc-kicker">{html.escape(fname)} · {idx}/{len(fdocs)}</div>'
                     f'<h2 class="doc-title">{html.escape(title)}</h2>'
                     f'<div class="doc-file">{doc_file}</div>'
                     + guide + md_to_html(body, used, budget) + '</section>')
        body_html = ('<div style="display:flex;gap:8px;margin-bottom:26px">' + ''.join(pn) + '</div>') + body_html
        depth = '../../'
        page = shell(title, f'{fname} · {short}', side, fname, body_html, depth)
        with open(os.path.join(fdir, fn), 'w', encoding='utf-8') as f:
            f.write(page)
    print('folder:', slug, len(fdocs), 'docs ->', fdir)

# ---------- 6. index ----------
WISDOM = [
 ("Price is what you pay. Value is what you get.", "价格是你付出的，价值是你得到的。", "1986 年股东信"),
 ("It's far better to buy a wonderful company at a fair price than a fair company at a wonderful price.", "以公平价格买一家优秀公司，远胜以极低价格买一家平庸公司。", "1989 年股东信"),
 ("In the short run, the market is a voting machine; in the long run, it's a weighing machine.", "短期看，市场是投票机；长期看，市场是称重机。", "1987 年股东信"),
 ("Our favorite holding period is forever.", "我们最喜欢的持有期限是：永远。", "1988 年股东信"),
 ("Risk comes from not knowing what you're doing.", "风险，来自于你不知道自己在做什么。", "投资箴言"),
 ("We simply attempt to be fearful when others are greedy and to be greedy only when others are fearful.", "我们只在别人贪婪时恐惧，只在别人恐惧时贪婪。", "2004 年股东信"),
 ("It's not necessary to do extraordinary things to get extraordinary results.", "取得非凡的成果，并不需要做非凡的事。", "名言"),
 ("In investing, what is comfortable is rarely profitable.", "在投资中，舒服的事很少能带来利润。", "名言"),
 ("You only have to do a very few things right in your life so long as you don't do too many things wrong.", "一生中你只需要把少数几件事做对，只要别把太多事做错。", "名言"),
 ("Someone's sitting in the shade today because someone planted a tree a long time ago.", "今天坐在树荫下的人，是很久以前种下树苗的人。", "股东大会语录"),
 ("Only when the tide goes out do you discover who's been swimming naked.", "只有当潮水退去，你才知道谁一直在裸泳。", "2008 年语境"),
 ("Time is the friend of the wonderful business, the enemy of the mediocre.", "时间是优秀企业的朋友，是平庸企业的敌人。", "股东大会语录"),
]

cards = []
for folder in folder_order:
    slug, fname, fdesc = folder_names[folder]
    n = len(by_folder.get(folder, []))
    if not n:
        continue
    cards.append(f'<a class="idx-card" href="pages/{slug}.html">'
                 f'<span class="n">{n} 篇</span>'
                 f'<div class="t">{html.escape(fname)}</div>'
                 f'<div class="d">{html.escape(fdesc)}</div></a>')

wisdom_html = ''.join(
    f'<div class="wisdom-card"><p class="en">“{html.escape(en)}”</p>'
    f'<div class="cn">{html.escape(cn)}</div><div class="tag">{html.escape(tag)}</div></div>'
    for en, cn, tag in WISDOM)

index = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>巴菲特文集 · 英文学习版</title>
<link rel="stylesheet" href="css/style.css">
</head><body>
<div class="idx-wrap">
<div class="hero">
<div class="kick">Warren Buffett Letters · 1956–2025</div>
<h1>巴菲特文集</h1>
<div class="sub">英文学习交互版 · 共 {sum(len(by_folder.get(f,[])) for f in folder_order)} 篇</div>
<div class="rule"></div>
</div>
<div class="sec-t">核心观点 · TIMELESS WISDOM</div>
<div class="wisdom">{wisdom_html}</div>
<div class="sec-t">文集目录 · CONTENTS</div>
{''.join(cards)}
<div class="hint">
<b>阅读说明</b><br>
① 每篇顶部有<b>「中文导读」</b>：这篇讲了什么、核心观点、好词好句，先看它再读原文<br>
② 正文中<b>超纲词与投资专业词首次出现时带括号中文注释</b>（大众词不注，每篇限量），如 float（保险浮存金）、margin of safety（安全边际）<br>
③ 建议从「股东大会实录」或「Charlie Rose 访谈」开始，句子短、口语化最好读<br>
④ 遇到注释拿不准或想深入的词，直接来问我，我可以结合原句讲解
</div>
</div>
</body></html>'''
with open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8') as f:
    f.write(index)
print('index.html written')
print('DONE ->', OUT)
