r"""albus -> Funktions-Netz (Inseln mit Brücken).
Aufruf: python tools\diagram.py datei.alb [aus.html]      (nur ansehen)
        python tools\diagram.py datei.alb|ordner --serve   (ansehen + Zeilen bearbeiten)
Jede Funktion (fn) und jedes Hauptprogramm (prog) ist eine Insel mit ihrem Code.
Eine Brücke läuft von der Zeile, die eine andere Funktion aufruft, zu dieser Funktion.
Dateien aus `use` werden mitgeladen. Der Text bleibt die Wahrheit, das Netz wird nur daraus berechnet."""
import sys
import re
import html
import os
import json


def parse(src):
    root = {"text": "", "kids": [], "line": 0}
    stack = [(-1, root)]
    for no, raw in enumerate(src.splitlines(), 1):
        if not raw.strip():
            continue
        ind = (len(raw) - len(raw.lstrip(" "))) // 4
        node = {"text": raw.strip(), "kids": [], "line": no}
        while stack and stack[-1][0] >= ind:
            stack.pop()
        stack[-1][1]["kids"].append(node)
        stack.append((ind, node))
    return root


def words(text):
    text = re.sub(r'"(?:\\.|[^"\\])*"', '""', text)
    text = re.split(r'\s#|\s//', text)[0]
    return re.findall(r"[A-Za-z_]\w*", text)


def find_use(text, here):
    m = re.match(r'use\s+"?([^"\s]+)"?\s*$', text)
    if not m:
        return None
    name = m.group(1)
    me = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(os.path.dirname(here), name), os.path.join(os.path.dirname(here), name + ".alb"),
              os.path.join(me, "..", "lib", name + ".alb"), os.path.join("lib", name + ".alb")):
        if os.path.isfile(p):
            return os.path.normpath(p)
    return None


FILES = []


def fidx(path):
    p = os.path.abspath(path)
    if p not in FILES:
        FILES.append(p)
    return FILES.index(p)


def collect(path, cards, seen):
    """Zerlegt eine Datei in Inseln (Karten): je fn und je prog eine, der Rest steht auf der Haupt-Karte."""
    seen.add(os.path.abspath(path))
    root = parse(open(path, encoding="utf-8").read())
    base = os.path.basename(path)
    f = fidx(path)
    top = {}

    def new(kind, title, ln, head):
        c = {"id": len(cards), "kind": kind, "title": title, "file": base, "lines": [], "f": f}
        cards.append(c)
        if head:
            c["lines"].append({"text": head, "ind": 0, "l": ln})
        return c

    def rec(node, ind, card):
        for k in node["kids"]:
            t = k["text"]
            if re.match(r'test\s+"', t):
                continue  # Tests gehören nicht ins Netz, sie färben nur die Funktionskarten
            m = re.match(r"fn (\w+)", t)
            if m:
                c = new("fn", m.group(1), k["line"], t)
                rec(k, 1, c)
            elif re.match(r"prog\b", t):
                c = new("prog", t.rstrip(":"), k["line"], t)
                rec(k, 1, c)
            else:
                if card is None:
                    if "c" not in top:
                        top["c"] = new("main", "Hauptteil", 0, None)
                    card = top["c"]
                card["lines"].append({"text": t, "ind": ind, "l": k["line"]})
                rec(k, ind + 1, card)

    rec(root, 0, None)
    for k in _all(root):
        p = find_use(k["text"], path)
        if p and os.path.abspath(p) not in seen:
            collect(p, cards, seen)


def _all(n):
    for k in n["kids"]:
        yield k
        yield from _all(k)


def build(path):
    cards = []
    collect(path, cards, set())
    fns = {c["title"]: c["id"] for c in cards if c["kind"] == "fn"}
    edges, seenE = [], set()
    for c in cards:
        for i, ln in enumerate(c["lines"]):
            w = words(ln["text"])
            if re.match(r"fn \w+", ln["text"]):
                w = w[2:]
            for x in w:
                t = fns.get(x)
                if t is not None and t != c["id"] and (c["id"], i, t) not in seenE:
                    seenE.add((c["id"], i, t))
                    edges.append({"a": c["id"], "i": i, "b": t})
    layer = {c["id"]: 0 for c in cards}
    for _ in range(len(cards)):
        ch = False
        for e in edges:
            if layer[e["b"]] < layer[e["a"]] + 1 and layer[e["a"]] < len(cards):
                layer[e["b"]] = layer[e["a"]] + 1
                ch = True
        if not ch:
            break
    for c in cards:
        c["layer"] = layer[c["id"]]
    return cards, edges


