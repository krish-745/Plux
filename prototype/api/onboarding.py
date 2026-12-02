"""Onboarding, Stage A (docs/product/systems.md 8.6, ONB-01..11): a new student reaches a first plan in about three
minutes, and every answer is saved with where it came from.

Steps, in order: consent, who, background, goals, sharpen, claims, check, time, voice, then finish and the reveal.
Stage B (grades and limits) is asked later from the Plan tab, through `profile_update`.

Sources (PS 2.2, "record the source of each item and weigh it"):
- you_said: the student told us (a claim, a goal, hours).
- assumed: we filled it in and the student can correct it (earlier core courses count as passed unless unticked).
- default: not asked yet; the programme's usual value (credit headroom, elective slots) until Stage B.
- tested: the onboarding check's graded answers. These are the only facts written to the evidence log.
"""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from functools import lru_cache

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field, field_validator

from experiments.prototype_1 import realdata as R
from experiments.prototype_1 import triggers
from experiments.prototype_1.schemas import StudentProfile

from prototype.api.config import get_p1_settings
from prototype.api import behaviour, db, diagnostic as D, goal_graphs, grading, kg_read, pg_graph, programmes, views
from prototype.api.engine import World, world
from prototype.api.explain import goal_name, topic_name

router = APIRouter(prefix="/api/onboarding", tags=["onboarding"])

STEPS = ("consent", "who", "background", "goals", "sharpen", "claims", "time", "voice")
CLAIM_LEVELS = ("a_little", "comfortable")
CLAIM_VALUE = {"a_little": R.CLAIM_LEVEL["intermediate"], "comfortable": R.CLAIM_LEVEL["advanced"]}
LEARN_BY = {"short_video": "Short videos", "reading": "Reading", "practice": "Practice problems"}
VOICES = {"warm": "Warm and encouraging", "brief": "Short and to the point"}
SUBJECTS_SHOWN = 10  # the claim step shows the goal's ten most relevant subjects
_lock = threading.Lock()  # one finish at a time: student ids are handed out in order


# ---------------- the catalogue, as onboarding sees it ----------------

@lru_cache(maxsize=2)
def _items_by_micro(kg_id: int) -> dict[str, list[D.Item]]:
    """Every auto-gradable question in the engine's catalogue, per topic. One item per (question, topic):
    a quiz and an exercise often wrap the same question, and it is asked once."""
    w = world()
    out: dict[str, dict[str, D.Item]] = {}
    for r in sorted(w.kg.resources.values(), key=lambda r: (r.activity != "quiz_item", r.id)):
        if r.activity == "reading" or r.micro not in w.kg.micro:
            continue
        qid = kg_read.question_id(r.id)
        k = kg_read.key_for(qid)
        if k is None or not k[0].gradable:
            continue
        key, row = k
        per = out.setdefault(r.micro, {})
        if qid in per:
            continue
        per[qid] = D.Item(item_id=r.id, question_id=qid, micro=r.micro,
                          difficulty=D.difficulty_logit(row.get("difficulty")),
                          guess=D.guess_floor(row["format"], len(row.get("options") or [])))
    return {m: list(v.values()) for m, v in out.items()}


def items_by_micro(w: World) -> dict[str, list[D.Item]]:
    return _items_by_micro(id(w.kg))


def _courses(w: World, programme: str | None):
    """The student's degree courses and shared fallback courses, where available."""
    return programmes.view(w.kg, programme or w.kg.programme).courses


def _prog(w: World, facts: dict) -> str:
    return ((facts.get("background") or {}).get("value") or {}).get("programme") or w.kg.programme


def subjects(w: World, goal_id: str | None, programme: str | None = None) -> list[dict]:
    """The goal's subjects: catalogue courses that teach the goal's topics, most relevant first, with how many
    auto-gradable questions they have. A subject can be checked if it has 3 or more questions on 2 or more topics."""
    goal = w.kg.goals.get(goal_id or "")
    if goal is None or not goal.targets:
        return []
    names = kg_read.course_names()
    ibm = items_by_micro(w)
    rows = []
    for c in _courses(w, programme).values():
        topics = [m for m, d in c.teaches.items() if d >= 0.5 and m in goal.targets]
        if not topics:
            continue
        weight = sum(goal.weights.get(m, 1.0) for m in topics)
        with_q = [m for m in topics if ibm.get(m)]
        n_q = len({i.question_id for m in with_q for i in ibm[m]})
        rows.append({
            "code": c.code,
            "name": (names.get(c.code) or {}).get("name") or c.title,
            "semester": c.semester,
            "core": c.course_type == "Core",
            "topics": len(topics),
            "weight": round(weight, 3),
            "questions": n_q,
            "checkable": n_q >= 3 and len(with_q) >= 2,
        })
    rows.sort(key=lambda r: (-r["weight"], r["code"]))
    return rows


