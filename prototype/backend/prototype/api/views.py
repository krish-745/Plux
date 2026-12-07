"""Turn the engine's plan and states into what each screen shows. Pure reads, no model calls (NFR-01)."""

from __future__ import annotations

from experiments.prototype_1_3 import macro, ordinance, realdata as R, settings as engine_settings
from experiments.prototype_1_3.academic_rules import Registration
from experiments.prototype_1_3.coverage import coverage as plan_coverage
from experiments.prototype_1_3.kt_engine import GATE_N, confident_low, proof_line
from experiments.prototype_1_3.outcomes import blocked_answer
from experiments.prototype_1_3.schemas import StudentProfile
from experiments.prototype_1_3.stats import sigmoid

from prototype.api import card_ids, db, feedback, kg_read, outside, reasons, retrieve, sources, strength
from prototype.api import progress as pts
from prototype.api.engine import World
from prototype.api.explain import cached, goal_name, humanize, template_for, topic_name

ASSESSED = ("quiz_item", "active_exercise")


def proof_state(s, has_evidence: bool, claimed: bool, now: float) -> str:
    """The PRD's proof states (CARD-06..10) from the engine's per-topic state. Proven only on the engine's rule."""
    if s.proficiency_demonstrated:
        return "review_due" if s.next_review_day is not None and now >= s.next_review_day else "proven"
    if s.assessments_taken > 0:
        return "practising"
    if claimed:
        return "you_said_so"
    return "not_started"


def diagnostic_label(as_of: str | None) -> str:
    """The source label for evidence from an earlier diagnostic: never shown as earned live."""
    from datetime import date

    try:
        d = date.fromisoformat(as_of) if as_of else None
    except ValueError:
        d = None
    return f"from your diagnostic, {d.day} {d.strftime('%b %Y')}" if d else "from your diagnostic"


def claim_word(level: float | None) -> str | None:
    """A claimed level in [0, 1] back to the profile's word (realdata.CLAIM_LEVEL)."""
    from experiments.prototype_1_3.realdata import CLAIM_LEVEL

    if level is None:
        return None
    return min(CLAIM_LEVEL, key=lambda w: abs(CLAIM_LEVEL[w] - level))


def claim_gap_label(word: str | None, as_of: str | None, pct: int) -> str:
    """Interest vs evidence, said plainly: what the student claimed and what the diagnostic showed."""
    from datetime import date

    try:
        on = f" on {date.fromisoformat(as_of).day} {date.fromisoformat(as_of).strftime('%b')}" if as_of else ""
    except ValueError:
        on = ""
    return f"You said {word or 'you know it'}; your diagnostic{on} showed {pct}%"


def progress(s) -> dict:
    """Progress toward proof, the D017 bar's own parts (PrototypePlan_v1 section 10)."""
    line = proof_line(s)  # Proof-3: only under confident_elo
    # d017 compares the score with a fixed line; confident_elo compares the low end of its band with CONF_BAR
    ability = confident_low(s) if line else sigmoid(s.elo_theta)
    out = {
        "checks": s.assessments_taken,
        "checks_needed": GATE_N,
        "distinct_passes": len(s.passed_items),
        "passes_needed": 2,
        "last_missed": s.consecutive_misses > 0,
        "ability": round(ability, 3),
        "ability_needed": engine_settings.CONF_BAR if line else engine_settings.ELO_PROVEN,
        "belief": round(s.predicted_mean, 3),
        "next_review_day": s.next_review_day,
    }
    if line:
        out["evidence"] = line["words"]
    return out


def _profile_goal(w: World, p):
    """Resolve profiles with no mapped goal to the planner's catalogue-only goal object.
    A mapped goal is read from the graph, so a World built without a Buddy (the show-cards test) still resolves."""
    goal = w.kg.goals.get(p.goal_id)
    if goal is not None:
        return goal
    return w.buddy._goal(p)


def _profile_goal_scope(w: World, p) -> dict:
    from prototype.api import goal_graphs

    if p.goal_id:
        return goal_graphs.plan_scope(w.kg, p.goal_id)
    return {
        "id": "",
        "name": p.declared_goal_raw or "No declared goal",
        "mapped": False,
        "plan_mode": "guidance",
        "mock": None,
    }


