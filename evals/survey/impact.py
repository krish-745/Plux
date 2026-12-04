"""Build the product lead's six-page survey impact brief from the public I-508 totals.

Run: python evals/survey/impact.py
Requires matplotlib, reportlab and pypdf. The survey export is not read.
"""
from html import escape
from io import BytesIO

from matplotlib import rc_context
from matplotlib.figure import Figure
from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle

from summary import (
    BLUE, CHART_INK, CONTENT, GAP, HEIGHT, HOME, INK, LINE, MARGIN, MUTED,
    SHADES, WIDTH, body, check_bottom, combined, label, number_axis, read_counts,
)

PALE = HexColor("#F0F5F4")
PAGE_COUNT = 6
CELLS = ParagraphStyle("Cell", fontName="Helvetica", fontSize=9, leading=12.5, textColor=INK)
HEADER = ParagraphStyle("Head", parent=CELLS, fontName="Helvetica-Bold", textColor=white)


def page(pdf, n, section, title, intro):
    if stringWidth(title, "Helvetica-Bold", 33) > CONTENT:
        raise ValueError(f"Page title overflows: {title}")
    label(pdf, section, MARGIN, 792, size=11, bold=True, color=BLUE)
    label(pdf, title, MARGIN, 750, size=33, bold=True)
    y = body(pdf, intro, MARGIN, 727)
    pdf.setStrokeColor(LINE)
    pdf.line(MARGIN, 48, WIDTH - MARGIN, 48)
    label(pdf, "Survey impact  |  I-508", MARGIN, 30, size=9, color=MUTED)
    label(pdf, f"{n} / {PAGE_COUNT}", WIDTH - MARGIN, 30, size=9, color=MUTED, right=True)
    return y - 25


def cite(pdf, text, y):
    return body(pdf, text, MARGIN, y)


def panel(pdf, title, text, x, y, width, height, *, value=None):
    pdf.setFillColor(PALE)
    pdf.roundRect(x, y - height, width, height, 9, fill=1, stroke=0)
    label(pdf, title, x + 15, y - 25, size=13, bold=True)
    top = y - 36
    if value:
        label(pdf, value, x + 15, y - 61, size=23, bold=True, color=BLUE)
        top = y - 72
    end = body(pdf, text, x + 15, top, width - 30)
    if end < y - height + 8:
        raise ValueError(f"Card content overflows: {title}")
    return y - height


def table(pdf, y, headers, rows, widths):
    cells = [[Paragraph(escape(text), HEADER) for text in headers]]
    cells += [[Paragraph(escape(text), CELLS) for text in row] for row in rows]
    grid = Table(cells, colWidths=widths)
    grid.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLUE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [PALE, white]),
        ("LINEBELOW", (0, 1), (-1, -1), 0.5, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]))
    _, height = grid.wrap(CONTENT, HEIGHT)
    grid.drawOn(pdf, MARGIN, y - height)
    return y - height


def steps(pdf, y, items):
    for i, (title, text) in enumerate(items, 1):
        pdf.setFillColor(BLUE)
        pdf.circle(MARGIN + 11, y - 7, 10, fill=1, stroke=0)
        label(pdf, str(i), MARGIN + 14, y - 10.5, size=10, bold=True, color=white, right=True)
        label(pdf, title, MARGIN + 33, y - 7, size=14, bold=True)
        y = body(pdf, text, MARGIN + 33, y - 16, CONTENT - 33) - 26
    return y


