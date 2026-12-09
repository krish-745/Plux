"""Rebuild pitch/figures/new/index.html by scanning figure folders.
Usage: python -I gallery.py <pitch/figures/new>"""
import html, json, re, sys
from pathlib import Path

root = Path(sys.argv[1])
ORDER = ["l1", "l2", "l3", "l4", "l5", "lens-product", "lens-tech", "lens-science", "lens-example", "simple", "complex"]
LABEL = {"l1": "Simple 1", "l2": "Simple 2", "l3": "Mid", "l4": "Complex", "l5": "Very complex",
         "lens-product": "Product lens", "lens-tech": "Tech lens", "lens-science": "Science lens",
         "lens-example": "Worked example", "simple": "Simple (v1)", "complex": "Complex (v1)"}

def rank(p):
    b = p.stem.replace("-v2", "")
    return (0 if p.stem.endswith("-v2") else 1, ORDER.index(b) if b in ORDER else 99, p.stem)

def lab(stem):
    b = stem.replace("-v2", "")
    return LABEL.get(b, b.replace("-", " ").capitalize()) + (" (v2, reworked)" if stem.endswith("-v2") else "")

fams = []
for d in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("_")):
    svgs = sorted(d.glob("*.svg"), key=rank)
    if not svgs: continue
    title = d.name.replace("-", " ").capitalize()
    meta = d / "meta.json"
    if meta.exists():
        title = json.loads(meta.read_text(encoding="utf-8")).get("title", title)
    fams.append((d.name, title, svgs))

css = """@font-face{font-family:Allo;src:url(../1_report_branch/docs/brand/fonts/Allo-Text-14-420-40.woff2)}
body{margin:0;font:15px Allo,'Helvetica Neue',Arial,sans-serif;color:#141414;background:#fbfaf7;
background-image:linear-gradient(#d9d4ca 1px,transparent 1px),linear-gradient(90deg,#d9d4ca 1px,transparent 1px),linear-gradient(rgba(217,212,202,.5) .5px,transparent .5px),linear-gradient(90deg,rgba(217,212,202,.5) .5px,transparent .5px);
background-size:120px 120px,120px 120px,24px 24px,24px 24px;padding:48px}
h1{font-size:32px;margin:0 0 8px}p.s{color:#5e5b55;margin:0 0 16px}nav{margin:0 0 32px;line-height:2}nav a{color:#c2611a;margin-right:14px}
section{background:#fbfaf7;border:1px solid #d9d4ca;margin:0 0 48px;padding:24px}
h2{margin:0 0 12px;font-size:20px}h2 a{color:#c2611a;font-size:14px;margin-left:8px}
.row{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:20px}
figure{margin:0;font-size:12px;color:#5e5b55}figure a{color:inherit;text-decoration:none}
img{width:100%;border:1px solid #d9d4ca;background:#fbfaf7;display:block;margin-bottom:4px}"""
css += """
.bar{position:sticky;top:0;z-index:5;background:#1c1d16;color:#fbfaf7;padding:10px 16px;margin:0 -48px 24px;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.bar input{font:inherit;padding:4px 8px;border:0}.bar button{font:inherit;background:#c2611a;color:#fff;border:0;padding:6px 12px;cursor:pointer}
.bar .ct{color:#eda461}.bar label{font-size:13px}
.an{display:flex;gap:4px;margin:4px 0;flex-wrap:wrap}.an button{font:12px inherit;border:1px solid #d9d4ca;background:#fff;padding:3px 8px;cursor:pointer}
.an button.on[data-v=keep]{background:#2e7d32;color:#fff;border-color:#2e7d32}.an button.on[data-v=maybe]{background:#eda461;border-color:#eda461}
.an button.on[data-v=drop]{background:#b3261e;color:#fff;border-color:#b3261e}.an button.on[data-v=star]{background:#141414;color:#fbfaf7}
figure textarea{width:100%;box-sizing:border-box;font:13px inherit;border:1px solid #d9d4ca;min-height:34px;resize:vertical}
figure.keep img{outline:4px solid #2e7d32}figure.drop img{opacity:.35}figure.star img{outline:4px solid #141414}
.fam{font:13px inherit;width:100%;box-sizing:border-box;border:1px solid #d9d4ca;margin:8px 0 0;min-height:30px}
.team{font-size:12px;color:#3d6db5;margin-top:2px}"""
fb_dir = root.parent / "feedback"
team = []
if fb_dir.exists():
    for f in sorted(fb_dir.glob("*.json")):
        try: team.append(json.loads(f.read_text(encoding="utf-8")))
        except Exception: pass
n = sum(len(s) for _, _, s in fams)
out = [f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Plux figures</title><style>{css}</style>',
       f'<h1>Plux figures</h1><p class="s">{len(fams)} families, {n} figures. Swiss ledger tokens on the graph-paper field. Click a figure to open it full size.</p><nav>']
