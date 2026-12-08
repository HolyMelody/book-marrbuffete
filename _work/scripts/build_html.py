# -*- coding: utf-8 -*-
"""Build a single interactive HTML reader for the Buffett letters corpus.
Click any word -> popup with phonetic + Chinese definition; wordbook saved to localStorage.
"""
import os, re, json, csv, html, sys

BASE = r'D:\Book\MarrBuffete\output'
DICT_CSV = r'D:\Book\MarrBuffete\ecdict.csv'
OUT_HTML = r'D:\Book\MarrBuffete\buffett-letters-reader.html'

# ---------- 1. collect corpus ----------
docs = []  # (folder, relpath, title, text)
for root, dirs, files in os.walk(BASE):
    dirs.sort()
    for fn in sorted(files):
        if not fn.endswith('.md') or fn == 'README.md':
            continue
        path = os.path.join(root, fn)
        rel = os.path.relpath(path, BASE)
        folder = rel.split(os.sep)[0]
        raw = open(path, encoding='utf-8').read()
        # title = first '# ' line or filename
        m = re.search(r'^#\s+(.+)$', raw, re.M)
        title = m.group(1).strip() if m else fn[:-3]
        # strip our metadata header lines (*Source: ...*) and leading '# '
        body = re.sub(r'^#\s+.*\n', '', raw, count=1)
        body = re.sub(r'^\*Source:[^\n]*\*\n', '', body)
        docs.append((folder, rel, title, body.strip()))

print('docs:', len(docs))

# ---------- 2. extract unique word tokens ----------
word_re = re.compile(r"[A-Za-z]+(?:['’][a-z]+)?")
tokens = set()
for _,_,_,body in docs:
    for w in word_re.findall(body):
        tokens.add(w.lower().replace('’', "'"))
print('unique tokens:', len(tokens))

# ---------- 3. load dictionary (only needed words) ----------
POS_RE = re.compile(r'^(n|v|vt|vi|adj|adv|prep|conj|pron|num|int|abbr|aux|art|symbol|phr|modal|pref|suf)\.\s*', re.I)

def clean_gloss(g):
    g = g.strip()
    # keep only first sense or two for tooltip brevity
    g = re.split(r'[；;]', g)[0]
    g = re.sub(r'\s{2,}', ' ', g)
    return g[:240]

entries = {}   # lowercase word -> [phon, gloss]
# ecdict.csv columns: word,phonetic,definition,translation,pos,collins,...
import csv as _csv
need = set(tokens)
with open(r'D:\Book\MarrBuffete\ecdict_test.csv', encoding='utf-8', errors='replace', newline='') as f:
    r = _csv.reader(f)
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
        gloss = row[3].strip() or row[2].strip()
        gloss = gloss.split('\n')[0].strip()
        gloss = re.sub(r'\s+', ' ', gloss)
        # keep first sense for brevity
        gloss = re.split(r'\\n|；', gloss)[0].strip(' ;；')
        if len(gloss) > 220:
            gloss = gloss[:220].rsplit(' ', 1)[0] + '…'
        if gloss:
            entries[w] = [phon, gloss]

print('dict entries found:', len(entries))

# map every token to a canonical entry via suffix stripping
missing = []
wordmap = {}
for t in sorted(tokens):
    hit = None
    cands = [t]
    for suf, rep in [("'s",''),('s',''),('es',''),('ies','y'),('ied','y'),
                     ('ing',''),('ed',''),('er',''),('est',''),('ly','')]:
        if t.endswith(suf) and len(t) > len(suf) + 2:
            cands.append(t[:-len(suf)] + rep)
    for cand in cands:
        if cand in entries:
            hit = cand
            break
        # ing/ed: try restored 'e' and doubled consonant
        if cand != t and cand + 'e' in entries:
            hit = cand + 'e'; break
        if cand != t and len(cand) >= 2 and cand[-1] == cand[-2] and cand[:-1] in entries:
            hit = cand[:-1]; break
    if hit:
        wordmap[t] = hit
    else:
        missing.append(t)
print('tokens mapped:', len(wordmap), 'missing:', len(missing))

