"""Rebuild survey_summary.pdf from checked-in, suppressed I-508 counts.

Run from any directory: python evals/survey/summary.py
Requires reportlab and pypdf. The private survey export is not an input.
"""
import re
from collections import defaultdict
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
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


def distribution(pdf, counts, q, title, x, y, used, *, bars=False, labels=None):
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
        y -= 8
        if bars:
            pdf.setFillColor(LINE)
            pdf.roundRect(x, y, COLUMN, 3, 1.5, fill=1, stroke=0)
            if count is not None:
                pdf.setFillColor(BLUE)
                pdf.roundRect(x, y, COLUMN * count / used, 3, 1.5, fill=1, stroke=0)
        y -= 17 if bars else 6
    return y - 21


def sample_page(pdf, received, used, excluded, counts):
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
    left = distribution(pdf, counts, 1, "Year of study", MARGIN, y, used, bars=True)
    left = distribution(pdf, counts, 2, "Programme", MARGIN, left, used, bars=True)
    right = distribution(pdf, counts, 5, "Main goal", MARGIN + COLUMN + GAP, y, used, bars=True)
    y = body(pdf, f"Source: I-508, Q1, Q2 and Q5. Each bar shows the share of the {used} "
             "included responses. Charts omit counts below 5. Blank and unrecognised answers "
             "can also leave a gap between the displayed counts and the sample total.",
             MARGIN, min(left, right) - 4)
    check_bottom(y)
    pdf.showPage()


def combined(counts, q, *labels):
    if any(label not in counts[q] for label in labels):
        raise ValueError(f"Update the report wording for suppressed Q{q} values.")
    return sum(counts[q][label] for label in labels)


def habits_page(pdf, used, counts):
    changed = combined(counts, 9, "Once", "Twice or more")
    mismatch = combined(counts, 11, "No, scores better elsewhere", "No, scores well in nothing yet")
    agreement = combined(counts, 12, "4", "5")
    dropped = combined(counts, 15, "Once", "Twice or more")
    y = start(pdf, 2, "Goals and study habits", "How students study",
              f"{changed} of {used} said their main goal had changed at least once (Q9). "
              f"{dropped} of {used} had dropped a study plan the previous semester (Q15).")
    x = MARGIN + COLUMN + GAP
    left = distribution(pdf, counts, 7, "Time with current goal", MARGIN, y, used)
    left = distribution(pdf, counts, 9, "Changes to main goal", MARGIN, left, used)
    left = distribution(pdf, counts, 11, "Interest and strongest subject", MARGIN, left, used)
    left = distribution(pdf, counts, 12, "Follow interest despite weak grades",
                        MARGIN, left, used, labels=["1", "2", "3", "4", "5"])
    right = distribution(pdf, counts, 14, "Weekly study outside class", x, y, used)
    right = distribution(pdf, counts, 15, "Plans dropped last semester", x, right, used)
    right = distribution(pdf, counts, 16, "Mocks or timed sets in 3 months", x, right, used,
                         labels=["None", "1 to 2", "3 to 5", "6 or more"])
    right = distribution(pdf, counts, 17, "Preferred learning formats", x, right, used)

    y = body(pdf, f"{mismatch} of {used} said they scored better elsewhere or did not yet score well "
             f"in any subject (Q11). {agreement} of {used} selected 4 or 5 out of 5 when asked if they "
             "would follow their interest despite weak grades (Q12).",
             MARGIN, min(left, right) - 4)
    y = body(pdf, f"Source: I-508. Shares use all {used} included responses. Q12 used a scale from "
             "1 (strongly disagree) to 5 (strongly agree). Q17 allowed more than one choice.",
             MARGIN, y - 14)
    check_bottom(y)
    pdf.showPage()


def planning_page(pdf, used, counts):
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
    y = min(left, right) - 8

    label(pdf, "Earlier interviews", MARGIN, y, size=14, bold=True)
    y = body(pdf, "In 30 coded interviews, 12 students mentioned software or tech goals, "
             "8 mentioned quant or finance, 7 mentioned higher studies and 6 mentioned AI. "
             "Interviewees could mention more than one goal. (PRD v2, section 02, goal families)",
             MARGIN, y - 13)
    y -= 31
    label(pdf, "How the findings inform the product", MARGIN, y, size=14, bold=True)
    y = body(pdf, f"Use the survey's year, programme and goal shares to check the profile mix "
             f"(Q1, Q2, Q5 and DQ-16). Quant or finance was the main goal for {quant} of {used}; "
             "review how much of that path needs deep coverage alongside the interview count "
             "of 8 mentions in 30. (PRD v2, section 10)", MARGIN, y - 13)
    y = body(pdf, f"Test a plan that adapts to a goal change and a plan that starts small after a "
             f"lapse. {combined(counts, 9, 'Once', 'Twice or more')} students changed their main goal "
             f"and {combined(counts, 15, 'Once', 'Twice or more')} dropped at least one "
             f"plan, each out of {used} (Q9, Q15). Use Q11 and Q12 to test cases where interest and "
             "grades diverge. Set mastery thresholds using assessed evidence. (IVE-01 to IVE-06)",
             MARGIN, y - 11)
    y = body(pdf, "Check whether prototype users understand and can use the recommendations "
             "in a facilitated session. Use real follow-up to measure plan use over four weeks. "
             "The survey asked about current habits and goals. (PS sections 6 and 7, T183)",
             MARGIN, y - 11)
    y = body(pdf, f"Survey source: I-508. Shares on this page use all {used} included responses.",
             MARGIN, y - 16)
    check_bottom(y)
    pdf.showPage()


def main():
    received, used, excluded, counts = read_counts()
    buffer = BytesIO()
    pdf = Canvas(buffer, pagesize=A4, invariant=True)
    sample_page(pdf, received, used, excluded, counts)
    habits_page(pdf, used, counts)
    planning_page(pdf, used, counts)
    pdf.save()

    writer = PdfWriter(clone_from=PdfReader(buffer))
    writer.metadata = None
    writer.write(HOME / "survey_summary.pdf")


if __name__ == "__main__":
    main()