def proven_set(w: World, sid: str) -> set[str]:
    """Topics proven right now (the engine's proof rule). Submit compares before and after to celebrate a new one."""
    return {t for t, s in w.states(sid).items() if s.proficiency_demonstrated}


def readiness(w: World, sid: str) -> dict:
    """Weighted share of the goal's topics that are proven (CARD-13's idea on the engine's topics)."""
    p = w.profile(sid)
    g = _profile_goal(w, p)
    states = w.states(sid)
    ext = set(w.kg.ext_goal_targets.get(p.goal_id, {}))
    claimed, checked = pts.outside_status(sid) if ext else (set(), set())
    # the same count as riff_pages.goals_overview: outside skills not already a course target weigh 1 each and count
    # as proven once their return check passed (a claim alone never does)
    ext_only = ext - set(g.targets)
    outside_proven = len(ext_only & checked)
    total = (sum(g.weights.get(t, 1.0) for t in g.targets) or 0.0) + len(ext_only)
    proven = sum(g.weights.get(t, 1.0) for t in g.targets if t in states and states[t].proficiency_demonstrated)
    practising = sum(1 for t in g.targets if t in states and states[t].assessments_taken > 0)
    course_proven = sum(1 for t in g.targets if t in states and states[t].proficiency_demonstrated)
    return {
        "goal_id": p.goal_id,
        "goal": g.name,
        "topics": len(g.targets) + len(ext_only),
        "proven_share": round((proven + outside_proven) / total, 3) if total else 0.0,
        "proven": course_proven + outside_proven,
        "course_topics": len(g.targets),
        "course_proven": course_proven,
        "outside_proven": outside_proven,
        "practising": practising,
        "has_topic_map": bool(g.targets or ext_only),
        "outside_total": len(ext),
        "outside_done": len(ext & (claimed | checked)),
        "outside_checked": len(ext & checked),
    }


# goal -> the frontend's persona key (journey.personaId; the Board's studentFor matches on it)
DEMO_PERSONA = {"GOAL_SDE": "sde", "GOAL_AI": "sde", "GOAL_QUANT": "quant", "GOAL_FOUNDER": "pm",
                "GOAL_DESIGNER": "designer"}


def demo_students(w: World) -> list[dict]:
    """config.DEMO_STUDENTS that exist in this world, in order, with what a picker needs. Ids only, no names."""
    from prototype.api.config import DEMO_STUDENTS

    out = []
    for sid in DEMO_STUDENTS:
        if sid not in w.student_ids:
            continue
        p = w.profile(sid)
        goal = w.kg.goals.get(p.goal_id)
        goal_name = goal.name if goal else R.GOAL_NAMES.get(p.goal_id, p.goal_id or "no goal yet")
        programme = (p.programme or "").replace("B.Tech ", "").replace("BS ", "")
        out.append({"id": sid, "persona": DEMO_PERSONA.get(p.goal_id, (p.goal_id or "").removeprefix("GOAL_").lower()),
                    "label": f"{programme}, semester {p.current_semester}, aiming at {goal_name.lower()}",
                    "goal_id": p.goal_id, "programme": p.programme, "semester": p.current_semester})
    return out


def onboarding_name(sid: str) -> str | None:
    """The display name a student gave in onboarding (no roll number, no surname asked)."""
    with db.cursor() as cur:
        cur.execute("SELECT facts->'who'->'value'->>'name' AS name FROM p1_onboarding WHERE student_id = %s", (sid,))
        r = cur.fetchone()
    return (r["name"] or None) if r else None


def student_card(w: World, sid: str) -> dict:
    p = w.profile(sid)
    raw = w.raw.get(sid)
    joined = None if raw is not None else onboarding_name(sid)
    return {
        "id": sid,
        "synthetic": raw is not None,
        "joined": joined is not None,
        "name": joined,
        "programme": p.programme,
        "year": p.year,
        "semester": p.current_semester,
        "cgpa": p.cgpa if p.cgpa_known else None,
        "goal_id": p.goal_id,
        "goal": goal_name(p.goal_id),
        "weekly_hours": p.weekly_hours_available,
        "remaining_open_electives": p.remaining_open_electives,
        "credit_headroom": p.next_sem_credit_headroom,
        "preferences": p.preferred_modalities,
        "completed_courses": len(p.completed_courses),
        "claims": len(p.self_declared_skills),
        "persona": (raw.get("persona") or raw.get("summary") or "")[:240] if isinstance(raw, dict) else "",
    }


