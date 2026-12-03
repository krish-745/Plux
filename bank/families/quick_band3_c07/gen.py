"""Three independently checked numeric quick checks for each requested band."""

from itertools import combinations, product
from math import lcm

from bank.common import PARTS, write_items

FAMILY = "quick_band3_c07"
MEDIUM = dict(zip(PARTS, (2, 2, 2, 2), strict=True))
HARD = dict(zip(PARTS, (3, 3, 3, 3), strict=True))


def _item(skill, band, number, prompt, result, checked, method, work, nudge, step):
    if result != checked:
        raise ValueError(f"{skill}/{band} case {number}: independent check disagrees")
    parts = HARD if band == "hard" else MEDIUM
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
        "checked_by": method,
        "key_receipt": {"method": f"independent: {method}", "value": str(checked)},
        "solution": f"{work} The result is {result}.",
        "hint": {"nudge": nudge, "step": step},
        "tests": [{"skill": skill, "w": 1.0}],
        "difficulty_parts": parts.copy(),
        "difficulty_raw": sum(parts.values()),
    }


def _cube_set(cube, nbits):
    return {value for value in range(1 << nbits)
            if all(bit == "-" or int(bit) == ((value >> (nbits - pos - 1)) & 1)
                   for pos, bit in enumerate(cube))}


def _sop_cost(terms):
    and_gates = sum(max(sum(bit != "-" for bit in term) - 1, 0) for term in terms)
    or_gates = max(len(terms) - 1, 0)
    inverters = {pos for term in terms for pos, bit in enumerate(term) if bit == "0"}
    return and_gates + or_gates + len(inverters)


def _valid_cubes(on_set, off_set, nbits):
    cubes = []
    for cube in product("01-", repeat=nbits):
        covered = _cube_set(cube, nbits)
        hits = covered & on_set
        if hits and not covered & off_set:
            cubes.append(("".join(cube), hits))
    return cubes


def _minimum_sop(on_set, off_set, nbits):
    cubes = _valid_cubes(on_set, off_set, nbits)
    best = (float("inf"), None)
    def search(covered, chosen):
        nonlocal best
        if on_set <= covered:
            cost = _sop_cost(chosen)
            if cost < best[0]:
                best = (cost, tuple(chosen))
            return
        uncovered = on_set - covered
        target = min(uncovered, key=lambda m: sum(m in hits for _, hits in cubes))
        for cube, hits in cubes:
            if target in hits and cube not in chosen:
                if len(chosen) < len(on_set):
                    search(covered | hits, (*chosen, cube))
    search(set(), ())
    return int(best[0]), best[1], cubes


def _minimum_sop_by_subsets(on_set, off_set, nbits):
    cubes = _valid_cubes(on_set, off_set, nbits)
    optimum = None
    for count in range(1, len(on_set) + 1):
        for subset in combinations(cubes, count):
            if on_set <= set().union(*(hits for _, hits in subset)):
                cost = _sop_cost(tuple(cube for cube, _ in subset))
                optimum = cost if optimum is None else min(optimum, cost)
        if optimum is not None:
            # Continue: a larger term count can still reduce literal cost.
            if count == len(on_set):
                break
    return optimum


def _term_text(term, names=("A", "B", "C")):
    literals = [name if bit == "1" else f"¬{name}" for name, bit in zip(names, term) if bit != "-"]
    return "·".join(literals) or "1"