def past_cores(w: World, semester: int, programme: str | None = None) -> list[dict]:
    """Core courses of the programme's earlier semesters: shown pre-ticked as passed (source: assumed)."""
    names = kg_read.course_names()
    out = [c for c in _courses(w, programme).values() if c.course_type == "Core" and c.semester and c.semester < semester]
    out.sort(key=lambda c: (c.semester, c.code))
    return [{"code": c.code, "name": (names.get(c.code) or {}).get("name") or c.title, "semester": c.semester,
             "credits": float(c.credits)} for c in out]


@router.get("/options")
def options(semester: int | None = None, goal_id: str | None = None, programme: str | None = None) -> dict:
    """What the onboarding screens offer. `semester` adds the earlier core courses; `goal_id` adds its subjects."""
    w = world()
    goals = [goal_graphs.plan_scope(w.kg, gid) for gid in w.kg.goals]
    mapped = [g for g in goals if g["plan_mode"] != "guidance"]
    out = {
        "programmes": [
            {"name": pg_graph.PROGRAMMES[code][0], "covered": code != "econ"}
            for code in w.kg.seed.get("programmes_loaded", (programmes.MAIN,))
        ] + [
            {"name": name, "covered": False}
            for name in (programmes.CHEMICAL, programmes.OTHER_BTECH, programmes.MTECH)
            if name == programmes.MTECH or programmes.scope(w.kg, name) == "shared_btech"
        ],
        "programmes_note": ("Economics covers the published curriculum outside the specialisation requirements. "
                            "Other B.Tech branches use the shared first year and open electives. "
                            "M.Tech starts with a goal plan."),
        "semesters": list(range(1, 9)),
        "goals": goals,
        "mapped_goals": mapped,
        "learn_by": [{"id": k, "name": v} for k, v in LEARN_BY.items()],
        "voices": [{"id": k, "name": v} for k, v in VOICES.items()],
        "limits": {"check_cap": D.STAGE_A_CAP, "subjects_checked": D.MAX_SUBJECTS, "claims_max": 6},
    }
    if semester is not None:
        if not 1 <= semester <= 8:
            raise HTTPException(422, "semester must be 1 to 8")
        out["past_cores"] = past_cores(w, semester, programme)
    if goal_id is not None:
        if goal_id not in w.kg.goals:
            raise HTTPException(404, f"unknown goal {goal_id!r}")
        out["subjects"] = subjects(w, goal_id, programme)[:SUBJECTS_SHOWN]
    return out


# ---------------- drafts ----------------

def _load(draft_id: str) -> dict:
    with db.cursor() as cur:
        cur.execute("SELECT id, student_id, facts, check_state, reveal FROM p1_onboarding WHERE id = %s", (draft_id,))
        r = cur.fetchone()
    if r is None:
        raise HTTPException(404, "no such onboarding; start again")
    return dict(r)


def _save(draft_id: str, **cols) -> None:
    sets = ", ".join(f"{k} = %s" for k in cols)
    with db.cursor() as cur:
        cur.execute(f"UPDATE p1_onboarding SET {sets} WHERE id = %s",
                    [Jsonb(v) if isinstance(v, (dict, list)) else v for v in cols.values()] + [draft_id])


def _open(draft_id: str) -> dict:
    d = _load(draft_id)
    if d["student_id"]:
        raise HTTPException(409, f"this onboarding is finished; the student is {d['student_id']}")
    return d


@router.post("")
def start() -> dict:
    draft_id = uuid.uuid4().hex
    with db.cursor() as cur:
        cur.execute("INSERT INTO p1_onboarding (id) VALUES (%s)", (draft_id,))
    return {"id": draft_id, "steps": list(STEPS)}


@router.get("/{draft_id}")
def get(draft_id: str) -> dict:
    """The draft as saved, so a refresh resumes where the student was."""
    d = _load(draft_id)
    cs = d["check_state"] or {}
    facts = d["facts"]
    w = world()
    if not d["student_id"] and "goals" in facts:
        goals = facts["goals"]
        value = goals["value"]
        facts = {**facts, "goals": {**goals, "value": {
            **value, "lead_mapped": _lead_mapped(w, value.get("lead")),
        }}}
    return {"id": d["id"], "student_id": d["student_id"], "facts": facts, "reveal": d["reveal"],
            "check": {"started": bool(cs), "done": bool(cs.get("done")), "asked": len(cs.get("asked", []))},
            "next_step": _next_step(facts, cs, w)}


