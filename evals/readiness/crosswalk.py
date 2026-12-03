"""Join only explicit identifiers and graph edges; keep blanks visible."""

from collections import Counter, defaultdict


JOURNEY_GOALS = {
    "sde": "goal_software_engineer", "ai": "goal_ai_engineer", "founder": "goal_founder",
    "designer": "goal_designer", "quant": "goal_quant", "higher_studies": "goal_gate_cs",
    "upsc": "goal_upsc",
}
# Reviewed topic aliases where the catalogue and the frozen card use different IDs.
# Every alias must still resolve to a tracked node on the selected goal's needs route.
TOPIC_ALIASES = {
    "arrays": ("x_l2_arrays_and_strings",),
    "recursion": ("x_l2_recursion_and_backtracking",),
    "search_trees": ("x_l2_trees_and_bst",),
    "scheduling": ("x_operating_systems_scheduling",),
    "databases": ("x_l2_relational_dbs", "x_l2_sql"),
    "networks": ("x_l2_computer_networks",),
    "evaluating_model": ("x_l2_model_evaluation",),
    "first_version": ("fnd_l2_a_first_version",),
    "case_study": ("des_l2_a_case_study",),
    "colour_contrast": ("des_l2_colour_and_contrast",),
    "layout_spacing": ("des_l2_layout_and_spacing",),
    "design_critique": ("des_l2_design_critique_round",),
    "design_tool": ("des_l2_working_in_a_design_tool",),
}


def gap(asset, ticket, *, search=None, detail=None):
    row = {"status": "unknown" if search else "missing", "asset": asset, "ticket": ticket}
    if search:
        row["search"] = search
    if detail:
        row["detail"] = detail
    return row


class Graph:
    def __init__(self, name, local, common=None):
        self.name = name
        self.goals = set(local["nodes"].get("goals", ()))
        self.nodes = defaultdict(set)
        self.notes = defaultdict(set)
        self.resources = defaultdict(set)
        self.tests = defaultdict(set)
        self.children = defaultdict(set)
        self.needs = defaultdict(dict)
        self.question_data = {}
        self.note_sources = {}
        self.available = set(local["available"])
        # Follow the release's common-question inheritance for these programmes.
        for data in (common, local):
            if data is None:
                continue
            self.available.update(data["available"])
            for kind, ids in data["nodes"].items():
                self.nodes[kind].update(ids)
            self.question_data.update(data["questions"])
            self.note_sources.update(data["note_sources"])
        self.units = self.nodes["skills"] | self.nodes["topics"]
        for data in (common, local):
            if data is None:
                continue
            for src, kind, dst, weight in data["edges"]:
                if kind == "part_of" and src in self.units:
                    self.children[dst].add(src)
                elif kind == "needs" and src in self.goals and weight > 0:
                    self.needs[src][dst] = weight
                elif kind == "tests" and src in self.question_data and weight > 0:
                    self.tests[dst].add(src)
                elif kind == "covers" and weight > 0:
                    if src in self.nodes["notes"]:
                        self.notes[dst].add(src)
                    if src in self.nodes["resources"]:
                        self.resources[dst].add(src)

    def descendants(self, unit):
        seen, pending = set(), [unit]
        while pending:
            current = pending.pop()
            if current not in seen:
                seen.add(current)
                pending.extend(self.children[current])
        return seen

    def search(self, table):
        return f"seed_data/kg/{self.name}/kg_{table}.json"

    def ready_units(self, goal, minimum=3):
        return sum(
            sum(self.question_data[q]["eligible"] for q in self.tests[unit]) >= minimum
            for unit in self.needs[goal]
        )


def card_rows(bank, graphs, scenes):
    if bank["cards"] is None:
        return [{"gaps": [gap("goal card", "T191", search="kg/cards.json")]}]

    by_goal = {goal: graph for graph in graphs for goal in graph.goals}
    rows = []
    for card in sorted(bank["cards"], key=lambda c: c["id"]):
        cid = card["id"]
        for journey, weight in sorted(card["journeys"].items()):
            goal = JOURNEY_GOALS.get(journey)
            graph = by_goal.get(goal)
            bound = set(graph.needs[goal]) if graph else set()
            roots = {cid: "exact id"}
            roots.update(dict.fromkeys(bank["engine_topics"].get(cid, ()), "engine/data/cards.sample.json"))
            roots.update(dict.fromkeys(TOPIC_ALIASES.get(cid, ()), "T191 topic alias"))
            card_slug = cid[2:] if cid.startswith(("q_", "d_", "f_")) else cid
            prefix = {"cs": "x_l2_", "design": "des_l2_", "founder": "fnd_l2_"}.get(graph.name) if graph else None
            if prefix:
                roots.setdefault(prefix + card_slug, "exact catalogue topic slug")
            matches = {}
            if graph:
                for root in sorted(roots.keys() & graph.units):
                    eligible = graph.descendants(root) & bound
                    if eligible:
                        matches[root] = eligible
            for unit, practice in (matches.items() or [(None, set())]):
                row = build_row(graph, cid, unit, practice, bank, scenes)
                row.update(journey=journey, goal=goal, weight=weight, link_evidence=roots.get(unit))
                if journey == "higher_studies":
                    row["scope"] = "GATE CS route only; MS needs its own released graph mapping"
                if not graph:
                    row["gaps"].insert(0, gap("goal", "T179", detail="No corresponding goal node in the release"))
                rows.append(row)
    return rows


