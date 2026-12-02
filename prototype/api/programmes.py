"""One planner graph for several programmes (CSE and Mechanical), each student held to their own curriculum.

The engine was built for one catalogue: `macro.requirements` and `verify.verify_plan` read every course in the graph
as the student's own programme. The merged graph (pg_graph.make_world) holds both curricula, so those two calls get a
*view* of the graph with only the student's programme's courses (`kg.seed["course_programmes"]`, from
kg_courses.programmes). Everything else (topics, goals, outside material, electives a student may take from another
department) stays shared. Students of a programme with no curriculum in the knowledge base see the graph unchanged,
as before. Installed once at startup by engine.World, like the belief variant.
"""

from __future__ import annotations

import copy
import functools

MAIN = "cse"
PROGRAMME_WORDS = {"cse": ("computer science",), "aids": ("artificial intelligence",), "me": ("mechanical",)}


def key(programme: str | None) -> str | None:
    p = (programme or "").lower()
    return next((k for k, words in PROGRAMME_WORDS.items() if any(w in p for w in words)), None)


def view(kg, programme: str | None):
    """The graph as the student's programme sees it: its own courses, and its name as the catalogue's."""
    seed = getattr(kg, "seed", None) or {}
    cp = seed.get("course_programmes")
    if not cp:
        return kg
    k = key(programme)
    if k not in seed.get("programmes_loaded", (MAIN,)):
        k = None  # e.g. AI and Data Science: its catalogue is not in the merged graph, so it sees CSE's, as before
    own = k or MAIN  # a programme with no curriculum here sees the main catalogue, exactly as before the merge
    v = copy.copy(kg)
    v.courses = {c: o for c, o in kg.courses.items() if own in cp.get(c, (own,))}
    if k:
        v.programme = programme
    return v


ACTIVE_FLOOR = 0.60  # verify.ACTIVE_SHARE: weeks that already pass are never touched


def keep_active(week: dict) -> dict:
    """A Mechanical topic often has notes but few questions, so a week can come out reading-heavy and fail the
    engine's own 60%-active rule. Drop reading-only blocks, latest first, until the week is active enough; they move to
    `deferred` (next week's list), so nothing disappears silently."""
    def mins(b, active=None):
        return sum(i["minutes"] for i in b["items"] if active is None or (not i["passive"]) == active)

    blocks = list(week.get("blocks", []))
    total = sum(mins(b) for b in blocks)
    act = sum(mins(b, True) for b in blocks)
    for b in reversed(list(blocks)):
        if not total or act / total >= ACTIVE_FLOOR:
            break
        if mins(b, True) == 0:
            blocks.remove(b)
            total -= mins(b)
            week.setdefault("deferred", []).append(b["micro"])
    if len(blocks) != len(week.get("blocks", [])):
        week = {**week, "blocks": blocks, "minutes": total}
    return week


_installed = False


def install() -> None:
    global _installed
    if _installed:
        return
    from experiments.prototype_1_3 import macro, micro, orchestrator, verify

    req = macro.requirements

    @functools.wraps(req)
    def requirements(profile, kg, *a, **kw):  # tech-2's backlog recovery (967ccc89) passes a Recovery as well
        return req(profile, view(kg, profile.programme), *a, **kw)

    vp = verify.verify_plan

    @functools.wraps(vp)
    def verify_plan(plan, profile, kg, states, rules):
        return vp(plan, profile, view(kg, profile.programme), states, rules)

    sm = macro.solve_macro

    @functools.wraps(sm)
    def solve_macro(profile, goal, kg, *a, **kw):  # credit caps, cores and slots: the student's own programme only
        return sm(profile, goal, view(kg, profile.programme), *a, **kw)

    bw = micro.build_week

    @functools.wraps(bw)
    def build_week(*a, **kw):
        from prototype.api import adaptive

        kg = kw.get("kg", a[2] if len(a) > 2 else None)
        states = kw.get("states", a[3] if len(a) > 3 else None)
        week = keep_active(bw(*a, **kw))
        if kg is None or states is None:
            return week
        return adaptive.apply(week, kg, states)  # tech-2's designs, both off unless P1_ADAPTIVE_PICK / P1_REVISION_SHARE

    micro.build_week = build_week
    macro.requirements = requirements
    macro.solve_macro = solve_macro
    verify.verify_plan = verify_plan
    orchestrator.verify_plan = verify_plan
    _installed = True
