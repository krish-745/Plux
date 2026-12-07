"""The goal graphs' outside material (stream 4's `kg/<graph>/ext/`) for the planner: founder and design, read the
same way the engine already reads `kg/cs/ext` (realdata.load_external), whose folder layout they don't share.

Outside skills have no questions, so the engine never times or grades them: they become the week's `self_study`
list (micro.self_study), which the student sees as outside steps (product.md 8.4). What this module adds:
- each goal graph's skills (with prerequisites), learning links by skill, and the goal's `needs` as targets;
- "pick n" groups (goal-kg-architecture.md section 2): of a group's members only the n heaviest stay targets, so a
  student is never sent to learn three backend frameworks when the goal needs one.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "kg"
# stream 4's goal node -> the engine's goal id (realdata.GOAL_NAMES); one table, read by retrieve and the planner
GOAL_GRAPHS = {"founder": {"goal_founder": "GOAL_FOUNDER"}, "design": {"goal_designer": "GOAL_DESIGNER"},
               "upsc": {"goal_upsc": "GOAL_CIVIL_SERVICES"}}  # T245


def _walk(n: dict, area: str, out: dict) -> None:
    kids = n.get("children")
    if kids:
        for c in kids:
            _walk(c, n.get("name", area), out)
    elif "ref" not in n and n.get("id"):
        out.setdefault(n["id"], {"id": n["id"], "name": n["name"], "area": area, "requires": list(n.get("requires", []))})


def pick_n(skills: list[dict], groups: dict[str, int] | None) -> dict[str, float]:
    """goal `skills` rows ({skill, w, group?}) -> {skill: w}, keeping only the n heaviest members of each group."""
    groups = groups or {}
    by_group: dict[str, list[dict]] = {}
    out: dict[str, float] = {}
    for s in skills:
        g = s.get("group")
        if g and g in groups:
            by_group.setdefault(g, []).append(s)
        else:
            out[s["skill"]] = float(s["w"])
    for g, members in by_group.items():
        for s in sorted(members, key=lambda s: (-float(s["w"]), s["skill"]))[: groups[g]]:
            out[s["skill"]] = float(s["w"])
    return out


def load(graph: str) -> dict:
    """{learning, ext_skills, ext_goal_targets} for one goal graph; empty parts when a file is missing."""
    base = ROOT / graph
    skills: dict[str, dict] = {}
    for f in sorted((base / "ext" / "courses").glob("*.json")):
        for t in json.loads(f.read_text(encoding="utf-8")).get("topics", []):
            _walk(t, t.get("name", ""), skills)
    learning = []
    for f in sorted((base / "ext" / "resources").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        course = d["course"]["name"]
        for r in d["resources"]:
            if not r.get("url"):
                continue
            for cv in r.get("covers", []):
                if cv["skill"] in skills:
                    learning.append(dict(id=r["id"], skill=cv["skill"], role=r["role"], title=r["title"],
                                         url=r["url"], licence=r.get("licence"), w=float(cv["w"]), course=course))
    targets = {}
    gfile = base / "goals.json"
    for g in json.loads(gfile.read_text(encoding="utf-8")) if gfile.exists() else []:
        gid = GOAL_GRAPHS.get(graph, {}).get(g["id"])
        if gid:
            targets[gid] = {s: w for s, w in pick_n(g["skills"], g.get("groups")).items() if s in skills}
    return {"learning": learning, "ext_skills": list(skills.values()), "ext_goal_targets": targets}


def merge_into(seed: dict, graphs=tuple(GOAL_GRAPHS)) -> dict:
    """Add each goal graph's outside material to a planner seed (ids never collide: `fnd_`, `des_`, `x_`)."""
    have = {s["id"] for s in seed.get("ext_skills", [])}
    for g in graphs:
        part = load(g)
        seed.setdefault("ext_skills", []).extend(s for s in part["ext_skills"] if s["id"] not in have)
        seed.setdefault("learning", []).extend(part["learning"])
        seed.setdefault("ext_goal_targets", {}).update(part["ext_goal_targets"])
    return seed



# External links only, checked against docs/sources/deep-goals/source-map.yaml.
GUIDANCE_LINKS = {
    "GOAL_HIGHER_STUDIES": (
        ("ETS GRE preparation", "https://www.ets.org/gre/test-takers/general-test/prepare.html"),
        ("OpenStax Writing Guide", "https://openstax.org/books/writing-guide/pages/preface"),
    ),
    "GOAL_CIVIL_SERVICES": (
        ("UPSC previous question papers", "https://www.upsc.gov.in/exam-documents/question-papers/"),
        ("NCERT textbooks", "https://ncert.nic.in/textbook.php"),
    ),
    "GOAL_FINANCE": (
        ("MIT OpenCourseWare Finance Theory I", "https://ocw.mit.edu/courses/15-401-finance-theory-i-fall-2008/"),
    ),
}


def plan_scope(kg, goal_id: str) -> dict:
    """Describe the goal plan and the timed practice a learner can actually reach."""
    if not goal_id:
        return {"id": "", "name": "No declared goal", "mapped": False, "plan_mode": "guidance", "mock": None}
    goal = kg.goals[goal_id]
    outside = bool(kg.ext_goal_targets.get(goal_id))
    mode = "weekly" if goal.targets else "outside" if outside else "guidance"
    mock = None
    if goal_id == "GOAL_QUANT":
        mock = {"id": "quant", "available": True}
        if mode == "guidance":
            mode = "timed_mock"
    elif goal_id in {"GOAL_GATE_CS", "GOAL_HIGHER_STUDIES"}:
        from prototype.api import gate_mock

        enabled = gate_mock.available()
        mock = {"id": "gate", "available": enabled, "draft": True}
        if enabled and goal_id == "GOAL_GATE_CS" and mode == "guidance":
            mode = "timed_mock"
    return {"id": goal.id, "name": goal.name, "mapped": bool(goal.targets or outside),
            "plan_mode": mode, "mock": mock,
            "resources": [{"title": title, "url": url} for title, url in GUIDANCE_LINKS.get(goal_id, ())]}
