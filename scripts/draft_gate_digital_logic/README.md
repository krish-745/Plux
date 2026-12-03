# Unshipped GATE Digital Logic candidate

Six original one-mark NAT items and three original two-mark MSQs fill the exact
shortage in the current original CSE mock pool. Each proposed key agrees with
a second exact computation and a fixed test. The current bank writer accepts
MCQ and numeric formats, so the draft checks the MSQs with the CSE seed shape
validator and separate option checks. The proposed items sit outside the
released CSE seed.

Run from the repository root:

```sh
python3 -B -m scripts.check_deep_goal_mocks
python3 -B -m unittest scripts.draft_gate_digital_logic.test_candidate
scratch=$(mktemp -d)
python3 -B -m scripts.draft_gate_digital_logic.regenerate --out "$scratch/forms"
```

The first command reports the tracked baseline and returns exit status 1 while its
checks are unmet. The draft command writes three form JSON files and a review bundle with the nine
original prompts and keys to a new directory outside Git worktrees. It keeps the existing technical and General
Aptitude allocations and moves one one-mark Engineering Mathematics slot into
Compiler Design. It selects eligible existing originals and all nine proposals.
Existing numeric questions must have integer keys for this draft. The proposed
fixed-point item specifies exactly three decimal places and its key is `-1.375`.
The draft tests cover item eligibility, shape, keypad entry, mark distribution,
penalties and uniqueness. The item difficulty bands are proposed. Timing and
scoring in a student session need separate verification.

Topic scope follows Section 2 of the official syllabus. The official information
brochure explains numerical entry and precision. [GATE CS syllabus](https://gate2026.iitg.ac.in/doc/GATE2026_Syllabus/CS_2026_Syllabus.pdf) ·
[GATE 2026 information brochure](https://gate2026.iitg.ac.in/doc/IB/GATE2026-IB-10102025.pdf)