def _block_view(w: World, b: dict, graphs: list[str]) -> dict:
    items = []
    for it in b["items"]:
        row = {"id": it["id"], "activity": it["activity"], "minutes": it["minutes"], "format": it.get("format")}
        if it["activity"] in ASSESSED:
            pub = kg_read.item_public(it["id"])
            row["gradable"] = bool(pub and pub["gradable"])
            row["source"] = pub["source"] if pub else None
            row["sources"] = pub["sources"] if pub else []  # R4 hook (A3)
        else:
            r = w.kg.resources.get(it["id"])
            row["title"] = getattr(r, "source", None) or it["id"]
            row["sources"] = [sources.source_of(it["id"])]  # R4 hook (A3): "Source not recorded" when the id isn't a graph row
        items.append(row)
    return {
        "topic": b["micro"],
        "topic_name": topic_name(b["micro"]),
        "card_id": card_ids.card_for(b["micro"], topic_name(b["micro"]),
                                     card_ids.membership(getattr(w, "c2l", {}) or {})),  # kg/cards.json card, for art
        "reason": b["reason"],
        "support": "free" if b["reason"] == "BRIDGE_VERIFY" else "guided",
        "reason_words": reasons.block_words(b["reason"]),
        "why": reasons.block_why(b["reason"]),  # S1: the "Why this?" sentence
        "minutes": sum(i["minutes"] for i in b["items"]),
        "items": items,
        "assessed": sum(1 for i in b["items"] if i["activity"] in ASSESSED),
        "recommended": [
            {"title": r.get("title"), "url": r.get("url"), "role": r.get("role"), "licence": r.get("licence")}
            for r in (b.get("recommended") or [])
        ],
        "checks_left": b.get("checks_left"),
        "sources": retrieve.materials_for(graphs, b["micro"])["sources"],  # R4 hook (A3): what to read for this topic
    }


def _reviews_due(w: World, sid: str, wk: dict) -> list:
    """The plan's reviews plus CoreLoop's FSRS reviews due now (core_loop_runtime), once each, plan order first."""
    from prototype.api import core_loop_runtime

    return list(dict.fromkeys([*(wk.get("reviews_due") or []), *core_loop_runtime.due_topics(w, sid)]))


def week(w: World, sid: str, rolling: bool = False) -> dict:
    """The week's blocks on the calendar. `rolling` (the Plan's day view, 6 Dec) lays them on today and the six days
    after it instead of Monday to Sunday, so late in the week the plan still has days to spread over."""
    from prototype.api.assessment_formats import assessment_formats

    from prototype.api import calendar_student
    v, plan = w.latest(sid)
    wk = w.week_of(sid, plan)
    profile = w.profile(sid)
    graphs = retrieve.graphs_for(profile)  # R1 hook (A3)
    calendar_week = calendar_student.week(w, sid, aligned=not rolling)
    calendar_week["day_targets"] = calendar_student.day_budgets(
        calendar_week, int(wk.get("budget_minutes") or wk.get("budget") or 0))
    selected, calendar_deferred = w.calendar_blocks(sid, wk, calendar_week)
    calendar_week["schedule"] = calendar_student.allocate_sessions(
        calendar_week, calendar_week["day_targets"], selected, calendar_week["slots"], rolling=rolling)
    in_exams = any(day["phase"] == "EXAM_WINDOW" for day in calendar_week["days"])
    outside_steps = [] if in_exams else pts.outside_steps(wk, sid, w.clock(sid))
    if profile.goal_id in outside.CHECK_GOALS:
        available = outside.available_skills(w, sid, outside_steps)
        for step in outside_steps:
            step["check_available"] = step["skill"] in available
    blocks = [_block_view(w, b, graphs) for b in selected]
    return {
        "calendar": calendar_week,
        "calendar_deferred": calendar_deferred,
        "exam_week": in_exams,
        "version": v,
        "budget_minutes": wk.get("budget_minutes") or wk.get("budget"),
        "minutes": sum(b["minutes"] for b in blocks),
        "blocks": blocks,
        "reviews_due": _reviews_due(w, sid, wk),
        "no_material": [{"topic": t, "name": topic_name(t)} for t in (wk.get("no_material") or [])][:50],
        "no_material_count": len(wk.get("no_material") or []),
        "deferred": list(dict.fromkeys([*(wk.get("deferred") or []), *calendar_deferred])),
        "outside": outside_steps,
        "source": wk.get("source", "p1_3"),
        **({k: wk[k] for k in ("split", "scenarios", "preset", "held") if k in wk} if wk.get("source") == "core_loop" else {}),
        **({"assessment_formats": formats} if (formats := assessment_formats(profile.goal_id, sid)) else {}),
    }


