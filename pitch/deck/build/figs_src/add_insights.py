# Adds an "Insight figures (report data)" segment from ins2_*.json: action-title figures built from the report's own numbers.
# Usage: python add_insights.py <dir with ins2_*.json>   (run from report-src)
import glob, json, re, sys, html, shutil

d = sys.argv[1]
page = "review/figures.html"
s = open(page, encoding="utf8").read()
s = re.sub(r"// ---- Insights \(generated\) ----.*?// ---- end insights ----\n", "", s, flags=re.S)


def clean(svg):
    svg = re.sub(r"<script.*?</script>", "", svg, flags=re.S | re.I)
    svg = re.sub(r"\son\w+\s*=\s*(\"[^\"]*\"|'[^']*')", "", svg)
    return re.sub(r"<(image|foreignObject)\b.*?(/>|</\1>)", "", svg, flags=re.S | re.I)


cards = []
for p in sorted(glob.glob(d + "/ins2_*.json")):
    try:
        for e in json.load(open(p, encoding="utf8")):
            ins = "".join("<li>%s</li>" % html.escape(x) for x in e.get("insights", []))
            desc = ("<b>How to read it.</b> %s<br><b>What it tells us</b><ul>%s</ul><b>Derived.</b> %s<br><b>Alt text (for readers and scrapers).</b> <i>%s</i>"
                    % (html.escape(e.get("read", "")), ins, html.escape(e.get("derived", "")), html.escape(e.get("alt", ""))))
            cards.append({"t": e.get("title", ""), "src": "Report data, " + html.escape(e.get("report_ref", "")), "d": desc, "svg": clean(e.get("svg", ""))})
    except Exception as ex:
        print("skip", p, ex)
js = ("S.splice(S.findIndex(s=>s.id==='insp'),0,{id:'ins2',name:'Insight figures (our data)',note:"
      + json.dumps("New figures built only from numbers in the report. Each title states the finding, values are labelled on the marks, and every card gives a how-to-read, three takeaways, a derived number with its arithmetic, and alt text. Rate them good, mid or bad.")
      + ",cards:[" + ",".join("{t:%s,src:%s,d:%s,v:[()=>%s]}" % (json.dumps(c["t"]), json.dumps(c["src"]), json.dumps(c["d"]), json.dumps(c["svg"])) for c in cards) + "]});")
s = s.replace("// ---------- UI ----------", "// ---- Insights (generated) ----\n" + js + "\n// ---- end insights ----\n// ---------- UI ----------", 1)
open(page, "w", encoding="utf8").write(s)
shutil.copy(page, "../report/IIT_5709_figure_review.html")
print(len(cards), "insight cards")