def combinational_design_process():
    cases = (
        ("medium", "Three switches A,B,C drive a lamp. When C=0, the lamp is on exactly when A and B agree; when C=1, it is on exactly when B=1. How many rows of the truth table turn it on?", {0,3,5,6}, set(), 3),
        ("medium", "A three-input alarm is on if the panel is armed and either of two doors is open, or if both doors are open even when it is disarmed. How many binary input combinations turn it on?", {3,5,6,7}, set(), 3),
        ("medium", "A three-input safety circuit asserts its output when exactly two inputs are high, or when all inputs are low. How many binary input combinations assert the output?", {0,3,5,6}, set(), 3),
        ("hard", "A,B,C are listed as binary minterm indices with A most significant. A controller is 1 on {1,2,5}, 0 on {0,4,6}, and don't-care on {3,7}. Among sum-of-products implementations using 2-input AND, 2-input OR, and NOT gates, what is the minimum gate count? Wires cost zero and shared input inversions count once. Product terms may share input inversions only.", {1,2,5}, {3,7}, 3),
        ("hard", "For inputs A,B,C (A most significant), a sensor output is 1 on minterms {0,2,3,4}, 0 on {6,7}, and don't-care on {1,5}. Find the minimum gate count for a sum-of-products implementation. Use 2-input AND/OR and NOT gates; wires cost zero and product terms may share input inversions only.", {0,2,3,4}, {1,5}, 3),
        ("hard", "A three-input control function is 1 on minterms {0,3,4,6}, 0 on {2,5}, and unspecified on {1,7}. With A as the most significant bit, find the minimum gate count among sum-of-products implementations using 2-input AND/OR and NOT gates. Wires cost zero and product terms may share input inversions only.", {0,3,4,6}, {1,7}, 3),
    )
    for index, (band, prompt, on_set, dc_set, nbits) in enumerate(cases, 1):
        off_set = set(range(1 << nbits)) - on_set - dc_set
        if band == "medium":
            conditions = (
                lambda a, b, c: b if c else a == b,
                lambda a, b, c: (a and (b or c)) or (b and c),
                lambda a, b, c: a + b + c in (0, 2),
            )
            result = sum(conditions[index - 1](*bits) for bits in product((0, 1), repeat=nbits))
            checked = (2 + 2, 1 + 3, 1 + 3)[index - 1]
            work = (
                "With C=0, two A/B pairs agree. With C=1, B must be 1 and either A is allowed.",
                "Disarmed, only the both-open case qualifies. Armed, three of the four door states qualify.",
                "There are three ways to choose the one low input in the exactly-two-high case, plus the all-low case.",
            )[index - 1]
            method = "truth-table evaluation checked by disjoint case counts"
            nudge = "Group the eight inputs by the rule that determines the output."
            step = "Count the qualifying rows in each disjoint case, then add the counts."
        else:
            result, terms, _ = _minimum_sop(on_set, off_set, nbits)
            checked = _minimum_sop_by_subsets(on_set, off_set, nbits)
            expression = " + ".join(_term_text(term) for term in terms)
            work = f"The minimized SOP is {expression}; its 2-input AND/OR gates and shared NOT gates total {result}. Exhaustive cover search confirms the minimum."
            method = "Quine-style implicant cover search and gate mapping"
            nudge = "Mark ON, OFF, and don't-care minterms separately before grouping adjacent binary rows."
            step = "Choose implicants that cover every ON row and no OFF row; then count the mapped gates."
        yield _item("combinational_design_process", band, index if band == "medium" else index - 3,
                    prompt, result, checked, method, work, nudge, step)


