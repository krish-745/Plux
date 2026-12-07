"""Module 4: the 4-layer knowledge graph (goals, courses and milestones, micro-topics, resources).

Edges: REQUIRES_PREREQ, TEACHES_MICRO, ASSESSES_MICRO, CONTRIBUTES_TO_GOAL, SIMILAR_SUBSTITUTE.
The graph loads from a seed folder of JSON. `mock_seed()` writes a small valid one so every test
runs without stream 4's data. `micro_layer_from_kg()` reads the micro layer of a real kg graph;
the real graph has no goals, CGPA cut-offs, mutex pairs or resources, so those stay mock.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from collections.abc import Mapping
import networkx as nx

HERE = Path(__file__).resolve().parent
MOCK_DIR = HERE / "data" / "mock_seed"


class _LazyDistance(Mapping):
    """kc -> {kc: hops}, computed per source on first use and cached. Same keys and values as the old all-pairs dict."""

    def __init__(self, undirected):
        self._g, self._cache = undirected, {}

    def __getitem__(self, a):
        if a not in self._g:
            raise KeyError(a)
        if a not in self._cache:
            self._cache[a] = dict(nx.single_source_shortest_path_length(self._g, a))
        return self._cache[a]

    def __iter__(self):
        return iter(self._g)

    def __len__(self):
        return len(self._g)


@dataclass
class Course:
    code: str
    title: str
    credits: float  # half credits exist in real catalogues (4.5)
    semester_offered: str  # Odd | Even | Both
    course_type: str  # Core | Dept_Elective | Open_Elective | Minor
    min_cgpa: float = 0.0
    semester: int | None = None  # the semester the programme puts a course in; None = not part of one (mock seed)
    weekly_workload_hrs: float = 6.0
    elective_slot: str | None = None  # DE-I..DE-VI: a student takes at most one course per slot; None = no slot
    prereqs: list[str] = field(default_factory=list)
    teaches: dict[str, float] = field(default_factory=dict)  # micro -> coverage depth
    mode: str | None = None
    first_year_prereqs: list[str] = field(default_factory=list)
    exam_day: float | None = None  # the day on the engine clock, if published

    def __post_init__(self) -> None:
        # The current catalogue uses zero for a course with no CGPA minimum on file.
        if self.min_cgpa is None:
            self.min_cgpa = 0.0


@dataclass
class Resource:
    id: str
    micro: str
    activity: str  # short_video | reading | active_exercise | quiz_item
    minutes: int
    source: str
    passive: bool
    format: str | None = None  # the question's format (mcq, short, ...); None for notes and the mock seed
    time_basis: str = "default"  # where `minutes` came from: marks | format median | default


@dataclass
class LearningResource:
    """A learning resource to recommend (external course page, video, problem set, discussion). It is never timed
    or answered: it carries no minutes, makes no evidence and does not count toward the week's budget."""

    id: str
    skill: str
    role: str  # teach | video | practice | discussion | platform
    title: str
    url: str
    licence: str | None
    w: float  # how much of the skill the resource covers (the graph's `covers` weight)
    course: str  # the external course it belongs to
    origin: str = "external"


@dataclass
class Goal:
    id: str
    name: str
    targets: dict[str, float]  # micro -> required level G
    weights: dict[str, float]  # micro or milestone -> importance
    milestones: list[str]
    courses: list[str] = field(default_factory=list)  # courses that serve goals with few micro-topics
    # What the goal needs that the catalogue has nothing for, as recorded by whoever curates the goal.
    # None = nobody has reviewed it yet; [] = reviewed, nothing missing. Coverage is "full" only for [].
    outside_catalogue: list[str] | None = None


def fixed_load(kg: "KnowledgeGraph", completed, sem: int, planned) -> tuple[float, float]:
    """(credits, contact hours) of the programme's own courses for a semester that the plan does not already count:
    core courses the programme puts there, not yet completed, not among the planner's own picks."""
    cs = [
        c
        for c in kg.courses.values()
        if c.course_type == "Core" and c.semester == sem and c.code not in completed and c.code not in planned
    ]
    return sum(c.credits for c in cs), sum(c.weekly_workload_hrs for c in cs)