def semester_eligibility(w: World, profile: StudentProfile, plan: dict) -> dict:
    """Project saved semester eligibility using the current profile, without updating the snapshot."""
    if profile.cgpa_known:
        return {**plan, "ask": None} if plan.get("ask") else plan
    semesters = plan.get("semesters", {})
    excluded = plan.get("excluded") or {}
    candidates = {code for codes in semesters.values() for code in codes}
    candidates.update(code for code, reason in excluded.items() if reason.startswith("CGPA_BELOW_MIN"))
    registration = Registration(w.kg, profile, w.buddy.rules.get("academic_rules"))
    blocked = {
        code: reason for code in sorted(candidates)
        if (course := w.kg.courses.get(code))
        and (reason := registration.refusal(course) or macro.cgpa_exclusion(profile, course))
        and reason.startswith("CGPA_UNKNOWN")
    }
    projected = {**plan, "standing": ordinance.standing(None)}
    if blocked:
        semesters = {term: [code for code in codes if code not in blocked] for term, codes in semesters.items()}
        excluded = {**excluded, **blocked}
        projected.update(semesters=semesters, excluded=excluded)
        if (goal := w.kg.goals.get(plan.get("goal_id"))) is not None:
            projected["coverage"] = plan_coverage(goal, w.kg, profile, semesters, excluded, registration=registration)
    projected["ask"] = macro.cgpa_ask(profile, w.kg, excluded, registration)
    return projected


def semester(w: World, sid: str) -> dict:
    from prototype.api import calendar_student, goal_graphs, programmes

    v, plan = w.latest(sid)
    names = kg_read.course_names()
    p = w.profile(sid)
    plan = semester_eligibility(w, p, plan)
    programme_courses = programmes.view(w.kg, p.programme).courses
    sems = []
    for s, codes in sorted(plan["semesters"].items(), key=lambda x: int(x[0])):
        rows = []
        for c in codes:
            course = programme_courses.get(c) or w.kg.courses.get(c)
            kc = names.get(c) or {}
            rows.append({
                "code": c,
                "name": kc.get("name") or (course.title if course else c),
                "credits": float(course.credits) if course else (float(kc["credits"]) if kc.get("credits") else None),
                "type": course.course_type if course else kc.get("course_type"),
                "slot": course.elective_slot if course else None,
                "feeds": [topic_name(t) for t in list((course.teaches if course else {}).keys())[:6]],
                # the same topics by id, in the same order: Make me notes drafts by id (notebook/draft)
                "feed_ids": list((course.teaches if course else {}).keys())[:6],
                "compulsory": c in plan.get("programme", {}).get("required", []),
            })
        sems.append({"semester": int(s), "courses": rows, "credits": sum(r["credits"] or 0 for r in rows),
                     "current": int(s) == p.current_semester})
    cov = plan.get("coverage") or {}
    programme_coverage = programmes.scope(w.kg, p.programme)
    programme_note = {
        "shared_btech": "Your branch is outside the knowledge graph. This plan uses the shared first year and open electives.",
        "goal_only": "This programme is outside the knowledge graph. The plan starts with your goal.",
    }.get(programme_coverage)
    if programme_coverage == "programme" and programmes.key(p.programme) == "econ":
        programme_note = programmes.ECONOMICS_NOTE
    return {
        "version": v,
        "goal_id": plan.get("goal_id"),
        "goal": goal_name(plan.get("goal_id", "")),
        **({"notes": plan["notes"]} if plan.get("notes") else {}),
        "semesters": sems,
        "ask": plan.get("ask"),
        "goal_scope": _profile_goal_scope(w, p),
        "completed": sorted(p.completed_courses),
        "completed_named": [{"code": c, "name": _course(c)["name"]} for c in sorted(p.completed_courses)],
        "excluded": plan.get("excluded"),
        **({"academic_rules": plan["academic_rules"]} if "academic_rules" in plan else {}),
        "coverage": {"level": cov.get("level"), "no_topic_map": cov.get("no_topic_map"),
                     "outside_catalogue": cov.get("outside_catalogue"), "limits": cov.get("limits"),
                     "programme_scope": programme_coverage, "programme_note": programme_note},
        "standing": plan.get("standing"),
        "options": plan.get("options", {}),
        "minor_options": minor_options(w, p),
        "timeline": calendar_student.term_timeline(w, sid),
    }


