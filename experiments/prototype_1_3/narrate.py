"""Module 10, last stage: explain a PlanDelta in words.

The template is the default and always works. An LLM (the existing app/llm client, so LiteLLM and
env-only config) is used only when one is passed in. Its text is checked: every course code and
topic id it names must be in the facts, or the template is used instead.

Two parts are always written in code, also when an LLM narrates the rest, because a judge must be
able to rely on them: the coverage boundary and the T4 options with their evidence.
"""

from __future__ import annotations

import json
import re

from experiments.prototype_1_3.coverage import statement as coverage_statement
from experiments.prototype_1_3.ordinance import standing_sentence
from experiments.prototype_1_3.schemas import PlanDelta

SYSTEM = (
    "You explain a student's study-plan change. Use only the facts in the JSON. Name courses by code "
    "and topics by id exactly as given. Say what changed, why, and any trade-off, in at most 5 sentences. "
    "Never invent a course, topic, number or rule. Do not describe coverage, options or the student's CPI standing or deferred study: those are added separately."
)
CODE = re.compile(r"\b[A-Z]{2,3}\d{2,3}\b")  # CSX06, HSX03, IKX01 on real data; the mock seed's CS101
MICRO = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")  # a topic id with an underscore: a_star_search, micro_x
NUMBER = re.compile(r"(?<![A-Za-z_\d.])\d+(?:\.\d+)?%?")
CODE_ONLY = ("options", "coverage", "standing", "deferred_study")  # never left to the model
LEVEL_WORDS = {"unreviewed": "not reviewed"}


def facts(delta: PlanDelta) -> dict:
    return json.loads(delta.model_dump_json())


def option_sentences(topic: str, o: dict) -> str:
    """One T4 offer: the gap with its evidence, then the two options. Tolerates an offer without details."""
    out = []
    a = o["A_close_gap"]
    unavailable = a.get("unavailable_reason")
    if unavailable:
        out.append(f"Option A for {topic} has no check or lesson material available.")
    elif "required" in o:
        lo, hi = o["ci_90"]
        out.append(
            f"Your goal {o['goal']} needs {topic} at {o['required']:.2f}. After {o['n']} assessed results your "
            f"estimate is {o['mean']:.2f} (90% range {lo:.2f}-{hi:.2f}); on this evidence the chance of reaching "
            f"{o['required']:.2f} is {o['p_reach']:.0%}."
        )
    else:
        out.append(f"Your results on {topic} are well below what your goal needs.")
    if not unavailable:
        line = f"Option A, close the gap: work through {', '.join(a['path'])}"
        if "path_minutes" in a:
            line += f" (about {a['path_minutes']} minutes of material)"
        line += f" and aim for {a['target_level']:.2f}"
        if "est_strong_results" in a:
            if a["est_strong_results"] is None:
                line += f"; even many results at {a['assumed_score']:.0%} would not get there on the current model"
            else:
                line += f"; at {a['assumed_score']:.0%} per result that is about {a['est_strong_results']} strong results"
        if a.get("before_courses"):
            line += f", before {', '.join(a['before_courses'])}"
        out.append(line + ".")
    b = o.get("B_pivot")
    if not b or not b.get("goal"):
        out.append("There is no other goal in the catalogue to offer as option B.")
    else:
        line = f"Option B, change goal to {b['goal']}: "
        line += f"it also needs {topic}, so the gap stays" if b["still_needs_topic"] else f"it does not need {topic}"
        if "fit" in b:
            f, cf = b["fit"], b["current_fit"]
            line += (
                f"; its evidence fit is {f['fit']:.2f} against {cf['fit']:.2f} for your goal now, with assessed "
                f"results on {f['assessed']} of its {f['topics']} topics"
            )
            line += f"; it would add {', '.join(b['courses_added']) or 'no courses'}"
            line += f" and drop {', '.join(b['courses_removed']) or 'none'}"
            line += f"; its coverage is {LEVEL_WORDS.get(b['coverage_level'], b['coverage_level'])}"
        out.append(line + ".")
    out.append("Nothing changes until you choose.")
    return " ".join(out)


