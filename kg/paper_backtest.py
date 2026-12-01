from itertools import combinations
from math import comb
from random import Random
from statistics import median

from kg.paper_signals import Item, Paper, SEED, _load, load_course_topics, load_papers
from kg.paper_spike import COURSES as SPIKE_COURSES, evaluate_course as evaluate_spike


def _item_coverage(item: Item, skills):
    if item.marks is None:
        return 0.0
    weight_total = sum(weight for _, weight in item.tests)
    matched = sum(weight for skill, weight in item.tests if skill in skills)
    return item.marks * min(1.0, matched / weight_total) if weight_total > 0 else 0.0


def _ratio(paper: Paper, topics, selected):
    skills = set().union(*(set(topics[t]) for t in selected)) if selected else set()
    covered = sum(_item_coverage(item, skills) for item in paper.items)
    total = next(iter({item.paper_marks for item in paper.items}))
    return covered / total if total else None


def _unrank_combination(n, k, index):
    result = []
    start = 0
    for left in range(k, 0, -1):
        for value in range(start, n):
            count = comb(n - value - 1, left - 1)
            if index < count:
                result.append(value)
                start = value + 1
                break
            index -= count
    return tuple(result)


def chance_ratio(paper, topics, size):
    topic_ids = sorted(topics)
    size = min(size, len(topic_ids))
    count = comb(len(topic_ids), size)
    if count <= 5000:
        picks = combinations(range(len(topic_ids)), size)
    else:
        picks = (_unrank_combination(len(topic_ids), size, i)
                 for i in Random(0).sample(range(count), 5000))
    return sum(_ratio(paper, topics, tuple(topic_ids[i] for i in pick)) for pick in picks) / min(count, 5000)


def build_holdouts(papers: list[Paper], topics):
    by_course = {}
    for paper in papers:
        by_course.setdefault(paper.course_code, []).append(paper)
    rows = []
    for course in sorted(by_course):
        course_papers = by_course[course]
        if len(course_papers) < 3:
            continue
        topics_by_course = topics(course) if callable(topics) else topics
        for held in sorted(course_papers, key=lambda p: (p.year, p.paper_id)):
            training = [p for p in course_papers if p.year < held.year]
            totals = {item.paper_marks for item in held.items}
            total = next(iter(totals)) if len(totals) == 1 and None not in totals else None
            marks_present = sum(item.marks for item in held.items if item.marks is not None)
            counts = {topic: sum(any(skill in set(skills) for item in p.items
                                     for skill, _ in item.tests) for p in training)
                      for topic, skills in topics_by_course.items()}
            top = tuple(sorted(topics_by_course, key=lambda t: (-counts[t], t))[:5])
            reasons = []
            if len(training) < 2:
                reasons.append("fewer than 2 training papers")
            if total is None or total <= 0:
                reasons.append("unknown or contradictory total")
            elif marks_present < .8 * total:
                reasons.append("marks below 80%")
            ratio = chance = lift = None
            if total is not None and total > 0:
                ratio = _ratio(held, topics_by_course, top)
                chance = chance_ratio(held, topics_by_course, len(top))
                lift = ratio - chance
            rows.append({"course": course, "paper": held, "training": training,
                         "training_count": len(training), "topic_count": len(topics_by_course),
                         "top_topics": top, "marks_present": marks_present, "total": total,
                         "ratio": ratio, "chance": chance, "lift": lift,
                         "evaluable": not reasons, "reason": "; ".join(reasons)})
    return rows


def overall_summary(rows):
    valid = [r for r in rows if r["evaluable"]]
    ratios = [r["ratio"] for r in valid]
    lifts = [r["lift"] for r in valid]
    fraction = sum(r >= .5 for r in ratios) / len(ratios) if ratios else 0.0
    median_ratio = median(ratios) if ratios else None
    median_lift = median(lifts) if lifts else None
    passed = (len(valid) >= 15 and median_ratio >= .5 and median_lift >= .10 and fraction >= .60)
    return {"evaluable_count": len(valid), "median_ratio": median_ratio,
            "median_lift": median_lift, "ratio_pass_fraction": fraction, "passed": passed}


def course_is_allowed(rows, overall_pass):
    valid = [r for r in rows if r["evaluable"]]
    return (overall_pass and len(valid) >= 2 and median(r["ratio"] for r in valid) >= .5
            and median(r["lift"] for r in valid) >= .10)