def minor_options(w: World, profile: StudentProfile) -> dict:
    """Show application checks separately from confirmed registration and the course plan."""
    from prototype.api.engine2.rule_levers import RuleBlocked, _verdicts

    try:
        minors = _verdicts(w, profile, profile.cgpa, profile.cgpa_known, None)
    except RuleBlocked:
        return {"status": "unavailable", "minors": []}
    return {
        "status": "available",
        "note": "Meeting the CGPA and programme criteria does not confirm admission or course registration.",
        "minors": minors,
    }


def history(w: World, sid: str) -> list[dict]:
    out = []
    for h in w.store.plan_history(sid):
        d = h["delta"] or {}
        c = cached(sid, h["version"])
        out.append({
            "version": h["version"],
            "trigger": reasons.slug(h["trigger"]),  # never the engine's code (S1)
            "initial": h["trigger"] == "INIT",
            "trigger_words": reasons.clause(h["trigger"]),
            # S1: one plain sentence per trigger; answers with no single trigger name the topics that moved (fix 18)
            "why": (h["trigger"] in (None, "NO_TRIGGER") and reasons.moved_sentence(d.get("kt_changes"), topic_name))
                   or reasons.sentence(h["trigger"]),
            "reason": reasons.scrub(humanize(d.get("trigger_reason", ""))),
            "added": d.get("added_courses", []),
            "removed": d.get("removed_courses", []),
            "moved": d.get("moved_courses", []),
            "inserted": [x.get("micro") for x in d.get("inserted_micro_bundles", [])],
            "pruned": d.get("pruned_micro_bundles", []),
            "deferred_study": d.get("deferred_study", []),
            "explanation": reasons.scrub(c["text"]) if c else None,
            "explanation_source": c["source"] if c else None,
        })
        r = out[-1]
        r["named"] = {  # the same diff, readable, for the change card
            "added": [_course(x) for x in r["added"]],
            "removed": [_course(x) for x in r["removed"]],
            "inserted": [{"id": t, "name": topic_name(t)} for t in r["inserted"] if t],
            "pruned": [{"id": t, "name": topic_name(t)} for t in (_tid(x) for x in r["pruned"]) if t],
        }
    return list(reversed(out))


def _course(code) -> dict:
    code = code if isinstance(code, str) else (code or {}).get("code", str(code))
    c = kg_read.course_names().get(code) or {}
    return {"id": code, "name": c.get("name") or code}


def _tid(x):
    """Pruned bundles come as 'topic_id (REASON)' strings or dicts."""
    t = x if isinstance(x, str) else (x or {}).get("micro")
    return t.split(" (")[0] if t else t


def _card(sid: str, h: dict) -> dict:
    c = cached(sid, h["version"])
    return {**h, "text": reasons.scrub(c["text"] if c else template_for(sid, h["version"])),
            "source": c["source"] if c else "template", "pending_words": c is None,
            "feedback": feedback.get(sid, h["version"])}  # S5: her tap on "Was this change right?"


def change_card(w: World, sid: str, version: int) -> dict | None:
    h = next((h for h in history(w, sid) if h["version"] == version), None)
    return _card(sid, h) if h else None


def change_cards(w: World, sid: str, limit: int) -> list[dict]:
    """The newest `limit` versions as cards, history read once (one read per card made /history quadratic)."""
    return [_card(sid, h) for h in history(w, sid)[:limit]]


