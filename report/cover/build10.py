"""Round 10: the chosen system (warm palette, claim rows) as print assets for the LaTeX reports.
Renders, per DESIGN.md, the frozen dark head band (one per section, each with its own torn animal panel)
and the torn sky foot strip as PNGs into report-src/img/sys/. Text stays in LaTeX (real, tagged).
    python3 report/cover/build10.py
"""
import pathlib, sys, io, contextlib, subprocess, tempfile
here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here))
with contextlib.redirect_stdout(io.StringIO()):
    import build3 as b3
out = here.parent.parent / "report-src" / "img" / "sys"; out.mkdir(parents=True, exist_ok=True)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
HEAD_H = 40  # mm, the frozen H1 head, extended per the lead (6 Dec)

# section key -> the animal in its torn panel
WHO = {"problem": "framing_a_problem", "data": "databases", "personal": "picking_a_segment", "adapt": "mock_rounds",
       "mastery": "timed_sets", "experience": "visual_hierarchy", "eng": "code_review", "eval": "evaluating_model",
       "collect": "databases", "shape": "statistics", "check": "metrics", "gaps": "search_trees", "profiles": "getting_users",
       "where": "networks", "ux": "prototyping", "journey": "scheduling", "today": "first_version", "plan": "scheduling",
       "learn": "linear_algebra", "prove": "mock_rounds", "voice": "pitching", "craft": "visual_hierarchy", "survey": "customer_interviews",
       "front": "unit_economics", "refs": "graphs"}

def shot(html, w_mm, h_mm, path):
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(f"<!doctype html><html><head><style>html,body{{margin:0;background:transparent}}"
                f".s{{position:relative;width:{w_mm}mm;height:{h_mm}mm;overflow:hidden}} .a{{position:absolute}}</style></head>"
                f"<body><div class=s>{html}</div></body></html>")
    px = lambda mm: round(mm / 25.4 * 96)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=4",
                    "--default-background-color=00000000", f"--window-size={px(w_mm)},{px(h_mm)}",
                    f"--screenshot={path}", f"file://{f.name}"], check=True, capture_output=True)

GLOW = ('<div class="a" style="inset:0;background:#1c1d16"></div>'
        '<div class="a" style="inset:0;background:radial-gradient(60% 120% at 90% 0%,rgb(216 162 94 / .16),transparent 70%)"></div>')
for key, who in WHO.items():
    if (out / f"head-{key}.png").exists(): continue
    shot(GLOW + b3.panel("build", who, w=54, h=54, x=152, y=-8, rot=7, cx=.1, cy=.14, cw=.78), 210, HEAD_H, out / f"head-{key}.png")
shot(b3.panel("build", None, w=240, h=20, x=-15, y=-6, rough=10, fray=4), 210, 9.6, out / "foot.png")
for key in ["problem","data","personal","adapt","mastery","experience","eng","eval","refs"]:
    if (out / f"panel-{key}.png").exists(): continue
    shot(b3.panel("build", WHO[key], w=46, h=46, x=3, y=3, rot=7, cx=.1, cy=.14, cw=.78), 52, 52, out / f"panel-{key}.png")
print("wrote", len(WHO) + 1, "assets to", out)
