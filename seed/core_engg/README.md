# Core engineering and GATE ME data (staged, status: proposed)

Built 4 Dec by tech-3 (stream 3). It stays here in `seed/` until tech-1 (stream 4) loads it into the graph and the bank. The ticket on main has the hand-off.

The product lead hasn't agreed to a GATE ME goal yet. PRD `10b` D2 and the 3 Dec "no further collection" call both point the other way, and the ask is on T239. Nothing here is loaded until that's settled.

## What's here

| Folder | What | Count |
| --- | --- | --- |
| `collected/` | GATE ME syllabus outline, paper pattern, PSUs that hire through GATE, MIT OCW ME courses (links and metadata only) | 133 topics, 11 PSUs, 8 OCW courses |
| `goal/` | `goal_gate_me` proposal: graph skills with need weights; a mock blueprint; syllabus topics with no skill yet | 123 skills, 10 unmapped |
| `items/` | Practice questions for 5 thin ME courses, made by `core_items.py` | 126 items over 42 skills |
| `resources/` | NPTEL ME and OCW courses mapped to ME skills. **Failed review, don't load** (see below) | 96 courses, 1,440 skill links |
| `review/` | A second model family's check of a sample (A3) | 80 rows: 56 agree, 20 disagree, 4 unsure |

## How the questions are checked
Each question in `items/core_items.py` is a real engineering problem with units, written by the team. The key is computed by the textbook formula and then a second, different way: a finite-difference solve, an RK4 simulation, bisection, a radiosity or nodal solve, numerical integration, or an enumeration. If the two disagree, the generator stops. MCQ distractors each name the mistake they catch.

An earlier lane shipped 135 template questions ("q=(a*b)/c with a=7"). A later one shipped wrong keys (a 3-2-1 fixture "restrains 3 degrees of freedom"). Both were thrown out. `test_core_engg.py` now fails on the template pattern.

Not built: GATE CS Compiler and Computer Architecture questions. All 58 of those skills already have at least 3 keyed items in `bank/out`.

## What the A3 review changed
- **Resources:** 16 of 20 sampled links were wrong. The lane gave each NPTEL course every skill of a loosely matched course, so Microrobotics was tagged with cam profiles and Aircraft Propulsion with biomass fuels. The whole file needs a redo with a per-link check; `resources/gaps.md` carries the warning.
- **Goal:** 3 off-syllabus skills were removed (3D rigid-body Euler equations, tensor-field calculus, CFD trade-offs). Two topics they covered moved to `unmapped.json`, and the aptitude logic topic now maps to `x_analytical_reasoning`. With 3 of 20 sampled weights wrong, a person should read the rest before loading.
- **Items:** 1 duplicate and 2 ambiguous stems were found and fixed. The generator now re-draws on a repeated stem, and a test checks for that.

## Hand-off to tech-1
- `goal/goal_gate_me.json` goes into `kg/me/goals.json`, and `goal/mock_gate_me.json` into `bank/mocks/blueprints/`.
- `items/*/out.jsonl` goes into `bank/families/` as families `core_mex14` … `core_mex33`.
- `resources/resources_me.jsonl`: not yet. Redo the mapping first.
- `collected/psu_gate.jsonl` goes into `seed/dated`, in the dated-exam shape.
- Leave out any row that `review/a3.jsonl` marks `disagree`.

## Check
`uv run --project kb --with pytest python -m pytest seed/core_engg -q` from the repo root. `python3 seed/core_engg/items/core_items.py` rebuilds the item files exactly.