def model(w: World, sid: str) -> dict:
    p = w.profile(sid)
    states = w.states(sid)
    g = _profile_goal(w, p)
    now = w.clock(sid)
    raw = w.store.states(sid)  # before the clock's decay, for the strength bar
    this_week = {b["micro"] for b in w.latest(sid)[1].get("week", {}).get("blocks", [])}
    member = card_ids.membership(getattr(w, "c2l", {}) or {})
    rows = []
    for t, s in states.items():
        has = s.assessments_taken > 0
        claimed = t in p.self_declared_skills
        prior = p.prior_diagnostic.get(t)  # an earlier diagnostic from the seed profile (proves only when strong, >= bar)
        if not (has or claimed or t in this_week or prior is not None):
            continue
        diag = prior is not None and not has  # a diagnostic outranks a claim; a live check outranks both
        word = claim_word(p.self_declared_skills.get(t)) if claimed else None
        pct = round(prior * 100) if prior is not None else None
        gap = diag and claimed and not s.proficiency_demonstrated  # claimed, and a diagnostic below the bar
        source = ("your checks" if has else claim_gap_label(word, p.diagnostic_as_of.get(t), pct) if gap else
                  diagnostic_label(p.diagnostic_as_of.get(t)) if diag else "you said" if claimed else None)
        rows.append({
            "topic": t,
            "name": topic_name(t),
            "state": proof_state(s, has, claimed, now),
            "for_goal": t in g.targets,
            "goal_level": g.targets.get(t),
            "progress": progress(s),
            "bar": strength.bar(raw[t], s),  # S3: fades with the clock
            "claimed_level": p.self_declared_skills.get(t),
            "evidence_source": source,
            "strength": "strong" if s.proficiency_demonstrated else ("medium" if has else ("weak" if claimed or diag else None)),
            "prior_diagnostic": round(prior * 100) if prior is not None else None,
            "diagnostic_date": p.diagnostic_as_of.get(t) if prior is not None else None,
            "claim_level": word,  # the profile's word for the claim (beginner, intermediate, advanced), or None
            "diagnostic_pct": pct,
            "card": card_ids.card_for(t, topic_name(t), member),  # the kg/cards.json card, for its art
        })
    rows += outside_cards(w, sid, p, now)
    order = {"proven": 0, "practising": 1, "you_said_so": 2, "not_started": 3}
    rows.sort(key=lambda r: (order.get(r["state"], 9), not r["for_goal"], r["name"]))
    return {"topics": rows, "readiness": readiness(w, sid), "strength_note": strength.COPY["faded_note"],
            "goal_topics_untouched": sum(1 for t in g.targets if t in states and states[t].assessments_taken == 0
                                         and t not in p.self_declared_skills),
            "completed_courses": [{"code": c, "grade": round(gp, 2) if gp is not None else None,
                                   **({"simulated": True} if c in p.simulated_completed_courses else {}),
                                   **({"not_on_record": True} if c in p.courses_not_on_record else {})}
                                  for c, gp in sorted(p.completed_courses.items())]}


_OUTSIDE_PARENT: dict[str, tuple[str, str]] = {}


def _outside_parent(skill: str) -> tuple[str, str] | None:
    """An outside skill's card: its parent topic in the outside graph (id, name), read once from the KG tables."""
    if not _OUTSIDE_PARENT:
        with db.cursor() as cur:
            cur.execute("SELECT e.src, e.dst, t.name FROM kg_edges e JOIN kg_topics t ON t.id = e.dst "
                        "WHERE e.type = 'part_of' AND t.kind = 'topic' AND e.graph = e.dst_graph "
                        "AND e.src IN (SELECT id FROM kg_skills WHERE source IS DISTINCT FROM 'syllabus')")
            for r in cur.fetchall():
                _OUTSIDE_PARENT.setdefault(r["src"], (r["dst"], r["name"]))
    return _OUTSIDE_PARENT.get(skill)


