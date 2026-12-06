"""Round 9: Allo only; layout is the variable. One frozen dark head (high, one-line lede) and five head options;
five minimal foot options (the round-3 torn sky strip among them); five new layouts, each an opener and a running page,
on the real Section 4 text, screens and figure data. Semantic HTML; tagged-PDF ready.
    python3 report/cover/build9.py      # writes report/cover/r9/
"""
import json, pathlib, sys, io, contextlib
here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here))
with contextlib.redirect_stdout(io.StringIO()):
    import build3 as b3, build4 as b4, build8 as b8, build6 as b6
from build8 import (STATS, T41, P41, L41, P41B, P41C, T42, P42, P42B, T43, P43, P43B, T45, P45, OPEN, EQB, LIST, CALLOUT, TABLE,
                    d_cases, d_dumb, d_weekend, d_meters, shot, fig, H2, P, STATROW, tokens_css)
out = here / "r9"; out.mkdir(exist_ok=True)
IMG, FONT = b4.IMG, b4.FONT
T = dict(b8.SYS[3], key="allo", name="Allo")
T["c"] = dict(T["c"], wash="#ece6dc", paper="#fbfaf7", s1="#d9874a", s2="#5a82bd", rule="#e2ddd3")
ST = tokens_css(T)
LEDE1 = 'Moves for the <em class="hl">right reasons</em>, holds still for the wrong ones.'

# ------------------------------------------------------------------ heads: H1 is frozen; H2 to H5 are options
SKY = ["build"]
def panel(**k): return b3.panel(SKY[0], "mock_rounds", **k)
HEADS = {
 1: ("Frozen: high, one line", lambda: f'<header class="hd h1">{panel(w=50, h=50, x=156, y=-6, rot=7, cx=.1, cy=.14, cw=.78)}'
        f'<p class="kick">Section 4</p><h1>Adaptation</h1><p class="lede">{LEDE1}</p></header>'),
 2: ("One row", lambda: f'<header class="hd h2">{panel(w=34, h=34, x=172, y=-4, rot=8, cx=.06, cy=.1, cw=.86, rough=10, fray=3)}'
        f'<p class="kick">4</p><h1>Adaptation</h1><p class="lede">{LEDE1}</p></header>'),
 3: ("Torn edge", lambda: f'<header class="hd h3">{panel(w=48, h=48, x=150, y=-2, rot=-6, cx=.1, cy=.14, cw=.78)}'
        f'<p class="kick">Section 4</p><h1>Adaptation</h1><p class="lede">{LEDE1}</p></header>'
        f'<svg class="tear" viewBox="0 0 210 6" preserveAspectRatio="none" aria-hidden="true"><path d="M0 0H210V2.2L203 3.6 196 2.4 188 4.1 181 2.8 172 4.4 165 2.6 157 3.9 149 2.5 141 4.2 133 2.9 124 4.5 117 2.7 108 3.8 100 2.4 92 4.3 84 2.8 76 4 68 2.5 60 4.4 52 2.9 44 3.7 36 2.4 28 4.2 20 2.8 12 3.9 5 2.6 0 3.5Z" fill="#1c1d16"/></svg>'),
 4: ("Big numeral", lambda: f'<header class="hd h4">{panel(w=46, h=46, x=158, y=-5, rot=7, cx=.1, cy=.14, cw=.78)}'
        f'<p class="kick" aria-label="Section 4">4</p><div><h1>Adaptation</h1><p class="lede">{LEDE1}</p></div></header>'),
 5: ("Dark block, panel on paper", lambda: f'<header class="hd h5"><div class="blk"><p class="kick">Section 4</p><h1>Adaptation</h1><p class="lede">{LEDE1}</p></div>'
        f'{panel(w=46, h=46, x=158, y=-3, rot=7, cx=.1, cy=.14, cw=.78)}</header>'),
}
CARD = lambda w, extra="": f'<img class="a rc" src="{b6.R("card-mock_rounds-advanced")}" alt="" aria-hidden="true" style="width:{w}mm;{extra}">'
HEADS[6] = ("Real card", lambda: f'<header class="hd h1">{CARD(40, "right:22mm;top:5mm;transform:rotate(6deg);z-index:2")}'
        f'<p class="kick">Section 4</p><h1>Adaptation</h1><p class="lede">{LEDE1}</p></header>')
