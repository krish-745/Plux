from collections import defaultdict

from kg.paper_signals import SEED, _load, load_course_topics, load_papers


COURSES = ("CSX07", "MEX17", "HSX36")


def evaluate_course(course_code, papers, topics):
    summary = {"course_code": course_code, "topic_count": len(topics),
               "chance": min(1.0, 5 / len(topics)) if topics else 0.0}
    papers = [p for p in papers if p.course_code == course_code]
    if not papers:
        return {**summary, "state": "unevaluable", "reason": "no papers",
                "older_paper_count": 0, "marks_present": None}
    newest_year = max(p.year for p in papers)
    older = [p for p in papers if p.year < newest_year]
    if not older:
        return {**summary, "state": "unevaluable", "reason": "no older paper",
                "older_paper_count": 0, "marks_present": None}
    newest = [p for p in papers if p.year == newest_year]
    if len(newest) != 1:
        return {**summary, "state": "unevaluable", "reason": "ambiguous newest paper",
                "older_paper_count": len(older), "marks_present": None}
    held = newest[0]
    marks_present = sum(i.marks for i in held.items if i.marks is not None)
    summary.update(paper_id=held.paper_id, older_paper_count=len(older), marks_present=marks_present)
    if not older:
        return {**summary, "state": "unevaluable", "reason": "no older paper"}
    totals = {i.paper_marks for i in held.items}
    if not totals or None in totals or len(totals) != 1:
        return {**summary, "state": "unevaluable", "reason": "unknown or contradictory total"}
    total = totals.pop()
    counts = defaultdict(int)
    for topic_id, skills in topics.items():
        skill_set = set(skills)
        counts[topic_id] = sum(
            any(skill in skill_set for item in p.items for skill, _ in item.tests)
            for p in older
        )
    top = tuple(sorted(topics, key=lambda tid: (-counts[tid], tid))[:5])
    selected_skills = set().union(*(set(topics[t]) for t in top)) if top else set()
    covered = 0.0
    for item in held.items:
        if item.marks is None:
            continue
        weight_total = sum(w for _, w in item.tests)
        matched = sum(w for skill, w in item.tests if skill in selected_skills)
        if weight_total > 0:
            covered += item.marks * min(1.0, matched / weight_total)
    ratio = covered / total if total else 0.0
    return {**summary, "paper_id": held.paper_id, "top_topics": top,
            "covered": covered, "total": total, "ratio": ratio,
            "state": "pass" if ratio >= 0.5 else "fail", "reason": ""}


def main():
    papers = load_papers()
    selected = []
    for course in COURSES:
        result = evaluate_course(course, papers, load_course_topics(course))
        selected.append(result)
    others = []
    for course in sorted({p.course_code for p in papers} - set(COURSES)):
        course_papers = [p for p in papers if p.course_code == course]
        if len(course_papers) >= 3:
            others.append(evaluate_course(course, papers, load_course_topics(course)))
    return selected, others


def write_report(path="kg/gates/T071_PAPER_SPIKE.md"):
    selected, others = main()
    conflicts = _load(SEED)[1]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("# T071\n\n")
        f.write("ratio = covered / total. Verdict uses CSX07, MEX17 and HSX36. A ratio near chance says little.\n\n")
        f.write("| course | paper_id | top five topic ids | topics | chance | older papers | marks present / total | covered | ratio | state | reason |\n")
        f.write("|---|---|---|---:|---:|---:|---:|---:|---:|---|---|\n")
        for r in selected:
            present = r.get("marks_present")
            f.write("| {} | {} | {} | {} | {} | {} | {} / {} | {} | {} | {} | {} |\n".format(
                r.get("course_code", "-"), r.get("paper_id", "-"),
                ", ".join(r.get("top_topics", ())) or "-",
                r.get("topic_count", "-"), r.get("chance", "-"), r.get("older_paper_count", "-"),
                "-" if present is None else present, r.get("total", "-"), r.get("covered", "-"),
                r.get("ratio", "-"), r["state"], r.get("reason", "-")))
        f.write("\n| course | ratio | topics | chance | older papers | marks present / total | state | reason |\n|---|---:|---:|---:|---:|---:|---|---|\n")
        for r in others:
            present = r.get("marks_present")
            f.write("| {} | {} | {} | {} | {} | {} / {} | {} | {} |\n".format(
                r["course_code"], r.get("ratio", "-"), r.get("topic_count", "-"),
                r.get("chance", "-"), r.get("older_paper_count", "-"), "-" if present is None else present,
                r.get("total", "-"), r["state"], r.get("reason", "-")))
        f.write("\n| whole spike | state |\n|---|---|\n")
        f.write("| T071 | {} |\n".format(
            "pass" if len(selected) == 3 and all(r["state"] == "pass" for r in selected) else "fail"))
        f.write("\n| year disagreements | exam disagreements | course disagreements | paper_marks disagreements |\n")
        f.write("|---:|---:|---:|---:|\n")
        f.write("| {} | {} | {} | {} |\n".format(
            conflicts["year"], conflicts["exam"], conflicts["course"], conflicts["paper_marks"]))
    return selected, others


if __name__ == "__main__":
    selected, others = write_report()
    print("course paper_id top_topics covered total ratio state")
    for r in selected:
        print(r.get("course_code"), r.get("paper_id", "-"), ",".join(r.get("top_topics", ())) or "-",
              r.get("covered", "-"), r.get("total", "-"), r.get("ratio", "-"), r["state"])
    print("course ratio")
    for r in others:
        print(r["course_code"], r.get("ratio", "-"))