def findings(used, counts):
    def stat(q, *options):
        n = combined(counts, q, *options)
        return f"{n} of {used}"

    design = counts[5].get("Design")
    design_text = f"{design} of {used}" if design is not None else "fewer than 5"
    return [
        ("Plans get dropped", stat(15, "Once", "Twice or more"), "Q15",
         "Prioritise the short restart and smaller next step already in v2.",
         "PRD 03d §2, CMB-03",
         "Keep the comeback flow in scope. Test the smaller plan after a lapse.",
         "Already in PRD v2"),
        ("Goals change", stat(9, "Once", "Twice or more"), "Q9",
         "Keep a goal change in the multi-semester demo. Show what the new plan keeps.",
         "PRD 02 §2.6 and PRD 07 §7.2, JDG-17",
         "Keep a goal-change fixture and show a valid new plan that retains proven skills.",
         "Already in PRD v2"),
        ("Interest and scores diverge",
         stat(11, "No, scores better elsewhere", "No, scores well in nothing yet"), "Q11",
         "Test cases where interest and assessed evidence pull in different directions.",
         "PRD 02 §2.4b, IVE-01 to IVE-06",
         "Keep the probe and student choice. Keep skill thresholds tied to assessed evidence.",
         "Already in PRD v2"),
        ("Minor rules and elective fit", stat(18, "Unsure of the rules"), "Q18/Q19",
         "Show minor eligibility and why an elective fits the goal. Both are in v2.",
         "PRD 02 §2.4 and PRD 05d R-349",
         "Keep rule-backed eligibility and elective fit in the plan. The backend work is PLAN.md §2, B-2b.4.",
         "Already in PRD v2"),
        ("Quant or finance as main goal", stat(5, "Quant or finance"), "Q5",
         "Review the current Deep scope. The share falls below the PRD's review trigger.",
         "PRD 02 §2.3, SCO-17 and PRD 10 §10.4",
         "Decide whether Quant stays Deep. The main-goal share is well below a quarter.",
         "Needs product lead decision"),
        ("Design as main goal", design_text, "Q5",
         "Review the current Deep scope. Confirm the option in the fielded form first.",
         "PRD 02 §2.3, SCO-14 and PRD 10 §10.4",
         "Confirm what the fielded form offered. Decide the depth after that check.",
         "Needs product lead decision"),
    ]


