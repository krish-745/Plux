"""Plan and infeasibility narratives. The LLM sees only structured facts built from the stored plan,
and its text is checked: every course code and every number must appear in those facts. One retry,
then a deterministic template built from the same facts.
"""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import BaseModel

from app.domain import Infeasibility, PlanContent, PlanItem
from app.graph.store import GraphStore
from app.llm.client import LLMClient

CODE_RE = re.compile(r"\b([A-Za-z]{2,4})[\s-]?(\d{3})\b")
NUM_RE = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?![\w])")


class CheckResult(BaseModel):
    ok: bool
    unknown_codes: list[str]
    unknown_numbers: list[str]


class Explanation(BaseModel):
    text: str
    source: str  # llm | template
    rejected_attempts: int = 0  # the offending tokens stay internal: they may name codes outside the data


# --- facts ---------------------------------------------------------------------------------------


def _skill(graph: GraphStore, sid: str) -> str:
    return graph.node("skill", sid)["name"] if sid in graph.skill_ids() else sid


def _item(graph: GraphStore, i: PlanItem) -> dict[str, Any]:
    return {"code": i.course_code, "title": i.title, "credits": i.credits, "hours_per_week": i.weekly_hours,
            "format": i.format, "why": i.reason, "teaches": [_skill(graph, s) for s in i.covers]}


def plan_facts(plan: PlanContent, graph: GraphStore, frozen: list[PlanItem] | None = None,
               diff: dict[str, Any] | None = None) -> dict[str, Any]:
    facts: dict[str, Any] = {
        "goals": [graph.node("goal", g)["name"] for g in plan.goal_ids],
        "first_term": plan.start_term,
        "last_term": plan.end_term,
        "course_count": len(plan.items),
        "total_credits": sum(i.credits for i in plan.items),
        "terms": [
            {"term": t.term, "name": t.name, "credits": t.credits, "hours_per_week": t.weekly_hours,
             "courses": [_item(graph, i) for i in plan.items if i.term == t.term]}
            for t in plan.terms
        ],
        "coverage": [
            {"goal": graph.node("goal", c.goal_id)["name"], "skills_needed": len(c.required),
             "already_proven": len(c.already_mastered), "covered_by_plan": len(c.covered_by_plan),
             "not_covered": {_skill(graph, s): why for s, why in c.not_covered.items()}}
            for c in plan.coverage
        ],
        "milestones": [{"name": m.name, "by_term": m.deadline_term, "status": m.status, "met_by": m.met_by,
                        "note": m.note} for m in plan.milestones],
    }
    if frozen:
        facts["already_taken"] = [{"code": i.course_code, "term": i.term, "result": i.reason} for i in frozen]
    if diff:
        facts["changes_since_last_version"] = {k: diff[k] for k in ("added", "removed", "moved") if k in diff}
    return facts


def infeasibility_facts(inf: Infeasibility, graph: GraphStore) -> dict[str, Any]:
    return {
        "goals": [graph.node("goal", g)["name"] for g in inf.goal_ids],
        "status": inf.status,
        "conflicting_requirements": [{"requirement": c.detail, "can_student_drop_it": c.relaxable}
                                     for c in inf.conflict],
        "fixes_that_work": [r.detail for r in inf.repairs if r.verified],
    }


# --- checker -------------------------------------------------------------------------------------


def _norm_num(s: str) -> str:
    return str(int(float(s))) if float(s).is_integer() else str(float(s))


def allowed_tokens(facts: dict[str, Any]) -> tuple[set[str], set[str]]:
    blob = json.dumps(facts, sort_keys=True)
    codes = {f"{a.upper()}{b}" for a, b in CODE_RE.findall(blob)}
    numbers = {_norm_num(n) for n in NUM_RE.findall(CODE_RE.sub(" ", blob))}
    return codes, numbers


def check_text(text: str, facts: dict[str, Any]) -> CheckResult:
    codes, numbers = allowed_tokens(facts)
    found_codes = {f"{a.upper()}{b}" for a, b in CODE_RE.findall(text)}
    found_nums = {_norm_num(n) for n in NUM_RE.findall(CODE_RE.sub(" ", text))}
    bad_codes, bad_nums = sorted(found_codes - codes), sorted(found_nums - numbers, key=float)
    return CheckResult(ok=not bad_codes and not bad_nums, unknown_codes=bad_codes, unknown_numbers=bad_nums)


