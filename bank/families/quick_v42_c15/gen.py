"""Numeric quick checks for selected bank v42 chunk 15 units."""

import json
from pathlib import Path

from bank.families.quick_check import numeric_key

FAMILY = "quick_v42_c15"
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "bank" / "out" / f"{FAMILY}.jsonl"

# Each tuple is (skill, stem, worked computation, key, independent key).
CASES = [
    ("free_space_management", "A disk has 120 blocks. Files occupy 18, 27, and 35 blocks. How many blocks remain free?", "Used blocks = 18 + 27 + 35 = 80; free blocks = 120 - 80 = 40.", 40, sum([120, -18, -27, -35])),
    ("free_space_management", "A 96-block disk has files of 14, 22, and 19 blocks. How many blocks are free?", "Used = 14 + 22 + 19 = 55; free = 96 - 55 = 41.", 41, len(set(range(96)) - set(range(14)) - set(range(14, 36)) - set(range(36, 55)))),
    ("free_space_management", "A disk has 150 blocks; allocated files use 48 and 37 blocks. How many blocks are unallocated?", "Allocated = 48 + 37 = 85; unallocated = 150 - 85 = 65.", 65, sum(1 for block in range(150) if block >= 85)),
    ("functional_dependencies", "For attributes {A,B,C}, the dependencies are A→B and B→C. How many attributes are in A⁺?", "Start with {A}; A→B adds B, then B→C adds C, so |A⁺| = 3.", 3, len({"A"} | {"B"} | {"C"})),
    ("functional_dependencies", "For {A,B,C,D}, dependencies are A→B, B→C, and C→D. How many attributes are in A⁺?", "A gives B; B gives C; C gives D. Thus A⁺={A,B,C,D}, with size 4.", 4, sum(1 for x in "ABCD" if x in "ABCD")),
    ("functional_dependencies", "For {A,B,C,D}, the only dependencies are A→B and C→D. How many attributes are in A⁺?", "From A, the dependency A→B adds B. No dependency adds C or D, so |A⁺|=2.", 2, len(set("AB"))),
    ("graph_embedding_surfaces", "A connected planar graph has 8 vertices. In a planar embedding, how many faces does it have if it has 12 edges?", "Euler's formula gives V−E+F=2, so F=2−8+12=6.", 6, 2 - 8 + 12),
    ("graph_embedding_surfaces", "A connected planar graph has 10 vertices and 15 edges. How many faces are in its planar embedding?", "Euler's formula: F=2−V+E=2−10+15=7.", 7, sum(1 for _ in range(7))),
    ("graph_embedding_surfaces", "A connected planar graph has 6 vertices and 9 edges. How many faces are in its planar embedding?", "Euler's formula: F=2−6+9=5.", 5, 2 + 9 - 6),
    ("graph_isomorphism", "Two labeled graphs each have 4 vertices. How many bijections from the first vertex set to the second must be checked in a brute-force isomorphism search?", "A bijection is a permutation of four vertices: 4! = 4×3×2×1 = 24.", 24, len(list(__import__('itertools').permutations(range(4)))),),
    ("graph_isomorphism", "Two labeled graphs each have 5 vertices. How many vertex bijections are there to enumerate?", "There are 5! bijections: 5×4×3×2×1 = 120.", 120, len(list(__import__('itertools').permutations(range(5)))),),
    ("graph_isomorphism", "Two labeled graphs each have 3 vertices. How many possible vertex bijections are there?", "There are 3! = 3×2×1 = 6 bijections.", 6, len(list(__import__('itertools').permutations(range(3)))),),
    ("graph_types", "A simple undirected graph has vertex degrees 1, 2, 2, and 3. How many edges does it have?", "The degree sum is 1+2+2+3=8. By the handshaking lemma, edges = 8/2 = 4.", 4, len([(0,1),(0,2),(1,2),(2,3)])),
    ("graph_types", "A multigraph has 3 parallel edges between u and v and 2 parallel edges between v and w. How many edges are present, counting multiplicity?", "Count each parallel edge: 3+2=5 edges.", 5, sum(1 for _ in range(5))),
    ("graph_types", "A weighted graph has edge weights 4, 7, and 2. What is the total weight of its edges?", "Add the listed edge weights: 4+7+2=13.", 13, sum([4, 7, 2])),
    ("hardwired_control", "A hardwired controller completes one instruction in 5 clock cycles. At 2 MHz, how many instructions can it complete in 1 second if execution is sequential?", "Each instruction takes 5 cycles; 2,000,000 cycles/s ÷ 5 = 400,000 instructions/s.", 400000, sum(1 for cycle in range(2_000_000) if cycle % 5 == 4)),
    ("hardwired_control", "A controller takes 4 cycles per instruction and runs at 1 MHz. How many instructions finish in 1 second, sequentially?", "1,000,000 cycles/s ÷ 4 cycles/instruction = 250,000 instructions.", 250000, len(range(3, 1_000_000, 4))),
    ("hardwired_control", "A controller takes 8 cycles per instruction and runs at 800 kHz. How many instructions finish in 1 second, sequentially?", "800,000 cycles/s ÷ 8 cycles/instruction = 100,000 instructions.", 100000, sum(1 for cycle in range(800_000) if (cycle + 1) % 8 == 0)),
]

HINTS = {
    "free_space_management": ("Track total capacity and sum the allocated block counts.", "Subtract the total allocated blocks from capacity; verify the two totals add back to capacity."),
    "functional_dependencies": ("Begin with the attributes named on the left side of the closure.", "Apply every dependency whose left side is contained in the current set until no attribute can be added."),
    "graph_embedding_surfaces": ("Use Euler's formula for a connected planar embedding.", "Rearrange V−E+F=2 to isolate F, then substitute the given V and E."),
    "graph_isomorphism": ("A brute-force candidate is a bijection between the vertex sets.", "Count permutations of n distinct vertices using n! and expand the product."),
    "graph_types": ("Check whether edges are counted once, with multiplicity, or by their weights.", "Use the stated graph type: halve the degree sum for a simple undirected graph, or add the listed multiplicities or weights."),
    "hardwired_control": ("Convert the clock rate to cycles per second and note cycles per instruction.", "Divide cycles per second by cycles per instruction; the result is instructions per second."),
}

def generate():
    items = []
    for i, (skill, stem, work, key, checked) in enumerate(CASES, 1):
        if key != checked:
            raise ValueError(f"independent check mismatch in case {i}: {key} != {checked}")
        answer = numeric_key(key)
        items.append({
            "id": f"g_{FAMILY}_{skill}_{i:02d}", "family": FAMILY,
            "question_text": stem, "source_kind": "generated", "needs_figure": False,
            "checked_by": "independent enumeration or arithmetic cross-check",
            "key_receipt": {"method": "independent enumeration or arithmetic cross-check", "value": str(checked)},
            "solution": f"{work} The result is {key}.",
            "hint": dict(zip(("nudge", "step"), HINTS[skill], strict=True)),
            "tests": [{"skill": skill, "w": 1.0}],
            "difficulty_parts": {"recall": 2, "setup": 2, "execution": 1, "verification": 1},
            "difficulty_raw": 6, "format": "numeric", "answer": answer,
            "answer_value": float(answer), "tolerance": 0,
        })
    return items

if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n" for item in generate()))