def core(delta: PlanDelta) -> str:
    """What changed and why: the part an LLM may reword."""
    lines = [f"Plan v{delta.version_from} -> v{delta.version_to} ({delta.trigger_code}): {delta.trigger_reason}."]
    for k, ch in sorted(delta.kt_changes.items()):
        lo, hi = ch["ci_90"]
        lines.append(
            f"{k}: estimate {ch['prev_mean']:.2f} -> {ch['new_mean']:.2f} "
            f"(90% range {lo:.2f}-{hi:.2f}), mastery probability {ch['new_p']:.2f}."
        )
    if delta.unverified:
        lines.append(
            "Marked completed but not yet proven: " + ", ".join(delta.unverified) + ". A short check is scheduled."
        )
    if delta.inserted_micro_bundles:
        lines.append(
            "Added this week: " + ", ".join(f"{b['micro']} ({b['reason']})" for b in delta.inserted_micro_bundles) + "."
        )
    if delta.updated_micro_bundles:
        lines.append(
            "Resized: "
            + ", ".join(
                f"{b['micro']} ({b['reason']}, {b['minutes_from']} -> {b['minutes_to']} minutes"
                + (
                    f", {b['checks_left']} check{'s' if b['checks_left'] != 1 else ''} left)"
                    if "checks_left" in b
                    else ")"
                )
                for b in delta.updated_micro_bundles
            )
            + "."
        )
    deferred = {study.micro for study in delta.deferred_study}
    pruned = [bundle for bundle in delta.pruned_micro_bundles if bundle.split(" (", 1)[0] not in deferred]
    if pruned:
        lines.append("Removed or moved later: " + ", ".join(pruned) + ".")
    if delta.held:
        lines.append(
            "Waiting until a check is passed: "
            + "; ".join(f"{h['micro']} (on {', '.join(h['waiting_on'])})" for h in delta.held)
            + "."
        )
    if delta.released:
        lines.append("Now open: " + ", ".join(delta.released) + ".")
    if delta.added_courses or delta.removed_courses:
        lines.append(
            f"Courses added: {', '.join(delta.added_courses) or 'none'}; "
            f"removed: {', '.join(delta.removed_courses) or 'none'}."
        )
    if delta.moved_courses:
        lines.append(
            "Moved: "
            + ", ".join(f"{m['course']} (semester {m['from']} -> {m['to']})" for m in delta.moved_courses)
            + "."
        )
    if delta.mus_conflicts:
        lines.append(
            "Your request can't be met because these rules conflict: "
            + ", ".join(delta.mus_conflicts)
            + ". This is the closest valid plan."
        )
    decided = {k.split(":", 1)[1] for k in delta.decisions}
    for k, choice in sorted(delta.decisions.items()):
        goal_id, topic = k.split(":", 1)
        lines.append(
            {
                "A": f"Decision recorded: option A (close the gap) for {topic}. "
                "Its dependents wait until that is done.",
                "A_DONE": f"The gap on {topic} is closed: option A is complete.",
                "A_REOPENED": f"The choice for {topic} is open again.",
                "B": f"Decision recorded: option B (change goal) for {topic}, leaving {goal_id}.",
            }.get(choice, f"Decision recorded for {topic}: {choice}.")
        )
    lapsed = [k for k in delta.options_withdrawn if k not in decided]
    if lapsed:
        lines.append(
            "No longer on offer, because the evidence or the goal changed: the options for " + ", ".join(lapsed) + "."
        )
    shown = (
        delta.unverified
        or delta.inserted_micro_bundles
        or delta.updated_micro_bundles
        or delta.pruned_micro_bundles
        or delta.held
        or delta.released
        or delta.added_courses
        or delta.removed_courses
        or delta.options
        or delta.options_withdrawn
        or delta.decisions
        or delta.coverage
        or delta.standing
    )
    if delta.other_changes and not shown:
        lines.append("Updated: " + ", ".join(delta.other_changes) + ".")
    return " ".join(lines)