def directory_structure():
    medium = (
        ("A directory tree has /home with 2 regular files and /home/team as a mount point containing one hidden placeholder file. Bind-mount /srv/team there; /srv/team contains 3 files and a /docs subdirectory with 2 files. Mounting hides the placeholder. How many regular-file paths are visible below /home?", 7, "The two /home files remain, and the mount exposes 3 team files plus 2 docs files; the placeholder is hidden.", "mounted-subtree replacement"),
        ("Directory /srv/u1 contains 2 files and a mountpoint /srv/u1/shared. The source /exports/shared contains 4 files in its root and 3 in its reports subdirectory. After binding /exports/shared onto /srv/u1/shared, how many file paths are visible under /srv/u1?", 9, "The two ordinary files in /srv/u1 remain. The mount exposes 4+3 source files, for 9 paths.", "bind-mount path expansion"),
        ("A filesystem has /data with 3 files outside /data/team. The team mountpoint has 2 files before mounting; its source /srv/team contains 5 files plus 2 inside /archive. After binding /srv/team onto /data/team, how many file paths are visible below /data?", 10, "The original two team files are hidden; visible count is 3+(5+2)=10.", "mountpoint visibility count"),
    )
    for index, (prompt, result, work, method) in enumerate(medium, 1):
        checked = (2 + 3 + 2, 2 + 4 + 3, 3 + 5 + 2)[index - 1]
        yield _item("directory_structure", "medium", index, prompt, result, checked, method, work,
                    "Identify which original paths are hidden by the mount.",
                    "Count unaffected paths and then the source tree visible at the mountpoint.")

    mounts = ((tuple("home/u/team".split("/")), tuple("srv/team".split("/"))),
              (tuple("home/u/team/docs".split("/")), tuple("srv/archive".split("/"))))
    symlinks = {tuple("srv/team/current".split("/")): "docs/plan",
                tuple("srv/team/shortcut".split("/")): "/srv/team/docs/plan"}
    files = {tuple("srv/team/docs/plan".split("/")): 17,
             tuple("srv/team/docs/old".split("/")): 23,
             tuple("srv/archive/plan".split("/")): 31,
             tuple("srv/archive/old".split("/")): 41}
    common = ("Files: /srv/team/docs/plan inode 17, /srv/team/docs/old inode 23, "
              "/srv/archive/plan inode 31, /srv/archive/old inode 41. Bind /srv/team "
              "onto /home/u/team, then /srv/archive onto /home/u/team/docs. In /srv/team, "
              "current is a relative symlink to docs/plan; shortcut is an absolute symlink "
              "to /srv/team/docs/plan. Relative links start at their parent, absolute links "
              "restart at /, and '..' from a mount root returns to the mountpoint parent. ")
    hard = (
        ("Paths in order: /home/u/team/docs/plan; /home/u/team/current; /home/u/team/shortcut; /home/u/team/docs/../current; /srv/team/current; /home/u/team/docs/old; /home/u/team/../team/current. How many reach inode 31?",
         ("/home/u/team/docs/plan", "/home/u/team/current", "/home/u/team/shortcut", "/home/u/team/docs/../current", "/srv/team/current", "/home/u/team/docs/old", "/home/u/team/../team/current"),
         31, ("srv/archive/plan", "srv/archive/plan", "srv/team/docs/plan", "srv/archive/plan", "srv/team/docs/plan", "srv/archive/old", "srv/archive/plan"), "mount-aware path and symlink resolution",
         "Mounted docs, relative current, docs/../current, and exiting then re-entering the team mount reach inode 31. The absolute shortcut and source path reach 17; docs/old reaches 41."),
        ("Paths: /home/u/team/current; /home/u/team/shortcut; /home/u/team/docs/old; /home/u/team/docs/../current; /home/u/team/../team/docs/plan; /srv/team/docs/plan; /home/u/team/docs/plan. How many reach inode 31?",
         ("/home/u/team/current", "/home/u/team/shortcut", "/home/u/team/docs/old", "/home/u/team/docs/../current", "/home/u/team/../team/docs/plan", "/srv/team/docs/plan", "/home/u/team/docs/plan"),
         31, ("srv/archive/plan", "srv/team/docs/plan", "srv/archive/old", "srv/archive/plan", "srv/archive/plan", "srv/team/docs/plan", "srv/archive/plan"), "mount-prefix and symlink resolution",
         "The mounted current path, docs/../current, mount re-entry, and mounted plan reach inode 31; shortcut and source plan reach 17, while docs/old reaches 41."),
        ("Paths: /home/u/team/current; /home/u/team/shortcut; /home/u/team/docs/old; /home/u/team/docs/../current; /home/u/team/../team/docs/plan; /srv/team/docs/plan; /home/u/team/docs/plan. How many reach inode 17?",
         ("/home/u/team/current", "/home/u/team/shortcut", "/home/u/team/docs/old", "/home/u/team/docs/../current", "/home/u/team/../team/docs/plan", "/srv/team/docs/plan", "/home/u/team/docs/plan"),
         17, ("srv/archive/plan", "srv/team/docs/plan", "srv/archive/old", "srv/archive/plan", "srv/archive/plan", "srv/team/docs/plan", "srv/archive/plan"), "source-versus-mounted inode resolution",
         "Only the absolute shortcut and source-tree plan reach inode 17; mounted docs paths resolve inside the archive."),
    )
    for number, (question, paths, target, certificates, method, work) in enumerate(hard, 1):
        resolved = [_resolve_mounted_path(path, mounts, symlinks, files) for path in paths]
        result = sum(inode == target for inode in resolved)
        checked = sum(files.get(tuple(path.split("/"))) == target for path in certificates)
        yield _item("directory_structure", "hard", number, common + question, result, checked, method, work,
                    "Resolve each component in order, applying the longest active mount prefix before following links.",
                    "Follow the link target and continue under the current mount namespace.")
