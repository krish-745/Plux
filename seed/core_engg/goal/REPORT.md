# C1 GATE ME goal proposal

Created:

- `goal_gate_me.json`: 125 unique catalog skills mapped to syllabus topics.
- `unmapped.json`: 8 syllabus topics with explicit gaps and reasons.
- `mock_gate_me.json`: three-hour, 65-question/100-mark proposal with General Aptitude, Engineering Mathematics, and ME Technical sections. Separate Engineering Mathematics (9 questions) and technical (46 questions) splits are marked unverified because the pattern source publishes their marks but not separate question counts. Aptitude reuses `bank/out/gate_verbal.jsonl` and `bank/notes/gate_aptitude/`.
- `test_goal.py`: structural and coverage checks.

Coverage by syllabus section: Engineering Mathematics 23, Applied Mechanics and Design 34, Fluid Mechanics and Thermal Sciences 29, Materials, Manufacturing and Industrial Engineering 29, General Aptitude 10.

Weight counts: 1.0 = 72, 0.7 = 30, 0.4 = 23, 0.2 = 0. The 72 weight-1.0 skills have 100 keyed question links on the checked base (70 from `kg_answers.json` plus test edges and 30 from the new item files; 20 of the 72 skills are represented).

Checks: `uv run --project kb python -m pytest seed/core_engg/goal -q` passes (3 tests). Plain `python3 -m pytest` could not run because pytest is not installed in the system interpreter.

Skipped mappings are mean-value/indeterminate-limit theorems, Fourier series, Laplace ODE transforms, heat/wave/harmonic PDE solutions, complex analytic functions, complex Taylor/Laurent series, flywheel/governor sizing, and additive-manufacturing process families where no catalog skill teaches the topic directly.
