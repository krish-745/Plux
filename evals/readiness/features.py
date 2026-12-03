"""PRD requirements, local evidence and follow-up owners for each surface."""

from .crosswalk import gap


PRD = "docs/prd_v2/"
PLAN = "docs/backend/PLAN.md"
OUTCOME_REQ = PRD + "05d-requirements-endterm.md:73"
PHASE = [
    ("Board runtime", "prototype/api/copilot.py", "T170", 154),
    ("Proactive to-dos", "prototype/api/nudges.py", "T171", 155),
    ("Talk and role-play", "prototype/api/mock.py", "T172", 156),
    ("Studio marking", "prototype/api/open_marks.py", "T173", 157),
    ("Milestone scheduling", "experiments/deterministic_engine/app/planner", "T174", 158),
    ("Voice", "prototype/api/speech/tts.py", "T176", 159),
    ("Student note uploads", None, "T175", 160),
    ("Job workers", "prototype/api/jobs.py", "T177", 161),
]
STUDIO_PATHS = {
    "simulated customers": "bank/scripts/sim_customers/customers.json",
    "role-play briefs": "bank/scripts/roleplay/briefs.json",
    "viva briefs": "bank/scripts/viva/briefs.json",
    "market-making scenarios": "bank/games/market_making/scenarios.json",
}


def asset(name, count, need, requirement, evidence, ticket, *, quality="unchecked", needed=True):
    return {
        "asset": name, "count": count, "need": need, "requirement": requirement, "evidence": evidence,
        "quality": quality, "required": needed,
        "gaps": (
            [gap(name, ticket, search=evidence)] if count is None
            else [gap(name, ticket)] if needed and count < need else []
        ),
    }


def pending(metric, ticket):
    return {"status": "no outcome yet", "metric": metric, "n": None, "ticket": ticket}


def measured(metric, result, n, evidence, ticket):
    if n == 0:
        return pending(metric, ticket)
    return {"status": "measured", "metric": metric, "n": n, "result": result, "evidence": evidence}


def feature(name, ai, assets, outcomes):
    required = [a for a in assets if a["required"]]
    complete = (
        all(not a["gaps"] and a["quality"] != "unchecked" for a in required)
        and all(o["status"] == "measured" for o in outcomes)
    )
    verdict = "complete" if complete else "thin" if any(a["count"] for a in assets) else "missing"
    gaps = [g for a in assets for g in a["gaps"]]
    gaps.extend(gap("outcome", o["ticket"], detail=o["metric"]) for o in outcomes if o["status"] != "measured")
    return {"feature": name, "verdict": verdict, "ai_part": ai, "assets": assets, "outcomes": outcomes, "gaps": gaps}