def render(cards):
    out = []
    for c in cards:
        rows = []
        for i, ln in enumerate(c["lines"]):
            rows.append(f'<div class="ln" id="l{c["id"]}_{i}" data-f="{c["f"]}" data-l="{ln["l"]}" '
                        f'style="padding-left:{ln["ind"] * 16 + 8}px">{html.escape(ln["text"])}</div>')
        out.append(f'<div class="card {c["kind"]}" id="c{c["id"]}" data-layer="{c["layer"]}">'
                   f'<div class="title"><b>{html.escape(c["title"])}</b><span>{html.escape(c["file"])}</span></div>'
                   f'{"".join(rows)}</div>')
    return "".join(out)


PAGE = r"""<!doctype html><html lang="de"><meta charset="utf-8"><title>albus Netz</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;900&family=Source+Sans+3:wght@400;600&family=Lora:ital@1&display=swap" rel="stylesheet">
<style>
:root{--bg:#f7f3ea;--fg:#1b1b1b;--card:#fffdf7;--fn:#efe6d2;--prog:#e9e0ec;--main:#f3dfc3;--thr:#b3261e;--bd:#1b1b1b}
html{color-scheme:light}
body{background:var(--bg);color:var(--fg);font:15px/1.5 'Source Sans 3',system-ui,sans-serif;margin:16px 24px}
h1{font:900 clamp(28px,5vw,44px)/1.1 'Playfair Display',serif;margin:0 0 4px;border-bottom:4px double var(--fg);padding-bottom:8px}
h1 small{display:block;font:italic 15px/1.4 Lora,serif;opacity:.7;margin-top:6px}
#wrap{position:relative;height:__H__px;min-width:100%}
.card{position:absolute;width:300px;border:1.5px solid var(--bd);border-radius:2px;background:var(--card);box-shadow:4px 4px 0 #0002;padding-bottom:6px}
.title{display:flex;justify-content:space-between;align-items:baseline;gap:8px;padding:6px 10px;border-bottom:1px solid var(--bd);cursor:grab;user-select:none}
.title b{font:700 17px 'Playfair Display',serif}
.fn .title{background:var(--fn)}.prog .title{background:var(--prog)}.main .title{background:var(--main)}
.title span{opacity:.6;font:italic 12px Lora,serif}
.ln{font:12.5px/1.45 ui-monospace,Consolas,monospace;white-space:pre-wrap;padding-top:1px;padding-bottom:1px;padding-right:8px}
.ln.call{border-right:4px solid var(--thr)}
.ln.bad{background:#b3261e26;outline:2px solid var(--thr)}
.card.pass .title{box-shadow:inset 6px 0 0 #2e7d32}.card.fail .title{box-shadow:inset 6px 0 0 var(--thr)}
.tb{font:700 12px 'Source Sans 3',sans-serif;font-style:normal;opacity:1!important;padding:0 6px;border:1px solid currentColor}.pass .tb{color:#2e7d32}.fail .tb{color:var(--thr)}
.ln[contenteditable]{outline:2px solid var(--thr);background:var(--card)}
#bar{margin:8px 0 12px;display:flex;gap:8px;flex-wrap:wrap}#bar button{font:inherit;padding:5px 12px;border:1px solid var(--bd);border-radius:2px;background:var(--card);color:var(--fg);cursor:pointer;letter-spacing:.04em}#bar button:hover{background:var(--thr);color:#fff}
a.back{color:var(--fg);font-weight:600;text-decoration:none;border-bottom:2px solid var(--thr)}a.back:hover{background:var(--thr);color:#fff}
svg{position:absolute;left:0;top:0;pointer-events:none;overflow:visible}
path{fill:none;stroke:var(--thr);stroke-width:2;opacity:.6}
path.on{opacity:1;stroke-width:3.5}
#term{position:fixed;left:0;right:0;bottom:0;background:#1b1b1b;color:#f7f3ea;border-top:4px double #f7f3ea;z-index:9;box-shadow:0 -4px 0 #0002}
#term .th{display:flex;gap:10px;align-items:baseline;padding:4px 14px;font:italic 13px Lora,serif;border-bottom:1px solid #f7f3ea55;cursor:pointer;user-select:none}
#term .th b{font:700 15px 'Playfair Display',serif;font-style:normal}#term .th i{flex:1}
#term button{font:inherit;font-size:13px;padding:1px 10px;border:1px solid #f7f3ea;background:none;color:#f7f3ea;cursor:pointer}#term button:hover{background:var(--thr)}
#term pre{margin:0;padding:8px 14px;height:200px;overflow:auto;font:13px/1.5 ui-monospace,Consolas,monospace;white-space:pre-wrap}
#term.zu pre,#term.zu .ti{display:none}#term .err{color:#ff8a80}#term .ok{color:#9ccc9c}#term .me{color:#f2c879}
#term .ti{display:flex;gap:8px;padding:4px 14px 8px;align-items:center}#term .ti span{font:13px ui-monospace,Consolas,monospace;color:#9ccc9c}
#term input{flex:1;font:13px ui-monospace,Consolas,monospace;background:#0e0e0e;color:#f7f3ea;border:1px solid #f7f3ea66;padding:3px 8px}#term input:disabled{opacity:.4}
body.serve{padding-bottom:300px}
#msg{position:fixed;right:16px;bottom:16px;background:#2c3e50;color:#fff;padding:6px 12px;border-radius:6px;display:none}
</style>
<h1>__TITLE__<small>Inseln = Funktionen, rote Brücken = Aufrufe. Titel ziehen verschiebt, Klick zeigt die Brücken. __HINT__</small></h1><div id="msg"></div>
<div id="bar"><button id="bArr">Anordnen</button><button id="bPng">Als Bild (PNG)</button><button id="bHtml">Als HTML</button></div>
<div id="wrap">__BODY__<svg id="svg"></svg></div>
<div id="term" hidden><div class="th" id="tth"><b>Terminal</b><i id="tst">…</i><button id="tRun">Neu starten</button><button id="tStop">Stopp</button><button id="tClr">Leeren</button></div><pre id="tout"></pre>
<div class="ti"><span>&gt;</span><input id="tIn" placeholder="Eingabe für das Programm, Enter sendet" autocomplete="off" disabled></div></div>
<script>
const E=__EDGES__,SERVE=__SERVE__,w=document.getElementById('wrap'),s=document.getElementById('svg');
const key='albus-netz2-'+location.pathname+location.search;let pos={};
try{pos=JSON.parse(localStorage.getItem(key)||'{}')}catch(e){}
let drag=null,sel=null;
const cards=[...document.querySelectorAll('.card')];
function fit(){let r=0,b=0;for(const c of cards){r=Math.max(r,c.offsetLeft+c.offsetWidth);b=Math.max(b,c.offsetTop+c.offsetHeight)}
  w.style.height=(b+32)+'px';w.style.width=(r+32)+'px'}
function savePos(){for(const c of cards)pos[c.id]=[c.offsetLeft,c.offsetTop];try{localStorage.setItem(key,JSON.stringify(pos))}catch(e){}}
function arrange(){
  const L={},nb={},cy={};cards.forEach(c=>{(L[c.dataset.layer]??=[]).push(c);nb[c.id]=[]});
  for(const e of E){nb['c'+e.a].push('c'+e.b);nb['c'+e.b].push('c'+e.a)}
  const ks=Object.keys(L).map(Number).sort((x,y)=>x-y);
  const place=(k,sort)=>{const m=c=>{const n=nb[c.id];return n.length?n.reduce((t,i)=>t+(cy[i]??0),0)/n.length:(cy[c.id]??0)};
    if(sort)L[k].sort((x,y)=>m(x)-m(y));
    let y=16,sc=0;for(const c of L[k]){const h=c.offsetHeight;if(y>16&&y+h>900){y=16;sc++}c.dataset.sc=sc;c.style.top=y+'px';cy[c.id]=y+h/2+sc*5000;y+=h+24}};
  ks.forEach(k=>place(k,false));
  for(let it=0;it<8;it++)(it%2?[...ks].reverse():ks).forEach(k=>place(k,true));
  let x=16;for(const k of ks){const n=1+Math.max(...L[k].map(c=>+c.dataset.sc));for(const c of L[k])c.style.left=(x+c.dataset.sc*330)+'px';x+=n*330+50}
  fit();savePos();draw(sel)}
const miss=cards.some(c=>!pos[c.id]);
if(miss){arrange();if(document.fonts)document.fonts.ready.then(()=>arrange())}else{for(const c of cards){c.style.left=pos[c.id][0]+'px';c.style.top=pos[c.id][1]+'px'}fit()}
for(const e of E){const l=document.getElementById('l'+e.a+'_'+e.i);if(l)l.classList.add('call')}
function draw(sel){
  s.innerHTML='';const r=w.getBoundingClientRect();
  s.setAttribute('width',r.width);s.setAttribute('height',r.height);
  for(const e of E){
    const A=document.getElementById('l'+e.a+'_'+e.i),B=document.querySelector('#c'+e.b+'>.title');
    if(!A||!B)continue;
    const x=A.getBoundingClientRect(),y=B.getBoundingClientRect();
    const fwd=y.left>x.right;
    const x1=(fwd?x.right:x.left)-r.left,y1=x.top+x.height/2-r.top;
    const x2=(fwd?y.left:y.right)-r.left,y2=y.top+y.height/2-r.top;
    const d=Math.max(60,Math.abs(x2-x1)/2)*(fwd?1:-1);
    const p=document.createElementNS('http://www.w3.org/2000/svg','path');
    p.setAttribute('d',`M${x1} ${y1} C${x1+d} ${y1} ${x2-d} ${y2} ${x2} ${y2}`);
    if(sel!==null&&(e.a===sel||e.b===sel))p.classList.add('on');
    s.appendChild(p);
  }
}
document.querySelectorAll('.title').forEach(t=>t.addEventListener('mousedown',e=>{
  const c=t.parentElement;drag={c,dx:e.clientX-c.offsetLeft,dy:e.clientY-c.offsetTop,moved:false};e.preventDefault()}));
addEventListener('mousemove',e=>{if(!drag)return;drag.moved=true;
  drag.c.style.left=Math.max(0,e.clientX-drag.dx)+'px';drag.c.style.top=Math.max(0,e.clientY-drag.dy)+'px';draw(sel)});
addEventListener('mouseup',()=>{if(!drag)return;const c=drag.c;
  if(drag.moved){fit();pos[c.id]=[c.offsetLeft,c.offsetTop];try{localStorage.setItem(key,JSON.stringify(pos))}catch(e){}}
  else{sel=+c.id.slice(1);document.querySelectorAll('.card').forEach(x=>x.style.outline='');c.style.outline='3px solid var(--thr)';}
  drag=null;draw(sel)});
document.body.addEventListener('click',e=>{if(!e.target.closest('.card')){sel=null;document.querySelectorAll('.card').forEach(x=>x.style.outline='');draw(null)}});
function msg(t){const m=document.getElementById('msg');m.textContent=t;m.style.display='block';setTimeout(()=>m.style.display='none',3000)}
if(SERVE)document.querySelectorAll('.ln').forEach(h=>h.addEventListener('dblclick',e=>{
  if(h.isContentEditable)return;
  const old=h.textContent;h.contentEditable='plaintext-only';h.focus();
  const done=async ok=>{h.removeEventListener('keydown',kd);h.removeEventListener('blur',bl);h.removeAttribute('contenteditable');
    const nw=h.textContent.replace(/\n/g,' ').trim();
    if(!ok||nw===old.trim()){h.textContent=old;return}
    const r=await fetch('/edit',{method:'POST',body:JSON.stringify({p:new URLSearchParams(location.search).get('p')||'',f:+h.dataset.f,l:+h.dataset.l,text:nw})});
    const j=await r.json();if(j.ok)location.reload();else{h.textContent=old;msg(j.error)}};
  const kd=e=>{if(e.key==='Enter'){e.preventDefault();done(true)}else if(e.key==='Escape')done(false)};
  const bl=()=>done(false);h.addEventListener('keydown',kd);h.addEventListener('blur',bl);}));

if(SERVE){
  document.body.classList.add('serve');
  const T=document.getElementById('term'),O=document.getElementById('tout'),St=document.getElementById('tst'),In=document.getElementById('tIn'),P=new URLSearchParams(location.search).get('p')||'';
  T.hidden=false;let stamp=null,gen=0,running=false;
  const post=async(u,b)=>(await fetch(u,{method:'POST',body:JSON.stringify(b)})).json();
  const add=(t,c)=>{if(!t)return;const near=O.scrollHeight-O.scrollTop-O.clientHeight<40,e=document.createElement('span');if(c)e.className=c;e.textContent=t;O.appendChild(e);if(near)O.scrollTop=O.scrollHeight};
  const setRun=v=>{running=v;In.disabled=!v;document.getElementById('tStop').disabled=!v;if(v)In.focus()};
  function clearMarks(){document.querySelectorAll('.ln.bad').forEach(x=>x.classList.remove('bad'));
    document.querySelectorAll('.card.pass,.card.fail').forEach(x=>x.classList.remove('pass','fail'));document.querySelectorAll('.tb').forEach(x=>x.remove())}
  function markTests(tests){const by={};
    for(const t of tests)for(const n of t.calls)(by[n]??={ok:0,bad:0})[t.ok?'ok':'bad']++;
    for(const c of cards){if(!c.classList.contains('fn'))continue;const r=by[c.querySelector('.title b').textContent];if(!r)continue;
      c.classList.add(r.bad?'fail':'pass');const b=document.createElement('span');b.className='tb';
      b.textContent=(r.bad?'✗ '+r.bad:'✓ '+r.ok);b.title=r.ok+' Test(s) grün, '+r.bad+' rot';c.querySelector('.title').appendChild(b)}}
  function markLine(n){document.querySelectorAll('.ln[data-f="0"][data-l="'+n+'"]').forEach(x=>{x.classList.add('bad');x.scrollIntoView({block:'nearest'})})}
  async function run(){
    const my=++gen;clearMarks();O.textContent='';setRun(false);St.textContent='prüft …';
    add('$ python albus.py '+(P||NAME)+'\n','ok');
    let j;try{j=await post('/run',{p:P})}catch(e){St.textContent='Server nicht erreichbar';return}
    if(my!==gen)return;
    if(j.error){add(j.error+'\n','err');St.textContent='Fehler';return}
    if(j.check&&j.check.error){add(j.check.error+'\n','err');add('[Prüfung fehlgeschlagen, das Programm wurde nicht gestartet]\n','err');
      if(j.check.line)markLine(j.check.line);St.textContent=new Date().toLocaleTimeString()+' · Fehler in der Prüfung';return}
    const tests=(j.check&&j.check.tests)||[];
    if(tests.length){for(const t of tests)add((t.ok?'✓ ':'✗ ')+t.name+(t.ok?'':(t.line?' (Zeile '+t.line+')':'')+': '+t.msg)+'\n',t.ok?'ok':'err');
      const red=tests.filter(t=>!t.ok).length;add(tests.length+' Tests, '+red+' rot\n\n',red?'err':'ok');markTests(tests);
      for(const t of tests)if(!t.ok&&t.line)markLine(t.line)}
    setRun(true);St.textContent='läuft …';let from=0;
    while(my===gen){
      let r;try{r=await (await fetch('/poll?p='+encodeURIComponent(P)+'&id='+j.id+'&from='+from)).json()}catch(e){St.textContent='Server nicht erreichbar';setRun(false);return}
      if(my!==gen)return;
      for(const [k,t] of r.chunks)add(t,k==='e'?'err':'');from=r.n;
      if(r.done){setRun(false);const good=r.code===0;
        add('\n['+(r.stopped?'gestoppt':'Ende, Code '+r.code)+', '+r.ms+' ms]\n',good?'ok':'err');
        St.textContent=new Date().toLocaleTimeString()+' · '+(good?'ok':r.stopped?'gestoppt':'Fehler');return}
      await new Promise(x=>setTimeout(x,150));
    }
  }
  async function watch(){
    try{const j=await (await fetch('/stamp?p='+encodeURIComponent(P))).json();
      if(stamp!==null&&j.t!==stamp){stamp=j.t;location.reload();return}stamp=j.t}catch(e){}
    setTimeout(watch,1500)}
  In.addEventListener('keydown',async e=>{if(e.key!=='Enter'||!running)return;const t=In.value;In.value='';add('> '+t+'\n','me');
    try{await post('/send',{p:P,text:t})}catch(x){add('(konnte nicht senden)\n','err')}});
  document.getElementById('tRun').onclick=e=>{e.stopPropagation();run()};
  document.getElementById('tStop').onclick=async e=>{e.stopPropagation();try{await post('/stop',{p:P})}catch(x){}};
  document.getElementById('tClr').onclick=e=>{e.stopPropagation();O.textContent=''};
  document.getElementById('tth').onclick=()=>T.classList.toggle('zu');
  setTimeout(run,0);watch();
}
function save(data,name,type){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data],{type}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)}
const NAME=document.querySelector('h1').firstChild.textContent.trim().replace(/\.alb$/,'');
document.getElementById('bArr').onclick=()=>arrange();
document.getElementById('bHtml').onclick=()=>{
  fit();const all={};cards.forEach(c=>all[c.id]=[c.offsetLeft,c.offsetTop]);
  const d=document.documentElement.cloneNode(true);
  d.querySelectorAll('#bar,#msg,#term').forEach(x=>x.remove());
  d.querySelectorAll('a[href="/"]').forEach(x=>x.parentElement.remove());
  d.querySelectorAll('.card').forEach(x=>x.style.outline='');
  d.querySelectorAll('[contenteditable]').forEach(x=>x.removeAttribute('contenteditable'));
  const sc=d.querySelector('script');
  sc.textContent=sc.textContent.replace('let pos={}','let pos='+JSON.stringify(all)).replace(/SERVE=(true|false)/,'SERVE=false');
  save('<!doctype html>\n'+d.outerHTML,NAME+'.netz.html','text/html')};
document.getElementById('bPng').onclick=()=>{
  fit();draw(null);const S=2,r=w.getBoundingClientRect(),cv=document.createElement('canvas');
  cv.width=r.width*S;cv.height=r.height*S;const x=cv.getContext('2d');x.scale(S,S);
  const root=getComputedStyle(document.documentElement),fg=getComputedStyle(document.body).color;
  x.fillStyle=getComputedStyle(document.body).backgroundColor;x.fillRect(0,0,r.width,r.height);
  for(const c of cards){const cr=c.getBoundingClientRect(),cx=cr.left-r.left,cyy=cr.top-r.top,cs=getComputedStyle(c);
    x.beginPath();x.roundRect(cx,cyy,cr.width,cr.height,10);x.fillStyle=cs.backgroundColor;x.fill();x.strokeStyle=cs.borderTopColor;x.lineWidth=1.5;x.stroke();
    const t=c.querySelector('.title'),tr=t.getBoundingClientRect();
    x.beginPath();x.roundRect(cx,cyy,cr.width,tr.height,[10,10,0,0]);x.fillStyle=getComputedStyle(t).backgroundColor;x.fill();
    x.textBaseline='middle';x.fillStyle=fg;x.font='bold 17px "Playfair Display",serif';x.textAlign='left';x.fillText(t.querySelector('b').textContent,cx+10,cyy+tr.height/2);
    x.globalAlpha=.6;x.font='italic 12px Lora,serif';x.textAlign='right';x.fillText(t.querySelector('span').textContent,cx+cr.width-10,cyy+tr.height/2);x.globalAlpha=1;
    x.textAlign='left';x.textBaseline='alphabetic';x.font='12.5px ui-monospace,Consolas,monospace';const cw=x.measureText('M').width,lh=12.5*1.45;
    for(const l of c.querySelectorAll('.ln')){const lr=l.getBoundingClientRect(),pl=parseFloat(getComputedStyle(l).paddingLeft),n=Math.max(1,Math.floor((lr.width-pl-8)/cw)),tx=l.textContent;
      for(let i=0,j=0;i<tx.length||j===0;i+=n,j++)x.fillText(tx.slice(i,i+n),lr.left-r.left+pl,lr.top-r.top+(j+.8)*lh+1);
      if(l.classList.contains('call')){x.fillStyle=root.getPropertyValue('--thr');x.fillRect(lr.right-r.left-4,lr.top-r.top,4,lr.height);x.fillStyle=fg}}}
  x.lineWidth=2;x.globalAlpha=.6;x.strokeStyle=root.getPropertyValue('--thr');
  s.querySelectorAll('path').forEach(p=>x.stroke(new Path2D(p.getAttribute('d'))));
  cv.toBlob(b=>save(b,NAME+'.netz.png','image/png'))};
addEventListener('resize',()=>draw(sel));draw(null);
</script></html>"""


