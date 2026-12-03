"""Publish one-question counts from the anonymous survey (R-353, DQ-16).

Usage: python evals/survey_counts.py PRIVATE_CSV [PUBLIC_MARKDOWN]

Adapted from the prototype 1.1 counter. Only fixed questionnaire labels can
appear in the output. The timestamp and Q22 are neither counted nor exported.
"""
import argparse
import csv
import re
import unicodedata
from collections import Counter
from pathlib import Path

MIN_CELL = 5
CONSENT = 1
MULTI = {10, 17, 21}

GOALS = (
    ("Software or IT", r"software.*|it job"),
    ("AI, ML or data", r"ai\b.*|ml\b.*|data science.*"),
    ("Quant or finance", r"quant.*|finance.*"),
    ("Higher studies in India", r"higher studies.*(?:india|gate|m\.tech).*"),
    ("Higher studies abroad", r"higher studies.*(?:abroad|phd|ms).*"),
    ("Civil services or government", r"civil services.*|upsc.*|government.*"),
    ("Startup", r"startup.*"),
    ("Product, consulting or MBA", r"product.*|consulting.*|mba.*"),
    ("Design", r"design"),
    ("Core engineering", r"core.*"),
    ("Undecided", r"not decided.*|undecided"),
)
SCALE = tuple((str(n), rf"{n}(?:\s*\(.*\))?") for n in range(1, 6))
QUESTIONS = {
    1: ("Year", (
        ("First year", r"1(?:st)?(?: year)?|first year"),
        ("Second year", r"2(?:nd)?(?: year)?|second year"),
        ("Third year", r"3(?:rd)?(?: year)?|third year"),
        ("Fourth year", r"4(?:th)?(?: year)?|fourth year"),
        ("Fifth year", r"5(?:th)?(?: year)?(?: \(dual degree\))?|fifth year"),
        ("Postgraduate", r"postgraduate|pg"),
    )),
    2: ("Programme", (
        ("CSE", r"cse|computer science(?: and engineering)?"),
        ("AI and Data Science", r"ai\b.*|artificial intelligence.*"),
        ("Electrical", r"electrical.*|ee"),
        ("Electronics", r"electronics.*|ece"),
        ("Mechanical", r"mechanical.*|me"),
        ("Chemical", r"chemical.*|che"),
        ("Civil", r"civil.*|ce"),
        ("Economics", r"economics"),
        ("Maths and Computing", r"math.*|mnc"),
        ("Other", r"other"),
    )),
    3: ("CGPA band", (
        ("Under 6", r"under 6|below 6|<\s*6"),
        ("6 to 7", r"6\s*(?:-|to)\s*7"),
        ("7 to 8", r"7\s*(?:-|to)\s*8"),
        ("8 to 9", r"8\s*(?:-|to)\s*9"),
        ("9 or above", r"9\s*(?:or above|and above|\+)|9\s*(?:-|to)\s*10"),
    )),
    4: ("Current backlog", (("Yes", "yes"), ("No", "no"))),
    5: ("Main goal", GOALS),
    6: ("Second goal", GOALS + (("None", r"none|no second goal"),)),
    7: ("Time with main goal", (
        ("Under 3 months", r"under 3 months|less than 3 months|<\s*3 months"),
        ("3 to 12 months", r"3\s*(?:-|to)\s*12 months"),
        ("1 to 2 years", r"1\s*(?:-|to)\s*2 years"),
        ("Over 2 years", r"(?:over|more than) 2 years|2\+ years"),
    )),
    8: ("Confidence in main goal (1 to 5)", SCALE),
    9: ("Changes to main goal", (
        ("Never", r"never|0"),
        ("Once", r"once|1"),
        ("Twice or more", r"twice.*|2\+"),
    )),
    10: ("Actions towards goal in the last 3 months", (
        ("Credit course", r"(?:a )?course for credit|(?:a )?credit course"),
        ("Online course", r"(?:an? )?online course"),
        ("Project", r"(?:a )?project"),
        ("Internship or research", r"(?:(?:an? )?internship|research).*"),
        ("Practice problems", r"practice problems"),
        ("Club or competition", r"(?:a )?(?:club|competition).*"),
        ("Nothing yet", r"nothing yet"),
    )),
    11: ("Does interest match strongest grades?", (
        ("Yes, same subject", r"yes.*"),
        ("No, scores better elsewhere", r"no\b.*(?:better|elsewhere).*"),
        ("No, scores well in nothing yet", r"no\b.*(?:well|yet).*"),
        ("Unsure", r"not sure|unsure"),
    )),
    12: ("Would follow interest with weak grades (1 to 5)", SCALE),
    13: ("Pushed towards a strength outside their interests", (("Yes", "yes"), ("No", "no"))),
    14: ("Weekly study outside class", (
        ("0 to 2 hours", r"0\s*(?:-|to)\s*2(?: hours)?"),
        ("2 to 5 hours", r"2\s*(?:-|to)\s*5(?: hours)?"),
        ("5 to 10 hours", r"5\s*(?:-|to)\s*10(?: hours)?"),
        ("10 to 15 hours", r"10\s*(?:-|to)\s*15(?: hours)?"),
        ("15 hours or more", r"15(?: hours)?\s*(?:or more|and above|\+)(?: hours)?"),
    )),
    15: ("Study plans dropped last semester", (
        ("Never", r"never|0"),
        ("Once", r"once|1"),
        ("Twice or more", r"twice.*|2\+"),
    )),
    16: ("Mock tests or timed sets in the last 3 months", (
        ("None", r"0|none"),
        ("1 to 2", r"1\s*(?:-|to)\s*2"),
        ("3 to 5", r"3\s*(?:-|to)\s*5"),
        ("6 or more", r"6\s*(?:or more|\+)"),
    )),
    17: ("Preferred learning formats", (
        ("Short videos", r"short videos"),
        ("Full lectures", r"full lectures"),
        ("Notes or books", r"notes.*|books"),
        ("Practice problems", r"practice problems"),
        ("Projects", r"projects?"),
        ("Talking it through", r"talking it through.*"),
    )),
    18: ("Minor eligibility and awareness", (
        ("Doing one", r"doing one|already doing.*"),
        ("Planning one", r"planning.*"),
        ("Not eligible", r"not eligible"),
        ("Not interested", r"not interested"),
        ("Unsure of the rules", r"(?:i )?don.t know the rules|not sure.*"),
    )),
    19: ("Reason for last open elective choice", (
        ("Fits goal", r"(?:it )?fits (?:my )?goal|goal fit"),
        ("Interest", r"interest"),
        ("Easy grading", r"easy grading"),
        ("Friends took it", r"friends.*"),
        ("Timetable fit", r"timetable.*"),
        ("Only option", r"(?:it was )?the only option|only option"),
        ("Has not chosen", r"(?:i )?haven.t chosen.*|not chosen.*"),
    )),
    20: ("Online course for or without credit", (
        ("For credit", r"for credit"),
        ("Without credit", r"without credit"),
        ("Never", r"no|never"),
    )),
    21: ("Tools currently used to study", (
        ("AI chat tools", r"ai chat tools.*"),
        ("YouTube", r"youtube"),
        ("Coaching", r"coaching"),
        ("Seniors' notes", r"seniors.? notes"),
        ("Coding or practice platforms", r"coding.*|practice platforms"),
        ("Textbooks", r"textbooks"),
        ("Nothing regular", r"nothing regular"),
    )),
}