def required(delta: PlanDelta) -> str:
    """The parts always written in code: T4 options and the coverage boundary."""
    parts = [option_sentences(k, o) for k, o in sorted(delta.options.items())]
    if delta.coverage:
        parts.append(coverage_statement(delta.coverage))
    if delta.standing:
        parts.append(standing_sentence(delta.standing))
    if delta.deferred_study:
        items = [f"{study.micro} ({study.minutes:g} min)" for study in delta.deferred_study]
        parts.append("Study deferred from this week includes " + ", ".join(items) + ".")
    return " ".join(x for x in parts if x)


def template(delta: PlanDelta) -> str:
    return " ".join(x for x in (core(delta), required(delta)) if x)


def _fact_numbers(f: dict) -> set[str]:
    """Every number in the facts, written the ways an explanation may write it: 0.8123 as 0.81, 0.8 and 81%."""
    out: set[str] = set()

    def walk(x) -> None:
        if isinstance(x, bool):
            return
        if isinstance(x, (int, float)):
            out.update({str(x), f"{x:g}", f"{x:.1f}", f"{x:.2f}", f"{x:.0f}"})
            out.add(f"{x:.3f}")
            out.add(f"{x:.4f}")
            if isinstance(x, float) and abs(x) <= 1.0:
                out.update({f"{x:.0%}", f"{x * 100:.0f}%", f"{x * 100:.1f}%", f"{x * 100:.2f}%", f"{x * 100:.1f}", f"{x * 100:.2f}"})
        elif isinstance(x, str):
            out.update(re.findall(r"\d+(?:\.\d+)?", x))  # also inside keys such as ci_90
        elif isinstance(x, dict):
            for k, v in x.items():
                walk(k)
                walk(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                walk(v)

    walk(f)
    return out


def check(text: str, f: dict) -> list[str]:
    """Course codes, topic ids and numbers in the text that the facts do not contain. Whole numbers up to 10 are
    allowed ("two weeks", "3 checks" in words), because a wording choice is not an invented fact."""
    blob = json.dumps(f)
    known_codes = set(CODE.findall(blob))
    for c in set(CODE.findall(text)):
        letters = c.rstrip("0123456789")
        if re.search(rf"{letters}_?{c[len(letters):]}", blob, re.I):  # lcb_25 written as LCB25
            known_codes.add(c)
    known_micro = set(MICRO.findall(blob))
    bad = [c for c in CODE.findall(text) if c not in known_codes]
    bad += [m for m in MICRO.findall(text) if m not in known_micro]
    known_nums = _fact_numbers(f)
    for n in NUMBER.findall(text):
        if n in known_nums or n.rstrip("%") in known_nums or (n.isdigit() and int(n) <= 10):
            continue
        bad.append(f"number {n}")
    return sorted(set(bad))


def narrate(delta: PlanDelta, llm=None) -> dict:
    if llm is None:
        return {"text": template(delta), "source": "template"}
    f = facts(delta)
    for_model = {k: v for k, v in f.items() if k not in CODE_ONLY}
    try:
        text = llm.complete_text(system=SYSTEM, user=json.dumps(for_model, sort_keys=True))
    except Exception as e:  # timeout, rate limit, provider down: the plan is already saved
        return {"text": template(delta), "source": "template", "llm_error": type(e).__name__}
    bad = check(text, f)
    if bad or not text.strip():
        return {"text": template(delta), "source": "template", "rejected": bad, "llm_text": text}
    return {"text": " ".join(x for x in (text.strip(), required(delta)) if x), "source": "llm"}