def outside_cards(w: World, sid: str, p, now: float) -> list[dict]:
    """The goal's outside-the-syllabus skills as cards, one per parent topic (e.g. Customer interviews), shown like
    course topics: proven when every skill under it passed its return check, practising when some did, you_said_so
    when only claimed, not_started when this week asks for one. Only cards the student has touched or has this week."""
    ext = w.kg.ext_goal_targets.get(p.goal_id, {})
    if not ext:
        return []
    claimed, checked = pts.outside_status(sid)
    diags = pts.outside_diagnostics(sid)  # earlier diagnostic per skill; strong ones at the bar are in `checked`
    levels = w.outside_claim_levels(sid) if hasattr(w, "outside_claim_levels") else {}
    live = checked - {s for s, d in diags.items() if d["proves"]}
    wk = w.latest(sid)[1].get("week", {})
    this_week = {s["skill"] for s in pts.outside_steps(wk, sid, now)}
    cards: dict[str, dict] = {}
    for skill in ext:
        par = _outside_parent(skill)
        if par is None:
            continue
        c = cards.setdefault(par[0], {"name": par[1], "skills": [], "checked": 0, "claimed": 0, "week": False,
                                      "live": 0, "diag": [], "said": []})
        c["skills"].append(skill)
        c["checked"] += skill in checked
        c["claimed"] += skill in claimed or skill in checked
        c["week"] |= skill in this_week
        c["live"] += skill in live
        if skill in diags:
            c["diag"].append(diags[skill])
        if skill in claimed:
            c["said"].append(levels.get(skill))
    rows = []
    for cid, c in cards.items():
        n = len(c["skills"])
        if not (c["claimed"] or c["week"] or c["diag"]):
            continue
        state = ("proven" if c["checked"] == n else "practising" if c["checked"] else
                 "you_said_so" if c["claimed"] else "not_started")
        as_of = max((d["as_of"] for d in c["diag"] if d["as_of"]), default=None)
        pct = round(100 * sum(d["score"] for d in c["diag"]) / len(c["diag"])) if c["diag"] else None
        known = [x for x in c["said"] if x is not None]
        word = claim_word(max(known)) if known else None
        # claimed, and the diagnostic came in below the bar (one at the bar proves its skills, so no gap to show)
        gap = bool(c["diag"] and c["said"] and state != "proven" and not c["live"]
                   and not any(d["proves"] for d in c["diag"]))
        source = ("your checks" if c["live"] else claim_gap_label(word, as_of, pct) if gap else
                  diagnostic_label(as_of) if c["diag"] else "you said" if c["claimed"] else None)
        how = "checked outside your courses" if c["live"] or not c["diag"] else "proven by your diagnostic"
        rows.append({"topic": cid, "name": c["name"], "state": state, "for_goal": True, "goal_level": None,
                     "progress": {"checks": c["checked"], "checks_needed": n,
                                  "evidence": f"{c['checked']} of {n} skills {how}."},
                     "bar": None, "claimed_level": None, "outside": True,
                     "evidence_source": source,
                     "strength": "strong" if state == "proven" else ("medium" if c["checked"] else
                                                                     "weak" if c["diag"] or c["claimed"] else None),
                     "prior_diagnostic": pct,
                     "diagnostic_date": as_of,
                     "claim_level": word,
                     "diagnostic_pct": pct,
                     "card": card_ids.card_for_outside(c["name"], c["skills"], getattr(w, "card_outside", {}) or {})})
    return rows


def evidence(w: World, sid: str, limit: int = 30) -> list[dict]:
    from prototype.api import flags

    held = flags.held_questions(sid)
    evs = w.store.events(sid)[-limit:]
    from prototype.api import calendar_student

    anchor = calendar_student.student_anchor(w, sid)  # `day` counts from the student's start; `date` is that day on the calendar
    return [{"date": calendar_student.date_of_day(w, sid, e.timestamp_days, anchor=anchor), "held": kg_read.question_id(e.item_id) in held, "event_id": e.event_id, "topic": e.node_id, "topic_name": topic_name(e.node_id), "item_id": e.item_id,
             "score": e.raw_score, "attempts": e.attempts, "day": round(e.timestamp_days, 2)} for e in reversed(evs)]