def diagonalization_halting():
    cases = (
        ("medium", ("1010", "0111", "1100", "0001"), "For the listed four-program prediction matrix (row i predicts program i on input i), construct the diagonal disagreement bit as the opposite of each diagonal prediction. How many 1s are in that four-bit diagonal word?", 2),
        ("medium", ("11001", "00110", "10101", "01100", "11110"), "A five-by-five table records predicted halt bits; row i, column j is the prediction for program i on input j. Flip the diagonal bits to form the diagonal word. How many 1s does it contain?", 2),
        ("medium", ("001", "110", "101"), "A three-program halt-prediction table has rows 001, 110, 101. Define diagonal bit i to be 1 minus row i's bit in column i. How many diagonal-word bits equal 1?", 2),
    )
    for index, (band, rows, prompt, stated) in enumerate(cases, 1):
        diag = [int(rows[i][i]) for i in range(len(rows))]
        result = sum(1 - bit for bit in diag)
        checked = sum(row[i] == "0" for i, row in enumerate(rows))
        yield _item("diagonalization_halting", band, index if band == "medium" else index - 3,
                    prompt + f" Matrix={rows}.", result, checked, "diagonal complement construction",
                    f"The self-predictions on the diagonal are {diag}; complementing them yields {sum(1-bit for bit in diag)} ones.",
                    "Read only entries (row i, column i), then flip each bit.",
                    "A diagonal 0 becomes 1; a diagonal 1 becomes 0.")

    toy_models = (
        (("011", "110", "101"), (0, 1, 2), 1),
        (("1010", "0001", "1110", "0101"), (3, 1, 2, 0, 2), 2),
        (("11001", "00111", "10100", "01110", "10011"), (0, 1, 3, 3, 4, 2), 4),
    )
    for number, (rows, queries, d) in enumerate(toy_models, 1):
        predictions = [int(rows[d][x]) for x in queries]
        diagonal_word = [1 - int(rows[x][x]) for x in queries]
        mismatched = [
            index for index, (predicted, diagonal_bit) in enumerate(zip(predictions, diagonal_word, strict=True), 1)
            if predicted != diagonal_bit
        ]
        result = len(mismatched)
        # Contradiction is equivalent to a column's bits agreeing before the flip.
        checked = sum(rows[d][x] == rows[x][x] for x in queries)
        prompt = (f"Finite toy decider table H has H[i,j]=1 exactly when it predicts program i halts on input code j; rows and columns are indexed from 0. "
                  f"Rows={rows}. A self-referential program D has code d={d}; on input x it queries H[x,x], loops if H says 1, and halts if H says 0. "
                  f"On the input sequence {queries}, how many predictions about D in row d disagree with what D does? Count repeated queries separately.")
        yield _item("diagonalization_halting", "hard", number, prompt, result, checked,
                    "simulated diagonal execution checked by column comparison",
                    f"The predictions about D are {predictions}, while its simulated halting bits are {diagonal_word}. "
                    f"The predictions disagree on queries {mismatched} (one-based). The query x=d is necessarily a disagreement.",
                    "Compare only predictions about D with D's computed behavior.",
                    "For each listed input, flip its diagonal bit and compare against the entry in row d for that input.")


def direct_contrapositive_proof():
    # Count actual counterexamples P and not-Q; check by counting periodic
    # residue classes in the bounded interval instead of scanning every n.
    cases = (
        (8, 1, 4, {1}, -20, 40, "If n² ≡ 1 (mod 8), then n ≡ 1 (mod 4)."),
        (16, 0, 4, {0}, -25, 31, "If n² ≡ 0 (mod 16), then n ≡ 0 (mod 4)."),
        (5, 1, 5, {1, 4}, -18, 29, "If n² ≡ 1 (mod 5), then n ≡ 1 or 4 (mod 5)."),
    )
    for index, (pmod, pres, qmod, qvalues, low, high, claim) in enumerate(cases, 1):
        period = lcm(pmod, qmod)
        p = lambda n: n * n % pmod == pres
        q = lambda n: n % qmod in qvalues
        result = sum(p(n) and not q(n) for n in range(low, high + 1))
        bad_residues = [r for r in range(period) if p(r) and not q(r)]
        full, remainder = divmod(high - low + 1, period)
        checked = full * len(bad_residues) + sum((low + offset) % period in bad_residues for offset in range(remainder))
        prompt = (f"Counterexample-search the implication: {claim} Use its contrapositive (if n fails the conclusion, it must fail the premise) to identify candidates. "
                  f"For integers n={low} through {high}, how many actual counterexamples satisfy the premise but not the conclusion?")
        witnesses = [n for n in range(low, high + 1) if p(n) and not q(n)]
        yield _item("direct_contrapositive_proof", "medium", index,
                    prompt, result, checked, "bounded counterexample search and residue-period audit",
                    f"Counterexamples require n² mod {pmod}={pres} and n mod {qmod} outside {{{', '.join(map(str, sorted(qvalues)))}}}. The search finds {witnesses[:6]}{', ...' if len(witnesses)>6 else ''}; one full residue period has {len(bad_residues)} counterexample classes.",
                    "Negate the conclusion first; the contrapositive says those candidates must also negate the premise.",
                    "Check both conditions on each candidate, then count only values satisfying premise AND not conclusion.")


def _mounted_physical_path(logical, mounts):
    matches = [(dest, source) for dest, source in mounts if logical[:len(dest)] == dest]
    if not matches:
        return logical
    dest, source = max(matches, key=lambda pair: len(pair[0]))
    return source + logical[len(dest):]