def page_for(path, serve):
    FILES.clear()
    cards, edges = build(path)
    height = max(600, max([sum(1 for c in cards if c["layer"] == L) for L in {c["layer"] for c in cards}] or [1]) * 0 +
                 max([sum(len(c["lines"]) * 19 + 60 for c in cards if c["layer"] == L) for L in {c["layer"] for c in cards}] or [0]) + 60)
    hint = "Doppelklick auf eine Zeile = bearbeiten (Enter speichert, Esc bricht ab)." if serve else ""
    page = (PAGE.replace("__TITLE__", html.escape(os.path.basename(path))).replace("__HINT__", hint)
            .replace("__SERVE__", "true" if serve else "false").replace("__H__", str(height))
            .replace("__BODY__", render(cards)).replace("__EDGES__", json.dumps(edges)))
    fns = [c for c in cards if c["kind"] == "fn"]
    return page, fns, edges


def edit_line(fi, line, text):
    """Eine Zeile ersetzen, Einrückung und Zeilenende bleiben. Gibt Fehlertext oder None zurück."""
    if not (0 <= fi < len(FILES)):
        return "Datei unbekannt"
    p = FILES[fi]
    raw = open(p, "rb").read().decode("utf-8")
    lines = raw.split("\n")
    if not (1 <= line <= len(lines)) or "\n" in text or "\r" in text:
        return "Zeile ungültig"
    old = lines[line - 1]
    cr = "\r" if old.endswith("\r") else ""
    core = old[:-1] if cr else old
    ind = core[: len(core) - len(core.lstrip(" "))]
    bak = p + ".bak"
    if not os.path.exists(bak):
        open(bak, "wb").write(raw.encode("utf-8"))
    lines[line - 1] = ind + text + cr
    open(p, "wb").write("\n".join(lines).encode("utf-8"))
    return None


