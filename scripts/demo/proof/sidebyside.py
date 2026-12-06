"""Build the product lead's side-by-side page from shots/proof/{sid}/case{N}/{before,after}.png.
Images are shrunk to JPEG (sips) under art/ and published next to the page. Usage: python3 sidebyside.py"""
import html, json, os, subprocess
from pathlib import Path

ROOT = Path(os.environ.get("DEMO_OUT", "/tmp/demo-proof"))
SRC = ROOT / "shots/review"
OUT = ROOT / "codex-sbs"
ART = OUT / "art"
STUDENTS = [("N01", "Mechanical → software engineer"), ("C011", "Economics → quant trading"), ("S037", "CSE → product or founder")]
CASES = [
    (1, "Fewer study hours", "Weekly hours drop (N01 and S037 to 4 h, C011 to 2 h); the week re-fits."),
    (2, "No electives left", "Open electives go to 0 and credit headroom to 0; the plan stops adding elective courses."),
    (3, "CGPA eligibility change", "Set N01 and S037 to 7.6 and C011 to 7.3. Compare what the minor rules allow."),
    (4, "Catalogue edit", "An admin moves one course to another semester (MEX39 → Sem 8, CBX03 → Sem 8, CSX29 → Sem 7); the check where the plan places the courses."),
    (5, "Quiz answered wrong", "Submit incorrect answers to a scheduled check and compare the next week."),
    (6, "Quiz answered right", "Submit correct answers to scheduled checks and compare the updated record and plan."),
    (7, "Goal change", "A new goal (N01 → AI, C011 → finance, S037 → software engineer) re-targets the plan."),
    (8, "Reject a course, offering lever", "Try rejecting a compulsory course, setting negative headroom, and offering a course in Semester 99. Compare the unchanged plan and the refusal reasons."),
]


def notes():
    p = SRC / "index.json"
    if not p.exists():
        return {}
    d = json.loads(p.read_text())
    rows = d if isinstance(d, list) else d.get("pairs") or d.get("cases") or []
    out = {}
    for r in rows:
        sid = r.get("sid") or r.get("student")
        n = r.get("case") or r.get("n")
        if sid and n is not None:
            out[(sid, int(str(n).replace("case", "")))] = r.get("moved") or r.get("note") or r.get("what") or ""
    return out


def shrink(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "72", "--resampleWidth", "1280", str(src), "--out", str(dst)],
                   check=True, capture_output=True)


def build():
    N = notes()
    files = {}
    done = 0
    sections = []
    for n, name, ask in CASES:
        rows = []
        for sid, who in STUDENTS:
            d = SRC / sid / f"case{n}"
            b, a = d / "before.png", d / "after.png"
            if b.exists() and a.exists():
                done += 1
                for tag, p in (("before", b), ("after", a)):
                    rel = f"art/{sid}-c{n}-{tag}.jpg"
                    shrink(p, OUT / rel)
                    files[rel] = str(OUT / rel)
                note = html.escape(N.get((sid, n), ""))
                rows.append(f"""<div class="pair"><div class="who"><b>{sid}</b><span>{html.escape(who)}</span></div>
<figure><figcaption>Before</figcaption><a href="art/{sid}-c{n}-before.jpg"><img src="art/{sid}-c{n}-before.jpg" alt="{sid} case {n} before" loading="lazy"></a></figure>
<figure><figcaption>After</figcaption><a href="art/{sid}-c{n}-after.jpg"><img src="art/{sid}-c{n}-after.jpg" alt="{sid} case {n} after" loading="lazy"></a></figure>
<p class="moved">{note or "&nbsp;"}</p></div>""")
            else:
                rows.append(f'<div class="pair missing"><div class="who"><b>{sid}</b><span>{html.escape(who)}</span></div><p class="moved">Not shot yet.</p></div>')
        sections.append(f"""<section id="case-{n}"><header><span class="num">Case {n}</span><h2>{html.escape(name)}</h2><p>{html.escape(ask)}</p></header>{''.join(rows)}</section>""")
    nav = "".join(f'<a href="#case-{n}">{n}. {html.escape(name)}</a>' for n, name, _ in CASES)
    page = f"""<title>Plux Case Proofs</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
/* layout: a case index on top, then one band per case with a before/after row per student */
:root {{ --bg:#f5f6f8; --panel:#ffffff; --fg:#16181d; --muted:#5d6470; --line:#dfe3ea; --accent:#b8650f;
  --body:"Inter",system-ui,sans-serif; --head:"Space Grotesk","Inter",system-ui,sans-serif; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#111318; --panel:#191c23; --fg:#e9ebef; --muted:#9aa2ae; --line:#2a2f39; --accent:#f0a24a; color-scheme:dark }} }}
:root[data-theme="dark"] {{ --bg:#111318; --panel:#191c23; --fg:#e9ebef; --muted:#9aa2ae; --line:#2a2f39; --accent:#f0a24a; color-scheme:dark }}
body {{ background:var(--bg); color:var(--fg); font:15px/1.55 var(--body); padding-left:max(16px,env(safe-area-inset-left,0px)); padding-right:max(16px,env(safe-area-inset-right,0px)); padding-block:32px 64px }}
main {{ max-width:1400px; margin:0 auto; display:grid; gap:40px }}
h1 {{ font:600 2rem/1.15 var(--head); margin:0; text-wrap:balance }}
.lede {{ color:var(--muted); max-width:70ch; margin:8px 0 0 }}
.count {{ font-variant-numeric:tabular-nums; color:var(--accent); font-weight:600 }}
nav {{ display:flex; flex-wrap:wrap; gap:8px 16px; margin-top:16px }}
nav a {{ color:var(--fg); text-decoration:none; border-bottom:1px solid var(--line) }}
nav a:hover, nav a:focus-visible {{ border-color:var(--accent); outline:none }}
section {{ display:grid; gap:16px; scroll-margin-top:16px }}
section header {{ display:grid; gap:2px }}
.num {{ font:500 .75rem/1 var(--body); letter-spacing:.08em; text-transform:uppercase; color:var(--accent) }}
h2 {{ font:600 1.35rem/1.2 var(--head); margin:0 }}
section header p {{ margin:0; color:var(--muted) }}
.pair {{ display:grid; grid-template-columns:150px minmax(0,1fr) minmax(0,1fr); gap:12px; align-items:start; background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:12px }}
.who {{ display:grid; gap:2px }} .who span {{ color:var(--muted); font-size:.85rem }}
figure {{ margin:0; display:grid; gap:4px; min-width:0 }}
figcaption {{ font-size:.75rem; letter-spacing:.06em; text-transform:uppercase; color:var(--muted) }}
img {{ width:100%; height:auto; border-radius:4px; border:1px solid var(--line); display:block }}
.moved {{ grid-column:2 / -1; margin:0; color:var(--fg) }}
.missing .moved {{ grid-column:2 / -1; color:var(--muted) }}
@media (max-width:760px) {{ .pair {{ grid-template-columns:minmax(0,1fr) }} .moved, .missing .moved {{ grid-column:auto }} }}
</style>
<main>
<div><h1>Plux case proofs</h1>
<p class="lede">Each of Adobe's eight cases run live on three students, N01, C011 and S037, on the judges' build (live data only, demo date Wed 21 Oct 2026). For each pair: the screen before the case, the same screen after. <span class="count">{done} of 24</span> pairs shot.</p>
<nav aria-label="Cases">{nav}</nav></div>
{''.join(sections)}
</main>"""
    (OUT / "index.html").write_text(page)
    (OUT / "files.json").write_text(json.dumps(files))
    print(done, "pairs;", len(files), "images")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    build()
