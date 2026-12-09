# Adds an "Inspirations" segment to the figure review page from the research JSON files.
# Usage: python add_inspirations.py <dir with insp_*.json>
import glob, json, re, sys, html, shutil

d = sys.argv[1]
page = "review/figures.html"
s = open(page, encoding="utf8").read()
s = re.sub(r"// ---- Inspirations \(generated\) ----.*?// ---- end inspirations ----\n", "", s, flags=re.S)
groups = {}
for p in sorted(glob.glob(d + "/insp_*.json")):
    try:
        for e in json.load(open(p, encoding="utf8")):
            groups.setdefault(e.get("kind", "other"), []).append(e)
    except Exception as ex:
        print("skip", p, ex)
labels = {"paper": "Research papers", "blog": "Product blogs and magazines", "consulting": "Consulting reports",
          "management": "Management slides", "dataviz": "Data-viz galleries", "edtech": "Learning science and edtech"}


def clean(svg):
    svg = re.sub(r"<script.*?</script>", "", svg, flags=re.S | re.I)
    svg = re.sub(r"\son\w+\s*=\s*(\"[^\"]*\"|'[^']*')", "", svg)
    svg = re.sub(r"<(image|foreignObject)\b.*?(/>|</\1>)", "", svg, flags=re.S | re.I)
    return svg


out = ["// ---- Inspirations (generated) ----"]
cards = []
for k, es in groups.items():
    for e in es:
        steps = "".join("<li>%s</li>" % html.escape(x) for x in e.get("steps", []))
        desc = ("<b>%s.</b> %s<ol>%s</ol><b>Why it could help us:</b> %s"
                % (html.escape(e.get("archetype", "")), html.escape(e.get("shows", "")), steps, html.escape(e.get("why", ""))))
        cards.append({"t": "%s: %s" % (labels.get(k, k), e.get("name", "")),
                      "src": "Inspiration only, redrawn, not copied. " + html.escape(e.get("source", "")),
                      "d": desc, "svg": clean(e.get("svg", ""))})
out.append("S.splice(S.findIndex(s=>s.id==='tour'),0,{id:'insp',name:'Inspirations (research)',note:"
           + json.dumps("Diagram styles found in research papers, product blogs, consulting reports, management slides, data-viz galleries and learning-science writing. Each is redrawn with placeholder labels. Rate them: good = try it in the report. Each card says how to read it and why it could help.")
           + ",cards:" + "[" + ",".join(
               "{t:%s,src:%s,d:%s,v:[()=>%s]}" % (json.dumps(c["t"]), json.dumps(c["src"]), json.dumps(c["d"]), json.dumps(c["svg"])) for c in cards)
           + "]});")
out.append("// ---- end inspirations ----\n")
marker = "// ---------- UI ----------"
s = s.replace(marker, "\n".join(out) + marker, 1)
open(page, "w", encoding="utf8").write(s)
shutil.copy(page, "../report/IIT_5709_figure_review.html")
print(len(cards), "cards")