HEADS[7] = ("Card and panel", lambda: f'<header class="hd h1">{panel(w=50, h=50, x=156, y=-6, rot=7, cx=.1, cy=.14, cw=.78)}{CARD(30, "right:52mm;top:9mm;transform:rotate(-8deg);z-index:2")}'
        f'<p class="kick">Section 4</p><h1>Adaptation</h1><p class="lede">{LEDE1}</p></header>')
def d_flow(T, w=176):
    """The flow wraps instead of shrinking: boxes stay >= 30 mm so text stays 10 pt."""
    from build8 import FLOW, svg
    c = T["c"]; gap = 6; per = max(1, min(len(FLOW), int((w + gap) // (30 + gap)))); bw = (w - gap * (per - 1)) / per; b = ""
    rows = -(-len(FLOW) // per)
    for i, (a, sub, kind) in enumerate(FLOW):
        r, k = divmod(i, per); x, y = k * (bw + gap), 2 + r * 23
        fill = (c["wash"], c["s2"], c["s1"])[kind]
        lum = lambda h: sum(int(h[i:i + 2], 16) * w for i, w in ((1, .299), (3, .587), (5, .114))) / 255
        tc = c["ink"] if kind == 0 else ("#ffffff" if lum(fill) < .6 else "#111b2c")
        b += (f'<rect x="{x}" y="{y}" width="{bw}" height="19" rx="{T["r"] * 1.2}" fill="{fill}"/><text x="{x + 3}" y="{y + 6}" font-weight="700" fill="{tc}">{a}</text>'
              f'<text x="{x + 3}" y="{y + 10.8}" fill="{tc}" opacity=".85">{sub[0]}</text><text x="{x + 3}" y="{y + 15.4}" fill="{tc}" opacity=".85">{sub[1]}</text>')
        if i < len(FLOW) - 1 and k < per - 1:
            b += f'<path d="M{x + bw + .8} {y + 9.5}H{x + bw + gap - 1}" stroke="{c["ink2"]}" stroke-width=".4" marker-end="url(#fw{T["key"]})"/>'
    b += f'<defs><marker id="fw{T["key"]}" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0L6 3L0 6z" fill="{c["ink2"]}"/></marker></defs>'
    return fig(svg(T, w, rows * 23, "Who moves the week", "Student types a sentence; the model proposes a busy_day change; code computes the new week; a card shows what moves; Approve applies it as a new plan version.", b),
               "The model only proposes; code computes; the student approves.")
RUNHEAD = '<header class="rh"><span><b>4</b> Adaptation</span><span>Team 5709</span></header>'

# ------------------------------------------------------------------ feet: F1 (the round-3 torn sky strip) is the default
FEET = {
 1: ("Torn sky strip", lambda n: '<footer class="ft f1">' + b3.panel(SKY[0], None, w=240, h=20, x=-15, y=1, rough=10, fray=4)
        + f'<span class="fo">{n}</span></footer>'),
 2: ("Hairline, folio", lambda n: f'<footer class="ft f2"><span>Plux · End-term report</span><span>4 Adaptation<b>{n}</b></span></footer>'),
 3: ("Folio only", lambda n: f'<footer class="ft f3"><b>{n}</b></footer>'),
 4: ("Dark tab", lambda n: f'<footer class="ft f4"><span class="tab">4 · <b>{n}</b></span></footer>'),
 5: ("Mascot and folio", lambda n: f'<footer class="ft f5"><img src="{IMG["mascot"]}" alt="Plux"><span>{n}</span></footer>'),
}

CSS = b8.BASE.replace("%FONT%", FONT) + """
.pg{font-family:Allo,system-ui,sans-serif}
.pg h2{font-size:12.5pt;font-weight:640;letter-spacing:-.015em;line-height:1.1;margin:0 0 1.6mm;text-wrap:balance}
.pg p{text-wrap:pretty}
.pg h2 .n{color:var(--acc);font-weight:700;margin-right:1mm}
.pg figure{break-inside:avoid}.pg figcaption{font-size:10pt;color:var(--ink2);margin-top:1.4mm;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pg .shot>img{border-radius:1.4mm;box-shadow:0 .25mm .6mm rgb(28 22 10 / .14),0 1.6mm 4.4mm -1mm rgb(28 22 10 / .22)}
.pg .pin{border-radius:50%;background:var(--acc);box-shadow:0 0 0 .6mm #fff}
.pg ul li{position:relative;padding-left:3.6mm;margin-top:1mm}.pg ul li::before{content:"";position:absolute;left:0;top:1.35mm;width:1.6mm;height:1.6mm;border-radius:50%;background:var(--acc)}
.pg .open{background:var(--callout);border-radius:1.4mm;padding:2.4mm 3mm;margin-top:3mm;color:var(--ink2)}.pg .open b{color:var(--ink);font-weight:640;margin-right:1mm}
.pg .eq{padding:2mm 0;margin:1.6mm 0}
.pg .tb th{font-weight:640;color:var(--ink2);border-bottom:.2mm solid var(--ink2)}.pg .tb td{border-bottom:.2mm solid var(--rule)}.pg .tb caption{font-weight:660;padding-bottom:1.2mm}
.pg .stats dt{font-size:22pt;font-weight:680;letter-spacing:-.035em;line-height:1;color:var(--ink);font-variant-numeric:tabular-nums}.pg .stats div:first-child dt{color:var(--acc)}.pg .stats dd{color:var(--ink2);margin-top:.8mm}
.pg .body{padding:0 17mm}
/* heads */
.hd{position:relative;flex:none;overflow:hidden;background:var(--headbg);color:#f4f1ec;padding:9mm 17mm 7mm}
.hd{background:var(--headbg)}.hd::after{content:"";position:absolute;inset:0;background:var(--headglow);pointer-events:none}
.hd .rc{filter:drop-shadow(0 2mm 4mm rgb(0 0 0 / .5))}.hd.h1:has(.rc){overflow:visible;z-index:3}
.hd .kick{font-size:10pt;font-weight:640;color:var(--accD);letter-spacing:.02em}
.hd h1{font-weight:640;font-size:24pt;letter-spacing:-.03em;line-height:1;margin-top:1mm}
.hd .lede{font-size:14pt;font-weight:540;letter-spacing:-.012em;line-height:1.15;margin-top:2.4mm;white-space:nowrap}
.hd.h2{display:flex;align-items:baseline;gap:4mm;padding:7mm 17mm 6.4mm}.hd.h2 .kick{font-size:24pt;font-weight:700;letter-spacing:-.03em;line-height:1}.hd.h2 h1{margin:0}.hd.h2 .lede{font-size:11pt;margin:0 0 0 3mm;color:rgb(244 241 236 / .8)}
.hd.h3{padding-bottom:9mm}.tear{display:block;width:100%;height:4mm;flex:none;margin-top:-.2mm}
.hd.h4{display:flex;gap:5mm;align-items:center}.hd.h4 .kick{font-size:52pt;font-weight:700;letter-spacing:-.06em;line-height:.8;color:var(--accD)}.hd.h4 h1{margin:0}
.hd.h5{background:none;padding:0;height:40mm;overflow:visible}.hd.h5::after{display:none}.hd.h5 .blk{background:var(--dark);width:150mm;height:36mm;padding:8mm 17mm;border-radius:0 0 2mm 0}
.rh{flex:none;display:flex;justify-content:space-between;align-items:center;height:12mm;padding:0 17mm;font-size:10pt;color:var(--ink2);border-bottom:.2mm solid var(--rule);margin-bottom:4mm}.rh b{color:var(--acc)}
.rh span:first-child{color:var(--ink);font-weight:600}
/* feet */
.ft{flex:none;position:relative;height:12mm;font-size:10pt;color:var(--ink2)}
.ft.f1{height:13mm;overflow:hidden}.ft.f1 .fo{position:absolute;right:17mm;top:1mm;font-weight:700;color:var(--ink)}
.ft.f1 svg{top:3.4mm !important}
.ft.f2{display:flex;justify-content:space-between;align-items:center;margin:0 17mm;border-top:.2mm solid var(--rule)}.ft.f2 b{color:var(--ink);margin-left:5mm}
.ft.f3{display:flex;justify-content:flex-end;align-items:center;padding:0 17mm}.ft.f3 b{font-size:14pt;color:var(--acc)}
.ft.f4{display:flex;justify-content:flex-end;align-items:flex-end}.ft.f4 .tab{background:var(--dark);color:rgb(244 241 236 / .7);padding:2.2mm 17mm 2.6mm 5mm;border-radius:1.6mm 0 0 0}.ft.f4 b{color:#f4f1ec}
.ft.f5{display:flex;justify-content:flex-end;align-items:center;gap:2mm;padding:0 17mm;font-weight:700;color:var(--ink)}.ft.f5 img{height:5mm}
/* ---------- layout 1: claim rows, full width; the number rides the heading row ---------- */
.L1 .stats{display:grid;grid-template-columns:repeat(4,1fr);gap:0 5mm;padding:5mm 17mm 0}
.L1 .stats div{border-top:.2mm solid var(--rule);padding-top:2mm}
.L1 .row{margin-top:7mm}
.L1 .rowh{display:flex;justify-content:space-between;align-items:baseline;border-bottom:.2mm solid var(--rule);padding-bottom:1.6mm;margin-bottom:2.4mm}
.L1 .rowh h2{margin:0}.L1 .rowh .k{font-size:10pt;color:var(--ink2)}.L1 .rowh .k b{font-size:15pt;color:var(--ink);font-weight:660;letter-spacing:-.03em;margin-right:1.2mm}
.L1 .c2{display:grid;grid-template-columns:1fr 1fr;gap:0 7mm}
.L1 .c2>*+*{margin-top:0}
/* ---------- layout 2: a slim rail of numerals; a 3-column field (text 2, figure 1) ---------- */
.L2 .stats{display:grid;grid-template-columns:16mm repeat(4,1fr);gap:0 5mm;padding:3.6mm 17mm 0}
.L2 .stats::before{content:""}
.L2 .sec{display:grid;grid-template-columns:16mm 1fr;gap:0 5mm;margin-top:3.2mm}
.L2 .sec>.rail{font-size:20pt;font-weight:640;letter-spacing:-.035em;line-height:.9;color:var(--faint);border-top:.2mm solid var(--rule);padding-top:2.2mm}
.L2 .sec>.f{border-top:.2mm solid var(--rule);padding-top:2mm;display:grid;grid-template-columns:2fr 1fr;gap:2mm 6mm}
.L2 .f>.all{grid-column:1/-1}.L2 .f h2 .n{display:none}
.L2 .note{font-size:10pt;line-height:1.15;color:var(--ink2)}.L2 .note b{display:block;font-size:18pt;color:var(--ink);letter-spacing:-.03em;line-height:1;margin-bottom:1mm}
.L2 .tcol{column-count:2;column-gap:6mm}
/* ---------- layout 3: bands ---------- */
.L3 .body{padding:0}
.L3 .stats{display:grid;grid-template-columns:repeat(4,1fr);gap:0 6mm;padding:5mm 17mm 3mm}
.L3 .band{padding:4.4mm 17mm;position:relative}
.L3 .band.dark{color:#f4f1ec;margin:2mm 9mm;padding:6mm 8mm 5mm;border-radius:2.4mm;box-shadow:0 .4mm 1mm rgb(28 22 10 / .18),0 3mm 8mm -3mm rgb(28 22 10 / .35);
  background:var(--stage)}
.L3 .band.dark figcaption{color:rgb(244 241 236 / .7)}
.L3 .band.warm{background:var(--glowband)}
.L3 .c3{display:grid;grid-template-columns:repeat(3,1fr);gap:0 6mm}.L3 .c2{display:grid;grid-template-columns:1fr 1fr;gap:0 7mm}
.L3 h2{font-size:13.5pt}.L3 .band.dark .shot>img{box-shadow:0 2mm 6mm -1mm rgb(0 0 0 / .55)}
/* ---------- layout 4: text left, a rail of real screens right ---------- */
.L4 .stats{display:grid;grid-template-columns:repeat(4,1fr);gap:0 5mm;padding:5mm 17mm 0}.L4 .stats div{border-top:.2mm solid var(--rule);padding-top:2mm}
.L4 .split{display:grid;grid-template-columns:1fr 66mm;gap:0 7mm;margin-top:5mm}
.L4 .main>section+section{margin-top:6.4mm}.L4 .rail>figure+figure{margin-top:5mm}
.L4 .rail figcaption{white-space:normal}
/* ---------- layout 5: figure first, then three columns ---------- */
.L5 .stats{display:grid;grid-template-columns:repeat(4,1fr);gap:0 5mm;padding:5mm 17mm 0}.L5 .stats div{border-top:.2mm solid var(--rule);padding-top:2mm}
.L5 .sec{margin-top:6.4mm}
.L5 .figrow{display:grid;grid-template-columns:1.4fr 1fr;gap:6mm;align-items:end;margin-bottom:3mm}
.L5 .c3{column-count:3;column-gap:6mm}
.L5 .sec h2{display:flex;align-items:baseline;gap:2.4mm}
"""
key = f'<span style="color:var(--ink2)"><i style="display:inline-block;width:2.2mm;height:2.2mm;border-radius:50%;background:var(--s2)"></i> before <i style="display:inline-block;width:2.2mm;height:2.2mm;border-radius:50%;background:var(--s1);margin-left:2mm"></i> after</span>'
APPROVED = lambda: shot("approved", [(14, 39, 1), (68, 49, 2)])

def L1():
    op = (STATROW() + '<div class="body">'
          + f'<section class="row"><div class="rowh">{H2("4.1", T41)}<span class="k"><b>21/24</b>re-plan</span></div>'
          + f'<div class="c2"><div>{P(P41)}{LIST}</div><div>{P(P41B)}{fig(d_cases(T), "Seven cases re-plan; the impossible edit is refused.")}</div></div></section>'
          + f'<section class="row"><div class="rowh">{H2("4.1.1", "The week follows the hours")}<span class="k"><b>300 → 119</b>min</span></div>'
          + f'<div class="c2"><div>{P(P41C)}{fig(shot("after", [(42, 20, 1)]), "After: 1 h 59 of 2 h, every course kept.")}</div><div>{fig(d_dumb(T), "Hollow before, solid after: the same share of hours.")}</div></div></section></div>')
    rn = ('<div class="body">'
          + f'<section class="row" style="margin-top:0"><div class="rowh">{H2("4.2", T42)}<span class="k"><b>480/480</b>min kept</span></div>'
          + f'<div class="c2"><div>{P(P42)}{P(P42B)}</div><div>{fig(APPROVED(), "1 proposal approved; 2 Saturday kept free.")}</div></div>'
          + f'<div class="c2" style="margin-top:2mm"><div>{fig(d_weekend(T), "Its 1 h 8 moves to Friday and Sunday.")}</div><div>{d_flow(T, 84)}</div></div></section>'
          + f'<section class="row"><div class="rowh">{H2("4.3", T43)}<span class="k"><b>0.20</b>the line</span></div><div class="c2"><div>{P(P43)}{EQB}</div><div>{P(P43B)}</div></div></section>'
          + f'<section class="row"><div class="rowh">{H2("4.5", T45)}<span class="k"><b>132</b>students</span></div><div class="c2"><div>{P(P45)}{CALLOUT}</div><div>{d_meters(T)}</div></div></section></div>')
    return op, rn

def L2():
    op = (STATROW() + '<div class="body">'
          + f'<section class="sec"><div class="rail">4.1</div><div class="f"><div>{H2("4.1", T41)}<div class="tcol">{P(P41)}{LIST}{P(P41B)}</div></div>'
          + f'<div class="note"><b>21 of 24</b>re-plan; 3 refused, rule named.</div>'
          + f'<div class="all">{fig(d_cases(T), "Seven cases re-plan; the impossible edit is refused.").replace("<figure", "<figure style=margin-top:-1.5mm", 1)}</div></div></section>'
          + f'<section class="sec"><div class="rail">–60%</div><div class="f"><div>{H2("", "The week follows the hours")}{P(P41C)}</div>{fig(shot("after", [(42, 20, 1)]), "After: 1 h 59 of 2 h.")}'
          + '</div></section></div>')
    rn = ('<div class="body">'
          + f'<section class="sec" style="margin-top:0"><div class="rail">4.2</div><div class="f"><div>{H2("4.2", T42)}<div class="tcol">{P(P42)}{P(P42B)}</div></div>'
          + f'<div class="note"><b>480/480</b>minutes kept after the hackathon.</div><div class="all" style="display:grid;grid-template-columns:2fr 1fr;gap:6mm;align-items:end">'
          + f'{fig(APPROVED(), "1 proposal approved; 2 Saturday kept free.")}{fig(d_weekend(T, 54), "Its 1 h 8 moves out.")}</div></div></section>'
          + f'<section class="sec"><div class="rail">4.3</div><div class="f"><div>{H2("4.3", T43)}{P(P43)}{EQB}</div><div class="note"><b>n ≥ 4</b>tested answers before Plux flags a mismatch.</div></div></section>'
          + f'<section class="sec"><div class="rail">4.5</div><div class="f"><div>{H2("4.5", T45)}{P(P45)}{CALLOUT}</div><div class="note"><b>132</b>students, one change each.</div>'
          + f'<div class="all">{d_meters(T)}</div></div></section></div>')
    return op, rn

def L3():
    op = (STATROW() + '<div class="body">'
          + f'<section class="band">{H2("4.1", T41)}<div class="c3"><div>{P(P41)}</div><div>{P(P41B)}</div><div><h3 style="font-weight:660">The week follows the hours</h3>{P(P41C)}</div></div></section>'
          + f'<section class="band dark"><div class="c2">{fig(shot("before"), "Before: C011, 5 h a week, 300 min.")}{fig(shot("after"), "After: 2 h a week, 119 min, every course.")}</div></section>'
          + f'<section class="band warm"><div class="c2">{fig(d_cases(T), "21 of 24 re-plan; 3 refused, rule named.")}<div>{LIST}</div></div></section></div>')
    rn = ('<div class="body">'
          + f'<section class="band" style="padding-top:1mm">{H2("4.2", T42)}<div class="c2"><div>{P(P42)}</div><div>{P(P42B)}</div></div></section>'
          + f'<section class="band dark"><div style="display:grid;grid-template-columns:118mm 1fr;gap:6mm;align-items:end">{APPROVED()}{d_weekend(dict(T, c=dict(T["c"], ink="#f4f1ec", ink2="#b9b4aa", wash="#34352c", paper="#1c1d16")), 52)}</div>'
          + '<figcaption style="margin-top:2mm">1 proposal approved; 2 Saturday kept free; its 1 h 8 moves to Friday and Sunday.</figcaption></section>'
          + f'<section class="band warm"><div class="c2"><div>{H2("4.3", T43)}{P(P43)}{EQB}</div><div>{H2("4.5", T45)}{d_meters(T)}</div></div></section>'
          + f'<section class="band">{d_flow(T)}{CALLOUT}</section></div>')
    return op, rn

def L4():
    op = (STATROW() + '<div class="body"><div class="split"><div class="main">'
          + f'<section>{H2("4.1", T41)}{P(P41)}{LIST}{P(P41B)}</section>'
          + f'<section>{H2("", "The week follows the hours")}{P(P41C)}{fig(d_dumb(T), "Hollow before, solid after.")}</section></div>'
          + f'<aside class="rail" aria-label="Screens">{fig(shot("before"), "Before: C011, 5 h a week, 300 min planned.")}{fig(shot("after", [(42, 20, 1)]), "After: 2 h a week; 1 the week holds 1 h 59 of 2 h.")}{fig(d_cases(T, True), "21 of 24 re-plan; 3 refused.")}</aside></div></div>')
    rn = ('<div class="body"><div class="split" style="margin-top:0"><div class="main">'
          + f'<section>{H2("4.2", T42)}{P(P42)}{P(P42B)}{d_flow(T, 103)}</section>'
          + f'<section>{H2("4.3", T43)}{P(P43)}{EQB}{P(P43B)}</section>'
          + f'<section>{H2("4.5", T45)}{P(P45)}{d_meters(T)}{CALLOUT}</section></div>'
          + f'<aside class="rail" aria-label="Screens">{fig(shot("typed"), "S037 types the request in the sidebar.")}{fig(APPROVED(), "1 proposal approved; 2 Saturday kept free.")}{fig(d_weekend(T, 66), "Its 1 h 8 moves to Friday and Sunday.")}</aside></div></div>')
    return op, rn

def L5():
    op = (STATROW() + '<div class="body">'
          + f'<section class="sec"><div class="figrow">{fig(d_cases(T), "Seven cases re-plan; the impossible edit is refused.")}<div>{fig(shot("after", [(42, 20, 1)]), "After the hours cut: 1 h 59 of 2 h.")}</div></div>'
          + f'{H2("4.1", T41)}<div class="c3">{P(P41)}{LIST}{P(P41B)}</div></section>'
          + f'<section class="sec"><div class="figrow" style="grid-template-columns:1fr 1fr">{fig(d_dumb(T), "Hollow before, solid after.")}<div>{H2("", "The week follows the hours")}{P(P41C)}</div></div></section></div>')
    rn = ('<div class="body">'
          + f'<section class="sec" style="margin-top:0"><div class="figrow">{fig(APPROVED(), "1 proposal approved; 2 Saturday kept free.")}{fig(d_weekend(T), "Its 1 h 8 moves to Friday and Sunday.")}</div>'
          + f'{H2("4.2", T42)}<div class="c3">{P(P42)}{P(P42B)}</div></section>'
          + f'<section class="sec"><div class="figrow" style="grid-template-columns:1fr 1fr">{d_meters(T)}<div>{H2("4.5", T45)}{P(P45)}{CALLOUT}</div></div></section>'
          + f'<section class="sec">{H2("4.3", T43)}<div style="display:grid;grid-template-columns:1fr 1fr;gap:0 6mm"><div>{P(P43)}{EQB}</div><div>{P(P43B)}</div></div></section></div>')
    return op, rn

LAYOUTS = [("Claim rows", "Full width. Each subsection's key number rides its heading row; text and figures in two even columns.", L1),
           ("Numeral rail", "A 16 mm rail holds only the numeral; the field is three columns: text over two, a note in the third, figures across.", L2),
           ("Bands", "Full-width strips: text in three columns, the app's screens on a dark strip, data on a warm strip.", L3),
           ("Screen rail", "Text on the left; a right rail of real screens and the small figure, in reading order beside the text.", L4),
           ("Figure first", "Each subsection opens on its figures, then the text runs in three columns under them.", L5)]

PROBE = """<script>document.fonts.ready.then(()=>setTimeout(()=>{const o=[...document.querySelectorAll('.pg')].map((p,i)=>{const b=p.querySelector('.body');const d=Math.round(Math.max(...[...b.querySelectorAll('p,li,figure,table,h2,aside,svg')].map(e=>e.getBoundingClientRect().bottom))-b.getBoundingClientRect().bottom);
const w=[...p.querySelectorAll('.hd .lede')].some(l=>l.getBoundingClientRect().right>p.getBoundingClientRect().right-12);return (d>1?'page'+(i+1)+':+'+d+'px ':'')+(w?'page'+(i+1)+':lede-wide':'')}).filter(Boolean);document.body.dataset.overflow=o.join(',')||'none'},200))</script>"""
PRINT = "@page{size:210mm 297mm;margin:0}body{margin:0}.pg{break-after:page}"
def page(cls, label, head, body, foot):
    return f'<section class="pg {cls}" style="{ST}" aria-label="{label}">{head}{body}{foot}</section>'
def doc(title, pages):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title><style>{CSS}{PRINT}</style></head><body>{"".join(pages)}{PROBE}</body></html>'

SHELL = b4.SHELL + ".sys-h{margin:30px 0 4px;font-size:18px;font-weight:600}.sys-p{color:rgb(244 241 236 / .62);font-size:14px;margin-bottom:14px;max-width:90ch}"
def sheet(title, groups):
    h = ""
    for name, note, pages in groups:
        figs = "".join(f'<figure><div class="fit">{p}</div><figcaption><b>{lab}</b></figcaption></figure>' for lab, p in pages)
        h += f'<h2 class="sys-h">{name}</h2><p class="sys-p">{note}</p><div class="grid">{figs}</div>'
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{CSS}{SHELL}</style></head><body><div class="wrap"><h1>{title}</h1>{h}</div></body></html>'

THEMES = {
 "warm": dict(name="Warm (current)", sky="build", c={},
   v=dict(headbg="#1c1d16", headglow="radial-gradient(60% 120% at 90% 0%,rgb(216 162 94 / .16),transparent 70%)", callout="#f4ede3", faint="#c9c2b6",
          stage="radial-gradient(75% 95% at 50% 118%,rgb(216 150 80 / .38),transparent 70%),#1c1d16",
          glowband="radial-gradient(70% 70% at 30% 55%,rgb(232 170 110 / .2),transparent 72%),linear-gradient(180deg,rgb(243 236 226 / 0),rgb(243 236 226 / .9) 30%,rgb(243 236 226 / .9) 70%,rgb(243 236 226 / 0))")),
 "chalk": dict(name="Chalkboard head, light page", sky="code",
   c=dict(paper="#f8f9fb", ink="#141b26", ink2="#566273", rule="#dfe4eb", acc="#b8792f", accD="#d8a25e", dark="#101a2b", s1="#2f66b8", s2="#a9b7c9", wash="#e8edf4", stop="#b3412e"),
   v=dict(headbg="#101a2b", callout="#edf1f7", faint="#c3ccd8",
          headglow="radial-gradient(70% 140% at 85% 130%,rgb(47 102 184 / .45),transparent 70%),radial-gradient(1px 1px at 50% 50%,rgb(169 205 247 / .22) .3mm,transparent .35mm) 0 0/2.4mm 2.4mm",
          stage="radial-gradient(75% 95% at 50% 120%,rgb(47 102 184 / .5),transparent 70%),radial-gradient(1px 1px at 50% 50%,rgb(169 205 247 / .16) .3mm,transparent .35mm) 0 0/2.4mm 2.4mm,#0d1626",
          glowband="radial-gradient(70% 70% at 30% 55%,rgb(150 197 249 / .22),transparent 72%),linear-gradient(180deg,rgb(232 237 244 / 0),rgb(232 237 244 / .9) 30%,rgb(232 237 244 / .9) 70%,rgb(232 237 244 / 0))")),
}
BASE_C = dict(T["c"])
def use_theme(k):
    global ST
    th = THEMES[k]; SKY[0] = th["sky"]
    T["c"] = dict(BASE_C, **th["c"])
    ST = tokens_css(T) + ";" + ";".join(f"--{a}:{b}" for a, b in th["v"].items())
    if k == "board": ST += ";--tile:#18263b"
groups_all = []
for tk, th in THEMES.items():
    use_theme(tk)
    sfx = "" if tk == "warm" else "-" + tk
    H, F = HEADS[1][1], FEET[1][1]
    groups = []
    for i, (name, note, fn) in enumerate(LAYOUTS, 1):
        op, rn = fn()
        pp = [("Opener", page(f"L{i}", f"Layout {i} {name}: Section 4 opener", H(), op, F(9))),
              ("Running page", page(f"L{i}", f"Layout {i} {name}: page 10", RUNHEAD, rn, F(10)))]
        groups.append((f"{th['name']} · {i} · {name}", note, pp))
        (out / f"layout-{i}{sfx}.html").write_text(doc(f"Layout {i}: {name}", [p for _, p in pp]))
    groups_all.append((th["name"], groups))
    if tk == "warm":
        op1 = L1()[0]
        hp = [(f"H{k} · {n}" + (" (frozen)" if k == 1 else ""), page("L1", f"Head {k}", f(), op1, F(9))) for k, (n, f) in HEADS.items()]
        fp = [(f"F{k} · {n}" + (" (default)" if k == 1 else ""), page("L1", f"Foot {k}", RUNHEAD, L1()[1], f(10))) for k, (n, f) in FEET.items()]
        (out / "heads.html").write_text(doc("Heads", [p for _, p in hp])); (out / "feet.html").write_text(doc("Feet", [p for _, p in fp]))
for tk, th in THEMES.items():
    g = [x for n, gs in groups_all if n == th["name"] for x in gs]
    (out / f"index-{tk}.html").write_text(sheet(f"{th['name']}: five layouts", g))
(out / "index.html").write_text(sheet("Allo only: five layouts in three palettes, heads, feet", [x for _, gs in groups_all for x in gs] + [("Heads", "H1 is frozen: high, one-line lede.", hp), ("Feet", "Minimal options; F1 is round 3's torn sky strip.", fp)]))
print("ok")
