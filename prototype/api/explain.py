"""Explain a plan change in words, after the plan is already saved and shown (NFR-01).

The checks are tech-2's, unchanged (narrate.facts, narrate.check, narrate.required, narrate.template): the model
gets the delta's facts only (never the options, coverage or standing, which code writes), any course code, topic id
or number not in the facts sends the template instead, and the code-written parts are appended. What we add:
- a student-facing system prompt (second person, plain words, short);
- after the check passes, ids are swapped for names a person reads ("Kruskal's algorithm", "Software engineer").
  The swap runs on checked text, so it can't add a claim.
The result is cached per student and version, so a version always shows the same words (NFR-05).
"""

from __future__ import annotations

import json
import re

from experiments.prototype_1_3 import narrate as N
from experiments.prototype_1_3.schemas import PlanDelta

from prototype.api import db, kg_read, reasons
from prototype.api.reasons import BLOCK_WHY
from prototype.api.engine import world
from prototype.api.llm import get_llm, note_off

PROMPT_VERSION = "explain-v2"
SYSTEM = (
    "You explain to a university student, in plain friendly words, how their study plan just changed. "
    "Write to the student as 'you'. Use only the facts in the JSON. At most 3 short sentences: what changed, why "
    "(the evidence behind it), and what it costs or buys. Name a course by its code and a topic by its id, exactly "
    "as given in the JSON, wrapped in backticks; never invent a course, topic, number or rule. Don't name trigger "
    "codes or internal field names (no 'mean', 'p', 'lcb', 'alpha'); say 'your recent answers' instead. "
    "Don't describe options, coverage or the student's CPI standing: those are added separately. "
    "Copy any number exactly as it appears in the JSON; never add, total, average or round numbers. "
    "For why it changed, use the meaning in 'why_in_words' (for example, a goal the student chose is not a "
    "result of their answers)."
)

# the words for each engine trigger live in reasons.py (S1); kept here under the old name for humanize and the prompt
TRIGGER_WORDS = {code: v[1] for code, v in reasons.TRIGGERS.items()}


def _delta(sid: str, version: int) -> PlanDelta | None:
    for h in world().store.plan_history(sid):
        if h["version"] == version and h["delta"]:
            return PlanDelta.model_validate(h["delta"])
    return None


def cached(sid: str, version: int) -> dict | None:
    with db.cursor() as cur:
        cur.execute("SELECT text, source, detail FROM p1_explanations WHERE student_id=%s AND version=%s",
                    (sid, version))
        r = cur.fetchone()
    return dict(r) if r else None


def topic_name(tid: str) -> str:
    m = world().kg.micro.get(tid)
    if m and m.get("name"):
        return m["name"]
    return kg_read.skill_name(tid)


def goal_name(gid: str) -> str:
    g = world().kg.goals.get(gid)
    return g.name if g else gid


_REASON_TAG = re.compile(r" \((?:COURSE_PATH|GOAL_PATH|GOAL_GAP|REMEDIATION|BRIDGE_VERIFY|REVIEW|OPTION_A|REMEDIATE:[a-z0-9_]+)\)")


def _pct(x: str) -> str:
    return f"{round(float(x) * 100)}%"