def index_page(root):
    """Liste aller .alb-Programme (ohne tests), nach Ordner gruppiert."""
    groups = {}
    for d, _, fs in os.walk(root):
        rel = os.path.relpath(d, root)
        if rel.split(os.sep)[0] in ("tests", "diagrams", "node_modules", ".git"):
            continue
        for f in sorted(fs):
            if f.endswith(".alb"):
                p = os.path.join(d, f)
                try:
                    _, fns, edges = page_for(p, False)
                    info = f"{len(fns)} fn, {len(edges)} Brücken"
                except Exception as e:
                    info = "Fehler: " + str(e)
                groups.setdefault(rel, []).append((os.path.relpath(p, root).replace(os.sep, "/"), info))
    rows = []
    for g in sorted(groups):
        rows.append(f"<h2>{html.escape(g if g != '.' else 'Hauptordner')}</h2><ul>")
        for rel, info in groups[g]:
            rows.append(f'<li><a href="/view?p={html.escape(rel)}">{html.escape(rel.split("/")[-1])}</a> <small>{info}</small></li>')
        rows.append("</ul>")
    total = sum(len(v) for v in groups.values())
    return ('<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>albus Programme</title>'
            '<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;900&family=Source+Sans+3:wght@400;600&family=Lora:ital@1&display=swap" rel="stylesheet">'
            '<style>html{color-scheme:light}:root{--bg:#f7f3ea;--fg:#1b1b1b;--thr:#b3261e}'
            'body{background:var(--bg);color:var(--fg);font:16px/1.6 "Source Sans 3",system-ui,sans-serif;margin:16px 24px;max-width:980px}'
            'h1{font:900 clamp(34px,6vw,60px)/1.1 "Playfair Display",serif;margin:0 0 4px;border-bottom:4px double var(--fg);padding-bottom:8px}'
            'h1 small{display:block;font:italic 16px/1.4 Lora,serif;opacity:.7;margin-top:6px}'
            'h2{font:700 22px "Playfair Display",serif;margin:26px 0 6px;border-bottom:1px solid var(--fg)}'
            'ul{list-style:none;padding:0 4px 0 0;margin:12px 0 0;columns:2 280px;column-gap:24px}li{padding:6px 10px;margin:0 0 6px;break-inside:avoid;background:#fffdf7;border:1px solid var(--fg);box-shadow:3px 3px 0 var(--fg);transition:transform .15s,box-shadow .15s}li:hover{transform:translate(-2px,-2px);box-shadow:5px 5px 0 var(--thr)}'
            'a{color:var(--fg);font-weight:600;text-decoration:none;border-bottom:2px solid var(--thr)}a:hover{background:var(--thr);color:#fff}'
            'small{font:italic 13px Lora,serif;opacity:.65;margin-left:6px}</style>'
            f'<h1>Alle albus-Programme<small>{total} Programme. Klick öffnet das Funktionsnetz.</small></h1>'
            + "".join(rows) + "</html>")