def _resolve_mounted_path(path, mounts, symlinks, files):
    pending = path.strip("/").split("/") if path != "/" else []
    logical = []
    expansions = 0
    while pending:
        component, pending = pending[0], pending[1:]
        if component in ("", "."):
            continue
        if component == "..":
            if tuple(logical) in {dest for dest, _ in mounts}:
                logical = logical[:-1]
            elif logical:
                logical.pop()
            continue
        parent = tuple(logical)
        logical.append(component)
        physical = _mounted_physical_path(tuple(logical), mounts)
        target = symlinks.get(physical)
        if target is None:
            continue
        expansions += 1
        if expansions > 16:
            raise ValueError("symlink cycle in authored case")
        logical = [] if target.startswith("/") else list(parent)
        pending = target.strip("/").split("/") + pending
    return files.get(_mounted_physical_path(tuple(logical), mounts))




def _dominators_by_fixpoint(nodes, edges, entry):
    preds = {node: {a for a, b in edges if b == node} for node in nodes}
    dom = {node: ({entry} if node == entry else set(nodes)) for node in nodes}
    changed = True
    while changed:
        changed = False
        for node in nodes:
            if node == entry:
                continue
            incoming = preds[node]
            new = {node} | (set.intersection(*(dom[p] for p in incoming)) if incoming else set())
            if new != dom[node]:
                dom[node] = new
                changed = True
    return dom


def _dominator_loops(nodes, edges, dom):
    preds = {node: {a for a, b in edges if b == node} for node in nodes}
    loops = []
    for tail, head in edges:
        if head not in dom[tail]:
            continue
        members = {head, tail}
        stack = [tail]
        while stack:
            node = stack.pop()
            if node == head:
                continue
            for pred in preds[node]:
                if pred not in members:
                    members.add(pred)
                    stack.append(pred)
        loops.append(members)
    return loops


def dominators_loops():
    cases = (
        ("medium", "Edges: entry→a, a→b, a→exit, b→c, c→a, c→exit. A natural loop is formed by a back edge whose head dominates its tail. Count total node/loop memberships.", ("entry", "a", "b", "c", "exit"), (("entry","a"),("a","b"),("a","exit"),("b","c"),("c","a"),("c","exit")), 3),
        ("medium", "Edges: entry→a, a→b, a→exit, b→c, c→b, c→exit. Count node/loop memberships over all natural loops (a node in two loops would count twice).", ("entry", "a", "b", "c", "exit"), (("entry","a"),("a","b"),("a","exit"),("b","c"),("c","b"),("c","exit")), 2),
        ("medium", "Edges: entry→a, a→b, a→exit, b→c, c→d, d→b, d→exit. Using dominance to identify the back edge, how many total node/loop memberships are in the natural loops?", ("entry", "a", "b", "c", "d", "exit"), (("entry","a"),("a","b"),("a","exit"),("b","c"),("c","d"),("d","b"),("d","exit")), 3),
    )
    for index, (band, prompt, nodes, edges, stated) in enumerate(cases, 1):
        dom = _dominators_by_fixpoint(nodes, edges, "entry")
        loops = _dominator_loops(nodes, edges, dom)
        result = sum(len(loop) for loop in loops)
        # Independent dominator computation: a node dominates v iff every simple
        # entry-to-v path contains it; then use the same natural-loop definition.
        paths = {node: [] for node in nodes}
        def walk(node, seen):
            paths[node].append(set(seen) | {node})
            for a, b in edges:
                if a == node and b not in seen:
                    walk(b, seen | {node})
        walk("entry", set())
        dom2 = {node: set.intersection(*paths[node]) if paths[node] else set() for node in nodes}
        checked = sum(len(loop) for loop in _dominator_loops(nodes, edges, dom2))
        yield _item("dominators_loops", band, index if band == "medium" else index - 3,
                    prompt, result, checked, "CFG dominator and natural-loop analysis",
                    f"The dominance sets identify {len(loops)} back edge(s); their loop sizes are {[len(loop) for loop in loops]}, totaling {result} memberships.",
                    "A back edge targets a node that dominates its source.",
                    "For each such edge, walk predecessors backward to collect its natural loop, including the header.")


def generate(seed=0):
    if seed != 0:
        raise ValueError("quick_band3_c07 is deterministic and accepts seed=0 only")
    builders = (combinational_design_process, diagonalization_halting, direct_contrapositive_proof,
                directory_structure, dominators_loops)
    return [item for builder in builders for item in builder()]


if __name__ == "__main__":
    print(write_items(FAMILY, generate(seed=0)))
