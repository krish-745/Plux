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
    return (ORDER.index(p.stem) if p.stem in ORDER else 99, p.stem)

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
n = sum(len(s) for _, _, s in fams)
out = [f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Plux figures</title><style>{css}</style>',
       f'<h1>Plux figures</h1><p class="s">{len(fams)} families, {n} figures. Swiss ledger tokens on the graph-paper field. Click a figure to open it full size.</p><nav>']
out += [f'<a href="#{s}">{html.escape(t)}</a>' for s, t, _ in fams]
out.append("</nav>")
for slug, title, svgs in fams:
    page = f' <a href="{slug}/index.html">page</a>' if (root / slug / "index.html").exists() else ""
    out.append(f'<section id="{slug}"><h2>{html.escape(title)}{page}</h2><div class="row">')
    for s in svgs:
        rel = f"{slug}/{s.name}"
        out.append(f'<figure><a href="{rel}"><img loading="lazy" src="{rel}" alt="{html.escape(title)}, {LABEL.get(s.stem, s.stem)}">{LABEL.get(s.stem, s.stem)}</a></figure>')
    out.append("</div></section>")
(root / "index.html").write_text("\n".join(out), encoding="utf-8")
print(f"{len(fams)} families, {n} svgs")