class KnowledgeGraph:
    def __init__(self, seed: dict):
        self.seed = seed
        self.micro: dict[str, dict] = {m["id"]: m for m in seed["micro"]}
        self.courses: dict[str, Course] = {c["code"]: Course(**c) for c in seed["courses"]}
        self.resources: dict[str, Resource] = {r["id"]: Resource(**r) for r in seed["resources"]}
        self.goals: dict[str, Goal] = {g["id"]: Goal(**g) for g in seed["goals"]}
        # external material (stream 4, D016): learning resources by skill, the skills only the external areas define,
        # and each goal's external targets. Empty on the mock seed.
        self.learning: dict[str, list[LearningResource]] = {}
        for r in seed.get("learning", []):
            self.learning.setdefault(r["skill"], []).append(LearningResource(**r))
        self.ext_skills: dict[str, dict] = {s["id"]: s for s in seed.get("ext_skills", [])}
        # an elective group that takes more than one course (BS Economics specialisation: R049); 1 when absent
        self.slot_sizes: dict[str, int] = dict(seed.get("slot_sizes", {}))
        # such a group's tracks (track -> courses): all its courses come from one track (R049)
        self.slot_tracks: dict[str, dict[str, list[str]]] = dict(seed.get("slot_tracks", {}))
        self.ext_goal_targets: dict[str, dict[str, float]] = seed.get("ext_goal_targets", {})
        self.milestones: dict[str, dict] = {m["id"]: m for m in seed["milestones"]}
        self.programme: str | None = seed.get("programme")  # the programme whose semesters and slots the catalogue holds
        self.mutex: list[tuple[str, str]] = [tuple(p) for p in seed.get("mutex", [])]
        self.substitutes: dict[str, list[str]] = {}
        for a, b in seed.get("substitutes", []):
            self.substitutes.setdefault(a, []).append(b)
            self.substitutes.setdefault(b, []).append(a)
        # T138 / O6: a prerequisite edge [prereq, dependent] is "checked" only when the seed lists it here. Plan order
        # follows checked edges only; an edge nobody has checked is shown as a suggestion, never enforced.
        self.checked_edges: set[tuple[str, str]] = {tuple(e) for e in seed.get("checked_edges", [])}
        self.rebuild()

    def follows_programme(self, name: str | None) -> bool:
        """True when a student's programme is the one this catalogue's semesters and slots belong to."""
        norm = lambda x: " ".join(w for w in (x or "").lower().split() if w != "in")  # noqa: E731
        return self.programme is not None and norm(name) == norm(self.programme)

    @property
    def first_year_courses(self) -> set[str]:
        return set(self.seed.get("first_year_courses", ())) & self.courses.keys()

    def slots(self) -> dict[str, list[str]]:
        """Elective slot -> its options in the catalogue (a student takes exactly one per slot)."""
        out: dict[str, list[str]] = {}
        for c in sorted(self.courses.values(), key=lambda c: c.code):
            if c.elective_slot:
                out.setdefault(c.elective_slot, []).append(c.code)
        return out

    def rebuild(self) -> None:
        """Recompute derived structure; call after an admin edit to the catalogue."""
        g = nx.DiGraph()
        for m in sorted(self.micro):
            g.add_node(m)
        for m in sorted(self.micro):
            for p in self.micro[m].get("requires", []):
                g.add_edge(p, m)  # prerequisite -> dependent
        self.G_kc = g
        self.G_checked = nx.DiGraph()  # only the checked edges
        self.G_checked.add_nodes_from(g.nodes)
        self.G_checked.add_edges_from(e for e in g.edges if e in self.checked_edges)
        # one deterministic topological order; `prereqs` sorts by it instead of re-sorting the whole graph per call
        acyclic = nx.is_directed_acyclic_graph(g)
        self._topo_pos = {n: i for i, n in enumerate(nx.lexicographical_topological_sort(g))} if acyclic else {}
        # hop distance on the undirected prerequisite graph, for RA4KT coherence and TSPP
        self.kc_distance = _LazyDistance(g.to_undirected())  # was all-pairs on every reset: ~100 s per API reset (T111)

    # ---- queries ----

    def prereqs(self, micro: str) -> list[str]:
        """Every ancestor of a micro-topic, foundations first (deterministic topological order)."""
        anc = nx.ancestors(self.G_kc, micro)
        if not self._topo_pos:  # a cycle: validate() reports it; keep the old behaviour of raising here
            return [n for n in nx.lexicographical_topological_sort(self.G_kc) if n in anc]
        return sorted(anc, key=self._topo_pos.__getitem__)

    def edge_checked(self, prereq: str, micro: str) -> bool:
        return (prereq, micro) in self.checked_edges and self.G_kc.has_edge(prereq, micro)

    def checked_prereqs(self, micro: str) -> list[str]:
        """Ancestors reachable through checked edges only, foundations first."""
        anc = nx.ancestors(self.G_checked, micro)
        return sorted(anc, key=lambda n: self._topo_pos.get(n, 0))

    def direct_prereqs(self, micro: str) -> list[str]:
        return sorted(self.G_kc.predecessors(micro))

    def dependents(self, micro: str) -> list[str]:
        return sorted(self.G_kc.successors(micro))

    def descendants(self, micro: str) -> set[str]:
        return nx.descendants(self.G_kc, micro)

    def distance(self, a: str, b: str) -> float:
        return float(self.kc_distance.get(a, {}).get(b, 99))

    def resources_for(self, micro: str) -> list[Resource]:
        return sorted((r for r in self.resources.values() if r.micro == micro), key=lambda r: r.id)

    def learn_from(self, skill: str, prefer: list[str] | None = None, limit: int = 3) -> list[LearningResource]:
        """The best learning resources for a skill: one to teach it, one video, one to practise, best cover first.
        `prefer` is the student's modality ("short_video") and moves that role to the front. A discussion or a platform
        link comes only when nothing else exists."""
        order = {"teach": 0, "video": 1, "practice": 2, "discussion": 3, "platform": 4}
        if prefer and any(m in ("short_video", "video") for m in prefer):
            order["video"] = -1
        elif prefer and prefer[0] == "practice":  # a student who learns by doing: practice first
            order["practice"] = -1
        out, seen = [], set()
        for r in sorted(self.learning.get(skill, []), key=lambda r: (order.get(r.role, 9), -r.w, r.id)):
            if r.role in seen or (r.role in ("discussion", "platform") and out):
                continue
            seen.add(r.role)
            out.append(r)
        return out[:limit]

    def courses_teaching(self, micro: str) -> list[str]:
        return sorted(c.code for c in self.courses.values() if micro in c.teaches)

    def topo_micro(self) -> list[str]:
        return list(nx.lexicographical_topological_sort(self.G_kc))

    def validate(self) -> list[str]:
        errors = []
        if not nx.is_directed_acyclic_graph(self.G_kc):
            errors.append("micro prerequisite cycle")
        course_g = nx.DiGraph()
        for c in self.courses.values():
            course_g.add_node(c.code)
            for p in c.prereqs:
                if p not in self.courses:
                    errors.append(f"{c.code}: unknown prerequisite course {p}")
                course_g.add_edge(p, c.code)
            for m in c.teaches:
                if m not in self.micro:
                    errors.append(f"{c.code}: teaches unknown micro {m}")
        if not nx.is_directed_acyclic_graph(course_g):
            errors.append("course prerequisite cycle")
        for m in self.micro.values():
            for p in m.get("requires", []):
                if p not in self.micro:
                    errors.append(f"{m['id']}: requires unknown micro {p}")
        for r in self.resources.values():
            if r.micro not in self.micro:
                errors.append(f"{r.id}: unknown micro {r.micro}")
        for g in self.goals.values():
            for k in list(g.targets) + [k for k in g.weights if k not in self.milestones]:
                if k not in self.micro:
                    errors.append(f"{g.id}: unknown target {k}")
            for ms in g.milestones:
                if ms not in self.milestones:
                    errors.append(f"{g.id}: unknown milestone {ms}")
        for a, b in self.mutex:
            if a not in self.courses or b not in self.courses:
                errors.append(f"mutex pair ({a}, {b}) names an unknown course")
        return errors