def answer_page(pdf, used, counts, items):
    y = page(pdf, 1, "Decision brief", "What the survey changes in v2",
             f"The survey includes {used} consenting adults from one institute. "
             "These answers come from students who chose to take part.")
    width = (CONTENT - GAP) / 2
    size = 145
    for i, (title, value, source, effect, *_) in enumerate(items):
        x = MARGIN + i % 2 * (width + GAP)
        if source == "Q18/Q19":
            fit = combined(counts, 19, "Fits goal")
            detail = f"Unsure of minor rules (Q18). {fit} of {used} chose an elective for goal fit (Q19). "
        else:
            detail = f"I-508 {source}. "
        bottom = panel(pdf, title, detail + effect, x, y - i // 2 * (size + 14), width, size, value=value)
    y = cite(pdf, "Source for all survey figures: I-508.", bottom - 23)
    check_bottom(y)
    pdf.showPage()


def prd_page(pdf, used, counts, items):
    fit = combined(counts, 19, "Fits goal")
    y = page(pdf, 2, "PRD v2", "Changes to the PRD",
             "“Already in PRD v2” describes the written requirement. "
             "Implementation has its own checks.")
    rows = [
        (title, f"{value} ({source})", ref, change, status)
        for title, value, source, _, ref, change, status in items
    ]
    rows[3] = (rows[3][0], f"{items[3][1]} unsure (Q18); {fit} of {used} chose for fit (Q19)", *rows[3][2:])
    rows.append((
        "Profile mix",
        f"{combined(counts, 11, 'Yes, same subject')} of {used} aligned (Q11)",
        "PRD 02 §2.6 and PRD 06 §6.10, DQ-16",
        "Proposed: reweight the release mix after agreeing how Q11 maps to the profile measure. Keep edge-case fixtures.",
        "Proposed",
    ))
    y = table(pdf, y, ["Finding", "I-508 count", "v2 file and section", "Change", "Status"], rows,
              [83, 81, 115, 153, CONTENT - 432])
    y = cite(pdf, "Files under docs/prd_v2: 02-scope-and-students.md, 03d-rewards-and-comebacks.md, "
             "05d-requirements-endterm.md, 06-measures-and-evals.md, 07-rubric-and-demo.md, and "
             "10-decisions-and-questions.md. Backend reference: docs/backend/PLAN.md.", y - 18)
    check_bottom(y)
    pdf.showPage()


def profile_chart(pdf, overlays, counts, used, y):
    height = 125
    label(pdf, "Survey shares for the profile mix", MARGIN, y, size=13, bold=True)
    figure = Figure(figsize=(CONTENT / 72, height / 72), facecolor="none")
    ax = figure.add_axes((0.27, 0.23, 0.68, 0.73))
    rows = [
        ("Third year (Q1)", combined(counts, 1, "Third year")),
        ("CSE (Q2)", combined(counts, 2, "CSE")),
        ("Software or IT (Q5)", combined(counts, 5, "Software or IT")),
        ("Interest matches grades (Q11)", combined(counts, 11, "Yes, same subject")),
    ]
    names, values = zip(*rows)
    shares = [100 * n / used for n in values]
    ax.barh(names, shares, height=0.59, color=SHADES[0])
    ax.set_ylim(len(rows) - 0.50, -0.50)
    ax.set_xlim(0, 60)
    number_axis(ax, "Share of included survey responses", range(0, 61, 10), percent=True)
    for i, (n, share) in enumerate(zip(values, shares)):
        ax.text(share + 1, i, f"{n} ({share:.0f}%)", va="center",
                color=CHART_INK, fontsize=8.5, fontweight="bold")
    top = y - 13
    overlays.append((pdf.getPageNumber() - 1, figure, MARGIN, top - height))
    return top - height - 13


def profile_page(pdf, overlays, used, counts):
    y = page(pdf, 3, "Student profiles", "The profile mix",
             "Use the survey to check one trait at a time. Keep goal-based personas as test fixtures "
             "and preserve rare cases needed for the release checks.")
    y = profile_chart(pdf, overlays, counts, used, y)
    y = body(pdf, "DQ-16 calls for shares within range. The PRD gives no numerical tolerance for these "
             "survey marginals. Agree the bands before scoring the release cohort. Include year, programme, "
             "goal, hours, grade bands, study tools, interest and goal-change shares. (PRD v2 06 §6.8, §6.10)", MARGIN, y)
    y -= 21
    y = panel(pdf, "Reweight the cohort", "The earlier I-508 note flagged too few aligned non-twin cases. "
              "Use the refreshed Q11 share as a reference. First agree how a self-reported match between "
              "interest and grades maps to the cohort's assessed interest/evidence cases. Keep the twins "
              "and edge cases in the test set. (I-508 impact note; PRD v2 02 §2.4b, §2.6)",
              MARGIN, y, CONTENT, 110)
    y -= 24
    label(pdf, "Persona fit bands", MARGIN, y, size=13, bold=True)
    y = table(pdf, y - 13, ["Band", "Planner rule in PRD v2 02 §2.4"],
              [("Aligned", "Courses cover 60% or more of the goal."),
               ("Bridgeable", "Courses cover 30% to 60% and outside work fits the available time."),
               ("Stretch", "Coverage below 30%, or outside work exceeds the available time."),
               ("Off-catalogue", "Most of the goal sits outside the catalogue.")], [120, CONTENT - 120])
    y = cite(pdf, "These bands describe course coverage and time. I-508 has separate goal and programme "
             "shares. Those shares cannot show how many students fall in each fit band. (PRD v2 02 §2.4)",
             y - 17)
    check_bottom(y)
    pdf.showPage()


def evals_page(pdf, received, used):
    y = page(pdf, 4, "Evaluation", "What the survey helps test",
             "The survey gives the release cohort a reference mix. The behaviour and pilot checks "
             "need their own results.")
    rows = [
        ("R-353", "Survey size and summary",
         f"{used} usable from {received} submissions, against a target of 60. PDF delivered.",
         "PRD v2 06 §6.8; I-508"),
        ("DQ-16", "Match survey marginals. Check at least two profiles per edge case, 80% or more plannable, and privacy.",
         "Blocked. The release receipt must cover all four checks. The margin bands still need agreement.",
         "PRD v2 06 §6.10; evals/data_quality.py; T123"),
        ("Fit bands and IVE", "Check that course coverage and outside hours set the fit band. Vary interest and evidence in twin fixtures.",
         "Fit thresholds are untested. A pass needs results from the twin and override checks.",
         "PRD v2 02 §2.4, §2.4b; 06 §6.9; backend PLAN.md G-4"),
        ("JDG-17", "Use goal drift to choose a fixture. Check a valid multi-semester plan, reasons for changes and retained skills.",
         "Specified. Replay evidence is follow-up under T142. Q9 does not score the demo.",
         "PRD v2 02 §2.6; 07 §7.2; T142"),
        ("M-20 to M-25b; M-28", "Time to plan, gap discovery and first proof. Then measure proof-days, active weeks, returns, and first-review survival.",
         "Owners confirmed. Event feeds and real-use readings are pending. Q15 motivates the comeback check.",
         "PRD v2 06 §1, §6.8; evals/survey/real-use-measures.md"),
    ]
    y = table(pdf, y, ["Check", "What it checks", "Status", "Source"], rows,
              [85, 157, 148, CONTENT - 390])
    y = cite(pdf, "Use these as separate gates. Meeting the survey target does not clear the "
             "release cohort or supply a real-use result.", y - 20)
    check_bottom(y)
    pdf.showPage()


def usefulness_page(pdf):
    y = page(pdf, 5, "Usefulness check", "The student check is pending",
             "Status: not run yet. This round will show whether students can use the "
             "recommendations and explain their next step.")
    y = panel(pdf, "Who runs it", "The tech-pm organises. Teammates facilitate 5 to 8 consenting "
              "students aged 18 or older. The product lead approves any claim.", MARGIN, y, CONTENT, 80)
    y -= 27
    y = steps(pdf, y, [
        ("Prepare the session", "Use the same build and prompts, two goal paths and a fictional demo account. "
         "Ask for consent before starting. Reset the account between students."),
        ("Try four tasks", "Find a first plan and its next step. Open a recommendation and find its reason. "
         "Try a practice check and find the feedback. Change study time or reject a recommendation."),
        ("Take five ratings", "Ask about the next step, recommendation usefulness and reasons, feedback, "
         "and the revised plan. Use the 1 to 5 scale and allow skips."),
        ("Tally outcomes", "Count what students could do with and without help. Count ratings in the same "
         "batch sheet. Publish counts only, with “fewer than 5” for small cells and suppression of revealing totals."),
    ])
    y = cite(pdf, "Source: evals/survey/usefulness-protocol.md and usefulness-tally.md. Report "
             "task completion and usefulness. Learning gain needs a separate study.", y)
    check_bottom(y)
    pdf.showPage()


def decisions_page(pdf, used, counts):
    y = page(pdf, 6, "Decisions", "Decisions for the product lead",
             f"The survey reached {used} usable responses. Scope, cohort targets and claim wording still need decisions.")
    quant = combined(counts, 5, "Quant or finance")
    y = steps(pdf, y, [
        ("Quant depth", f"Keep Quant at Deep or revise the scope? {quant} of {used} named quant or finance "
         "as their main goal (I-508 Q5; PRD v2 10 §10.4)."),
        ("Design depth", "Confirm that Design appeared in the fielded form before using its suppressed "
         "main-goal count to decide whether to keep Deep (I-508 Q5; PRD v2 10 §10.4)."),
        ("Goal and programme grouping", "Decide whether a future, explicitly approved coarse grouping "
         "would answer the branch-fit question. Keep the current release to separate marginals (I-508 impact note)."),
        ("Subgroup minima and profile bands", "Decide whether the old recruitment minima become requirements. "
         "Agree the DQ-16 marginal bands and the Q11 reweighting rule before scoring. (T183, T036; PRD v2 06 §6.10)"),
        ("Claim wording", "Approve the wording after the human-run check. Tie it to observed task completion "
         "and usefulness ratings. (T183; usefulness protocol)"),
    ])
    check_bottom(y)
    pdf.showPage()


def main():
    received, used, _, counts = read_counts()
    items = findings(used, counts)
    buffer = BytesIO()
    pdf = Canvas(buffer, pagesize=(WIDTH, HEIGHT), invariant=True)
    overlays = []
    answer_page(pdf, used, counts, items)
    prd_page(pdf, used, counts, items)
    profile_page(pdf, overlays, used, counts)
    evals_page(pdf, received, used)
    usefulness_page(pdf)
    decisions_page(pdf, used, counts)
    pdf.save()
    writer = PdfWriter(clone_from=PdfReader(buffer))
    with rc_context({"pdf.fonttype": 42}):
        for index, figure, x, y in overlays:
            chart_pdf = BytesIO()
            figure.savefig(chart_pdf, format="pdf", transparent=True,
                           metadata={"Creator": None, "Producer": None, "CreationDate": None})
            writer.pages[index].merge_transformed_page(
                PdfReader(chart_pdf).pages[0], Transformation().translate(x, y)
            )
    writer.metadata = None
    writer.write(HOME / "survey_impact.pdf")


if __name__ == "__main__":
    main()
