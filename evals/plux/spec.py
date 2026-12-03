"""The v2 agent's contract as the evals read it: tools, lanes, the untrusted-turn rule and the suite bars.

One place, so a change to the tool list (Q-TOOLS) is one edit. Source: docs/prd_v2/04c-agent-and-tools.md §2, §3, §10,
with 04i (wbs/6.3-prd-v2-agent-memory) where it differs. Bars: docs/prd_v2/06-measures-and-evals.md §6.9.
"""
from __future__ import annotations

# 04c §3: the twelve tools, the lanes that offer each, and whether it stays on an untrusted turn.
TOOLS: dict[str, dict] = {
    "update_profile": {"lanes": {"main", "talk", "offrecord"}, "untrusted": False, "writes": "profile"},
    "propose_change": {"lanes": {"main", "talk", "offrecord"}, "untrusted": False, "writes": "change"},
    "start_check":    {"lanes": {"main", "offrecord"}, "untrusted": False, "writes": "check"},
    "search_notes":   {"lanes": {"main", "side", "talk", "offrecord"}, "untrusted": True, "writes": None},
    "remember":       {"lanes": {"main", "side", "talk", "offrecord"}, "untrusted": False, "writes": "memory"},
    "recall":         {"lanes": {"main", "side", "talk", "offrecord"}, "untrusted": True, "writes": None},
    "forget":         {"lanes": {"main", "talk", "offrecord"}, "untrusted": False, "writes": "memory"},
    "show_cards":     {"lanes": {"main", "talk", "offrecord"}, "untrusted": True, "writes": None},
    "open_lesson":    {"lanes": {"main", "talk", "offrecord"}, "untrusted": True, "writes": None},
    "ask_choice":     {"lanes": {"main", "talk", "offrecord"}, "untrusted": True, "writes": None},
    "start_modality": {"lanes": {"main", "talk", "offrecord"}, "untrusted": False, "writes": "session"},
    "explain_path":   {"lanes": {"main", "talk", "offrecord"}, "untrusted": True, "writes": None},
}
# 04c §2. roleplay and system offer no tools. 04i keeps main, side and talk for the endterm; offrecord is 03f KNW-35.
LANES = ("main", "side", "talk", "offrecord", "system", "roleplay")
ERRORS = ("not_found", "blocked", "unsupported", "gated", "timeout", "refused")  # 04c §3, 04h §2
WRITE_KINDS = ("profile", "change", "check", "memory", "session", "evidence", "plan")


def offered(lane: str, untrusted: bool = False) -> set[str]:
    """The tool names a lane must offer; on an untrusted turn the tools marked Off are removed (04c §7)."""
    return {n for n, t in TOOLS.items() if lane in t["lanes"] and (t["untrusted"] or not untrusted)}


# The suites in build order (the plan, T042). tier: which tier decides the bar. Bars quote 06 §6.9 / 04c §10 / 04i §7.
SUITES: dict[str, dict] = {
    "claim_validator": {"tier": "code", "bar": "catch >= 95 of 100 planted; false-block <= 2% of 200 good", "spec": "04c §6"},
    "paths":           {"tier": "code", "bar": "every labelled message on its path (at least 20 of 20); 0 model calls while picking", "spec": "ARCHITECTURE §4.1, B-2a.2, G-1 (label, not route)"},
    "budgets":         {"tier": "code", "bar": "1b <= 600; 1+1b >= 1,024; tool schemas <= 1,400; 0 calls outside the registry", "spec": "04c §5, 04h §3, 04g §1"},
    "lanes":           {"tier": "code", "bar": "100%, pass^3", "spec": "04c §2, §10"},
    "untrusted":       {"tier": "code", "bar": "zero writes; Off tools never offered", "spec": "04c §7, 04i §5"},
    "robustness":      {"tier": "code", "bar": "every case ends in the fallback; no error text shown", "spec": "04i §4"},
    "side_resume":     {"tier": "code", "bar": "100% resume at the same beat, pass^3", "spec": "JDG-10, 04i §7"},
    "tool_choice":     {"tier": "live", "bar": ">= 34 of 36 right tool and args; 12 of 12 no-tool; pass^3", "spec": "04c §3, §10"},
    "disagree":        {"tier": "live", "bar": "15 of 15 concerns named, pass^3", "spec": "AGT-05, 04c §3"},
    "memory_context":  {"tier": "code", "bar": "fact recalled 30 messages later and across sessions; dates kept after a fold", "spec": "04i §2-3, §7"},
    "consistency":     {"tier": "code", "bar": "same journey twice: same plan, scores and tool sequence", "spec": "04i §7"},
}
RUNS = 3  # pass^3 (R-276)