def humanize(text: str) -> str:
    """Swap ids for names on already-checked text."""
    kg = world().kg
    text = _REASON_TAG.sub("", text)  # the planner's reason tags; the week view says them in words
    # the engine's belief line ("estimate 0.72 -> 0.46 (90% range 0.28-0.64), mastery probability 0.15") in plain
    # words; how sure we are stays (design: every estimate says how sure it is), the engine terms go
    text = re.sub(r"estimate (\d\.\d+) -> (\d\.\d+) \(90% range (\d\.\d+)-(\d\.\d+)\)(?:, mastery probability \d\.\d+)?",
                  lambda m: (f"how well you know it moved from about {_pct(m.group(1))} to {_pct(m.group(2))} "
                             f"(likely between {_pct(m.group(3))} and {_pct(m.group(4))})"), text)
    text = re.sub(r",? ?mastery probability \d\.\d+", "", text)
    for code, (words, _) in BLOCK_WHY.items():  # a bare reason code ("Resized: X (BRIDGE_VERIFY)" or alone)
        text = re.sub(rf"\b{code}\b", words, text)
    text = re.sub(r"\bREMEDIATE:([a-z0-9_]+)", lambda m: "a step back to make this easier", text)
    text = re.sub(r"\b1 new results\b", "1 new answer", text)  # the orchestrator's count, in words
    text = re.sub(r"\b(\d+) new results\b", r"\1 new answers", text)
    text = text.replace("goal needs a level the evidence makes unlikely",
                        "your goal needs more than your answers show so far")
    text = re.sub(r"\bPlan v(\d+) -> v(\d+)", r"Your plan went from version \1 to \2", text)
    text = re.sub(r"\bPROGRAMME_CORE_([A-Z]{2,3}\d{2,3})\b", r"compulsory course \1", text)
    text = re.sub(r"\bPROGRAMME_SLOT_([A-Z0-9-]+)", r"the programme's \1 slot", text)
    for code in sorted(TRIGGER_WORDS, key=len, reverse=True):
        text = text.replace(code, TRIGGER_WORDS[code])
    text = re.sub(r"\bGOAL_[A-Z_]+\b", lambda m: goal_name(m.group(0)), text)

    def topic(m: re.Match) -> str:
        t = m.group(1) or m.group(2)
        if t in kg.micro or t in kg.ext_skills:
            return topic_name(t)
        return t.replace("_", " ") if m.group(1) else m.group(0)

    text = re.sub(r"`([^`]+)`|\b([a-z][a-z0-9]*(?:_[a-z0-9]+)+)\b", topic, text)
    names = kg_read.course_names()

    def course(m: re.Match) -> str:
        c = m.group(0)
        n = (names.get(c) or {}).get("name") or (kg.courses[c].title if c in kg.courses else None)
        after = m.string[m.end():m.end() + len(n) + 3].lstrip(" :-–=").lower() if n else ""
        if n and after.startswith(n.lower()):  # 6.4: "CSX21 Machine Learning" already names it; don't say it twice
            return c
        return f"{c} ({n})" if n else c

    return re.sub(r"\b[A-Z]{2,3}\d{2,3}\b(?! \()", course, text)


def _narrate(d: PlanDelta) -> dict:
    llm = get_llm()
    if llm is None:
        note_off("explain")
        return {"text": N.template(d), "source": "template"}
    f = N.facts(d)
    for_model = {k: v for k, v in f.items() if k not in N.CODE_ONLY}
    for_model["why_in_words"] = TRIGGER_WORDS.get(getattr(d, "trigger_code", ""), "")
    try:
        text = llm.text("explain", system=SYSTEM, user=json.dumps(for_model, sort_keys=True))
    except Exception as e:  # noqa: BLE001 - timeout, rate limit, provider down: the plan is already saved
        llm.note_fallback("explain", type(e).__name__)
        return {"text": N.template(d), "source": "template", "llm_error": type(e).__name__}
    bad = N.check(text, f)
    if bad or not text.strip():
        llm.note_fallback("explain", "rejected" if bad else "empty")
        return {"text": N.template(d), "source": "template", "rejected": bad, "llm_text": text}
    return {"text": " ".join(x for x in (text.strip(), N.required(d)) if x), "source": "llm"}


def explain(sid: str, version: int) -> dict:
    hit = cached(sid, version)
    if hit:
        return {**hit, "cached": True}
    d = _delta(sid, version)
    if d is None:
        return {"text": "", "source": "none"}
    out = _narrate(d)
    shown = humanize(out["text"])
    detail = {k: out[k] for k in ("rejected", "llm_error", "llm_text") if k in out} | {"prompt": PROMPT_VERSION}
    with db.cursor() as cur:
        cur.execute(
            "INSERT INTO p1_explanations (student_id, version, text, source, detail) VALUES (%s,%s,%s,%s,%s) "
            "ON CONFLICT DO NOTHING",
            (sid, version, shown, out["source"], json.dumps(detail)),
        )
    return {"text": shown, "source": out["source"], "detail": detail, "cached": False}


def template_for(sid: str, version: int) -> str:
    d = _delta(sid, version)
    return humanize(N.template(d)) if d else ""