def load_seed(folder: Path = MOCK_DIR) -> KnowledgeGraph:
    if not (folder / "graph.json").exists():
        write_mock_seed(folder)
    return KnowledgeGraph(json.loads((folder / "graph.json").read_text()))


def write_mock_seed(folder: Path = MOCK_DIR) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    seed, students = mock_seed()
    (folder / "graph.json").write_text(json.dumps(seed, indent=1, sort_keys=True) + "\n")
    (folder / "students.json").write_text(json.dumps(students, indent=1, sort_keys=True) + "\n")
    return folder


def mock_seed() -> tuple[dict, list[dict]]:
    """A small invented catalogue, marked MOCK. Codes are generic; nothing is from a real institute."""
    micro = [
        ("micro_arrays", []),
        ("micro_pointers", ["micro_arrays"]),
        ("micro_call_stack", ["micro_pointers"]),
        ("micro_recursion", ["micro_call_stack"]),
        ("micro_trees", ["micro_recursion"]),
        ("micro_dp_memoization", ["micro_trees"]),
        ("micro_sql_basics", ["micro_arrays"]),
        ("micro_sql_joins", ["micro_sql_basics"]),
        ("micro_normalisation", ["micro_sql_joins"]),
        ("micro_sets_logic", []),
        ("micro_graphs_discrete", ["micro_sets_logic", "micro_recursion"]),
        ("micro_vectors", []),
        ("micro_matrices", ["micro_vectors"]),
        ("micro_eigenvalues", ["micro_matrices"]),
        ("micro_probability", ["micro_sets_logic"]),
    ]
    courses = [
        dict(
            code="CS101",
            title="Introductory Programming",
            credits=4,
            semester_offered="Both",
            course_type="Core",
            teaches={"micro_arrays": 1.0, "micro_pointers": 0.8, "micro_call_stack": 0.6},
        ),
        dict(
            code="CS201",
            title="Data Structures and Algorithms",
            credits=4,
            semester_offered="Odd",
            course_type="Open_Elective",
            prereqs=["CS101"],
            teaches={"micro_recursion": 1.0, "micro_trees": 1.0, "micro_dp_memoization": 0.8},
        ),
        dict(
            code="CS302",
            title="Databases",
            credits=3,
            semester_offered="Even",
            course_type="Open_Elective",
            min_cgpa=7.5,
            prereqs=["CS101"],
            teaches={"micro_sql_basics": 1.0, "micro_sql_joins": 1.0, "micro_normalisation": 1.0},
        ),
        dict(
            code="MA204",
            title="Discrete Mathematics",
            credits=3,
            semester_offered="Both",
            course_type="Open_Elective",
            teaches={"micro_sets_logic": 1.0, "micro_graphs_discrete": 1.0},
        ),
        dict(
            code="MA201",
            title="Linear Algebra",
            credits=3,
            semester_offered="Odd",
            course_type="Core",
            teaches={"micro_vectors": 1.0, "micro_matrices": 1.0, "micro_eigenvalues": 1.0},
        ),
        dict(
            code="ST202",
            title="Applied Statistics",
            credits=3,
            semester_offered="Even",
            course_type="Open_Elective",
            prereqs=["MA201"],
            teaches={"micro_probability": 1.0},
        ),
        dict(
            code="HS301",
            title="Governance and Public Policy",
            credits=3,
            semester_offered="Both",
            course_type="Open_Elective",
            teaches={},
        ),
        dict(
            code="CH301",
            title="Process Design Core",
            credits=4,
            semester_offered="Odd",
            course_type="Dept_Elective",
            teaches={},
        ),
    ]
    resources = []
    for i, (m, _) in enumerate(micro):
        name = m.removeprefix("micro_")
        src = "NPTEL" if i % 2 == 0 else "MIT_OCW"
        resources += [
            dict(
                id=f"oer_{name}_video",
                micro=m,
                activity="short_video",
                minutes=20 + 5 * (i % 3),
                source=f"catalogue:{src}:{name}",
                passive=True,
            ),
            dict(
                id=f"ex_{name}_practice",
                micro=m,
                activity="active_exercise",
                minutes=40,
                source="catalogue:internal",
                passive=False,
            ),
            dict(
                id=f"quiz_{name}_checkpoint",
                micro=m,
                activity="quiz_item",
                minutes=10,
                source="catalogue:internal",
                passive=False,
            ),
        ]
    swe = [
        "micro_arrays",
        "micro_pointers",
        "micro_call_stack",
        "micro_recursion",
        "micro_trees",
        "micro_dp_memoization",
        "micro_sql_basics",
        "micro_sql_joins",
        "micro_graphs_discrete",
    ]
    da = [
        "micro_vectors",
        "micro_matrices",
        "micro_eigenvalues",
        "micro_probability",
        "micro_sql_basics",
        "micro_sql_joins",
    ]
    goals = [
        dict(
            id="GOAL_SWE",
            name="Software engineer",
            targets={m: 0.70 for m in swe},
            weights={m: 1.0 for m in swe} | {"MILE_SWE_PROJECT": 1.0, "MILE_MOCK_INTERVIEW_1": 1.0},
            milestones=["MILE_SWE_PROJECT", "MILE_MOCK_INTERVIEW_1"],
            outside_catalogue=[],  # reviewed: the mock catalogue lists everything this goal needs
        ),
        dict(
            id="GOAL_DATA_ANALYTICS",
            name="Data analytics",
            targets={m: 0.70 for m in da},
            weights={m: 1.0 for m in da} | {"MILE_ANALYTICS_PROJECT": 1.0},
            milestones=["MILE_ANALYTICS_PROJECT"],
            # outside_catalogue left unset on purpose: this goal has not been reviewed
        ),
        dict(
            id="GOAL_UPSC",
            name="Civil services",
            targets={},
            weights={"MILE_UPSC_OPTIONAL_ESSAY": 1.0},
            milestones=["MILE_UPSC_OPTIONAL_ESSAY"],
            courses=["HS301"],
            outside_catalogue=[
                "general studies papers",
                "depth in an optional subject beyond one elective",
                "current affairs",
                "interview preparation",
            ],
        ),
    ]
    milestones = [
        dict(id="MILE_SWE_PROJECT", kind="project", hours=20, needs=["micro_trees", "micro_sql_joins"]),
        dict(id="MILE_ANALYTICS_PROJECT", kind="project", hours=20, needs=["micro_probability", "micro_sql_joins"]),
        dict(id="MILE_MOCK_INTERVIEW_1", kind="mock_interview", hours=2, needs=["micro_dp_memoization"]),
        dict(id="MILE_UPSC_OPTIONAL_ESSAY", kind="essay", hours=6, needs=[]),
    ]
    seed = dict(
        note="MOCK seed for experiments/prototype_1_3. Invented; not institute data.",
        micro=[dict(id=m, requires=r) for m, r in micro],
        checked_edges=[[p, m] for m, r in micro for p in r],  # the mock's edges are marked checked
        courses=courses,
        resources=resources,
        goals=goals,
        milestones=milestones,
        mutex=[["MA204", "CS201"]],
        substitutes=[["CS302", "MA204"], ["ST202", "MA204"]],
    )
    # personas from docs/product/students.md; goals mapped to the nearest mock goal
    students = [
        dict(
            student_id="riya",
            programme="Mechanical",
            year=2,
            cgpa=7.4,
            goal_id="GOAL_SWE",
            completed_courses={"CS101": 0.75},
            remaining_open_electives=2,
            next_sem_credit_headroom=6,
            weekly_hours_available=8.0,
            current_semester=3,
            last_semester=8,
            mutex_course_pairs=[["MA204", "CS201"]],
            preferred_modalities=["short_video"],
        ),
        dict(
            student_id="kabir",
            programme="Computer Science",
            year=3,
            cgpa=8.1,
            goal_id="GOAL_DATA_ANALYTICS",
            completed_courses={"CS101": 0.85, "CS201": 0.8, "MA201": 0.7},
            remaining_open_electives=3,
            next_sem_credit_headroom=10,
            weekly_hours_available=4.0,
            current_semester=5,
            last_semester=8,
            preferred_modalities=["reading"],
        ),
        dict(
            student_id="meher",
            programme="Computer Science",
            year=1,
            cgpa=8.4,
            goal_id="GOAL_SWE",
            completed_courses={},
            self_declared_skills={"micro_arrays": 0.8, "micro_recursion": 0.85},
            remaining_open_electives=4,
            next_sem_credit_headroom=12,
            weekly_hours_available=6.0,
            current_semester=2,
            last_semester=8,
            preferred_modalities=["short_video"],
        ),
    ]
    return seed, students