# ---------- 4. build compact JS dict ----------
# emit {canonical: [phon, gloss]} for canonicals actually referenced
used = sorted(set(wordmap.values()))
jsdict = {k: entries[k] for k in used}
dict_js = 'const DICT=' + json.dumps(jsdict, ensure_ascii=False, separators=(',', ':')) + ';'
map_js = 'const WORDMAP=' + json.dumps(wordmap, ensure_ascii=False, separators=(',', ':')) + ';'
print('js dict size:', len(dict_js)//1024, 'KB; wordmap:', len(map_js)//1024, 'KB')

# ---------- 5. render docs to HTML ----------
def md_to_html(text):
    # escape
    t = html.escape(text, quote=False)
    # line-level: join hard-wrapped lines into paragraphs
    lines = t.split('\n')
    out = []
    para = []
    def flush():
        nonlocal para
        if para:
            out.append('<p>' + ' '.join(para) + '</p>')
            para = []
    for ln in lines:
        s = ln.strip()
        if not s:
            flush()
            continue
        if s.startswith('### '):
            flush(); out.append('<h4>' + s[4:] + '</h4>'); continue
        if s.startswith('## '):
            flush(); out.append('<h3>' + s[3:] + '</h3>'); continue
        if s.startswith('# '):
            flush(); out.append('<h2>' + s[2:] + '</h2>'); continue
        if s.startswith('> '):
            flush(); out.append('<blockquote>' + s[2:] + '</blockquote>'); continue
        if s.startswith('- ') or re.match(r'^\d+\.\s', s):
            flush()
            tag = 'li'
            out.append('<p class="li">' + s + '</p>')
            continue
        para.append(s)
    flush()
    # merge consecutive <p class="li"> into <ul>? keep simple, styled as list
    return '\n'.join(out)

folder_names = {
 '00-front-matter': '封面与目录',
 '01-partnership-letters': '合伙基金信件 1957-1969',
 '02-berkshire-shareholder-letters': '伯克希尔股东信 1970-2025',
 '04-annual-meeting-transcripts': '股东大会实录 1994-2020',
 '05-op-eds-articles': '专栏文章',
 '06-misc-letters-and-notes': '其他书信与文章',
 '07-charlie-rose-interviews': 'Charlie Rose 访谈',
}
folder_order = ['00-front-matter','01-partnership-letters','02-berkshire-shareholder-letters',
                '04-annual-meeting-transcripts','05-op-eds-articles',
                '06-misc-letters-and-notes','07-charlie-rose-interviews']

sections_html = []
toc_items = []
doc_idx = 0
for folder in folder_order:
    fdocs = [d for d in docs if d[0] == folder]
    if not fdocs:
        continue
    items = []
    for _, rel, title, body in fdocs:
        doc_idx += 1
        aid = f'doc-{doc_idx}'
        short = rel.split(os.sep)[-1][:-3]
        items.append((aid, short, title))
        sections_html.append(f'<section class="doc" id="{aid}">')
        sections_html.append(f'<h2 class="doc-title">{html.escape(title)}</h2>')
        sections_html.append(f'<div class="doc-file">{html.escape(rel)}</div>')
        sections_html.append(md_to_html(body))
        sections_html.append('</section>')
    toc_items.append((folder_names.get(folder, folder), items))

# TOC html
toc_html = []
for fname, items in toc_items:
    toc_html.append(f'<div class="toc-folder">{html.escape(fname)} <span class="cnt">{len(items)}</span></div>')
    for aid, short, title in items:
        toc_html.append(f'<a class="toc-item" href="#{aid}" data-target="{aid}" title="{html.escape(title)}">{html.escape(short)}</a>')

page = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>巴菲特文集 · 英文学习版</title>
<style>
:root { --bg:#faf8f4; --ink:#2b2b2b; --accent:#8a5a2b; --card:#fff; --line:#e5ddd0; --hl:#fff3c4; }
* { box-sizing:border-box; }
body { margin:0; font-family:"Georgia","Songti SC","SimSun",serif; background:var(--bg); color:var(--ink); display:flex; height:100vh; }
#sidebar { width:300px; min-width:300px; overflow-y:auto; background:#f3ede3; border-right:1px solid var(--line); padding:14px 10px; font-size:13px; }
#sidebar h1 { font-size:17px; margin:6px 8px 12px; color:var(--accent); }
.toc-folder { font-weight:bold; margin:14px 8px 4px; color:#6b5233; }
.toc-folder .cnt { color:#a08c6d; font-weight:normal; font-size:11px; }
.toc-item { display:block; padding:3px 8px; color:#4a4033; text-decoration:none; border-radius:4px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.toc-item:hover { background:#e8dfcf; }
#main { flex:1; overflow-y:auto; padding:28px 40px 120px; max-width:960px; }
.doc { margin-bottom:56px; padding-bottom:24px; border-bottom:1px dashed var(--line); }
.doc-title { font-size:24px; color:var(--accent); margin:0 0 4px; }
.doc-file { font-size:11px; color:#a08c6d; font-family:monospace; margin-bottom:14px; }
.doc p { font-size:17px; line-height:1.85; margin:0 0 14px; text-align:justify; }
.doc h3 { font-size:19px; margin:20px 0 8px; color:#6b4f2a; }
.doc h4 { font-size:16px; margin:16px 0 6px; color:#6b4f2a; }
.doc blockquote { border-left:3px solid var(--accent); margin:10px 0; padding:4px 14px; color:#5c5344; background:#fff; }
.doc .li { margin-left:18px; }
.doc .li::before { content:"• "; color:var(--accent); }
#tooltip { position:fixed; z-index:99; display:none; background:#fff; border:1px solid var(--line); border-radius:8px; box-shadow:0 6px 24px rgba(0,0,0,.15); padding:12px 14px; max-width:340px; font-family:"Segoe UI","Microsoft YaHei",sans-serif; font-size:14px; }
#tooltip .w { font-size:18px; font-weight:bold; color:var(--accent); }
#tooltip .ph { color:#888; margin-left:8px; font-style:italic; }
#tooltip .g { margin-top:6px; line-height:1.6; }
#tooltip .ops { margin-top:8px; }
#tooltip button { font-size:12px; padding:3px 10px; border:1px solid var(--accent); background:#fff; color:var(--accent); border-radius:12px; cursor:pointer; }
#tooltip button:hover { background:var(--accent); color:#fff; }
#wordbook-btn { position:fixed; right:18px; bottom:18px; z-index:50; background:var(--accent); color:#fff; border:none; border-radius:24px; padding:12px 20px; font-size:15px; cursor:pointer; box-shadow:0 4px 14px rgba(0,0,0,.2); }
#wordbook-panel { position:fixed; right:0; top:0; bottom:0; width:360px; z-index:60; background:#fff; border-left:1px solid var(--line); box-shadow:-6px 0 20px rgba(0,0,0,.1); transform:translateX(100%); transition:transform .25s; overflow-y:auto; padding:16px; font-family:"Segoe UI","Microsoft YaHei",sans-serif; }
#wordbook-panel.open { transform:none; }
#wordbook-panel h3 { margin:0 0 10px; font-size:16px; }
#wordbook-panel .wb-item { padding:8px 0; border-bottom:1px solid #eee; font-size:14px; }
#wordbook-panel .wb-item .w { font-weight:bold; color:var(--accent); cursor:pointer; }
#wordbook-panel .wb-item .g { color:#555; font-size:13px; }
#toolbar { position:fixed; left:310px; top:12px; z-index:40; display:flex; gap:6px; }
#toolbar button { font-size:12px; padding:4px 10px; border:1px solid var(--line); background:#fff; border-radius:12px; cursor:pointer; color:#5c5344; }
mark.sel { background:var(--hl); }
@media (max-width:900px){ #sidebar{display:none} #toolbar{left:8px} }
</style>
</head>
<body>
<div id="sidebar">
<h1>📖 巴菲特文集<br><small style="font-weight:normal;color:#a08c6d">点击任意单词查看释义</small></h1>
<div id="toc">__TOC__</div>
</div>
<div id="toolbar">
<button id="fs-down">A−</button><button id="fs-up">A＋</button>
<button id="wb-clear">清空生词本</button>
</div>
<div id="main">__BODY__</div>
<div id="tooltip"></div>
<button id="wordbook-btn">生词本 <span id="wb-count">0</span></button>
<div id="wordbook-panel"><h3>生词本</h3><div id="wb-list"></div></div>
<script>
__DICT__
__WORDMAP__
const WB_KEY='buffett_wb_v1';
let wb={}; try{wb=JSON.parse(localStorage.getItem(WB_KEY)||'{}')}catch(e){}
function saveWB(){localStorage.setItem(WB_KEY,JSON.stringify(wb));renderWB();}
function renderWB(){
  const n=Object.keys(wb).length; document.getElementById('wb-count').textContent=n;
  const el=document.getElementById('wb-list');
  el.innerHTML=Object.keys(wb).sort().map(w=>{
    const e=DICT[wb[w]]||DICT[w]; const g=e?e[1]:'';
    return `<div class="wb-item"><span class="w" data-w="${w}">${w}</span> <span style="color:#999">${e&&e[0]?e[0]:''}</span><div class="g">${g}</div></div>`;
  }).join('')||'<p style="color:#999">点击正文中的单词 → 点"收藏"加入生词本</p>';
}
document.getElementById('wb-clear').onclick=()=>{wb={};saveWB();};
document.getElementById('wordbook-btn').onclick=()=>document.getElementById('wordbook-panel').classList.toggle('open');
document.getElementById('wb-list').addEventListener('click',e=>{
  const s=e.target.closest('.w'); if(!s)return;
  const w=s.dataset.w; showTip(w, s.getBoundingClientRect());
});
// ---- word lookup ----
function lookup(raw){
  const w=raw.toLowerCase().replace(/[’‘]/g,"'");
  const canon=WORDMAP[w];
  if(canon&&DICT[canon])return{w,canon,e:DICT[canon]};
  // try progressive suffix strips for out-of-vocab inflections
  for(const suf of ["'s","s","es","ies","ied","ing","ed","er","est","ly"]){
    if(w.endsWith(suf)&&w.length>suf.length+2){
      let base=w.slice(0,-suf.length);
      if(suf==='ies')base=base+'y';
      if(suf==='ied')base=base+'y';
      if(suf==='ing'||suf==='ed'){
        for(const b of [base,base+'e',base+base.slice(-1)]){
          const c=WORDMAP[b]||b;
          if(DICT[c])return{w,canon:c,e:DICT[c]};
        }
      }
      const c=WORDMAP[base]||base;
      if(DICT[c])return{w,canon:c,e:DICT[c]};
    }
  }
  return null;
}
const tip=document.getElementById('tooltip');
function showTip(w,rect){
  const r=lookup(w);
  if(!r){tip.style.display='none';return;}
  const saved=wb[w]||wb[r.w];
  tip.innerHTML=`<div><span class="w">${r.w}</span>${r.e[0]?`<span class="ph">/${r.e[0]}/</span>`:''}</div><div class="g">${r.e[1]}</div><div class="ops"><button id="tip-save">${saved?'✓ 已收藏':'☆ 收藏'}</button></div>`;
  tip.style.display='block';
  const tw=tip.offsetWidth, th=tip.offsetHeight;
  let x=rect.left+window.scrollX, y=rect.bottom+window.scrollY+6;
  if(x+tw>window.innerWidth-10)x=window.innerWidth-tw-10;
  if(y+th>window.innerHeight-10)y=rect.top+window.scrollY-th-6;
  tip.style.left=x+'px'; tip.style.top=y+'px';
  document.getElementById('tip-save').onclick=()=>{
    if(wb[w]||wb[r.w]){delete wb[w];delete wb[r.w];}
    else wb[w]=r.canon;
    saveWB(); showTip(w,rect);
  };
}
document.addEventListener('click',e=>{
  if(e.target.closest('#tooltip,#wordbook-panel,#wordbook-btn,#toolbar,#sidebar'))return;
  // get word under cursor
  let range=null;
  if(document.caretRangeFromPoint){range=document.caretRangeFromPoint(e.clientX,e.clientY);}
  else if(document.caretPositionFromPoint){const p=document.caretPositionFromPoint(e.clientX,e.clientY);if(p)range=document.createRange(),range.setStart(p.offsetNode,p.offset),range.collapse(true);}
  if(!range)return;
  const node=range.startContainer;
  if(node.nodeType!==3)return;
  const txt=node.textContent; let i=range.startOffset;
  // expand to word boundaries
  const isW=c=>/[A-Za-z'’]/.test(c);
  let a=i,b=i;
  while(a>0&&isW(txt[a-1]))a--;
  while(b<txt.length&&isW(txt[b]))b++;
  if(a===b)return;
  const w=txt.slice(a,b);
  if(w.length<2)return;
  // position rect
  const r2=document.createRange(); r2.setStart(node,a); r2.setEnd(node,b);
  const rect=r2.getBoundingClientRect();
  showTip(w,rect);
});
document.addEventListener('scroll',()=>{tip.style.display='none';},{passive:true});
// font size
document.getElementById('fs-up').onclick=()=>{document.documentElement.style.fontSize=(parseFloat(getComputedStyle(document.body).fontSize)+1)+'px';};
document.getElementById('fs-down').onclick=()=>{document.documentElement.style.fontSize=(parseFloat(getComputedStyle(document.body).fontSize)-1)+'px';};
// smooth scroll for toc
document.querySelectorAll('.toc-item').forEach(a=>a.onclick=e=>{
  e.preventDefault();const t=document.getElementById(a.dataset.target);
  if(t)t.scrollIntoView({behavior:'smooth',block:'start'});
});
renderWB();
</script>
</body>
</html>'''

page = page.replace('__TOC__', '\n'.join(toc_html))
page = page.replace('__BODY__', '\n'.join(sections_html))
page = page.replace('__DICT__', dict_js)
page = page.replace('__WORDMAP__', map_js)

with open(OUT_HTML, 'w', encoding='utf-8') as f:
    f.write(page)
print('written:', OUT_HTML, os.path.getsize(OUT_HTML)//1024//1024, 'MB')
print('missing sample:', missing[:30])
