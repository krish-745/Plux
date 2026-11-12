"""Module 10, last stage: explain a PlanDelta in words.

The template is the default and always works. An LLM (the existing app/llm client, so LiteLLM and
env-only config) is used only when one is passed in. Its text is checked: every course code and
topic id it names must be in the facts, or the template is used instead.
"""

from __future__ import annotations

import json
import re

from experiments.prototype_1.schemas import PlanDelta

SYSTEM = (
    "You explain a student's study-plan change. Use only the facts in the JSON. Name courses by code "
    "and topics by id exactly as given. Say what changed, why, and any trade-off, in at most 5 sentences. "
    "Never invent a course, topic, number or rule."
)
CODE = re.compile(r"\b[A-Z]{2}\d{3}\b")
MICRO = re.compile(r"\bmicro_[a-z_]+\b")


def facts(delta: PlanDelta) -> dict:
    return json.loads(delta.model_dump_json())


def template(delta: PlanDelta) -> str:
    lines = [f"Plan v{delta.version_from} -> v{delta.version_to} ({delta.trigger_code}): {delta.trigger_reason}."]
    for k, ch in sorted(delta.kt_changes.items()):
        lo, hi = ch["ci_90"]
        lines.append(
            f"{k}: estimate {ch['prev_mean']:.2f} -> {ch['new_mean']:.2f} "
            f"(90% range {lo:.2f}-{hi:.2f}), mastery probability {ch['new_p']:.2f}."
        )
    inserted = [b for b in delta.inserted_micro_bundles]
    if inserted:
        lines.append("Added this week: " + ", ".join(f"{b['micro']} ({b['reason']})" for b in inserted) + ".")
    if delta.pruned_micro_bundles:
        lines.append("Removed or moved later: " + ", ".join(delta.pruned_micro_bundles) + ".")
    if delta.added_courses or delta.removed_courses:
        lines.append(
            f"Courses added: {', '.join(delta.added_courses) or 'none'}; "
            f"removed: {', '.join(delta.removed_courses) or 'none'}."
        )
    if delta.mus_conflicts:
        lines.append(
            "Your request can't be met because these rules conflict: "
            + ", ".join(delta.mus_conflicts)
            + ". This is the closest valid plan."
        )
    return " ".join(lines)


def check(text: str, f: dict) -> list[str]:
    blob = json.dumps(f)
    known_codes = set(CODE.findall(blob))
    known_micro = set(MICRO.findall(blob))
    bad = [c for c in CODE.findall(text) if c not in known_codes]
    bad += [m for m in MICRO.findall(text) if m not in known_micro]
    return sorted(set(bad))


def narrate(delta: PlanDelta, llm=None) -> dict:
    f = facts(delta)
    if llm is None:
        return {"text": template(delta), "source": "template"}
    try:
        text = llm.complete_text(system=SYSTEM, user=json.dumps(f, sort_keys=True))
    except Exception as e:  # timeout, rate limit, provider down: the plan is already saved
        return {"text": template(delta), "source": "template", "llm_error": type(e).__name__}
    bad = check(text, f)
    if bad or not text.strip():
        return {"text": template(delta), "source": "template", "rejected": bad}
    return {"text": text.strip(), "source": "llm"}