class Run:
    """Ein laufendes Programm: Ausgabe sammelt sich in `chunks`, Eingabe geht über stdin."""
    LIMIT = 600      # Sekunden, danach wird es beendet
    MAX_CHARS = 2_000_000

    def __init__(self, proc):
        import threading
        import time
        self.proc, self.chunks, self.done, self.stopped = proc, [], False, False
        self.lock, self.t0, self.size, self.end = threading.Lock(), time.time(), 0, None
        self.id = str(int(self.t0 * 1000))
        readers = [threading.Thread(target=self.read, args=(proc.stdout, "o"), daemon=True),
                   threading.Thread(target=self.read, args=(proc.stderr, "e"), daemon=True)]
        for r in readers:
            r.start()
        threading.Thread(target=self.wait, args=(readers,), daemon=True).start()
        threading.Timer(self.LIMIT, self.kill).start()

    def read(self, pipe, kind):
        import codecs
        dec = codecs.getincrementaldecoder("utf-8")("replace")
        while True:
            b = pipe.read1(4096)
            if not b:
                break
            text = dec.decode(b)
            with self.lock:
                self.size += len(text)
                if self.size > self.MAX_CHARS:
                    self.chunks.append(("e", "\n[zu viel Ausgabe, das Programm wurde beendet]\n"))
                    self.kill()
                    break
                self.chunks.append((kind, text))

    def wait(self, readers):
        import time
        self.proc.wait()
        for r in readers:
            r.join(2)
        with self.lock:
            self.done, self.end = True, time.time()

    def kill(self):
        if self.proc.poll() is None:
            self.stopped = True
            try:
                self.proc.kill()
            except OSError:
                pass

    def send(self, text):
        if self.proc.poll() is None:
            try:
                self.proc.stdin.write((text + "\n").encode("utf-8"))
                self.proc.stdin.flush()
            except OSError:
                pass


