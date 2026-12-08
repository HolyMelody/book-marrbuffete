# -*- coding: utf-8 -*-
"""Build multi-file interactive HTML reader for the Buffett corpus.
Output: reader/index.html + reader/css + reader/js + one HTML per folder.
Click a word -> tooltip (phonetic + Chinese gloss, up to 2 senses).
Click elsewhere / Esc / scroll -> tooltip closes. Wordbook in localStorage.
"""
import os, re, json, csv, html

BASE = r'D:\Book\MarrBuffete\output'
DICT_CSV = r'D:\Book\MarrBuffete\ecdict_test.csv'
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

# ---------- 2. tokens ----------
word_re = re.compile(r"[A-Za-z]+(?:['’][a-z]+)?")
tokens = set()
for _,_,_,body in docs:
    for w in word_re.findall(body):
        tokens.add(w.lower().replace('’', "'"))
print('unique tokens:', len(tokens))

# ---------- 3. dictionary ----------
entries = {}
need = set(tokens)
with open(DICT_CSV, encoding='utf-8', errors='replace', newline='') as f:
    r = csv.reader(f)
    next(r, None)
    for row in r:
        if len(row) < 4 or not row[0]:
            continue
        w = row[0].strip().lower()
        if w not in need or w in entries:
            continue
        if not re.fullmatch(r"[a-z][a-z'\-]*", w):
            continue
        phon = row[1].strip()
        gloss = (row[3].strip() or row[2].strip())
        # take up to 2 senses separated by '；' or literal \n
        parts = re.split(r'\\n|；', gloss)
        senses = []
        for p in parts:
            p = re.sub(r'\s+', ' ', p).strip(' ;；')
            if p:
                senses.append(p)
            if len(senses) == 2:
                break
        gloss = '；'.join(senses)
        if len(gloss) > 260:
            gloss = gloss[:260].rsplit(' ', 1)[0] + '…'
        if gloss:
            entries[w] = [phon, gloss]
print('dict entries:', len(entries))

wordmap = {}
missing = []
for t in sorted(tokens):
    hit = None
    cands = [t]
    for suf, rep in [("'s",''),('s',''),('es',''),('ies','y'),('ied','y'),
                     ('ing',''),('ed',''),('er',''),('est',''),('ly','')]:
        if t.endswith(suf) and len(t) > len(suf) + 2:
            cands.append(t[:-len(suf)] + rep)
    for cand in cands:
        if cand in entries:
            hit = cand; break
        if cand != t and cand + 'e' in entries:
            hit = cand + 'e'; break
        if cand != t and len(cand) >= 2 and cand[-1] == cand[-2] and cand[:-1] in entries:
            hit = cand[:-1]; break
    if hit:
        wordmap[t] = hit
    else:
        missing.append(t)
print('mapped:', len(wordmap), 'missing:', len(missing))

used = sorted(set(wordmap.values()))
jsdict = {k: entries[k] for k in used}

# ---------- 4. write shared assets ----------
os.makedirs(os.path.join(OUT, 'css'), exist_ok=True)
os.makedirs(os.path.join(OUT, 'js'), exist_ok=True)
os.makedirs(os.path.join(OUT, 'pages'), exist_ok=True)

with open(os.path.join(OUT, 'js', 'dict.js'), 'w', encoding='utf-8') as f:
    f.write('const DICT=' + json.dumps(jsdict, ensure_ascii=False, separators=(',', ':')) + ';\n')
    f.write('const WORDMAP=' + json.dumps(wordmap, ensure_ascii=False, separators=(',', ':')) + ';\n')