out.insert(1, '<div class="bar"><b>Review</b><label>Your handle <input id="who" size="12" placeholder="e.g. product-lead"></label>'
           '<span class="ct" id="ct"></span><button id="exp">Export JSON</button><button id="clr" style="background:#5e5b55">Clear mine</button>'
           '<label>Saved in this browser. Export, put the file in pitch/figures/feedback/, commit and push.</label></div>')
out += [f'<a href="#{s}">{html.escape(t)}</a>' for s, t, _ in fams]
out.append("</nav>")
for slug, title, svgs in fams:
    page = f' <a href="{slug}/index.html">page</a>' if (root / slug / "index.html").exists() else ""
    out.append(f'<section id="{slug}"><h2>{html.escape(title)}{page}</h2><div class="row">')
    for s in svgs:
        rel = f"{slug}/{s.name}"
        out.append(f'<figure data-id="{rel}"><a href="{rel}"><img loading="lazy" src="{rel}" alt="{html.escape(title)}, {lab(s.stem)}">{lab(s.stem)}</a>'
                   '<div class="an"><button data-v="keep">✓ Keep</button><button data-v="maybe">? Maybe</button><button data-v="drop">✗ Drop</button><button data-v="star">★ Slide pick</button></div>'
                   '<textarea placeholder="Note: what to change, which slide"></textarea><div class="team"></div></figure>')
    out.append(f'</div><textarea class="fam" data-fam="{slug}" placeholder="Note on the whole {html.escape(title)} family"></textarea><div class="team" data-famteam="{slug}"></div></section>')
out.append("<script>const TEAM=" + json.dumps(team).replace("</", "<\\/") + ";\n" + r"""
const KEY='plux-figs-review';let st=JSON.parse(localStorage.getItem(KEY)||'{"who":"","figs":{},"fams":{}}');
const save=()=>{localStorage.setItem(KEY,JSON.stringify(st));count()};
const who=document.getElementById('who');who.value=st.who||'';who.oninput=()=>{st.who=who.value;save()};
function count(){const v=Object.values(st.figs);const c=k=>v.filter(x=>x.v===k).length;
 document.getElementById('ct').textContent=`✓ ${c('keep')}  ? ${c('maybe')}  ✗ ${c('drop')}  ★ ${v.filter(x=>x.star).length}`}
document.querySelectorAll('figure[data-id]').forEach(f=>{const id=f.dataset.id;const s=()=>st.figs[id]||(st.figs[id]={v:'',star:false,note:''});
 const paint=()=>{const x=st.figs[id]||{};f.className=(x.v||'')+(x.star?' star':'');
  f.querySelectorAll('.an button').forEach(b=>b.classList.toggle('on',b.dataset.v==='star'?!!x.star:b.dataset.v===x.v))};
 f.querySelectorAll('.an button').forEach(b=>b.onclick=()=>{const x=s();if(b.dataset.v==='star')x.star=!x.star;else x.v=x.v===b.dataset.v?'':b.dataset.v;paint();save()});
 const t=f.querySelector('textarea');t.value=(st.figs[id]||{}).note||'';t.oninput=()=>{s().note=t.value;save()};paint();
 const tm=TEAM.map(r=>{const x=(r.figs||{})[id];if(!x||(!x.v&&!x.star&&!x.note))return'';return `${r.who||'?'}: ${x.v||''}${x.star?' ★':''}${x.note?' "'+x.note+'"':''}`}).filter(Boolean);
 f.querySelector('.team').textContent=tm.join(' · ')});
document.querySelectorAll('textarea.fam').forEach(t=>{const k=t.dataset.fam;t.value=st.fams[k]||'';t.oninput=()=>{st.fams[k]=t.value;save()};
 document.querySelector(`[data-famteam="${k}"]`).textContent=TEAM.filter(r=>(r.fams||{})[k]).map(r=>`${r.who||'?'}: "${r.fams[k]}"`).join(' · ')});
document.getElementById('exp').onclick=()=>{if(!st.who){alert('Type your handle first');return}
 const figs={};for(const[k,x]of Object.entries(st.figs))if(x.v||x.star||x.note)figs[k]=x;
 const fams={};for(const[k,x]of Object.entries(st.fams))if(x)fams[k]=x;
 const b=new Blob([JSON.stringify({who:st.who,exported:new Date().toISOString(),figs,fams},null,1)],{type:'application/json'});
 const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download=`figs-${st.who.replace(/[^a-z0-9_-]/gi,'_')}.json`;a.click()};
document.getElementById('clr').onclick=()=>{if(confirm('Clear your marks in this browser?')){st={who:st.who,figs:{},fams:{}};save();location.reload()}};
count();
</script>""")
(root / "index.html").write_text("\n".join(out), encoding="utf-8")
print(f"{len(fams)} families, {n} svgs")