# --- templates -----------------------------------------------------------------------------------


WHY_WORDS = {
    "goal": "for your goal", "core": "a required core course", "prerequisite": "needed before a later course",
    "required": "you asked for it", "kept": "kept from your plan", "filler": "to reach the minimum credits",
    "milestone": "for a milestone",
}


def plan_template(f: dict[str, Any]) -> str:
    goals = " and ".join(f["goals"])
    lines = [f"Your plan towards {goals} runs from term {f['first_term']} to term {f['last_term']}: "
             f"{f['course_count']} courses, {f['total_credits']} credits."]
    for t in f["terms"]:
        if not t["courses"]:
            lines.append(f"{t['name']} (term {t['term']}): nothing planned.")
            continue
        parts = []
        for c in t["courses"]:
            teaches = f"; teaches {', '.join(c['teaches'])}" if c["teaches"] else ""
            parts.append(f"{c['code']} {c['title']} ({WHY_WORDS.get(c['why'], c['why'])}{teaches})")
        lines.append(f"{t['name']} (term {t['term']}, {t['credits']} credits): " + "; ".join(parts) + ".")
    for c in f["coverage"]:
        for skill, why in c["not_covered"].items():
            lines.append(f"Not covered: {skill}. {why}.")
    for m in f["milestones"]:
        if m["status"] == "unreachable":
            lines.append(f"Milestone '{m['name']}' can't be met by term {m['by_term']}: {m['note']}.")
    return "\n".join(lines)


def infeasibility_template(f: dict[str, Any]) -> str:
    lines = ["There is no plan that meets all of these at once:"]
    lines += [f"- {c['requirement']}" for c in f["conflicting_requirements"]]
    if f["fixes_that_work"]:
        lines.append("Any one of these changes would make a plan possible:")
        lines += [f"- {r}" for r in f["fixes_that_work"]]
    return "\n".join(lines)


# --- LLM -----------------------------------------------------------------------------------------

SYSTEM = """You explain a student's study plan in plain, warm, short prose (under 180 words).
Use only the facts in the JSON. Mention course codes and numbers only if they appear in the JSON,
exactly as written there. Do not add courses, grades, dates or numbers of your own.
Say why each term's courses are there, and be honest about what the plan can't cover."""

SYSTEM_INFEASIBLE = """You explain to a student why no study plan fits their requirements (under 120 words).
Use only the facts in the JSON. Name the clashing requirements and the fixes that work.
Mention course codes and numbers only if they appear in the JSON, exactly as written there."""


def _narrate(facts: dict[str, Any], system: str, template: str, llm: LLMClient | None) -> Explanation:
    if llm is None:
        return Explanation(text=template, source="template")
    rejected: list[CheckResult] = []
    user = json.dumps(facts, sort_keys=True, indent=1)
    for _ in range(2):
        prompt = user
        if rejected:
            last = rejected[-1]
            prompt += (f"\n\nYour last answer mentioned things not in the facts: codes {last.unknown_codes}, "
                       f"numbers {last.unknown_numbers}. Remove them.")
        text = llm.complete_text(system=system, user=prompt).strip()
        result = check_text(text, facts)
        if result.ok and text:
            return Explanation(text=text, source="llm", rejected_attempts=len(rejected))
        rejected.append(result)
    return Explanation(text=template, source="template", rejected_attempts=len(rejected))


def explain_plan(plan: PlanContent, graph: GraphStore, llm: LLMClient | None, *,
                 frozen: list[PlanItem] | None = None, diff: dict[str, Any] | None = None) -> Explanation:
    facts = plan_facts(plan, graph, frozen, diff)
    return _narrate(facts, SYSTEM, plan_template(facts), llm)


def explain_infeasibility(inf: Infeasibility, graph: GraphStore, llm: LLMClient | None) -> Explanation:
    facts = infeasibility_facts(inf, graph)
    return _narrate(facts, SYSTEM_INFEASIBLE, infeasibility_template(facts), llm)
