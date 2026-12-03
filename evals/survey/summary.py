"""Rebuild survey_summary.pdf from checked-in, suppressed I-508 counts.

Run from any directory: python evals/survey/summary.py
Requires matplotlib, reportlab and pypdf. The private survey export is not an input.
"""
import re
from collections import defaultdict
from io import BytesIO
from pathlib import Path

from matplotlib import rc_context
from matplotlib.figure import Figure
from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

HOME = Path(__file__).resolve().parent
COUNTS = HOME.parents[1] / "ops/insights/I-508-student-survey-counts.md"
WIDTH, HEIGHT = A4
MARGIN = 42
GAP = 24
CONTENT = WIDTH - 2 * MARGIN
COLUMN = (CONTENT - GAP) / 2
INK = HexColor("#172B3B")
MUTED = HexColor("#465B66")
BLUE = HexColor("#22645D")
LINE = HexColor("#D8E3E3")
BODY = ParagraphStyle("Body", fontName="Helvetica", fontSize=10.5, leading=15, textColor=INK)
SHADES = ("#214C49", "#567572", "#8CA8A4", "#C5D5D2")
CHART_INK = "#172B3B"
CHART_LINE = "#D8E3E3"
INTERVIEWS = 30
INTERVIEW_GOALS = {"Software or IT": 12, "Quant or finance": 8}


def read_counts():
    totals = {}
    counts = defaultdict(dict)
    question = None
    for line in COUNTS.read_text(encoding="utf-8").splitlines():
        heading = re.fullmatch(r"## Q(\d+)\. .*", line)
        value = re.fullmatch(r"- (.+): (\d+) \((\d+)%\)", line)
        total = re.fullmatch(r"- (Responses .+): (\d+)", line)
        if heading:
            question = int(heading[1])
        elif value and question is not None:
            count = int(value[2])
            if count < 5:
                raise ValueError("I-508 contains an unsuppressed small count.")
            counts[question][value[1]] = count
        elif total:
            totals[total[1]] = int(total[2])
    received = totals["Responses received"]
    used = totals["Responses used"]
    excluded = totals["Responses excluded for lack of consent"]
    if received != used + excluded or min(received, used, excluded) < 5:
        raise ValueError("I-508 receipt counts do not reconcile or require suppression.")
    return received, used, excluded, counts


def label(pdf, text, x, y, *, size=10, bold=False, color=INK, right=False):
    pdf.setFillColor(color)
    pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    draw = pdf.drawRightString if right else pdf.drawString
    draw(x, y, text)


def body(pdf, text, x, y, width=CONTENT):
    paragraph = Paragraph(text, BODY)
    _, height = paragraph.wrap(width, HEIGHT)
    paragraph.drawOn(pdf, x, y - height)
    return y - height


def start(pdf, number, section, title, subtitle):
    label(pdf, section, MARGIN, 792, size=11, bold=True, color=BLUE)
    label(pdf, title, MARGIN, 750, size=35, bold=True)
    y = body(pdf, subtitle, MARGIN, 727)
    pdf.setStrokeColor(LINE)
    pdf.line(MARGIN, 48, WIDTH - MARGIN, 48)
    label(pdf, "Student survey  |  R-353", MARGIN, 30, size=9, color=MUTED)
    label(pdf, f"{number} / 3", WIDTH - MARGIN, 30, size=9, color=MUTED, right=True)
    return y - 25


def check_bottom(y):
    if y < 63:
        raise ValueError("Report content extends into the footer.")


def distribution(pdf, counts, q, title, x, y, used, *, labels=None):
    label(pdf, title, x, y, size=12, bold=True)
    label(pdf, f"Q{q}", x + COLUMN, y, color=MUTED, right=True)
    rows = counts[q]
    labels = labels or list(rows)
    if not labels:
        labels = ["Suppressed answers"]
    y -= 19
    for name in labels:
        count = rows.get(name)
        result = f"{count}  ({100 * count / used:.0f}%)" if count is not None else "fewer than 5"
        label(pdf, name, x, y, size=9.5)
        label(pdf, result, x + COLUMN, y, size=9.5, bold=True, right=True)
        y -= 14
    return y - 21