def week_start(day: float) -> float:
    return (day // 7.0) * 7.0


def answered_this_week(w: World, sid: str) -> set[str]:
    """Item ids answered since this week began. The engine may ask the same item again in a later week."""
    start = week_start(w.clock(sid))
    ids = {e.item_id for e in w.store.events(sid) if e.timestamp_days >= start}
    return ids | {"q:" + kg_read.question_id(i) for i in ids} | {"q:" + q for q in shown_this_week(w, sid)}


def shown_this_week(w: World, sid: str) -> set[str]:
    """Question ids whose answer was revealed this week. They count as done but never as evidence."""
    with db.cursor() as cur:
        cur.execute("SELECT question_id FROM p1_shown WHERE student_id=%s AND day >= %s",
                    (sid, week_start(w.clock(sid))))
        return {r["question_id"] for r in cur.fetchall()}


def is_done(item_id: str, done: set[str]) -> bool:
    """An exercise and a quiz can wrap the same question. Answering it once counts for both, so the student never
    sees the same question twice in a block; the engine still gets one event, not two."""
    return item_id in done or "q:" + kg_read.question_id(item_id) in done


def today(w: World, sid: str, minutes: int = 30) -> dict:
    """One next step for the minutes available (HOME-01), the latest changes (HOME-02), readiness (HOME-05)."""
    if w.store.latest_plan(sid) is None:
        p = w.profile(sid)
        if p.current_semester > p.last_semester:
            return blocked_answer("PLANNING_HORIZON", "There are no semesters left in the planning horizon.")
        return blocked_answer("plan_unavailable", "A plan is not available for this student yet.")
    wk = week(w, sid)
    done = answered_this_week(w, sid)
    blocks = [b for b in wk["blocks"] if b["assessed"]]
    open_blocks = [b for b in blocks if any(not is_done(i["id"], done) for i in b["items"] if i["activity"] in ASSESSED)]
    fit = [b for b in open_blocks if b["minutes"] <= minutes] or open_blocks
    step = fit[0] if fit else None
    alts = [b for b in fit[1:3]]
    calendar_today = next((d for d in wk["calendar"]["days"] if d["on"] == wk["calendar"]["today"]), None)
    holiday = calendar_today and calendar_today["holiday"]
    holiday_off = bool(holiday and not wk["calendar"]["study_holidays"])
    if holiday_off:
        step, alts = None, []
    from prototype.api import step_evidence

    step = step_evidence.annotate(w, sid, step)  # checks_needed and last_answer, for the step line
    hist = history(w, sid)
    changes = [change_card(w, sid, h["version"]) for h in hist[:3] if not h["initial"] or len(hist) == 1]
    return {
        "student": student_card(w, sid),
        "calendar": calendar_today,
        "calendar_reminders": wk["calendar"].get("reminders", []),
        "holiday_off": holiday_off,
        "exam_week": wk["exam_week"],
        "day": round(w.clock(sid), 2),
        "minutes": minutes,
        "step": step,
        "alternatives": alts,
        "changes": [c for c in changes if c],
        "readiness": readiness(w, sid),
        "reviews_due": wk["reviews_due"],
        "week_minutes": wk["minutes"],
        "blocks_open": len(open_blocks),
        "blocks_total": len(blocks),
        "outside": wk["outside"],
        "progress": pts.compute(w, sid),  # PTS: points, streak, heatmap
        "coverage": coverage(w, sid, len(blocks), len(wk["outside"])),
    }


# PS persona (Appendix A, UPSC): humanities and social-science electives that support an optional subject. Chosen by
# department (HS) and type (IDE), never by course name; eligibility and slots are not checked here.
GOAL_ELECTIVES = {"GOAL_CIVIL_SERVICES": ("HS%", "IDE")}


def coverage(w: World, sid: str, n_blocks: int, n_outside: int) -> dict:
    """PRN-02 and the rubric's "say when it isn't possible": what this build can't plan for this student, in words,
    and what it can still offer. `covered` is false only when the week has nothing to check and nothing outside."""
    from prototype.api import goal_graphs

    p = w.profile(sid)
    g = _profile_goal(w, p)
    goal_scope = _profile_goal_scope(w, p)
    covered = bool(n_blocks or n_outside or (goal_scope["mock"] or {}).get("available"))
    out = {"covered": covered, "goal": g.name, "electives": [], "goal_scope": goal_scope}
    if goal_scope["plan_mode"] == "guidance":
        out["missing"] = f"The knowledge base has no weekly skill plan for {g.name.lower()} yet."
    elif not covered and goal_scope["plan_mode"] != "timed_mock":
        out["missing"] = "No study or outside activity fits this week with the available material."
    rule = GOAL_ELECTIVES.get(p.goal_id) if not covered else None
    if rule:
        with db.cursor() as cur:
            cur.execute("SELECT id, name, credits FROM kg_courses WHERE id LIKE %s AND course_type = %s ORDER BY id LIMIT 8",
                        rule)
            out["electives"] = [{"code": r["id"], "name": r["name"], "credits": float(r["credits"] or 0)}
                                for r in cur.fetchall()]
    return out
