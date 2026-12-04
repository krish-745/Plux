"""Survey (real, 92, I-508) vs synthetic dev cohort (124) share deltas. Counts only. Run: python evals/survey/real_vs_synthetic.py evals/survey/real_vs_synthetic.pdf"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

NS, NC = 92, 124
DARK, LIGHT, RED, GREEN, INK = "#1f4e4a", "#9fbdb8", "#b5452f", "#2f7a52", "#1b2a33"
S = None  # suppressed (<5) in the survey

dims = [
    ("Year of study", "Q1", [("1st", 15, 9), ("2nd", 33, 49), ("3rd", 36, 46), ("4th+", 6, 20)]),
    ("Programme", "Q2", [("CSE / AI-DS", 41, 53), ("Chemical", 17, 12), ("Electrical / Electronics", 14, 11),
                         ("Mechanical", S, 23), ("Other branches", 9, 25)]),
    ("Main goal", "Q5", [("Software / IT", 29, 34), ("AI / ML / data", 19, 18), ("Undecided", 10, 2),
                         ("Quant / finance", 7, 16), ("Product / MBA", 7, 7), ("Govt / UPSC", 5, 11),
                         ("Core engineering", 5, 1), ("Higher studies", S, 14), ("Startup", S, 10), ("Design", S, 10)]),
    ("CGPA band", "Q3", [("Under 6", 6, 5), ("6 to 7", S, 31), ("7 to 8", 27, 50), ("8 to 9", 36, 9),
                         ("9 or above", 12, 1), ("Not given", 6, 28)]),
    ("Weekly study outside class", "Q14", [("0-2 h", 25, 6), ("2-5 h", 25, 60), ("5-10 h", 25, 48),
                                           ("10-15 h", 7, 10), ("15+ h", 9, 0)]),
    ("Goal changes", "Q9", [("Never", 43, 107), ("Once", 27, 13), ("Twice or more", 22, 4)]),
    ("Current backlog", "Q4", [("Has a backlog", 8, 4)]),
]


def pct(n, N):
    return 100 * n / N


def delta(s, c):
    """Synthetic minus survey, in percentage points. Survey <5 -> use 0..4.9 as a range."""
    cp = pct(c, NC)
    if s is None:
        lo, hi = cp - pct(4, NS), cp
        return (lo + hi) / 2, f"{lo:+.0f} to {hi:+.0f}"
    d = cp - pct(s, NS)
    return d, f"{d:+.0f}"


rows = []
for name, q, cats in dims:
    for lab, s, c in cats:
        d, txt = delta(s, c)
        rows.append((abs(d), name, lab, s, c, txt))
rows.sort(reverse=True)

out = sys.argv[1]
with PdfPages(out) as pdf:
    # Page 1: headline + biggest gaps
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.07, 0.95, "Real vs synthetic students", fontsize=24, weight="bold", color=INK)
    fig.text(0.07, 0.925, "Survey (92 real students) vs synthetic dev cohort (124 profiles). Held-out 30 not used.",
             fontsize=9.5, color="#445")
    fig.text(0.07, 0.905, "Delta = synthetic share minus survey share, in percentage points (pp). "
             "+ means the fake students have too many.", fontsize=9.5, color="#445")
    ax = fig.add_axes([0.32, 0.36, 0.6, 0.52])
    top = rows[:14][::-1]
    labels = [f"{r[2]}  ({r[1]})" for r in top]
    vals = [(r[4] / NC * 100 - (r[3] or 2.5) / NS * 100) for r in top]
    ax.barh(labels, vals, color=[RED if v > 0 else GREEN for v in vals])
    for i, (v, r) in enumerate(zip(vals, top)):
        ax.text(v + (1 if v > 0 else -1), i, r[5] + " pp", va="center", ha="left" if v > 0 else "right", fontsize=8.5)
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_xlim(-45, 45)
    ax.set_title("The 14 biggest gaps", loc="left", fontsize=12, weight="bold", color=INK)
    ax.set_xlabel("pp  (red = too many in synthetic, green = too few)")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(labelsize=8.5)
    notes = [
        "What this means, in short:",
        "1. Fake students are steadier than real ones: 86% never changed goal vs 47% in the survey.",
        "2. Fake students have lower grades: most sit at 6-8 CGPA; real students mostly 8-9 and 9+.",
        "3. Study hours are squeezed to the middle: few fake students study 0-2 h or 15+ h a week.",
        "4. Mechanical, design, startup and higher-studies goals are over-represented on purpose",
        "    (edge cases and journeys the PRD must test), so not every gap is a bug.",
        "5. Year 2 is heavy (40% vs 36%), 4th-year is heavier than the survey, 1st-year is light.",
        "Survey answers under 5 are hidden; those gaps show as a range.",
    ]
    for i, t in enumerate(notes):
        fig.text(0.07, 0.30 - i * 0.026, t, fontsize=9.8 if i else 11, weight="bold" if i == 0 else "normal", color=INK)
    fig.text(0.07, 0.04, "Sources: ops/insights/I-508 (survey counts); evals/students/profiles + cohort150/profiles "
             "and hidden/*.yaml (synthetic).", fontsize=7.5, color="#667")
    pdf.savefig(fig); plt.close(fig)

    # Pages 2-3: side-by-side bars per dimension
    for page in (dims[:4], dims[4:]):
        fig, axes = plt.subplots(len(page), 1, figsize=(8.27, 11.69))
        fig.subplots_adjust(left=0.27, right=0.95, top=0.95, bottom=0.05, hspace=0.55)
        for ax, (name, q, cats) in zip(axes, page):
            labs = [c[0] for c in cats][::-1]
            sv = [pct(c[1], NS) if c[1] is not None else 0 for c in cats][::-1]
            cv = [pct(c[2], NC) for c in cats][::-1]
            y = range(len(labs))
            ax.barh([i + 0.2 for i in y], sv, 0.4, color=DARK, label="Survey (real, n=92)")
            ax.barh([i - 0.2 for i in y], cv, 0.4, color=LIGHT, label="Synthetic (n=124)")
            for i, c in enumerate(cats[::-1]):
                ax.text((sv[i] or 0) + 0.8, i + 0.2, "<5" if c[1] is None else f"{sv[i]:.0f}%", va="center", fontsize=7.5)
                ax.text(cv[i] + 0.8, i - 0.2, f"{cv[i]:.0f}%", va="center", fontsize=7.5, color="#335")
                d, txt = delta(c[1], c[2])
                ax.text(1.0, i, txt + " pp", transform=ax.get_yaxis_transform(), va="center", ha="right",
                        fontsize=8, weight="bold", color=RED if d > 3 else GREEN if d < -3 else "#556")
            ax.set_yticks(list(y)); ax.set_yticklabels(labs, fontsize=8.5)
            ax.set_title(f"{name}  ({q})", loc="left", fontsize=11, weight="bold", color=INK)
            ax.set_xlim(0, 100); ax.set_xlabel("% of group", fontsize=8)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
            ax.legend(fontsize=7.5, loc="lower right", bbox_to_anchor=(0.88, 0), frameon=False)
        pdf.savefig(fig); plt.close(fig)

    # Page 4: interest vs evidence + caveats
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(0.07, 0.95, "Interest vs grades, and how to read this", fontsize=18, weight="bold", color=INK)
    ax = fig.add_axes([0.3, 0.68, 0.62, 0.2])
    labs = ["Aligned (interest = best scores)", "Not aligned / interest ahead", "Low on both", "Unsure / not coded"]
    sv = [38 / 92, 22 / 92, 17 / 92, 15 / 92]
    cv = [12 / 59, (34 + 5) / 59, 8 / 59, 0]
    y = range(len(labs))
    ax.barh([i + 0.2 for i in y], [v * 100 for v in sv], 0.4, color=DARK, label="Survey Q11 (n=92)")
    ax.barh([i - 0.2 for i in y], [v * 100 for v in cv], 0.4, color=LIGHT, label="Synthetic IVE case (n=59 coded)")
    for i in y:
        ax.text(sv[i] * 100 + 0.8, i + 0.2, f"{sv[i]*100:.0f}%", va="center", fontsize=7.5)
        ax.text(cv[i] * 100 + 0.8, i - 0.2, f"{cv[i]*100:.0f}%", va="center", fontsize=7.5)
    ax.set_yticks(list(y)); ax.set_yticklabels(labs, fontsize=8.5); ax.invert_yaxis()
    ax.set_xlim(0, 80); ax.legend(fontsize=7.5, frameon=False, loc="lower right")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    txt = [
        "Real students are aligned twice as often (41% vs 20%). The synthetic set leans on 'interest ahead' cases",
        "because they are the product's hard case. This is the reweighting point in the decision brief.",
        "",
        "How to read these gaps",
        "- Red/green numbers are pp deltas. Under about 5 pp is close enough for a 92-person survey.",
        "- Some gaps are on purpose: the cohort over-samples edge cases, journeys (design, startup,",
        "  higher studies) and Mechanical students so every PRD path has test students.",
        "- Some gaps look like real bugs in the generator: grades too low, goals too stable,",
        "  study hours too narrow, backlogs too rare (3% vs 9%).",
        "- Mappings are approximate: survey 'goal changes since joining' vs synthetic goal history plus",
        "  simulated goal events; survey Q11 is a feeling, synthetic IVE is a coded case.",
        "- DQ-16 has no agreed tolerance yet. A first proposal: within 10 pp per option, or explain why.",
        "",
        "What to decide (product lead)",
        "1. Which gaps are intended (edge-case over-sampling) and which to fix in the generator.",
        "2. The DQ-16 band (for example 10 pp) and whether to report a weighted mix next to the raw one.",
    ]
    for i, t in enumerate(txt):
        bold = t in ("How to read these gaps", "What to decide (product lead)")
        fig.text(0.07, 0.60 - i * 0.027, t, fontsize=11 if bold else 9.5, weight="bold" if bold else "normal", color=INK)
    pdf.savefig(fig); plt.close(fig)
print("ok", out)