def normalized(value):
    text = unicodedata.normalize("NFKC", value).casefold().strip()
    return text.translate(str.maketrans("–—−’", "---'"))


def show(count):
    return "fewer than 5" if count < MIN_CELL else str(count)


def labels_for(question, value):
    options = QUESTIONS[question][1]
    values = value.split(",") if question in MULTI else (value,)
    labels = set()
    for choice in values:
        choice = normalized(choice)
        for label, pattern in options:
            if re.fullmatch(pattern, choice):
                labels.add(label)
                break
        else:
            if choice == "prefer not to say":
                labels.add("Prefer not to say")
    return labels


def summarize(path):
    total = used = 0
    counts = {question: Counter() for question in QUESTIONS}
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.reader(source)
        if len(next(rows, ())) != 24:
            raise ValueError("Expected a timestamp, consent field and 22 survey questions.")
        for row in rows:
            total += 1
            if len(row) <= CONSENT or row[CONSENT].strip() != "Yes":
                continue
            used += 1
            for question in QUESTIONS:
                column = question + 1
                if column < len(row):
                    counts[question].update(labels_for(question, row[column]))
    return total, used, counts


def markdown(total, used, counts):
    def share(count):
        return f"{count} ({100 * count / used:.0f}%)"

    lines = [
        "---",
        "type: insight",
        "date: 2026-12-03",
        "handle: tech-pm",
        "feeds: [1, 2, 4, 5]",
        "links: [R-353, T183, T036, T037, T033, T044, DQ-16, JDG-17, D012]",
        "---",
        "# Student survey counts",
        "",
        f"- Responses received: {show(total)}",
        f"- Responses used: {show(used)}",
        f"- Responses excluded for lack of consent: {show(total - used)}",
        "",
        "The anonymous form was open to students aged 18 or older at one institute. "
        "Students chose whether to take part. These answers describe the sample.",
        "",
        "Shares use all included responses as the denominator. Students could skip questions "
        "and select multiple options on Q10, Q17 and Q21. Each student counts at most once "
        "per option. Counts below 5 are shown as “fewer than 5”. "
        "Unrecognised labels, timestamps and Q22 are excluded.",
        "",
        "Rebuild with `python evals/survey_counts.py PRIVATE_CSV ops/insights/I-508-student-survey-counts.md`. "
        "Keep the CSV outside the repository.",
        "",
    ]
    for question, (title, _) in QUESTIONS.items():
        lines.append(f"## Q{question}. {title}")
        visible = [(label, n) for label, n in counts[question].most_common() if n >= MIN_CELL]
        lines.extend(f"- {label}: {share(n)}" for label, n in visible)
        if len(visible) != len(counts[question]) or not visible:
            lines.append("- Suppressed answers: fewer than 5 per option")
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("output", type=Path, nargs="?")
    args = parser.parse_args()
    if args.output and args.output.resolve() == args.csv.resolve():
        parser.error("The output must be separate from the private input.")
    try:
        result = markdown(*summarize(args.csv))
    except (OSError, ValueError, csv.Error):
        parser.exit(1, "Could not read the expected survey export.\n")
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result)


if __name__ == "__main__":
    main()