print('dict.js KB:', (os.path.getsize(os.path.join(OUT,'js','dict.js')))//1024)

# contextual glosses (AI-written, corpus-specific) + corpus example sentences
ctx = {}
for i in range(6):
    p = rf'D:\Book\MarrBuffete\ctx_glosses_{i}.json'
    if os.path.exists(p):
        try:
            ctx.update(json.load(open(p, encoding='utf-8')))
        except Exception as e:
            print('ctx chunk', i, 'parse fail:', e)
examples = {}
if os.path.exists(r'D:\Book\MarrBuffete\examples.json'):
    examples = json.load(open(r'D:\Book\MarrBuffete\examples.json', encoding='utf-8'))
print('ctx glosses:', len(ctx), '| examples:', len(examples))

# proper nouns / names that the generic dictionary glosses wrongly (e.g. warren -> 养兔场)
# REPLACE: show instead of dict gloss. NOTE: shown as extra line, dict gloss kept.
PROPER_REPLACE = {
 'warren':'沃伦·巴菲特（人名）','buffett':'沃伦·巴菲特 / 巴菲特家族',
 'berkshire':'伯克希尔（Berkshire Hathaway 公司及地名）','hathaway':'哈撒韦（公司名组成部分）',
 'charlie':'查理·芒格（人名）','munger':'查理·芒格',
 'omaha':'奥马哈（内布拉斯加州城市，伯克希尔总部所在地）',
 'coke':'可口可乐（Coca-Cola）','coca':'可口可乐','cola':'可乐',
 'dow':'道琼斯（工业平均指数）','schloss':'沃尔特·施洛斯（价值投资者，"超级投资人"之一）',
 'ajit':'阿吉特·贾恩（伯克希尔副董事长，巴菲特长期搭档）','gates':'比尔·盖茨',
 'graham':'本杰明·格雷厄姆（"价值投资之父"，巴菲特导师）','ben':'本杰明·格雷厄姆（多指 Graham）',
 'walter':'沃尔特·施洛斯（人名，多指 Schloss）','greg':'格雷格·阿贝尔（现任伯克希尔CEO，人名）',
 'clayton':'克莱顿（Clayton Homes 房屋公司）','scott':'斯科特（人名，多指 Scott Fetzer 公司）',
 'don':'唐（人名）','geico':'GEICO（政府雇员保险公司）',
 'china':'中国','america':'美国','nebraska':'内布拉斯加州（巴菲特故乡）','california':'加利福尼亚州',
 'york':'纽约（多与 New 连用）','inc':'公司后缀（Incorporated）',
 'fisher':'菲利普·费雪（成长投资之父）','dodd':'戴维·多德（《证券分析》作者）',
 'bezos':'杰夫·贝索斯','ballmer':'史蒂夫·鲍尔默',
 "see's":'See\'s Candies（糖果公司，巴菲特1972年收购）',
}
PROPER_NOTE = {
 'rose':'人名：Charlie Rose（财经记者/节目名）',
 'bill':'人名：比尔（多指盖茨）；词典义：账单/法案',
 'jobs':'人名：史蒂夫·乔布斯（复数形式罕见，多作单数）',
 'national':'常见于公司名（如 National Indemnity）',
 'general':'常见于公司名（如 General Re）',
 'wall':'常见于 Wall Street（华尔街）',
 'express':'常见于 Express 公司/快递业',
 'states':'美式英语中常指"美国各州"',
 'zone':'文中多指专属区域/领域',
}
with open(os.path.join(OUT, 'js', 'ctx.js'), 'w', encoding='utf-8') as f:
    f.write('const CTX=' + json.dumps(ctx, ensure_ascii=False, separators=(',', ':')) + ';\n')
    f.write('const EXAMPLES=' + json.dumps(examples, ensure_ascii=False, separators=(',', ':')) + ';\n')
    f.write('const PROPER=' + json.dumps(PROPER_REPLACE, ensure_ascii=False, separators=(',', ':')) + ';\n')
    f.write('const PROPER_NOTE=' + json.dumps(PROPER_NOTE, ensure_ascii=False, separators=(',', ':')) + ';\n')
print('ctx.js KB:', (os.path.getsize(os.path.join(OUT,'js','ctx.js')))//1024)

# per-doc Chinese study guides (written by parallel subagents)
import glob
SUMM = {}
for p in glob.glob(r'D:\Book\MarrBuffete\doc_summaries_*.json'):
    try:
        SUMM.update(json.load(open(p, encoding='utf-8')))
    except Exception as e:
        print('summary parse fail:', p, e)
print('summaries loaded:', len(SUMM))

CSS = r'''
:root{
  --bg:#f7f3ec; --paper:#fffdf8; --ink:#2e2a24; --ink2:#5c554a;
  --accent:#9a6b2f; --accent2:#c8a06a; --line:#e8dfd0;
  --hl:#fdf0b8; --sidebar:#f1eadd;
}
*{box-sizing:border-box}
html{font-size:17px}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:Georgia,"Times New Roman","Songti SC","SimSun",serif;}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}

/* ---------- layout ---------- */
.layout{display:flex;min-height:100vh}
#sidebar{width:280px;flex:0 0 280px;background:var(--sidebar);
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
.nav-item .yr{color:#b3a181;font-size:11px;margin-right:6px}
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
.doc h4{font-size:1rem;color:#6b5a3e;margin:1.4em 0 .5em}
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

/* ---------- tooltip ---------- */
#tooltip{position:fixed;z-index:99;display:none;background:#fffdf8;
  border:1px solid var(--line);border-radius:10px;box-shadow:0 8px 30px rgba(60,45,20,.18);
  padding:12px 16px;max-width:360px;font-family:"Segoe UI","Microsoft YaHei",sans-serif;
  font-size:14px;line-height:1.55}
#tooltip .w{font-size:1.15rem;font-weight:700;color:var(--accent)}
#tooltip .ph{color:#98a;font-style:italic;margin-left:8px}
#tooltip .g{margin-top:5px;color:#3c362c}
#tooltip .ops{margin-top:8px;display:flex;gap:8px;align-items:center}
#tooltip button{font-size:12px;padding:3px 12px;border:1px solid var(--accent);
  background:#fff;color:var(--accent);border-radius:12px;cursor:pointer}
#tooltip button:hover{background:var(--accent);color:#fff}
#tooltip .g.ctx{color:#1d5c2e;font-weight:600}
#tooltip .g.dict{color:#6b6252;font-size:13px}
#tooltip .g.prop{color:#8a5a00;font-weight:700}
#tooltip .g.propn{color:#8a7452;font-size:13px}
#tooltip .ex{margin-top:7px;font-size:12px;color:#7a6a4f;font-style:italic;
  border-top:1px dashed var(--line);padding-top:6px;line-height:1.6}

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

/* ---------- wordbook ---------- */
#wordbook-btn{position:fixed;right:20px;bottom:20px;z-index:50;background:var(--accent);
  color:#fff;border:none;border-radius:26px;padding:12px 22px;font-size:14px;
  cursor:pointer;box-shadow:0 6px 18px rgba(120,80,30,.3);
  font-family:"Segoe UI","Microsoft YaHei",sans-serif}
#wordbook-btn:hover{background:#84591f}
#wordbook-panel{position:fixed;right:0;top:0;bottom:0;width:380px;z-index:60;
  background:#fffdf8;border-left:1px solid var(--line);
  box-shadow:-8px 0 30px rgba(60,45,20,.15);
  transform:translateX(105%);transition:transform .28s ease;overflow-y:auto;
  padding:20px;font-family:"Segoe UI","Microsoft YaHei",sans-serif;font-size:14px}
#wordbook-panel.open{transform:none}
#wordbook-panel h3{margin:0 0 12px;font-size:16px;color:var(--accent)}
#wordbook-panel .hd{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}
#wordbook-panel .hd button{font-size:12px;border:1px solid var(--line);background:#fff;
  border-radius:12px;padding:3px 10px;cursor:pointer;color:#8a7452}
.wb-item{padding:9px 0;border-bottom:1px solid #f0e8d8}
.wb-item .w{font-weight:700;color:var(--accent);cursor:pointer;font-size:15px}
.wb-item .ph{color:#98a;font-style:italic;font-size:12px;margin-left:6px}
.wb-item .g{color:#5c554a;font-size:13px;margin-top:2px;line-height:1.5}
.wb-empty{color:#b3a181;font-size:13px;padding:20px 0;text-align:center}
mark.sel{background:var(--hl);border-radius:2px}
::selection{background:#f3d98b}

/* ---------- index page ---------- */
.idx-wrap{max-width:860px;margin:0 auto;padding:60px 28px 100px}
.idx-wrap h1{font-size:2rem;color:#3a3128;margin:0 0 6px}
.idx-wrap .sub{color:#8a7452;margin-bottom:36px;font-size:15px}
.idx-card{display:block;background:var(--paper);border:1px solid var(--line);
  border-radius:14px;padding:20px 24px;margin-bottom:14px;color:var(--ink);
  transition:box-shadow .2s,transform .2s}
.idx-card:hover{box-shadow:0 6px 24px rgba(120,90,40,.12);transform:translateY(-1px);text-decoration:none}
.idx-card .t{font-size:1.15rem;font-weight:700;color:var(--accent)}
.idx-card .d{color:#8a7452;font-size:13px;margin-top:4px}
.idx-card .n{float:right;color:#b3a181;font-size:13px;margin-top:4px}
.hint{background:#fdf6e3;border:1px solid #ecd9a8;border-radius:10px;
  padding:12px 16px;font-size:13px;color:#7a6335;margin-top:30px;line-height:1.7}
@media(max-width:860px){#sidebar{display:none}}
'''
with open(os.path.join(OUT, 'css', 'style.css'), 'w', encoding='utf-8') as f:
    f.write(CSS)

JS = r'''
(function(){
const WB_KEY='buffett_wb_v1';
let wb={};try{wb=JSON.parse(localStorage.getItem(WB_KEY)||'{}')}catch(e){}
function saveWB(){try{localStorage.setItem(WB_KEY,JSON.stringify(wb))}catch(e){}renderWB();}
function esc(s){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
function lookup(raw){
  const w=raw.toLowerCase().replace(/[’‘]/g,"'");
  const canon=WORDMAP[w];
  const ckey=canon||w;
  const prop=(typeof PROPER!=='undefined')?(PROPER[w]||PROPER[ckey]||null):null;
  const propN=(typeof PROPER_NOTE!=='undefined')?(PROPER_NOTE[w]||PROPER_NOTE[ckey]||null):null;
  const e=((canon&&DICT[canon])?DICT[canon]:(DICT[w]||null));
  const ctxG=(typeof CTX!=='undefined')?(CTX[w]||CTX[ckey]||null):null;
  const ex=(typeof EXAMPLES!=='undefined')?(EXAMPLES[w]||EXAMPLES[ckey]||null):null;
  if(prop||e||ctxG||ex||propN)return{w,canon:ckey,e:e,ctx:ctxG,ex:ex,prop:prop,propN:propN};
  for(const suf of ["'s","s","es","ies","ied","ing","ed","er","est","ly"]){
    if(w.endsWith(suf)&&w.length>suf.length+2){
      let base=w.slice(0,-suf.length);
      if(suf==='ies'||suf==='ied')base=base+'y';
      const tries=[base];
      if(suf==='ing'||suf==='ed')tries.push(base+'e',base+base.slice(-1));
      for(const b of tries){
        const c=WORDMAP[b]||b;
        if(DICT[c])return{w,canon:c,e:DICT[c],
          ctx:(typeof CTX!=='undefined')?(CTX[b]||CTX[c]||null):null,
          ex:(typeof EXAMPLES!=='undefined')?(EXAMPLES[b]||EXAMPLES[c]||null):null};
      }
    }
  }
  return null;
}
const tip=document.getElementById('tooltip');
function hideTip(){tip.style.display='none';}
function showTip(w,rect){
  const r=lookup(w);
  if(!r){hideTip();return;}
  const saved=wb[w]||wb[r.w];
  let html='<div><span class="w">'+esc(r.w)+'</span>'+
    (r.e&&r.e[0]?'<span class="ph">/'+esc(r.e[0])+'/</span>':'')+'</div>';
  if(r.prop)html+='<div class="g prop">🏷️ '+esc(r.prop)+'</div>';
  else{
    if(r.propN)html+='<div class="g propn">🏷️ '+esc(r.propN)+'</div>';
    if(r.ctx)html+='<div class="g ctx">📌 本文语境：'+esc(r.ctx)+'</div>';
    if(r.e&&r.e[1])html+='<div class="g'+(r.ctx?' dict':'')+'">'+(r.ctx?'词典：':'')+esc(r.e[1])+'</div>';
  }
  if(r.ex)html+='<div class="ex">“'+esc(r.ex)+'”</div>';
  html+='<div class="ops"><button id="tip-save">'+(saved?'✓ 已收藏':'☆ 收藏')+'</button></div>';
  tip.innerHTML=html;
  tip.style.display='block';
  const tw=tip.offsetWidth,th=tip.offsetHeight;
  let x=rect.left+window.scrollX,y=rect.bottom+window.scrollY+8;
  if(x+tw>window.innerWidth-10)x=window.innerWidth-tw-10;
  if(y+th>window.innerHeight-10)y=rect.top+window.scrollY-th-8;
  if(x<8)x=8;
  tip.style.left=x+'px';tip.style.top=y+'px';
  const b=document.getElementById('tip-save');
  if(b)b.onclick=function(){
    if(wb[w]||wb[r.w]){delete wb[w];delete wb[r.w];}else wb[w]=r.canon;
    saveWB();showTip(w,rect);
  };
}
function wordAtPoint(x,y){
  let range=null;
  if(document.caretRangeFromPoint)range=document.caretRangeFromPoint(x,y);
  else if(document.caretPositionFromPoint){
    const p=document.caretPositionFromPoint(x,y);
    if(p){range=document.createRange();range.setStart(p.offsetNode,p.offset);range.collapse(true);}
  }
  if(!range)return null;
  const node=range.startContainer;
  if(!node||node.nodeType!==3)return null;
  // must be inside .doc content
  if(!node.parentElement||!node.parentElement.closest('.doc'))return null;
  const txt=node.textContent;let i=range.startOffset;
  const isW=c=>/[A-Za-z'’]/.test(c);
  let a=i,b=i;
  while(a>0&&isW(txt[a-1]))a--;
  while(b<txt.length&&isW(txt[b]))b++;
  if(a===b||b-a<2||b-a>30)return null;
  const w=txt.slice(a,b);
  const r2=document.createRange();r2.setStart(node,a);r2.setEnd(node,b);
  return{w,rect:r2.getBoundingClientRect()};
}
document.addEventListener('click',function(e){
  if(e.target.closest('#tooltip,#wordbook-panel,#wordbook-btn,#topbar,#sidebar'))return;
  const hit=wordAtPoint(e.clientX,e.clientY);
  if(hit)showTip(hit.w,hit.rect);else hideTip();
});
document.addEventListener('keydown',function(e){if(e.key==='Escape')hideTip();});
document.addEventListener('scroll',hideTip,{passive:true});
// wordbook
function renderWB(){
  const n=Object.keys(wb).length;
  const c=document.getElementById('wb-count');if(c)c.textContent=n;
  const el=document.getElementById('wb-list');if(!el)return;
  const keys=Object.keys(wb).sort();
  el.innerHTML=keys.map(function(w){
    const e=DICT[wb[w]]||DICT[w];
    const cx=(typeof CTX!=='undefined')?(CTX[w]||CTX[wb[w]]||null):null;
    const g=cx|| (e?e[1]:'');
    return '<div class="wb-item"><span class="w" data-w="'+esc(w)+'">'+esc(w)+'</span>'+
      (e&&e[0]?'<span class="ph">/'+esc(e[0])+'/</span>':'')+
      '<div class="g">'+esc(g)+'</div></div>';
  }).join('')||'<div class="wb-empty">还没有生词。<br>阅读时点击任意单词 → 点「☆ 收藏」。</div>';
}
const wbBtn=document.getElementById('wordbook-btn');
if(wbBtn)wbBtn.onclick=function(){document.getElementById('wordbook-panel').classList.toggle('open');};
const wbPanel=document.getElementById('wordbook-panel');
if(wbPanel){
  const x=wbPanel.querySelector('.close-wb');
  if(x)x.onclick=function(){wbPanel.classList.remove('open');};
  wbPanel.addEventListener('click',function(e){
    const s=e.target.closest('.w');if(!s)return;
    const hit=wordAtPoint(e.clientX,e.clientY);
    showTip(s.dataset.w,s.getBoundingClientRect());
  });
}
const clr=document.getElementById('wb-clear');
if(clr)clr.onclick=function(){wb={};saveWB();};
renderWB();
})();
'''
with open(os.path.join(OUT, 'js', 'app.js'), 'w', encoding='utf-8') as f:
    f.write(JS)

# ---------- 5. markdown -> html ----------
def md_to_html(text):
    t = html.escape(text, quote=False)
    lines = t.split('\n')
    out, para, lst = [], [], None
    def flush_p():
        nonlocal para
        if para:
            out.append('<p>' + ' '.join(para) + '</p>'); para = []
    def flush_l():
        nonlocal lst
        if lst:
            out.append('</%s>' % lst[0]); lst = None
    for ln in lines:
        s = ln.strip()
        if not s:
            flush_p(); flush_l(); continue
        if s.startswith('### '):
            flush_p(); flush_l(); out.append('<h4>' + s[4:] + '</h4>'); continue
        if s.startswith('## '):
            flush_p(); flush_l(); out.append('<h3>' + s[3:] + '</h3>'); continue
        if s.startswith('# '):
            flush_p(); flush_l(); out.append('<h2>' + s[2:] + '</h2>'); continue
        if s.startswith('> '):
            flush_p(); flush_l()
            out.append('<blockquote><p>' + s[2:] + '</p></blockquote>'); continue
        m = re.match(r'^[-*]\s+(.*)', s)
        if m:
            flush_p()
            if not lst or lst[0] != 'ul':
                flush_l(); out.append('<ul>'); lst = ('ul',)
            out.append('<li>' + m.group(1) + '</li>'); continue
        m = re.match(r'^(\d+)[.)]\s+(.*)', s)
        if m:
            flush_p()
            if not lst or lst[0] != 'ol':
                flush_l(); out.append('<ol>'); lst = ('ol',)
            out.append('<li>' + m.group(2) + '</li>'); continue
        # table-ish line: many pipes
        if s.count('|') >= 3:
            flush_p(); flush_l()
            out.append('<div class="table">' + s + '</div>'); continue
        if re.match(r'^-{3,}$', s):
            flush_p(); flush_l(); out.append('<hr>'); continue
        para.append(s)
    flush_p(); flush_l()
    html_body = '\n'.join(out)
    # merge consecutive li already handled; fix stray </ul> ordering is fine
    return html_body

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

# per-folder doc lists
by_folder = {f: [] for f in folder_order}
for d in docs:
    by_folder.setdefault(d[0], []).append(d)

# ---------- 6. pages: folder index + one page per document ----------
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
<div class="brand">📖 巴菲特文集<small>点击单词看释义 · ☆ 收藏生词</small></div>
{sidebar_inner}
</aside>
<div id="main">
<div id="topbar">
<a class="btn" href="{depth}index.html">☰ 目录</a>
<span class="pos">{html.escape(topbar_pos)}</span>
<span class="sp"></span>
<button id="wb-clear" title="清空生词本">清空生词</button>
<span style="color:#b3a181;font-size:12px">字号</span>
<button onclick="document.documentElement.style.fontSize='16px'">A−</button>
<button onclick="document.documentElement.style.fontSize='18px'">A＋</button>
</div>
<div class="page-wrap">
{body_inner}
</div>
</div>
</div>
<div id="tooltip"></div>
<button id="wordbook-btn">生词本 <span id="wb-count">0</span></button>
<div id="wordbook-panel">
<div class="hd"><h3 style="margin:0">生词本</h3><button class="close-wb">关闭</button></div>
<div id="wb-list"></div>
</div>
<script src="{depth}js/dict.js"></script>
<script src="{depth}js/ctx.js"></script>
<script src="{depth}js/app.js"></script>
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
        # prev/next bar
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
        body_html = ('<section class="doc">'
                     f'<div class="doc-kicker">{html.escape(fname)} · {idx}/{len(fdocs)}</div>'
                     f'<h2 class="doc-title">{html.escape(title)}</h2>'
                     f'<div class="doc-file">{html.escape(rel)}</div>'
                     + guide + md_to_html(body) + '</section>')
        # inject prev/next into topbar via extra span: simplest—prepend a nav row in body
        body_html = ('<div style="display:flex;gap:8px;margin-bottom:26px">' + ''.join(pn) + '</div>') + body_html
        depth = '../../'
        page = shell(title, f'{fname} · {short}', side, fname, body_html, depth)
        with open(os.path.join(fdir, fn), 'w', encoding='utf-8') as f:
            f.write(page)
    print('folder:', slug, len(fdocs), 'docs ->', fdir)

# ---------- 7. index ----------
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

index = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>巴菲特文集 · 英文学习版</title>
<link rel="stylesheet" href="css/style.css">
</head><body>
<div class="idx-wrap">
<h1>📖 巴菲特文集</h1>
<div class="sub">Warren Buffett Letters 1956–2025 · 英文学习交互版 · 共 {sum(len(by_folder.get(f,[])) for f in folder_order)} 篇</div>
{''.join(cards)}
<div class="hint">
<b>使用方法</b><br>
① 每篇顶部有<b>「中文导读」</b>：这篇讲了什么、核心观点、好词好句，先看它再读原文<br>
② 阅读时点击任意单词 → 弹出<b>音标 + 本文语境义/词典义 + 原文例句</b>；人名专名显示中文名<br>
③ 点「☆ 收藏」加入<b>生词本</b>（右下角，自动保存）<br>
④ 点空白处 / Esc / 滚动 → 释义框自动关闭<br>
⑤ 建议从「股东大会实录」或「Charlie Rose 访谈」开始，句子短、口语化最好读<br>
⑥ 遇到释义拿不准的词，直接来问我，我可以结合原句讲解
</div>
</div>
</body></html>'''
with open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8') as f:
    f.write(index)
print('index.html written')
print('DONE ->', OUT)