def features(bank, base_paths, stock_count, rows, coverage):
    def files(name, paths, need, prd, ticket, *, needed=True):
        return asset(name, sum(p in base_paths for p in paths), need, prd,
                     "Base tracked paths: " + ", ".join(paths), ticket, needed=needed)

    experience = PRD + "03-experience.md"
    p0 = PRD + "05-requirements.md"
    p1 = PRD + "05b-requirements-p1-p2.md"
    end = PRD + "05d-requirements-endterm.md"
    studio = PRD + "03g-studio-and-deep-goals.md"
    source = "kg/releases/bank_v*.json + seed_data/kg/*/kg_edges.json + bank/mocks/supply.py"
    student = "prototype/web/app/s/[sid]"
    ready = sum(c["with_at_least_three"] for c in coverage)
    units = sum(c["units"] for c in coverage)
    mapped = len({r["card"] for r in rows if r.get("skill_or_topic")})
    mocks = bank["mocks"]
    forms = sum(not f["short_slots"] for f in mocks.values()) if mocks is not None else None
    mock_receipt = measured("Seed-0 mock forms without short slots", forms, len(mocks or {}),
                            "bank/mocks/build.py and bank/mocks/blueprints/", "T193")
    routes = [
        asset(f"{row['goal']} units with 3+ serveable items", row["with_at_least_three"], row["units"],
              p0 + ":64", source, "T192", quality="machine-checked")
        for row in coverage
    ]
    phase_assets = [
        asset(name + " scaffold", int(any(p == path or p.startswith(f"{path}/") for p in base_paths)),
              1, f"{PLAN}:{line}", f"Base tracked paths: {path}", ticket, needed=False)
        if path else asset(name + " scaffold", None, 1, f"{PLAN}:{line}",
                           "git ls-tree -r HEAD -- prototype/api (note/upload paths)", ticket, needed=False)
        for name, path, ticket, line in PHASE
    ]
    phase_assets.extend(
        asset(name + " done-when receipt", None, 1, f"{PLAN}:{line}",
              "Base tracked evals/ and prototype/api/tests/; no complete scoped receipt located", ticket)
        for name, _, ticket, line in PHASE
    )
    voice = pending("Voice transcript parity with text", "T176")
    character = pending("Students find the evidence and next step", "T197")
    return [
        feature("Onboarding", "Parse profile claims. Code computes fit and selects the check.", [
            files("Start page and rapid-fire router", (
                "prototype/web/app/start/page.tsx", "prototype/api/engine2/loop_router.py",
            ), 2, p0 + ":57–59", "T135"),
            asset("Items in a first check on each evidenced demo route", None, 3, p0 + ":57",
                  "prototype/api/onboarding.py and prototype/api/engine2/loop_router.py; no release-matched route replay",
                  "T135"),
        ], [pending("New profiles reaching a first valid plan after a 3–8 item check", "T135")]),
        feature("Today and Plan", "Explain the selected activity and trade-off. Code builds the plan and dates.", [
            files("Today and Plan pages", (f"{student}/page.tsx", f"{student}/plan/page.tsx"),
                  2, experience + ":256–257", "T162"),
            asset("Daily deck slots delivered", None, 3, p0 + ":72",
                  "prototype/api/main.py Today route and evals/; no deck receipt for the pinned release", "T194"),
        ], [pending("Valid next steps and plan movement on the three full journeys", "T188")]),
        feature("Board", "Propose a lesson from sources. Code validates commands and grades.", [
            files("Board command scaffold", ("prototype/api/copilot.py",),
                  1, PRD + "04b-board-tools-and-todos.md:29", "T170", needed=False),
            asset("Stock scenes on the base", stock_count, 10, p0 + ":87",
                  "git ls-tree base; frontend/src/scenes/stock.ts and scene/lesson registry search", "T170"),
            asset("Generated lesson validation or fallback cases", None, 20, p0 + ":89",
                  "Base evals/ and prototype/api/tests/ search for Board generation and fallback", "T170"),
        ], [pending("Transfer to an unseen item", "T183")]),
        feature("Arena", "Give feedback and simulate roles. Code controls the clock, selection and marks.", [
            asset("Pinned mock forms without short slots", forms, len(coverage), PRD + "02-scope-and-students.md:43–48",
                  "bank/mocks/build.py; seed 0, including practice-only forms", "T193", quality="machine-checked"),
            asset("Interview and role-play runtime modalities with receipts", None, 2, experience + ":259",
                  "prototype/api/mock.py + base evals/ for voice interview and role-play", "T172"),
        ], [mock_receipt]),
        feature("Notebook", "Draft edits and summaries for student approval. Code keeps history and isolates proof.", [
            asset("Persisted block kinds", None, 5, experience + ":293",
                  "git grep notebook on base under prototype/api and prototype/web", "T167"),
            asset("Course, goal and mix views with code sort receipts", None, 3, p1 + ":105",
                  "Base prototype/web routes and evals/; no Notebook view receipt", "T167"),
        ], [pending("Saved blocks survive reload and the next proof check stays isolated", "T167")]),
        feature("You", "Explain evidence and limits. Code owns the record, points and eligibility.", [
            files("You page and progress store", (f"{student}/you/page.tsx", "prototype/api/progress.py"),
                  2, experience + ":261", "T198"),
            asset("Economy patterns with a return-to-due-skill receipt", None, 4,
                  PRD + "03d-rewards-and-comebacks.md:160", "Base evals/ and progress code for ECO-14 receipt", "T166"),
        ], [pending("Return to a due skill", "T166")]),
        feature("Dock", "Ground the reply in the selection and propose actions. Code checks claims and writes.", [
            files("Streaming dock component", ("prototype/web/components/funda/professor-dock.tsx",),
                  1, p0 + ":86", "T162"),
            asset("Contexts with a selection-grounding receipt", None, 4, experience + ":265",
                  "Base prototype/web/components/funda/professor-dock.tsx and evals/copilot", "T197"),
        ], [voice, character]),
        feature("Studio", "Play characters and give feedback. Code checks known facts and measurements.", [
            files("Open-answer marking scaffold", ("prototype/api/open_marks.py",), 1, studio + ":43–46",
                  "T173", needed=False),
            asset("Workspaces with seeded offline task and report", None, 5, end + ":29",
                  "Base prototype/web and bank/ for full workspace and report integration", "T173"),
            asset("Simulated customers", bank["studio"]["simulated customers"], 10, end + ":40",
                  STUDIO_PATHS["simulated customers"], "T195"),
            *[
                asset(name, bank["studio"][name], 1, studio + ":35–41", STUDIO_PATHS[name],
                      "T195", needed=False)
                for name in ("role-play briefs", "viva briefs", "market-making scenarios")
            ],
            asset("Person-labelled pieces per applicable open-work task type", None, 50, studio + ":129",
                  "Base and release Studio asset and eval paths; no matched human-label receipt", "T196"),
        ], [pending("Criterion-level receipts in Studio reports", "T173")]),
        feature("Deep goals", "Coach from approved learn sources and provide practice feedback.", [
            asset("Frozen cards with a release unit link", mapped if bank["cards"] is not None else None,
                  53, PRD + "04-system.md:76", "kg/cards.json + engine/data/cards.sample.json + release edges", "T191",
                  quality="machine-checked"),
            *routes,
            asset("Full goal packs with learn sources, proof and mock", None, 6,
                  PRD + "02-scope-and-students.md:43–48", "Release seed and bank/; no linked pack receipt", "T179"),
        ], [measured("Weighted release units with 3+ serveable items", ready, units, source, "T192")]),
        feature("Phase L", "Propose Board commands, to-dos and feedback within tool and validation limits.",
                phase_assets, [pending("Eight planned done-when checks", "T164"), voice]),
    ]