def chart(pdf, overlays, title, source, x, y, height, width=COLUMN):
    label(pdf, title, x, y, size=12, bold=True)
    label(pdf, source, x + width, y, color=MUTED, right=True)
    figure = Figure(figsize=(width / 72, height / 72), facecolor="none")
    top = y - 10
    overlays.append((pdf.getPageNumber() - 1, figure, x, top - height))
    return figure, top - height - 14


def number_axis(ax, caption, ticks, *, percent=False):
    ax.set_xticks(ticks, [f"{tick}%" if percent else str(tick) for tick in ticks])
    ax.set_xlabel(caption, color=CHART_INK, fontsize=8, labelpad=2)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=CHART_LINE, linewidth=0.7)
    ax.tick_params(axis="x", length=0, labelsize=8, pad=3, colors=CHART_INK)
    ax.tick_params(axis="y", length=0, labelsize=8, pad=5, colors=CHART_INK)
    for spine in ax.spines.values():
        spine.set_visible(False)


def bars(pdf, overlays, counts, q, title, x, y, *, total=None):
    rows = sorted(counts[q].items(), key=lambda row: -row[1])
    height = 32 + 13 * len(rows)
    figure, bottom = chart(pdf, overlays, title, f"Q{q}", x, y, height)
    ax = figure.add_axes((0.49, 27 / height, 0.48, 1 - 30 / height))
    if not rows:
        ax.set_axis_off()
        ax.text(0, 0.5, "fewer than 5 per option", fontsize=8)
        return bottom
    names, values = zip(*rows)
    ax.barh(names, values, height=0.58, color=SHADES[0])
    ax.set_ylim(len(rows) - 0.45, -0.55)
    limit = ((max(values) + 9) // 10) * 10
    ax.set_xlim(0, limit + (18 if total else 6))
    number_axis(ax, "Students (count)", range(0, limit + 1, 10 if limit < 50 else 20))
    for i, value in enumerate(values):
        caption = f"{value} ({100 * value / total:.0f}%)" if total else str(value)
        ax.text(value + 1, i, caption, va="center", fontsize=8, fontweight="bold", color=CHART_INK)
    return bottom


def donut(pdf, overlays, title, source, x, y, rows, unit):
    figure, bottom = chart(pdf, overlays, title, source, x, y, 86)
    ax = figure.add_axes((0, 0.03, 0.37, 0.93))
    visible = [(name, n, SHADES[i]) for i, (name, n) in enumerate(rows) if n >= 5]
    if visible:
        ax.pie([n for _, n, _ in visible], colors=[color for _, _, color in visible],
               startangle=90, counterclock=False, wedgeprops={"width": 0.36, "edgecolor": "white"})
    total = sum(n for _, n in rows)
    ax.text(0, 0, str(total) if len(visible) == len(rows) else "Reported",
            ha="center", va="center", color=CHART_INK, fontsize=12, fontweight="bold")
    ax.set_axis_off()
    figure.text(0.41, 0.87, f"{unit} (count)", color=CHART_INK, fontsize=8)
    for i, (name, value) in enumerate(rows):
        legend_y = 0.65 - i * 0.22
        figure.text(0.41, legend_y, "■", color=SHADES[i], fontsize=9)
        caption = str(value) if value >= 5 else "fewer than 5"
        figure.text(0.48, legend_y, f"{name}  {caption}", color=CHART_INK, fontsize=8.5)
    return bottom


def interest_chart(pdf, overlays, counts, x, y, used):
    rows = list(counts[11].items())
    figure, bottom = chart(pdf, overlays, "Interest and strongest subject", "Q11", x, y, 104)
    ax = figure.add_axes((0.06, 0.62, 0.89, 0.25))
    ax.set_xlim(0, used)
    ax.set_ylim(-0.6, 0.6)
    ax.set_yticks([])
    number_axis(ax, "Students (count)", range(0, used + 1, 20))
    start = 0
    for i, (name, value) in enumerate(rows):
        ax.barh(0, value, left=start, color=SHADES[i], height=0.8, edgecolor="white")
        ax.text(start + value / 2, 0, str(value), ha="center", va="center",
                fontsize=8, fontweight="bold", color="white" if i < 2 else CHART_INK)
        start += value
        legend_y = 0.28 - i * 0.079
        figure.text(0.04, legend_y, "■", color=SHADES[i], fontsize=8)
        figure.text(0.11, legend_y, name, color=CHART_INK, fontsize=8)
    return bottom


def comparison(pdf, overlays, counts, y, used):
    figure, bottom = chart(pdf, overlays, "Goals in the survey and interviews", "Q5 / PRD v2 §02",
                           MARGIN, y, 111, CONTENT)
    series = (
        ("Survey main goal", used, counts[5], SHADES[0]),
        ("Interview mention", INTERVIEWS, INTERVIEW_GOALS, SHADES[2]),
    )
    ax = figure.add_axes((0.20, 0.25, 0.76, 0.57))
    ax.set_yticks([0, 1], list(INTERVIEW_GOALS))
    ax.set_xlim(0, 50)
    ax.set_ylim(1.47, -0.47)
    number_axis(ax, "Share of respondents", range(0, 51, 10), percent=True)
    for i, (name, total, values, color) in enumerate(series):
        legend_x = 0.22 + i * 0.35
        figure.text(legend_x, 0.90, "■", color=color, fontsize=9)
        figure.text(legend_x + 0.03, 0.90, f"{name} (n={total})", color=CHART_INK, fontsize=8.5)
        for j, goal in enumerate(INTERVIEW_GOALS):
            count = values.get(goal, 0)
            row = j + (i - 0.5) * 0.35
            if count < 5:
                ax.text(0.5, row, "fewer than 5", va="center", fontsize=8, color=CHART_INK)
                continue
            share = 100 * count / total
            ax.barh(row, share, height=0.29, color=color)
            ax.text(share + 0.6, row, f"{count} ({share:.0f}%)", va="center",
                    fontsize=8, fontweight="bold", color=CHART_INK)
    return bottom


def sample_page(pdf, overlays, received, used, excluded, counts):
    y = start(pdf, 1, "Sample and method", "Student survey summary",
              "An anonymous survey about students' goals, grades and study habits.")
    for i, (count, caption) in enumerate((
        (received, "Submissions"), (used, "Included"), (excluded, "Excluded for lack of consent"),
    )):
        x = MARGIN + i * CONTENT / 3
        label(pdf, str(count), x, y - 15, size=31, bold=True, color=BLUE)
        label(pdf, caption, x, y - 32, size=10, color=MUTED)

    y = body(pdf, "Students at one institute chose whether to answer the anonymous form. "
             "To take part, they had to confirm they were 18 or older and agree to the use of "
             "their answers in totals. Students could skip questions. The responses describe "
             "this self-selected group and cannot establish how common these experiences are "
             "across the institute or how well the app works. (T036, I-508)", MARGIN, y - 52)
    y -= 26
    x = MARGIN + COLUMN + GAP
    left = bars(pdf, overlays, counts, 1, "Year of study", MARGIN, y, total=used)
    left = bars(pdf, overlays, counts, 2, "Programme", MARGIN, left, total=used)
    right = bars(pdf, overlays, counts, 5, "Main goal", x, y, total=used)
    right = donut(pdf, overlays, "Consent and inclusion", "I-508", x, right,
                  [("Included", used), ("Excluded", excluded)], "Submissions")
    y = body(pdf, f"Source: I-508. Percentages use all {used} consenting responses. "
             "Suppressed options each had fewer than 5 responses. Blank and unrecognised "
             "answers can also leave a gap between the rows and the sample total.",
             MARGIN, min(left, right) - 4)
    check_bottom(y)
    pdf.showPage()


def combined(counts, q, *labels):
    if any(label not in counts[q] for label in labels):
        raise ValueError(f"Update the report wording for suppressed Q{q} values.")
    return sum(counts[q][label] for label in labels)


def habits_page(pdf, overlays, used, counts):
    changed = combined(counts, 9, "Once", "Twice or more")
    mismatch = combined(counts, 11, "No, scores better elsewhere", "No, scores well in nothing yet")
    agreement = combined(counts, 12, "4", "5")
    dropped = combined(counts, 15, "Once", "Twice or more")
    y = start(pdf, 2, "Goals and study habits", "How students study",
              f"{changed} of {used} said their main goal had changed at least once (Q9). "
              f"{dropped} of {used} had dropped a study plan the previous semester (Q15).")
    x = MARGIN + COLUMN + GAP
    left = distribution(pdf, counts, 7, "Time with current goal", MARGIN, y, used)
    left = donut(pdf, overlays, "Changes to main goal", "Q9", MARGIN, left,
                 [(name, counts[9].get(name, 0)) for name in ("Never", "Once", "Twice or more")],
                 "Students")
    left = interest_chart(pdf, overlays, counts, MARGIN, left, used)
    left = distribution(pdf, counts, 12, "Follow interest despite weak grades",
                        MARGIN, left, used, labels=["1", "2", "3", "4", "5"])
    right = distribution(pdf, counts, 14, "Weekly study outside class", x, y, used)
    right = distribution(pdf, counts, 15, "Plans dropped last semester", x, right, used)
    right = distribution(pdf, counts, 16, "Mocks or timed sets in 3 months", x, right, used,
                         labels=["None", "1 to 2", "3 to 5", "6 or more"])
    right = bars(pdf, overlays, counts, 17, "Preferred learning formats", x, right)

    y = body(pdf, f"{mismatch} of {used} said they scored better elsewhere or did not yet score well "
             f"in any subject (Q11). {agreement} of {used} selected 4 or 5 out of 5 when asked if they "
             "would follow their interest despite weak grades (Q12).",
             MARGIN, min(left, right) - 4)
    y = body(pdf, f"Source: I-508. Shares use all {used} included responses. Q12 used a scale from "
             "1 (strongly disagree) to 5 (strongly agree). Q17 allowed more than one choice.",
             MARGIN, y - 14)
    check_bottom(y)
    pdf.showPage()


def planning_page(pdf, overlays, used, counts):
    minor = combined(counts, 18, "Unsure of the rules")
    fit = combined(counts, 19, "Fits goal")
    quant = combined(counts, 5, "Quant or finance")
    y = start(pdf, 3, "Course choices and product decisions", "What the planner must handle",
              f"{minor} of {used} students were unsure of the minor rules (Q18). "
              f"{fit} of {used} chose their last open elective for goal fit (Q19).")
    x = MARGIN + COLUMN + GAP
    left = distribution(pdf, counts, 18, "Minor plans and awareness", MARGIN, y, used)
    left = distribution(pdf, counts, 20, "Online course credit", MARGIN, left, used)
    right = distribution(pdf, counts, 19, "Last open elective choice", x, y, used)
    right = bars(pdf, overlays, counts, 21, "Tools currently used to study", x, right)
    y = comparison(pdf, overlays, counts, min(left, right), used)
    y = body(pdf, f"Source: I-508 and PRD v2, section 02. The survey asked for one main goal. "
             f"The {INTERVIEWS} interviewees could mention several. Seven mentioned higher studies "
             "and six mentioned AI. Students could select multiple tools in Q21.", MARGIN, y)
    y -= 21
    label(pdf, "How the findings inform the product", MARGIN, y, size=14, bold=True)
    y = body(pdf, f"Check the profile mix against Q1, Q2 and Q5 (DQ-16). Review how much depth "
             f"the quant or finance path needs. It was the main goal for {quant} of {used} survey "
             "respondents and came up in 8 of 30 interviews. (PRD v2, section 10)", MARGIN, y - 13)
    y = body(pdf, "Test goal changes and restarts after a lapse (Q9, Q15, page 2). Use Q11 and Q12 "
             "to test where interest and grades diverge. Set mastery thresholds with assessed evidence "
             "(IVE-01 to IVE-06). Use a facilitated session to test recommendations and follow up "
             "to measure plan use over four weeks. (PS sections 6 and 7, T183)", MARGIN, y - 10)
    check_bottom(y)
    pdf.showPage()


def main():
    received, used, excluded, counts = read_counts()
    buffer = BytesIO()
    pdf = Canvas(buffer, pagesize=A4, invariant=True)
    overlays = []
    sample_page(pdf, overlays, received, used, excluded, counts)
    habits_page(pdf, overlays, used, counts)
    planning_page(pdf, overlays, used, counts)
    pdf.save()

    writer = PdfWriter(clone_from=PdfReader(buffer))
    with rc_context({"pdf.fonttype": 42}):
        for page_index, figure, x, y in overlays:
            vector = BytesIO()
            figure.savefig(vector, format="pdf", transparent=True,
                           metadata={"Creator": None, "Producer": None, "CreationDate": None})
            writer.pages[page_index].merge_transformed_page(
                PdfReader(vector).pages[0], Transformation().translate(x, y)
            )
    writer.metadata = None
    writer.write(HOME / "survey_summary.pdf")


if __name__ == "__main__":
    main()