def micro_layer_from_kg(graph_json: dict, course_ids: set[str] | None = None) -> dict:
    """The micro layer of a real kg graph.json (stream 4) in this module's seed shape.

    Leaf skills become micro-topics and leaf-to-leaf `requires` become prerequisites. A `requires`
    on a topic is expanded to the topic's leaves. Goals, courses' credits and rules, and resources
    are not in kg/ and are left empty.
    """
    nodes = {n["id"]: n for n in graph_json["nodes"] if n.get("type") not in ("question", "note")}
    children: dict[str, list[str]] = {}
    for e in graph_json["edges"]:
        if e["type"] == "part_of" and e["from"] in nodes:
            children.setdefault(e["to"], []).append(e["from"])

    def leaves(i: str) -> list[str]:
        if nodes.get(i, {}).get("is_leaf"):
            return [i]
        out, stack, seen = [], [i], set()
        while stack:
            x = stack.pop()
            for c in children.get(x, []):
                if c in seen:
                    continue
                seen.add(c)
                (out.append(c) if nodes[c].get("is_leaf") else stack.append(c))
        return out

    keep = {
        i for i, n in nodes.items() if n.get("is_leaf") and (course_ids is None or n.get("course_id") in course_ids)
    }
    req: dict[str, set[str]] = {i: set() for i in keep}
    for e in graph_json["edges"]:
        if e["type"] == "requires" and e["from"] in keep:
            req[e["from"]].update(x for x in leaves(e["to"]) if x in keep and x != e["from"])
    return dict(
        note="micro layer from kg/; goals, courses and resources not included",
        micro=[dict(id=i, requires=sorted(req[i])) for i in sorted(keep)],
        courses=[],
        resources=[],
        goals=[],
        milestones=[],
        mutex=[],
        substitutes=[],
    )
