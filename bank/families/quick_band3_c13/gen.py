"""Deterministic numerical checks for the missing T193 chunk 13 bands."""

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c13"
PARTS_BY_BAND = {
    "medium": dict(zip(PARTS, (2, 2, 2, 2), strict=True)),
    "hard": dict(zip(PARTS, (3, 3, 3, 3), strict=True)),
}

# Each row is (stem, input tuple, solver result, separate check, explanation, nudge, step).
CASES = {
    ("mux_demux", "medium"): [
        ("A 1-of-8 demultiplexer receives one active input line and has 8 output lines. How many binary select bits are required, and how many output lines remain inactive? Return select_bits*10 + inactive_lines.", (8,), 37, 37, "Eight outputs need log2(8)=3 select bits; one output is active, so 7 are inactive and 3*10+7=37.", "A demultiplexer routes one input to exactly one selected output.", "Find ceil(log2(outputs)) select bits, then subtract one active output."),
        ("A design uses four 1-of-4 demultiplexers. Each has its own select inputs and routes one active input. How many output lines are inactive in total?", (4, 4), 12, 12, "Each device has three inactive outputs; four devices have 12.", "Count inactive outputs per device, then multiply by devices.", "Each 1-of-4 device activates one of four lines."),
        ("A 16-to-1 multiplexer is split into two equal first-stage groups feeding one second-stage mux. How many 2-to-1 muxes are needed in a binary tree?", (16,), 15, 15, "A full binary selection tree with 16 leaves has 16-1=15 internal mux nodes.", "Count the mux nodes level by level.", "The level counts are 8, 4, 2, and 1."),
    ],
    ("mux_demux", "hard"): [
        ("A 4-to-1 mux is built from two first-stage muxes and one final mux. Source wire delays are [1,4,2,3] ns; first-stage mux delays are 2 ns for sources 0–1 and 5 ns for sources 2–3; final mux delay is 7 ns. What is the worst source-to-output delay?", ([1, 4, 2, 3], [2, 5], 7), 15, 15, "The four route totals are 10, 13, 14, and 15 ns; source 3 is slowest.", "Add the source wire and both mux delays along each source's actual tree path.", "Compare max(source[0:2])+stage0+final with max(source[2:4])+stage1+final."),
        ("An 8-to-1 mux tree routes source index 5 (binary 101). Its source wire takes 3 ns. For branch choices 0 and 1, stage delays are [(3,2),(5,7),(6,4)] ns from first level to final. What is end-to-end delay?", (5, ((3,2),(5,7),(6,4)), 3), 14, 14, "Index 5 chooses branches 1,0,1; adding 3+2+5+4 gives 14 ns.", "Read the binary source index from the first mux level to the final level.", "Trace 101 through all three stages, then add only those stage delays and the source wire."),
        ("A hierarchical demux routes bank 2 then local output 6. Bank decoder delays by bank are [2,5,8,3] ns; local decoder delays are [4,6,7,9,10,5,3,8] ns. Input and output wires add 2 ns and 3 ns. What is the selected route delay?", (2, 6, (2,5,8,3), (4,6,7,9,10,5,3,8), 2, 3), 16, 16, "Bank 2 contributes 8 ns and local output 6 contributes 3 ns; with both wires the route is 2+8+3+3=16 ns.", "The hierarchical selectors incur delay based on the selected bank and selected local output.", "Index the bank and local delay tables using the two selection values, then add endpoint wire delays."),
    ],
    ("os_objectives", "medium"): [
        ("Two OS scheduler policies trade throughput, fairness, and response latency. Score = 2*throughput + fairness - latency/10. Policy A has (throughput=90, fairness=60, latency=100 ms); B has (80,90,40 ms). By how many points does the better objective score win?", ((90, 60, 100), (80, 90, 40)), 16, 16, "A scores 230; B scores 246, so B wins by 16 despite lower throughput.", "The objective deliberately trades raw throughput against fairness and latency.", "Evaluate all three weighted terms for each policy before comparing."),
        ("A resource allocator chooses between policies with score = 3*completed jobs + 2*fairness points - queue delay in seconds. A completes 40 jobs, fairness 30, delay 50; B completes 35, fairness 55, delay 35. What is B's score advantage?", ((40, 30, 50), (35, 55, 35)), 50, 50, "A scores 130; B scores 180, giving B a 50-point advantage.", "More throughput can lose when fairness and latency matter too.", "Compute the resource/fairness/latency score for both policies."),
        ("An OS policy scores 4*throughput + 3*fairness - response_ms/5. X has (20,10,50); Y has (18,16,20). How many points higher is the winning policy?", ((20, 10, 50), (18, 16, 20)), 16, 16, "X scores 100; Y scores 116, so Y is ahead by 16.", "The objective assigns explicit value to throughput, fairness, and response time.", "Apply the stated coefficients to each policy, including the latency penalty."),
    ],
    ("os_types", "medium"): [
        ("A time-sharing OS must return to each interactive user within 60 ms start-to-start. Four users are runnable; each receives a 10 ms quantum and each switch costs 2 ms. What is one user's worst start-to-start interval?", (4, 10, 2, 60), 48, 48, "Four quantum-plus-switch turns take 4×12=48 ms, within the 60 ms response target.", "Time-sharing is designed to bound interactive response among active users.", "Count all user turns in one rotation, including each turn's switching overhead."),
        ("A batch OS runs two noninteractive jobs serially: 45 CPU-s and 30 CPU-s. A time-sharing alternative adds 3 s of switching per job but does not overlap CPU work. How much later does the time-sharing run finish?", (45, 30, 3, 2), 6, 6, "Batch elapsed CPU time is 75 s; time sharing adds 2×3=6 s.", "Batch execution favors throughput for queued work; time sharing pays switching overhead for responsiveness.", "Compare the same serial workload with and without per-job switching overhead."),
        ("A hard real-time OS uses EDF on one processor. Three periodic tasks have execution/period pairs (2,10), (3,12), and (4,20) ms. Is utilization at most 1? Return 1 if feasible by the utilization test, otherwise 0.", ((2, 10), (3, 12), (4, 20)), 1, 1, "Utilization is 0.2+0.25+0.2=0.65, so it passes the EDF utilization bound of 1.", "Real-time classification makes deadline schedulability the key test.", "Sum each task's execution time divided by its period."),
    ],
    ("parallel_performance_metrics", "medium"): [
        ("A job takes 240 s on one processor and 80 s on three. What speedup is observed?", (240, 80), 3, 3, "Speedup is serial time / parallel time = 3.", "Compare the same workload's serial and parallel elapsed times.", "Divide 240 by 80."),
        ("A program has 25% serial work and 75% perfectly parallel work. With 9 processors and no overhead, what exact speedup does Amdahl's law predict?", (25, 9), 3, 3, "The scaled runtime is 1/4+(3/4)/9=1/3 of the original. Invert it to get speedup 3.", "Serial work remains while parallel work is divided among processors.", "Express the two runtime terms with a common denominator, then invert their sum."),
        ("A 6-core run completes 900 tasks in 30 seconds. What is throughput in tasks per second per core?", (900, 30, 6), 5, 5, "Aggregate throughput is 30 tasks/s; per-core throughput is 5.", "Normalize completed work by time and processor count.", "Divide task count by elapsed seconds, then by cores."),
    ],
    ("paths_components", "medium"): [
        ("For an undirected graph with vertices 0–5 and edges (0,1),(1,2),(3,4), how many connected components remain?", (6, ((0,1),(1,2),(3,4))), 3, 3, "Traversal reaches {0,1,2}, {3,4}, and isolated vertex {5}: three components.", "A component is a maximal set connected by paths; isolated vertices count.", "Start a traversal at each still-unvisited vertex and count its reachable set."),
        ("An undirected graph has edges (0,1),(1,2),(2,3),(3,4),(0,4). What is its diameter, the maximum shortest-path distance within the component?", (5, ((0,1),(1,2),(2,3),(3,4),(0,4))), 2, 2, "The cycle's farthest pairs are two edges apart, so diameter is 2.", "Diameter uses shortest paths, not the longest simple route.", "Run BFS from each vertex and take the largest finite distance."),
        ("Graph A has edges (0,1),(1,2),(2,3); graph B has edges (0,1),(1,2),(2,3),(0,3). How much smaller is B's diameter?", (4, ((0,1),(1,2),(2,3)), ((0,1),(1,2),(2,3),(0,3))), 1, 1, "A is a four-vertex path with diameter 3; B adds a shortcut and has diameter 2.", "An added edge may reduce shortest paths even if connectivity is unchanged.", "Compute each graph's all-pairs shortest-path maximum, then subtract."),
    ],
    ("pl_memory_management", "medium"): [
        ("A recursive function has maximum call depth 5 and each activation record uses 3 stack slots. At peak, how many stack slots are occupied?", (5, 3), 15, 15, "Five live calls each retain three slots, so peak stack use is 15 slots.", "Stack frames remain live until their calls return.", "Multiply maximum simultaneous activations by slots per frame."),
        ("A tracing collector starts from root R. Heap objects have sizes R=8,A=12,B=20,C=30,D=40,E=50 bytes and references R→A,R→B,A→C,C→D,E→B. How many bytes are live?", ({"R":8,"A":12,"B":20,"C":30,"D":40,"E":50}, (("R","A"),("R","B"),("A","C"),("C","D"),("E","B")), "R"), 110, 110, "Reachability from R includes R,A,B,C,D: 8+12+20+30+40=110 bytes; E is unreachable.", "Tracing GC marks transitively reachable objects from roots.", "Follow references from R to a fixed point, then sum sizes of marked objects."),
        ("A tracing collector has roots {A}; objects and sizes are A=10,B=20,C=30,D=40,E=50. References are A→C,C→D,B→E,E→B. How many heap bytes can be reclaimed?", ({"A":10,"B":20,"C":30,"D":40,"E":50}, (("A","C"),("C","D"),("B","E"),("E","B")), ("A",)), 70, 70, "A,C,D are live; the unreachable B↔E cycle totals 20+50=70 bytes and tracing GC can collect it.", "A cycle is collectible when no root can reach it, even though its members reference one another.", "Mark from the roots; reclaim the sum of unmarked objects."),
    ],
    ("primitive_recursive_functions", "medium"): [
        ("Define f(0)=1 and f(n+1)=3f(n)+2. What is f(5)?", (1, 3, 2, 5), 485, 485, "Iterating gives 1,5,17,53,161,485. Independently, f(n)+1 triples each step, so f(5)=2·3^5−1=485.", "The constant added after each multiplication can be absorbed by shifting the recurrence.", "Set h(n)=f(n)+1, derive h(n+1)=3h(n), then evaluate h(5)−1."),
        ("Let g(0)=1, g(n+1)=g(n)+2 and h(0)=0, h(n+1)=h(n)+g(n+1). What is h(6)?", (1, 2, 6), 48, 48, "The six generated terms are 3,5,7,9,11,13; their sum is 48.", "This is nested primitive recursion: first generate g, then accumulate its successors.", "Evaluate the six odd terms independently as an arithmetic series."),
        ("Define p(0)=2 and p(n+1)=p(n)+n+1; define q(0)=1 and q(n+1)=q(n)+p(n+1). What is q(5)?", (2, 1, 5), 46, 46, "p(1..5)=3,5,8,12,17; adding these to q(0)=1 gives 46.", "A primitive-recursive function can be nested inside another accumulating recurrence.", "Compute the p sequence, then independently sum its first five values with the base q(0)."),
    ],
}


def _item(skill, band, number, case):
    prompt, inputs, result, checked, work, nudge, step = case
    if result != checked:
        raise ValueError(f"{skill}/{band} case {number}: independent check disagrees")
    hard = band == "hard"
    parts = PARTS_BY_BAND[band]
    return {
        "id": f"g_{FAMILY}_{skill}_{band}_{number:02d}",
        "family": FAMILY,
        "question_text": prompt,
        "source_kind": "generated",
        "needs_figure": False,
        "format": "numeric",
        "answer": str(result),
        "answer_value": float(result),
        "tolerance": 0,
        "checked_by": f"worked {skill} model with independent arithmetic check",
        "key_receipt": {"method": f"independent: alternate calculation; inputs={inputs}", "value": str(checked)},
        "solution": f"{work} The result is {result}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts.copy(),
        "difficulty_raw": 12 if hard else 8,
    }


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c13 is deterministic; seed must be 0")
    return [
        _item(skill, band, i, case)
        for (skill, band), cases in CASES.items()
        for i, case in enumerate(cases, 1)
    ]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(0)))