def run_backtest():
    papers = load_papers()
    topics = lambda course: load_course_topics(course)
    rows = build_holdouts(papers, topics)
    overall = overall_summary(rows)
    course_results = []
    for course in sorted({r["course"] for r in rows}):
        course_rows = [r for r in rows if r["course"] == course]
        valid = [r for r in course_rows if r["evaluable"]]
        course_results.append({"course": course, "evaluable_count": len(valid),
                               "median_ratio": median(r["ratio"] for r in valid) if valid else None,
                               "median_lift": median(r["lift"] for r in valid) if valid else None,
                               "allowed": course_is_allowed(course_rows, overall["passed"])})
    spike = [evaluate_spike(course, papers, topics(course)) for course in SPIKE_COURSES]
    newest_rows = []
    for course in SPIKE_COURSES:
        cp = [p for p in papers if p.course_code == course]
        newest_year = max(p.year for p in cp) if cp else None
        siblings = [p for p in cp if p.year == newest_year]
        if len(siblings) == 1:
            newest_rows.extend(r for r in rows if r["course"] == course and r["paper"].paper_id == siblings[0].paper_id)
    return rows, overall, course_results, spike, newest_rows


def write_report(path="kg/gates/T071_PAPER_BACKTEST.md"):
    rows, overall, courses, spike, newest_rows = run_backtest()
    conflicts = _load(SEED)[1]
    shown = lambda value: "-" if value is None else value
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("# T071 back-test\n\n")
        f.write("Overall PASS requires at least 15 evaluable holdouts, median ratio >= 0.5, median lift >= 0.10, and at least 60% with ratio >= 0.5. A course is allowed only if overall PASS, at least 2 evaluable holdouts, median ratio >= 0.5, and median lift >= 0.10.\n\n")
        f.write("| verdict | evaluable holdouts | unevaluable holdouts | median ratio | median lift | ratio >= 0.5 | R-199 |\n|---|---:|---:|---:|---:|---:|---|\n")
        f.write("| {} | {} | {} | {} | {} | {} | {} |\n\n".format(
            "PASS" if overall["passed"] else "FAIL", overall["evaluable_count"], len(rows) - overall["evaluable_count"],
            overall["median_ratio"], overall["median_lift"], overall["ratio_pass_fraction"],
            "allowed" if overall["passed"] else "off"))
        f.write("| course | paper_id | year | exam | training papers | topics | ratio | chance | lift | marks present / total | evaluable | reason |\n")
        f.write("|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|---|\n")
        for r in rows:
            p = r["paper"]
            f.write("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} / {} | {} | {} |\n".format(
                r["course"], p.paper_id, p.year, p.exam_kind, r["training_count"], r["topic_count"],
                shown(r["ratio"]), shown(r["chance"]), shown(r["lift"]), r["marks_present"], shown(r["total"]),
                "yes" if r["evaluable"] else "no", r["reason"] or "-"))
        reason_counts = {}
        for r in rows:
            for reason in r["reason"].split("; ") if r["reason"] else ():
                reason_counts[reason] = reason_counts.get(reason, 0) + 1
        f.write("\n| unevaluable reason | holdouts |\n|---|---:|\n")
        for reason, count in sorted(reason_counts.items()):
            f.write("| {} | {} |\n".format(reason, count))
        f.write("\n| year disagreements | exam disagreements | course disagreements | paper_marks disagreements |\n|---:|---:|---:|---:|\n")
        f.write("| {} | {} | {} | {} |\n".format(
            conflicts["year"], conflicts["exam"], conflicts["course"], conflicts["paper_marks"]))
        f.write("\n| course | evaluable holdouts | median ratio | median lift | allowed |\n|---|---:|---:|---:|---|\n")
        for r in courses:
            f.write("| {} | {} | {} | {} | {} |\n".format(
                r["course"], r["evaluable_count"], shown(r["median_ratio"]), shown(r["median_lift"]),
                "yes" if r["allowed"] else "no"))
        f.write("\n| original course | paper_id | top five topic ids | covered | total | ratio | state |\n|---|---|---|---:|---:|---:|---|\n")
        for r in spike:
            f.write("| {} | {} | {} | {} | {} | {} | {} |\n".format(
                r.get("course_code"), r.get("paper_id", "-"), ", ".join(r.get("top_topics", ())) or "-",
                r.get("covered", "-"), r.get("total", "-"), shown(r.get("ratio")), r["state"]))
        f.write("\n| newest holdout course | paper_id | year | ratio | chance | lift | evaluable | reason |\n|---|---|---:|---:|---:|---:|---|---|\n")
        for r in newest_rows:
            p = r["paper"]
            f.write("| {} | {} | {} | {} | {} | {} | {} | {} |\n".format(
                r["course"], p.paper_id, p.year, shown(r["ratio"]), shown(r["chance"]), shown(r["lift"]),
                "yes" if r["evaluable"] else "no", r["reason"] or "-"))
    return rows, overall, courses, spike, newest_rows


if __name__ == "__main__":
    rows, overall, courses, _, _ = write_report()
    print("overall evaluable median_ratio median_lift allowed_courses")
    print("{} {} {} {} {}".format("PASS" if overall["passed"] else "FAIL",
          overall["evaluable_count"], overall["median_ratio"], overall["median_lift"],
          sum(r["allowed"] for r in courses)))
