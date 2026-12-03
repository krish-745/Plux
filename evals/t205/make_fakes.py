"""T205 eval: draw 20 made-up transcripts (10 clean PDFs, 10 phone-style photos) in 4 layouts.

Everything is invented: placeholder student, placeholder institute, catalogue codes from seed/course.csv and
random grades. Files go to evals/t205/files/ (git-ignored, regenerated the same way every time, seed 205),
each with <id>.expected.json holding the rows a perfect read returns.

    python evals/t205/make_fakes.py
"""

from __future__ import annotations

import csv
import io
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "files"
LETTERS = ["AA", "AB", "BB", "BC", "CC", "CD", "DD"]
POINTS = {"AA": 10, "AB": 9, "BB": 8, "BC": 7, "CC": 6, "CD": 5, "DD": 4}
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"]


def catalogue() -> list[dict]:
    with (ROOT / "seed" / "course.csv").open() as f:
        return list(csv.DictReader(line for line in f if not line.startswith("#")))


def make_record(rng: random.Random, courses: list[dict]) -> list[dict]:
    sems = rng.randint(2, 4)
    picked = rng.sample(courses, min(len(courses), sems * rng.randint(2, 3)))
    rows = []
    for i, c in enumerate(picked):
        rows.append(
            {
                "term": i % sems + 1,
                "course_code": c["code"],
                "course_name": c["title"],
                "credits": float(c["credits"]),
                "grade": rng.choice(LETTERS),
            }
        )
    return sorted(rows, key=lambda r: (r["term"], r["course_code"]))


def header(styles) -> list:
    return [
        Paragraph("SAMPLE UNIVERSITY - GRADE REPORT (made-up data)", styles["Title"]),
        Paragraph("Name: Test Student &nbsp;&nbsp; Roll No: XX00000 &nbsp;&nbsp; Programme: B.Tech", styles["Normal"]),
        Spacer(1, 10),
    ]


GRID = TableStyle(
    [
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
    ]
)


def layout_pdf(rows: list[dict], layout: int) -> bytes:
    styles = getSampleStyleSheet()
    story = header(styles)
    terms = sorted({r["term"] for r in rows})
    if layout == 0:  # a table per semester
        for t in terms:
            story.append(Paragraph(f"Semester {t}", styles["Heading3"]))
            data = [["Course Code", "Course Name", "Credits", "Grade"]]
            data += [
                [r["course_code"], r["course_name"], f"{r['credits']:g}", r["grade"]] for r in rows if r["term"] == t
            ]
            story += [Table(data, style=GRID), Spacer(1, 8)]
    elif layout == 1:  # one long table with a semester column
        data = [["Sem", "Code", "Title", "Cr", "Grade"]]
        data += [[str(r["term"]), r["course_code"], r["course_name"], f"{r['credits']:g}", r["grade"]] for r in rows]
        story.append(Table(data, style=GRID))
    elif layout == 2:  # semesters side by side, two per row
        blocks = []
        for t in terms:
            data = [[f"SEMESTER {ROMAN[t - 1]}", "", ""], ["Code", "Cr", "Gr"]]
            data += [[r["course_code"], f"{r['credits']:g}", r["grade"]] for r in rows if r["term"] == t]
            blocks.append(Table(data, style=GRID))
        pairs = [blocks[i : i + 2] + [""] * (2 - len(blocks[i : i + 2])) for i in range(0, len(blocks), 2)]
        story.append(Table(pairs))
    else:  # grade points instead of letters, with a result column
        for t in terms:
            story.append(Paragraph(f"Term {ROMAN[t - 1]}", styles["Heading3"]))
            data = [["Subject Code", "Subject", "Credits", "Grade Point", "Result"]]
            data += [
                [r["course_code"], r["course_name"], f"{r['credits']:g}", str(POINTS[r["grade"]]), "PASS"]
                for r in rows
                if r["term"] == t
            ]
            story += [Table(data, style=GRID), Spacer(1, 8)]
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4).build(story)
    return buf.getvalue()


def as_photo(pdf: bytes, rng: random.Random) -> bytes:
    """Render, then make it look like a phone photo: tilt, dim light, a shadow, blur and JPEG noise."""
    import pypdfium2 as pdfium

    page = pdfium.PdfDocument(pdf)[0]
    img = page.render(scale=2.2).to_pil().convert("RGB")
    bg = Image.new("RGB", (int(img.width * 1.15), int(img.height * 1.1)), (90, 80, 70))
    bg.paste(img, ((bg.width - img.width) // 2, (bg.height - img.height) // 2))
    img = bg.rotate(rng.uniform(-6, 6), expand=True, fillcolor=(90, 80, 70), resample=Image.BICUBIC)
    shade = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(shade)
    for x in range(img.width):
        d.line([(x, 0), (x, img.height)], fill=int(110 * x / img.width))
    img = Image.composite(Image.new("RGB", img.size, (0, 0, 0)), img, shade)
    img = ImageEnhance.Brightness(img).enhance(rng.uniform(0.7, 0.9))
    img = img.filter(ImageFilter.GaussianBlur(rng.uniform(0.6, 1.2)))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=rng.randint(55, 75))
    return buf.getvalue()


def main() -> None:
    rng = random.Random(205)
    courses = catalogue()
    OUT.mkdir(exist_ok=True)
    for i in range(20):
        rows = make_record(rng, courses)
        layout = i % 4
        pdf = layout_pdf(rows, layout)
        kind = "pdf" if i < 10 else "photo"
        name = f"t{i + 1:02d}-{kind}-layout{layout}"
        if kind == "pdf":
            (OUT / f"{name}.pdf").write_bytes(pdf)
        else:
            (OUT / f"{name}.jpg").write_bytes(as_photo(pdf, rng))
        expected = [{k: r[k] for k in ("term", "course_code", "credits", "grade")} for r in rows]
        (OUT / f"{name}.expected.json").write_text(json.dumps(expected, indent=1))
    print(f"wrote 20 made-up transcripts to {OUT}")


if __name__ == "__main__":
    main()