def build_row(graph, card, unit, practice, bank, scenes):
    gaps = []
    scene_ids = None
    if scenes is not None:
        scene_ids = sorted({card, bank["frontend_aliases"].get(card, card)} & scenes)
    if unit is None:
        gaps.append(gap("skill/topic", "T191", search=(
            "kg/cards.json + engine/data/cards.sample.json + catalogue topic IDs + release needs and part_of edges"
        )))
    if scene_ids is None:
        gaps.append(gap("scene", "T170", search="frontend/src/scenes/stock.ts and scene/lesson paths on the base"))
    elif not scene_ids or unit is None:
        gaps.append(gap("scene", "T170", detail="No stock scene joined to a release unit"))

    result = {
        "card": card, "graph": graph.name if graph else None, "skill_or_topic": unit,
        "practice_units": sorted(practice), "notes": None, "scenes": scene_ids,
        "questions": None, "sources": None, "gaps": gaps,
    }
    if unit is None:
        gaps.extend(gap(asset, ticket, search="Requires a resolved card-to-unit link") for asset, ticket in (
            ("note", "T179"), ("questions", "T192"), ("source", "T179"),
        ))
        return result

    targets = practice | {unit}
    notes = set().union(*(graph.notes[u] for u in targets))
    note_join_available = {"notes", "edges"} <= graph.available
    if not note_join_available and not notes:
        gaps.append(gap("note", "T179", search=f"{graph.search('notes')} + {graph.search('edges')}"))
    elif not notes:
        gaps.append(gap("note", "T179", detail="No note has a covers edge to this topic or its linked units"))
    result["notes"] = sorted(notes) if note_join_available or notes else None

    qids = set().union(*(graph.tests[u] for u in targets))
    items = [graph.question_data[qid] for qid in qids]
    counts = Counter((q["tier"], q["band"]) for q in items)
    result["questions"] = {
        "total": len(qids),
        "tier_by_band": [
            {"tier": tier, "band": band, "count": n} for (tier, band), n in sorted(counts.items())
        ],
        "serveable": sum(q["eligible"] for q in items),
    }
    if not qids and not {"questions", "edges"} <= graph.available:
        result["questions"] = None
        gaps.append(gap("questions", "T192", search=f"{graph.search('questions')} + {graph.search('edges')}"))
    elif not qids:
        gaps.append(gap("questions", "T192", detail="No questions have a tests edge to the linked units"))
    elif result["questions"]["serveable"] < 3:
        gaps.append(gap("checked question supply", "T192", detail="Fewer than three serveable quick questions"))
    if any(q["band"] == "unknown" for q in items):
        gaps.append(gap("question band", "T193", search="Release manifest bands + bank/mocks/blueprints/_levels.json"))

    questions_with_source = Counter(q["source"] for q in items if q["source"])
    note_sources = {
        n: graph.note_sources.get(n) or bank["authored_note_sources"].get(n) for n in sorted(notes)
    }
    resource_ids = set().union(*(graph.resources[u] for u in targets))
    result["sources"] = {
        "notes": note_sources,
        "questions": dict(sorted(questions_with_source.items())),
        "questions_without_source": len(items) - questions_with_source.total(),
        "linked_learning_resources": sorted(resource_ids),
    }
    if (not resource_ids and not notes and not questions_with_source
            or any(value is None for value in note_sources.values())
            or result["sources"]["questions_without_source"]):
        gaps.append(gap("source", "T179", detail="At least one provenance link is missing"))
    return result


def build(bank, scenes):
    common = bank["graphs"].get("common")
    graphs = [
        Graph(name, data, common if name in {"cs", "me", "econ"} else None)
        for name, data in sorted(bank["graphs"].items())
    ]
    rows = card_rows(bank, graphs, scenes)
    # Preserve the released graph layer even where the PRD-card binding is missing.
    # A released unit is not counted as a mapped judge-facing card.
    coverage = [
        {"goal": goal, "graph": graph.name, "units": len(graph.needs[goal]), "with_at_least_three": graph.ready_units(goal)}
        for graph in graphs for goal in sorted(graph.goals)
    ]
    routes = []
    for graph in graphs:
        for goal in sorted(graph.goals):
            for unit, weight in sorted(graph.needs[goal].items()):
                if unit in graph.units:
                    row = build_row(graph, unit, unit, {unit}, bank, scenes)
                    row["card"] = None
                else:
                    row = build_row(graph, None, None, set(), bank, scenes)
                    row["unresolved_unit"] = unit
                row.update(goal=goal, weight=weight)
                routes.append(row)
    return rows, routes, sorted(coverage, key=lambda row: row["goal"])