def serve(path, port):
    import subprocess
    import threading
    import time
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from urllib.parse import urlparse, parse_qs

    runs, runs_lock = {}, threading.Lock()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    hosts = (f"127.0.0.1:{port}", f"localhost:{port}")

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body, ctype):
            b = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def nope(self):
            self.send(404, '<!doctype html><html lang="de"><meta charset="utf-8"><title>Nicht gefunden</title>'
                      '<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@900&family=Lora:ital@1&display=swap" rel="stylesheet">'
                      '<style>html{color-scheme:light}body{background:#f7f3ea;color:#1b1b1b;margin:48px 24px;max-width:700px}'
                      'h1{font:900 clamp(40px,8vw,72px)/1.1 "Playfair Display",serif;border-bottom:4px double #1b1b1b}'
                      'p{font:italic 18px Lora,serif}a{color:#1b1b1b;border-bottom:2px solid #b3261e;text-decoration:none}a:hover{background:#b3261e;color:#fff}</style>'
                      '<h1>Nicht gefunden</h1><p>Diese Seite gibt es nicht. <a href="/">Zurück zu allen Programmen</a></p></html>', "text/html")

        def pick(self, rel):
            if not os.path.isdir(path):
                return path
            p = os.path.normpath(os.path.join(path, rel))
            if not p.endswith(".alb") or not os.path.abspath(p).startswith(os.path.abspath(path)) or not os.path.isfile(p):
                return None
            return p

        def host_ok(self):
            return self.headers.get("Host", "") in hosts

        def post_ok(self):
            """Nur Aufrufe von unserer eigenen Seite: sonst könnte jede fremde Webseite hier Programme starten (run_command!)."""
            return self.host_ok() and self.headers.get("Origin") in ("http://" + h for h in hosts)

        def body(self):
            return json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")

        def do_GET(self):
            u = urlparse(self.path)
            if not self.host_ok():
                return self.nope()
            q = parse_qs(u.query)
            if u.path == "/stamp":
                p = self.pick(q.get("p", [""])[0])
                if not p:
                    return self.nope()
                d = os.path.dirname(p)
                t = max(os.path.getmtime(os.path.join(d, x)) for x in os.listdir(d) if x.endswith(".alb"))
                return self.send(200, json.dumps({"t": t}), "application/json")
            if u.path == "/poll":
                p = self.pick(q.get("p", [""])[0])
                if not p:
                    return self.nope()
                with runs_lock:
                    r = runs.get(os.path.abspath(p))
                if not r or r.id != q.get("id", [""])[0]:
                    return self.send(200, json.dumps({"chunks": [], "n": 0, "done": True, "code": -1, "ms": 0, "stopped": True}), "application/json")
                start = int(q.get("from", ["0"])[0] or 0)
                with r.lock:
                    out = {"chunks": r.chunks[start:], "n": len(r.chunks), "done": r.done}
                    out.update(code=r.proc.returncode, stopped=r.stopped, ms=int(((r.end or time.time()) - r.t0) * 1000))
                return self.send(200, json.dumps(out), "application/json")
            if u.path == "/" and os.path.isdir(path):
                return self.send(200, index_page(path), "text/html")
            if u.path in ("/", "/view"):
                p = self.pick(q.get("p", [""])[0])
                if not p:
                    return self.nope()
                page = page_for(p, True)[0]
                if os.path.isdir(path):
                    page = page.replace("<h1>", '<p><a class="back" href="/">&larr; alle Programme</a></p><h1>', 1)
                return self.send(200, page, "text/html")
            self.nope()

        def do_POST(self):
            if self.path not in ("/run", "/send", "/stop", "/edit") or not self.post_ok():
                return self.nope()
            try:
                d = self.body()
                p = self.pick(d.get("p", ""))
                if not p:
                    raise ValueError("Pfad nicht erlaubt")
                key = os.path.abspath(p)
                if self.path == "/run":
                    return self.send(200, json.dumps(self.start(p, key)), "application/json")
                if self.path in ("/send", "/stop"):
                    with runs_lock:
                        r = runs.get(key)
                    if r and self.path == "/send":
                        r.send(str(d.get("text", ""))[:10000])
                    elif r:
                        r.kill()
                    return self.send(200, json.dumps({"ok": True}), "application/json")
                page_for(p, True)
                err = edit_line(int(d["f"]), int(d["l"]), str(d["text"]))
            except Exception as e:
                err = str(e)
            self.send(200, json.dumps({"ok": err is None, "error": err}), "application/json")

        def start(self, p, key):
            """Alten Lauf beenden, Programm prüfen (+ Tests), dann starten."""
            with runs_lock:
                old = runs.pop(key, None)
            if old:
                old.kill()
            env = dict(os.environ, PYTHONIOENCODING="utf-8")
            albus = os.path.join(root, "albus.py")
            try:
                c = subprocess.run([sys.executable, albus, "--test", "--json", os.path.abspath(p)], cwd=root, env=env,
                                   stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
                check = json.loads(c.stdout.decode("utf-8", "replace").strip().splitlines()[-1])
            except subprocess.TimeoutExpired:
                return {"error": "Die Prüfung war nach 30 Sekunden nicht fertig (Endlosschleife in einem test?)."}
            except Exception:
                check = None
            if check and check.get("error"):
                return {"check": check}
            proc = subprocess.Popen([sys.executable, "-u", albus, os.path.abspath(p)], cwd=root, env=env,
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            r = Run(proc)
            with runs_lock:
                runs[key] = r
            return {"id": r.id, "check": check}

    print(f"Diagramm-Editor: http://127.0.0.1:{port}  (Strg+C beendet; Sicherung: DATEI.bak)")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    path = args[0]
    if "--serve" in sys.argv:
        return serve(path, 8765)
    out = args[1] if len(args) > 1 else os.path.splitext(path)[0] + ".diagram.html"
    page, fns, edges = page_for(path, False)
    open(out, "w", encoding="utf-8").write(page)
    print(f"ok: {len(fns)} Funktionen, {len(edges)} Brücken -> {out}")


main()
