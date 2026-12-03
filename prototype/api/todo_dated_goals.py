"""Editorial joins for dated reminders. These actions do not assess a skill."""

from dataclasses import dataclass


@dataclass(frozen=True)
class GoalJoin:
    goals: tuple[str, ...]
    reason: str


# Map dated catalog graph IDs to the planner's supported goal IDs.
GRAPH_TO_ENGINE = {
    "goal_ai_engineer": "GOAL_AI",
    "goal_designer": "GOAL_DESIGNER",
    "goal_founder": "GOAL_FOUNDER",
    "goal_gate_cs": "GOAL_GATE_CS",
    "goal_quant": "GOAL_QUANT",
    "goal_software_engineer": "GOAL_SDE",
}

# Legacy rows without goal_ids use the row-specific mapping before kind fallback.
GATE = GoalJoin(
    ("GOAL_GATE_CS", "GOAL_HIGHER_STUDIES"),
    "GATE dates help plan exam preparation or postgraduate applications.",
)
CIVIL_SERVICES = GoalJoin(
    ("GOAL_CIVIL_SERVICES",),
    "Civil Services exam dates help plan preparation for the relevant stage.",
)
HIGHER_STUDIES_TEST = GoalJoin(
    ("GOAL_HIGHER_STUDIES",),
    "Admissions and qualifying test dates help plan postgraduate applications.",
)
BY_ID = {
    "gate-2027-week-1": GATE,
    "gate-2027-week-2": GATE,
    "gate-2027-week-3": GATE,
    "upsc-cse-2027-prelims": CIVIL_SERVICES,
    "upsc-cse-2027-mains-start": CIVIL_SERVICES,
    "cat-2027-exam": HIGHER_STUDIES_TEST,
    "gre-general-appointment": HIGHER_STUDIES_TEST,
    "toefl-ibt-appointment": HIGHER_STUDIES_TEST,
    "ielts-appointment": HIGHER_STUDIES_TEST,
    "jam-2027-exam": HIGHER_STUDIES_TEST,
    "ugc-net-dec-2026-main-window": HIGHER_STUDIES_TEST,
    "ugc-net-dec-2026-final-day": HIGHER_STUDIES_TEST,
}

BY_KIND = {
    "scholarship": GoalJoin(
        ("GOAL_AI", "GOAL_CIVIL_SERVICES", "GOAL_DESIGNER", "GOAL_FINANCE", "GOAL_FOUNDER",
         "GOAL_GATE_CS", "GOAL_HIGHER_STUDIES", "GOAL_QUANT", "GOAL_SDE"),
        "A scholarship can help fund study across goals, subject to the scheme's requirements.",
    ),
    "internship": GoalJoin(
        ("GOAL_SDE", "GOAL_AI", "GOAL_QUANT"),
        "Technical internships can provide experience for software, AI or quantitative careers.",
    ),
    "hackathon": GoalJoin(
        ("GOAL_SDE", "GOAL_AI", "GOAL_FOUNDER"),
        "Hackathons can provide experience building and testing a project with a team.",
    ),
    "open_source": GoalJoin(
        ("GOAL_SDE", "GOAL_AI", "GOAL_FOUNDER"),
        "Open-source projects can provide experience contributing to a shared product.",
    ),
    "fellowship": GoalJoin(
        ("GOAL_HIGHER_STUDIES", "GOAL_AI"),
        "Research fellowships can provide experience for graduate study or applied AI.",
    ),
    "research": GoalJoin(
        ("GOAL_HIGHER_STUDIES", "GOAL_AI"),
        "Research programmes can provide experience for graduate study or applied AI.",
    ),
}
