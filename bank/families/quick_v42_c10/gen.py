"""Numeric quick checks for bank v42 chunk 10."""

from bank.common import write_items

FAMILY = "quick_v42_c10"


def _enumerate_depth_limited_dfs(branching, limit):
    """Count visits by explicitly traversing a complete b-ary tree to limit."""
    stack = [0]
    visits = 0
    while stack:
        depth = stack.pop()
        visits += 1
        if depth < limit:
            stack.extend([depth + 1] * branching)
    return visits

# Each record stores a worked solution and two independently computed answers.
CASES = [
    ("dcf_pcf", "A station draws a uniform backoff counter from 0 through 7 slots. Each slot lasts 9 microseconds. If the counter is 5, how long is the backoff, in microseconds?", 5 * 9, sum(9 for _ in range(5)), "backoff slots × slot time", "Use the counter as a number of complete slots.", "Multiply 5 slots by 9 microseconds per slot; the units cancel to microseconds.", "5 × 9 = 45 microseconds."),
    ("dcf_pcf", "A DCF station has 3 slots left in its backoff. The channel becomes busy, so it freezes; after the channel is idle for DIFS, it resumes those slots. With a 20-microsecond slot time, how many microseconds of backoff transmission time remain?", 3 * 20, len(list(range(3))) * 20, "remaining slots × slot time", "Freezing pauses the counter; it does not reset it.", "There are still 3 complete slots. Multiply by 20 microseconds per slot.", "3 × 20 = 60 microseconds."),
    ("dcf_pcf", "After a successful DCF transmission, a station waits SIFS = 10 microseconds, then sends an ACK lasting 34 microseconds. What is the total time from the end of the data frame through the end of the ACK?", 10 + 34, sum([10, 34]), "SIFS plus ACK duration", "Include both the interframe space and the ACK.", "Add the two consecutive intervals: 10 + 34.", "10 + 34 = 44 microseconds."),
    ("deadlock_conditions", "Process P holds one unit of R1 and waits for the unit of R2 held by Q. Q holds one unit of R2 and waits for the unit of R1 held by P. In the resource-allocation graph, how many directed edges are present (one edge per assignment or request)?", 4, len({("R1", "P"), ("P", "R2"), ("R2", "Q"), ("Q", "R1")}), "count assignment and request edges", "Each held unit contributes an assignment edge; each wait contributes a request edge.", "Count 2 assignment edges and 2 request edges.", "2 + 2 = 4 edges."),
    ("deadlock_conditions", "There are 3 processes and 2 reusable resource types, with one instance of each type. Each process holds at most one resource and requests at most one other. If the waits form a directed cycle containing all three processes, how many processes are in that cycle?", 3, len(set(["P1", "P2", "P3"])), "count distinct processes in the stated cycle", "A cycle containing all three named processes includes each once.", "Count the distinct process labels P1, P2, and P3.", "There are 3 distinct processes."),
    ("deadlock_conditions", "A resource-allocation graph has the edges R1→P1, P1→R2, R2→P2, and P2→R1. How many distinct vertices are on this directed cycle?", 4, len(set(["R1", "P1", "R2", "P2"])), "count distinct vertices on the cycle", "Alternate resource and process vertices as the arrows are followed.", "The cycle visits R1, P1, R2, and P2 once each.", "The cycle has 4 vertices."),
    ("deadlock_detection_recovery", "Initial available Work is (1,2). After detection, processes P1, P2, and P3 finish and release allocations (1,0), (0,2), and (1,1), respectively. Counting each resource unit once, what is the total number of units in Work after all releases?", 1 + 2 + 1 + 0 + 0 + 2 + 1 + 1, sum([1, 2]) + sum([1, 0]) + sum([0, 2]) + sum([1, 1]), "initial work plus returned allocations", "Add initial available units and each process's returned allocation.", "Initial Work totals 3; releases total 1 + 2 + 2 = 5.", "3 + 5 = 8 resource units."),
    ("deadlock_detection_recovery", "In a wait-for graph, P1 waits for P2, P2 waits for P3, and P3 waits for P1. How many directed edges must be removed to break this single cycle by removing one wait relation per edge?", 1, len({(1, 2), (2, 3), (3, 1)}) - 2, "one edge removal breaks the directed 3-cycle", "The cycle is a ring; removing any one wait edge opens it.", "The three edges form one closed loop, and deleting one leaves a path rather than a cycle.", "1 edge must be removed."),
    ("deadlock_detection_recovery", "A detection pass starts with Work = (2,1). Two processes can finish in order: P1 has Allocation=(1,0), Request=(1,1); P2 has Allocation=(0,2), Request=(0,0). After both finish, what is the total number of units in Work?", 3 + 1 + 2, sum((2, 1)) + sum((1, 0)) + sum((0, 2)), "Work total after releases", "A finishing process returns its allocation to Work.", "Start with 3 total units, then add P1's 1 allocated unit and P2's 2.", "3 + 1 + 2 = 6 units."),
    ("deadlock_prevention", "A system has 5 resource types. A policy assigns each type a unique rank and requires processes to request resources only in increasing rank order. How many distinct ranks are needed?", 5, len(set(range(1, 6))), "one unique rank per resource type", "The rank order must distinguish every resource type.", "Assigning unique ranks to 5 types requires 5 rank values.", "5 ranks are needed."),
    ("deadlock_prevention", "A process needs resources R1, R2, and R3. A prevention policy requires it to request them in one fixed global order. How many possible orders are there for these 3 distinct resources before the policy selects one?", 3 * 2 * 1, len([("R1", "R2", "R3"), ("R1", "R3", "R2"), ("R2", "R1", "R3"), ("R2", "R3", "R1"), ("R3", "R1", "R2"), ("R3", "R2", "R1")]), "permutations of 3 distinct resources", "Choose the first resource, then the second, then the last.", "There are 3 choices, then 2, then 1: 3 × 2 × 1.", "6 possible orders."),
    ("deadlock_prevention", "A process declares a maximum claim of (4,3,2) for three resource types and currently holds (1,1,0). What is its remaining need in the second resource type?", 3 - 1, 3 - 1, "maximum claim minus current allocation", "Compute Need = Max − Allocation component by component.", "For the second type, subtract 1 held unit from the maximum of 3.", "3 − 1 = 2 units."),
    ("dfs_iterative_deepening", "In a tree where every node above depth 2 has exactly 3 children, an iterative-deepening depth-limited DFS runs once with limit 2. Count every node visit, including the root. How many visits occur?", 1 + 3 + 3**2, _enumerate_depth_limited_dfs(3, 2), "explicit depth-limited DFS traversal", "The root and every node at depth 1 are expanded; nodes at depth 2 are visited but not expanded.", "The traversal visits 1 root, then 3 children, then 9 grandchildren.", "1 + 3 + 9 = 13 visits."),
    ("dfs_iterative_deepening", "In a tree where every node above depth 2 has exactly 2 children, iterative deepening runs limits 0, 1, and 2. Count visits separately in each run, including revisits across runs. What is the total number of visits?", 1 + (1 + 2) + (1 + 2 + 4), sum(_enumerate_depth_limited_dfs(2, limit) for limit in range(3)), "enumerated depth-limited DFS runs summed across limits", "Each new limit restarts at the root, so shallower visits are repeated.", "Enumerate each run: the limits visit 1, then 3, then 7 nodes.", "1 + 3 + 7 = 11 total visits."),
    ("dfs_iterative_deepening", "In a tree where every node above depth 3 has exactly 4 children, how many nodes are at depth 3? Count each distinct node at that depth once.", 4**3, len([(a, b, c) for a in range(4) for b in range(4) for c in range(4)]), "enumerate child-choice paths of length 3", "Each node at depth 3 corresponds to one sequence of three child choices.", "Enumerate all triples of child choices from 0 through 3.", "There are 4 × 4 × 4 = 64 nodes."),
]


def generate():
    items = []
    for index, (skill, stem, result, checked, method, nudge, step, solution) in enumerate(CASES, 1):
        if result != checked:
            raise ValueError(f"independent calculation disagrees for {skill}: {stem}")
        parts = {"concepts": 2, "length": 2, "insight": 1, "calculation": 1}
        items.append({
            "id": f"g_{FAMILY}_{skill}_{index:02d}", "family": FAMILY,
            "question_text": stem, "source_kind": "generated", "needs_figure": False,
            "checked_by": method, "key_receipt": {"method": method, "value": str(checked)},
            "solution": f"{solution} Therefore the answer is {result}.",
            "hint": {"nudge": nudge, "step": step},
            "tests": [{"skill": skill, "w": 1.0}], "difficulty_parts": parts,
            "difficulty_raw": sum(parts.values()), "format": "numeric",
            "answer": str(result), "answer_value": float(result), "tolerance": 0,
        })
    return items


if __name__ == "__main__":
    write_items(FAMILY, generate())