def _next_step(facts: dict, cs: dict, w: World) -> str:
    for s in STEPS[:6]:  # up to claims
        if s == "sharpen" and not _needs_sharpen(facts, w):
            continue
        if s not in facts:
            return s
    if not cs.get("done"):
        return "check"
    for s in STEPS[6:]:
        if s not in facts:
            return s
    return "finish"


def _lead_mapped(w: World, lead: str | None) -> bool:
    return lead in w.kg.goals and goal_graphs.plan_scope(w.kg, lead)["plan_mode"] != "guidance"


def _needs_sharpen(facts: dict, w: World) -> bool:
    g = (facts.get("goals") or {}).get("value") or {}
    return bool(g) and not _lead_mapped(w, g.get("lead"))


class Step(BaseModel):
    step: str
    value: dict


class Consent(BaseModel):
    adult: bool
    store_answers: bool


class Who(BaseModel):
    name: str = Field(min_length=1, max_length=40)

    @field_validator("name")
    @classmethod
    def letters_only(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v or any(ch.isdigit() for ch in v) or "@" in v:
            raise ValueError("a first name or a nickname is enough (no numbers, no email)")
        return v


class Background(BaseModel):
    programme: str = Field(min_length=1, max_length=80)
    semester: int = Field(ge=1, le=8)
    not_passed: list[str] = Field(default_factory=list, max_length=40)  # earlier cores the student unticked
    # optional, v2 (P1_ONBOARDING_V=2): a grade point (0 to 10) per earlier core, and the CGPA. They set the prior.
    grades: dict[str, float] = Field(default_factory=dict, max_length=40)
    cgpa: float | None = Field(default=None, ge=0, le=10)


class Goals(BaseModel):
    lead: str  # a goal id, or "not_sure"
    others: list[str] = Field(default_factory=list, max_length=2)


class Sharpen(BaseModel):
    choice: str  # a mapped goal id, or "keep" for an unmapped lead goal


class Claims(BaseModel):
    levels: dict[str, str] = Field(default_factory=dict)  # subject code -> a_little | comfortable


class Time(BaseModel):
    hours_per_week: float = Field(ge=1, le=40)
    session_minutes: int = Field(ge=10, le=90)
    learn_by: list[str] = Field(default_factory=list, max_length=3)


class Voice(BaseModel):
    voice: str


def _value(step: str, raw: dict, facts: dict, w: World) -> tuple[dict, str]:
    """Validate one step's answer. Returns (value, source)."""
    try:
        if step == "consent":
            v = Consent(**raw)
            if not (v.adult and v.store_answers):
                raise HTTPException(422, "Funda is for students 18 and over who agree to keep their answers")
            return v.model_dump(), "you_said"
        if step == "who":
            return {"name": Who(**raw).name}, "you_said"
        if step == "background":
            v = Background(**raw)
            v.programme = " ".join(v.programme.split())
            scope = programmes.scope(w.kg, v.programme)
            if scope == "goal_only" and v.programme != programmes.MTECH:
                raise HTTPException(422, "choose an offered programme or enter a B.Tech branch")
            allowed = {c["code"] for c in past_cores(w, v.semester, v.programme)}
            bad = sorted(set(v.not_passed) - allowed)
            if bad:
                raise HTTPException(422, f"not an earlier core course: {', '.join(bad)}")
            bad = sorted(c for c, g in v.grades.items() if c not in allowed or not 0 <= g <= 10)
            if bad:
                raise HTTPException(422, f"not an earlier core course, or a grade outside 0 to 10: {', '.join(bad)}")
            return v.model_dump(), "you_said"
        if step == "goals":
            v = Goals(**raw)
            ids = set(w.kg.goals)
            if v.lead != "not_sure" and v.lead not in ids:
                raise HTTPException(422, f"unknown goal {v.lead!r}")
            others = [g for g in dict.fromkeys(v.others) if g in ids and g != v.lead]
            lead_mapped = _lead_mapped(w, v.lead)
            return {"lead": v.lead, "others": others, "lead_mapped": lead_mapped}, "you_said"
        if step == "sharpen":
            v = Sharpen(**raw)
            g = (facts.get("goals") or {}).get("value") or {}
            mapped = {gid for gid in w.kg.goals if goal_graphs.plan_scope(w.kg, gid)["plan_mode"] != "guidance"}
            if v.choice == "keep" and g.get("lead") not in (None, "not_sure"):
                return {"choice": "keep", "plan_goal": g["lead"]}, "you_said"
            if v.choice not in mapped:
                raise HTTPException(422, "pick one of the goals Funda can plan")
            return {"choice": v.choice, "plan_goal": v.choice}, "you_said"
        if step == "claims":
            v = Claims(**raw)
            offered = {s["code"] for s in subjects(w, _plan_goal(facts), _prog(w, facts))[:SUBJECTS_SHOWN]}
            levels = {c: lv for c, lv in v.levels.items() if lv in CLAIM_LEVELS}
            bad = sorted(set(levels) - offered)
            if bad:
                raise HTTPException(422, f"not one of the subjects offered: {', '.join(bad)}")
            if len(levels) > 6:
                raise HTTPException(422, "pick up to six; the rest you can show as you go")
            return {"levels": levels}, "you_said"
        if step == "time":
            v = Time(**raw)
            v.learn_by = [x for x in v.learn_by if x in LEARN_BY]
            return v.model_dump(), "you_said"
        if step == "voice":
            v = Voice(**raw)
            if v.voice not in VOICES:
                raise HTTPException(422, "pick one of the two")
            return v.model_dump(), "you_said"
    except HTTPException:
        raise
    except Exception as e:  # pydantic's message, without echoing the input
        raise HTTPException(422, str(e).split("\n")[-1][:200] if str(e) else "invalid answer") from e
    raise HTTPException(422, f"unknown step {step!r}")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _offered(step: str, value: dict, facts: dict, w: World) -> list[dict] | None:
    """The options this step put in front of the student, as [{group, options: [{id, name}]}]. None: a typed answer."""
    try:
        def opts(d: dict) -> list[dict]:
            return [{"id": k, "name": v} for k, v in d.items()]

        if step == "consent":
            return [{"group": "Agreed to", "options": [{"id": "adult", "name": "I'm 18 or over"},
                                                       {"id": "store_answers", "name": "Funda may keep my answers"}]}]
        if step == "background":
            return [{"group": "Programme", "options": [{"id": value["programme"], "name": value["programme"]}]},
                    {"group": "Semester", "options": [{"id": str(n), "name": str(n)} for n in range(1, 9)]},
                    {"group": "Earlier core courses (pre-ticked as passed)",
                     "options": [{"id": c["code"], "name": c["name"]} for c in past_cores(w, value["semester"], value["programme"])]}]
        if step == "goals":
            return [{"group": "Goals", "options": [{"id": g.id, "name": g.name} for g in w.kg.goals.values()]
                     + [{"id": "not_sure", "name": "Not sure yet"}]}]
        if step == "sharpen":
            return [{"group": "Goals Funda can plan", "options": [{"id": g.id, "name": g.name}
                                                                  for g in w.kg.goals.values() if g.targets]}]
        if step == "claims":
            return [{"group": "Subjects", "options": [{"id": s["code"], "name": s["name"]}
                                                      for s in subjects(w, _plan_goal(facts), _prog(w, facts))[:SUBJECTS_SHOWN]]},
                    {"group": "Level", "options": [{"id": "a_little", "name": "A little"},
                                                   {"id": "comfortable", "name": "Comfortable"}]}]
        if step == "time":
            return [{"group": "Learn by", "options": opts(LEARN_BY)}]
        if step == "voice":
            return [{"group": "Voice", "options": opts(VOICES)}]
    except Exception:  # noqa: BLE001 - recording what was offered must never block an answer
        return None
    return None  # who: typed


@router.patch("/{draft_id}")
def save_step(draft_id: str, body: Step) -> dict:
    d = _open(draft_id)
    w = world()
    facts = dict(d["facts"] or {})
    previous_programme = _prog(w, facts)
    value, source = _value(body.step, body.value, facts, w)
    # p1.1 C1 (V2): keep what was offered and when, so the console can show the answer as chosen
    facts[body.step] = {"value": value, "source": source, "offered": _offered(body.step, value, facts, w), "at": _now()}
    cs = d["check_state"] or {}
    # an earlier answer changed what the check asks: start the check again
    if body.step in ("background", "goals", "sharpen", "claims") and cs:
        cs = {}
    if body.step == "goals":
        facts.pop("sharpen", None)
        facts.pop("claims", None)
    if body.step == "background":
        if previous_programme != value["programme"]:
            old_claims = facts.get("claims")
            if old_claims and _claims(w, facts) != old_claims["value"]["levels"]:
                facts.pop("claims")
        facts["passed"] = {"value": sorted({c["code"] for c in past_cores(w, value["semester"], value["programme"])}
                                           - set(value["not_passed"])), "source": "assumed"}
    _save(draft_id, facts=facts, check_state=cs)
    return {"saved": body.step, "next_step": _next_step(facts, cs, w)}


def _plan_goal(facts: dict) -> str | None:
    """The goal the plan is built for: the lead goal, or what the sharpen step settled."""
    sh = (facts.get("sharpen") or {}).get("value") or {}
    if sh.get("plan_goal"):
        return sh["plan_goal"]
    g = (facts.get("goals") or {}).get("value") or {}
    lead = g.get("lead")
    return None if lead in (None, "not_sure") else lead


def _claims(w: World, facts: dict) -> dict:
    levels = ((facts.get("claims") or {}).get("value") or {}).get("levels", {})
    if not levels:
        return {}
    courses = _courses(w, _prog(w, facts))
    return {code: level for code, level in levels.items() if code in courses}


# ---------------- the check ----------------

def _subjects_to_check(w: World, facts: dict) -> list[D.Subject]:
    """Up to four subjects, claimed ones first, then passed courses, each by relevance to the goal.
    A passed course is checked too: completing a course is not the same as being able to do it (PS 2.4)."""
    goal = _plan_goal(facts)
    rows = [r for r in subjects(w, goal, _prog(w, facts)) if r["checkable"]]
    claims = ((facts.get("claims") or {}).get("value") or {}).get("levels", {})
    passed = set(((facts.get("passed") or {}).get("value")) or [])
    first = [r for r in rows if r["code"] in claims and r["code"] not in passed]
    then = [r for r in rows if r["code"] in passed]
    goal_targets = w.kg.goals[goal].targets if goal else {}
    ibm = items_by_micro(w)
    v2 = _version() == 2
    out = []
    for r in (first + then)[: D.MAX_SUBJECTS]:
        c = w.kg.courses[r["code"]]
        topics = sorted(m for m, d in c.teaches.items() if d >= 0.5 and m in goal_targets)
        basis = "passed" if r["code"] in passed else claims.get(r["code"], "none")
        sub = D.Subject(code=r["code"], name=r["name"], basis=basis, items=[i for m in topics for i in ibm.get(m, [])])
        if v2:
            sub.prior_mu = _grade_prior_mu(w, facts, r["code"])
            sub.chain = _chain(w, topics)
        out.append(sub)
    return out


def _version() -> int:
    return get_p1_settings().onboarding_v


def _grade_prior_mu(w: World, facts: dict, code: str) -> float | None:
    """v2: where we start comes from grades, not claims. A passed course's own grade counts fully; any other subject
    starts from the student's general level (the mean of their grades, else the CGPA), at half the weight. The blend
    with the cohort mean is the engine's own (kt_engine.init_skill). No grades and no CGPA: None (the v1 table)."""
    bg = (facts.get("background") or {}).get("value") or {}
    grades = {c: g for c, g in (bg.get("grades") or {}).items() if c in set((facts.get("passed") or {}).get("value") or [])}
    cohort = w.store.calib.cohort_mean
    if code in grades:
        return D.grade_prior_mu(0.5 * grades[code] / 10.0 + 0.5 * cohort)
    general = (sum(grades.values()) / len(grades)) if grades else bg.get("cgpa")
    if general is None:
        return None
    return D.grade_prior_mu(0.25 * general / 10.0 + 0.75 * cohort)


def _chain(w: World, topics: list[str]) -> dict[str, tuple[frozenset, frozenset]]:
    """For each of a subject's goal topics: the subject's topics below it and above it, from the graph's prerequisites."""
    tset = set(topics)
    return {m: (frozenset(set(w.kg.prereqs(m)) & tset), frozenset(w.kg.descendants(m) & tset)) for m in topics}


def _state(w: World, facts: dict, cs: dict) -> tuple[list[D.Subject], dict]:
    subs = _subjects_to_check(w, facts)
    if not cs:
        cs = {"subjects": [s.code for s in subs], "asked": [], "current": None, "done": False}
    by_code = {s.code: s for s in subs}
    subs = [by_code[c] for c in cs["subjects"] if c in by_code]
    return subs, cs


def _answers_for(subject: D.Subject, cs: dict) -> list[tuple[D.Item, bool, bool]]:
    idx = {i.item_id: i for i in subject.items}
    return [(idx[a["item_id"]], a["correct"], a["dont_know"]) for a in cs["asked"]
            if a["subject"] == subject.code and a["item_id"] in idx]


def _advance(subs: list[D.Subject], cs: dict, seed: str) -> tuple[D.Subject | None, D.Item | None]:
    """The next (subject, question), or (None, None) when the check is over."""
    total = len(cs["asked"])
    for s in subs:
        ans = _answers_for(s, cs)
        if not ans and D.STAGE_A_CAP - total < D.PER_SUBJECT_MIN:
            continue  # not enough budget left to say anything about a new subject
        if D.subject_done(s, ans) is None and total < D.STAGE_A_CAP:
            return s, D.next_item(s, ans, seed)
    return None, None


def _progress(subs: list[D.Subject], cs: dict) -> dict:
    return {"asked": len(cs["asked"]), "cap": D.STAGE_A_CAP,
            "subjects": [{"code": s.code, "name": s.name, "asked": len(_answers_for(s, cs)),
                          "done": D.subject_done(s, _answers_for(s, cs)) is not None} for s in subs]}


@router.post("/{draft_id}/check/next")
def check_next(draft_id: str) -> dict:
    d = _open(draft_id)
    facts = d["facts"] or {}
    if "claims" not in facts:
        raise HTTPException(409, "answer the earlier steps first")
    w = world()
    subs, cs = _state(w, facts, d["check_state"] or {})
    if cs.get("done"):
        return {"done": True, "progress": _progress(subs, cs), "summary": summary(subs, cs)}
    s, item = _advance(subs, cs, draft_id)
    if item is None:
        cs["done"], cs["current"] = True, None
        _save(draft_id, check_state=cs)
        return {"done": True, "progress": _progress(subs, cs), "summary": summary(subs, cs)}
    cs["current"] = {"item_id": item.item_id, "subject": s.code}
    _save(draft_id, check_state=cs)
    pub = kg_read.item_public(item.item_id) or {}
    return {"done": False, "subject": {"code": s.code, "name": s.name}, "progress": _progress(subs, cs),
            "question": {k: pub.get(k) for k in ("item_id", "format", "text", "stem", "options", "sources")}}  # R4 hook (A3)


class CheckAnswer(BaseModel):
    item_id: str
    response: int | list[int] | str | None = None
    dont_know: bool = False
    seconds: float = Field(0, ge=0, le=3600)


@router.post("/{draft_id}/check/answer")
def check_answer(draft_id: str, body: CheckAnswer) -> dict:
    d = _open(draft_id)
    cs = d["check_state"] or {}
    cur = cs.get("current")
    if not cur or cur["item_id"] != body.item_id:
        raise HTTPException(409, "that isn't the question being asked; ask for the next one")
    k = kg_read.key_for(kg_read.question_id(body.item_id))
    if k is None or not k[0].gradable:  # can't happen: only gradable questions are asked
        raise HTTPException(500, "this question can't be graded")
    if not body.dont_know and body.response in (None, "", []):
        raise HTTPException(422, "pick an answer, or press Don't know")
    correct = False if body.dont_know else bool(grading.grade(k[0], body.response))
    w = world()
    micro = w.kg.resources[body.item_id].micro
    pub = kg_read.item_public(body.item_id) or {}
    cs["asked"].append({"item_id": body.item_id, "subject": cur["subject"], "micro": micro, "correct": correct,
                        "dont_know": body.dont_know, "minutes": round(body.seconds / 60.0, 2),
                        # p1.1 C1 (V2): what was shown and what she picked (a typed answer is data, never run)
                        "text": (pub.get("text") or "")[:300], "options": pub.get("options"),
                        "response": body.response if isinstance(body.response, (int, list)) else (str(body.response)[:300] if body.response is not None else None),
                        "seconds": body.seconds, "at": _now()})
    cs["current"] = None
    _save(draft_id, check_state=cs)
    behaviour.record(draft_id, "answer_given", None, item=body.item_id, correct=correct, seconds=body.seconds, attempts=1, hints=0, dont_know=body.dont_know, onboarding=True)  # p1.1 C2
    reveal = kg_read.item_reveal(body.item_id)
    return {"correct": correct, "dont_know": body.dont_know, "answer": reveal.get("answer"),
            "sources": reveal.get("sources", [])}  # R4 hook (A3)


@router.post("/{draft_id}/check/skip")
def check_skip(draft_id: str) -> dict:
    """The student would rather not be checked now. Claims stay "you said", nothing is recorded as tested."""
    d = _open(draft_id)
    w = world()
    subs, cs = _state(w, d["facts"] or {}, d["check_state"] or {})
    cs["done"], cs["current"], cs["skipped"] = True, None, True
    _save(draft_id, check_state=cs)
    return {"done": True, "summary": summary(subs, cs)}


def summary(subs: list[D.Subject], cs: dict) -> list[dict]:
    """Per checked subject: what was asked, what was right, the estimate, and plain words."""
    out = []
    for s in subs:
        ans = _answers_for(s, cs)
        if not ans:
            continue
        chance = D.solve_chance(D.posterior(s.basis, ans, s.prior_mu))
        missed = [topic_name(i.micro) for i, c, _ in ans if not c]
        right = sum(1 for _, c, _ in ans if c)
        out.append({"code": s.code, "name": s.name, "basis": s.basis, "asked": len(ans), "right": right,
                    "chance": round(chance, 3), "level": D.level(chance),
                    "words": D.words(s.name, right, len(ans), list(dict.fromkeys(missed)))})
    return out


# ---------------- finish ----------------

def build_profile(w: World, facts: dict, cs: dict, student_id: str,
                  version: int | None = None) -> tuple[dict, list[dict]]:
    """The StudentProfile and the graded answers to write as evidence. `version` is for the eval; the app reads the setting."""
    v2 = (version or _version()) == 2
    bg = facts["background"]["value"]
    goal = _plan_goal(facts)
    if goal is None:
        raise HTTPException(409, "the goal isn't settled yet: answer the sharpen step")
    tm = facts["time"]["value"]
    passed = facts.get("passed", {}).get("value") or []
    claims = _claims(w, facts)
    subs, cs = _state(w, facts, cs)
    sm = {r["code"]: r for r in summary(subs, cs)}
    bg_grades = (bg.get("grades") or {}) if v2 else {}
    goal_targets = w.kg.goals[goal].targets
    declared: dict[str, float] = {}
    for code, lv in claims.items():
        if code in passed:
            continue  # a passed course's grade sets the starting belief; a claim on top would be ignored anyway
        c = w.kg.courses[code]
        level = D.claim_after_check(sm[code]["chance"]) if code in sm else CLAIM_VALUE[lv]
        for m, dep in c.teaches.items():
            if dep >= 0.5 and m in goal_targets:
                declared[m] = max(declared.get(m, 0.0), level)
    if v2:  # one answer informs both ends of a chain: below a right answer is likely known, above a wrong one unknown
        for sub in subs:
            if sub.chain is None or sub.code in passed:
                continue
            for item, ok, _ in _answers_for(sub, cs):
                below, above = sub.chain.get(item.micro, (frozenset(), frozenset()))
                for m in below if ok else above:
                    if m in goal_targets:
                        declared[m] = max(declared.get(m, 0.0), 0.7) if ok else min(declared.get(m, 1.0), 0.25)
    sem = int(bg["semester"])
    profile = StudentProfile(
        student_id=student_id,
        programme=bg.get("programme") or w.kg.programme,
        year=(sem + 1) // 2,
        cgpa=float(bg["cgpa"]) if v2 and bg.get("cgpa") is not None else 0.0,
        cgpa_known=bool(v2 and bg.get("cgpa") is not None),  # v1: asked in Stage B
        goal_id=goal,
        completed_courses={c: (round(bg_grades[c] / 10.0, 3) if c in bg_grades else R.UNKNOWN_GRADE)
                           for c in passed if c in w.kg.courses},
        self_declared_skills=declared,
        weekly_hours_available=float(tm["hours_per_week"]),
        preferred_modalities=[x for x in tm.get("learn_by", []) if x in ("short_video", "reading")] or ["short_video"],
        current_semester=sem,
        last_semester=8,
    ).model_dump(mode="json")
    answers = []
    for a in cs.get("asked", []):
        r = w.kg.resources.get(a["item_id"])
        answers.append({**a, "expected_minutes": float(r.minutes) if r else 5.0})
    return profile, answers


def _next_id() -> str:
    with db.cursor() as cur:
        cur.execute("SELECT max(substring(student_id from 2)::int) AS n FROM p1_onboarding WHERE student_id LIKE 'U%'")
        n = (cur.fetchone()["n"] or 0) + 1
    return f"U{n:04d}"


@router.post("/{draft_id}/finish")
def finish(draft_id: str) -> dict:
    with _lock:
        d = _open(draft_id)
        facts = d["facts"] or {}
        w = world()
        missing = [s for s in STEPS if s not in facts and not (s == "sharpen" and not _needs_sharpen(facts, w))]
        if missing:
            raise HTTPException(409, f"still to answer: {', '.join(missing)}")
        cs = d["check_state"] or {}
        subs, cs = _state(w, facts, cs)
        if subs and not cs.get("done"):
            raise HTTPException(409, "finish the quick check first, or skip it")
        sid = _next_id()
        profile, answers = build_profile(w, facts, cs, sid)
        w.add_student(profile, answers)
        rv = reveal(w, sid, facts, subs, cs)
        with db.cursor() as cur:
            cur.execute("UPDATE p1_onboarding SET student_id=%s, check_state=%s, reveal=%s, finished_at=now() "
                        "WHERE id=%s", (sid, Jsonb(cs), Jsonb(rv), draft_id))
        return {"student_id": sid, "reveal": rv}


def reveal(w: World, sid: str, facts: dict, subs: list[D.Subject], cs: dict) -> dict:
    """The reveal screen (ONB-10): where the student starts, by kind of evidence, and the first plan in brief."""
    goal = _plan_goal(facts)
    g = (facts.get("goals") or {}).get("value") or {}
    checked = summary(subs, cs)
    checked_codes = {c["code"] for c in checked}
    claims = _claims(w, facts)
    names = {r["code"]: r["name"] for r in subjects(w, goal, _prog(w, facts))}
    said = [{"code": c, "name": names.get(c, c), "level": lv} for c, lv in claims.items() if c not in checked_codes]
    sem = views.semester(w, sid)
    now = next((s for s in sem["semesters"] if s["current"]), None)
    td = views.today(w, sid, int(facts["time"]["value"]["session_minutes"]))
    step = td.get("step")
    return {
        "student_id": sid,
        "name": facts["who"]["value"]["name"],
        "goal": goal_name(goal),
        "goal_id": goal,
        "wanted_goal": goal_name(g["lead"]) if g.get("lead") not in (None, "not_sure") and g["lead"] != goal else None,
        "other_goals": [goal_name(x) for x in g.get("others", [])],
        "checked": checked,
        "skipped_check": bool(cs.get("skipped")),
        "said": said,
        "assumed_passed": len(facts.get("passed", {}).get("value") or []),
        "not_passed": facts["background"]["value"].get("not_passed", []),
        "plan": {
            "version": sem["version"],
            "semesters": len(sem["semesters"]),
            "this_semester": [{"code": c["code"], "name": c["name"]} for c in (now["courses"] if now else [])],
            "first_step": {"topic": step["topic_name"], "minutes": step["minutes"]} if step else None,
            "week_minutes": td.get("week_minutes"),
        },
        "later": ["Add your grades for the courses you've done (2 minutes). Grades sharpen the plan.",
                  "Tell us your credit cap and any courses you don't want together."],
    }


# ---------------- Stage B: grades and limits, asked later ----------------

class ProfileUpdate(BaseModel):
    grades: dict[str, float] = Field(default_factory=dict)  # course code -> grade point, 0 to 10
    credit_headroom: int | None = Field(None, ge=0, le=40)
    not_together: list[tuple[str, str]] = Field(default_factory=list, max_length=10)
    cgpa: float | None = Field(None, ge=0, le=10)
    hours_per_week: float | None = Field(None, ge=1, le=40)


def profile_update(w: World, sid: str, body: ProfileUpdate) -> dict:
    """Stage B (ONB-12..14): grades for passed courses, the credit cap, courses not to take together, the CGPA.
    The starting beliefs are rebuilt from the new grades (replay), then the plan is rebuilt, as a student change."""
    with w.lock:
        w._at(sid)
        p = w.profile(sid)
        bad = sorted(c for c in body.grades if c not in p.completed_courses)
        if bad:
            raise HTTPException(422, f"grades only for courses you've passed: {', '.join(bad)}")
        for c, gp in body.grades.items():
            if not 0 <= gp <= 10:
                raise HTTPException(422, "a grade point is 0 to 10")
            if gp < R.O.PASS_GRADE_POINT:
                p.completed_courses.pop(c)  # an F is not a completed course (ordinance 13.2)
            else:
                p.completed_courses[c] = round(gp / 10.0, 3)
        for a, b in body.not_together:
            if a not in w.kg.courses or b not in w.kg.courses:
                raise HTTPException(422, f"unknown course in {a} / {b}")
        if body.not_together:
            p.mutex_course_pairs = sorted({tuple(sorted(x)) for x in [*p.mutex_course_pairs, *body.not_together]})
        if body.credit_headroom is not None:
            p.next_sem_credit_headroom = body.credit_headroom
        if body.cgpa is not None:
            p.cgpa, p.cgpa_known = body.cgpa, True
        if body.hours_per_week is not None:
            p.weekly_hours_available = body.hours_per_week
        w.store.update_profile(p)
        w.store.replay(sid)
        out = w.buddy._replan_macro(sid, triggers.T5, "you added your grades and limits")
        return {**out, "delta": out["delta"].model_dump() if hasattr(out.get("delta"), "model_dump") else out.get("delta")}
