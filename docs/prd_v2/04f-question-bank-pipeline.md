---
part: 04f
title: The question bank pipeline
owner: tech-1 (stream 4, content and releases), tech-pm (stream 2, gates and the quality report)
read_when: "You add, generate, check, release or calibrate questions, or write an item family"
depends_on: "04-system.md §4.3 (QB ids); 03e DSY-07, DAT-07; 04e §4, §6, §7; research/02b §5; research/03a §2.10"
status: "Written 2026-11-21 under the product lead's delegation. Gate thresholds are starting guesses; tech-pm owns the bars"
---

# 4f. The question bank pipeline

The bank gates most of v2 (`04` §4.3): daily problems, mocks, levels and proof all draw on it, and about 4,900 items sit at `proposed` with none checked by a person. This part says how it grows without giving up the deterministic loop.

## 1. The rule that keeps the loop deterministic

- **The live loop picks only from a frozen, versioned release** (`bank vN`). Same student state and same version, same pick (`04e` §7). Every answer row stores the bank version.
- **Two exceptions, both safe by construction.** Item family variants (§2) may be made live, because code computes their key. Questions Plux writes in conversation are practice only, weight 0.3, never proof (`04e` §4); a good one can be promoted into the next release through the gates.

## 2. Item families (QB-01)

A family is a template plus a small program. It gives unlimited unseen variants with keys guaranteed by code, which is where the bank grows fastest for numeric, code and procedural skills.

```python
class Family(Protocol):
    id: str                      # "fam.cs.bst_insert"
    version: int
    tests: dict[str, float]      # skill id -> weight, sums to 1 (DAT-04)
    format: Literal["mcq", "msq", "numeric", "order", "code"]
    raw_difficulty: int          # 4 to 16 (04e §5)
    def generate(self, rng: Random) -> dict: ...           # the data (a list of keys to insert, a table, a matrix)
    def render(self, data: dict) -> Stem: ...              # text, options, the Board component if any (04b A.3)
    def solve(self, data: dict) -> Key: ...                # pure Python, no I/O
    def distractors(self, data: dict) -> list[Distractor]: ...   # value, signals (a prerequisite skill id or None), why
    def check(self, data: dict, key: Key) -> bool: ...     # an independent second computation where one exists
```

- **Where:** a new path proposed for stream 4 (`bank/families/<programme>/`), with a task to its owner; nothing is created here.
- **Determinism:** `rng = Random(sha256(id, version, seed))`. A variant's id is `fam:<id>@<version>#<seed>`. Live variants take `seed = sha256(student, unit, attempt_no)`, so a replay rebuilds the same item.
- **Sandbox:** families run in a subprocess with no network, a 2 s timeout and 256 MB, standard library plus SymPy only [untested limits]. A family that raises or times out is dropped from the release.
- **Admission test:** each family ships with a unit test that pins 20 seeds to their keys, and `solve` and `check` agree on 1,000 seeds.
- **Weight:** 0.5 until the family has 10 counted answers across its variants, then 1.0 (`04e` §4).
- **Board link:** a family whose `render` names a checked Board component (`04b` A.3) gives the Board its "On your own" variant for free (BT-11).

## 3. What to make first (DSY-07)

**The generation queue**, one per programme, recomputed at each release:

priority(skill) = need(skill) × (1 + direct dependents(skill))

for every skill whose practice unit has fewer than 3 `machine-checked` quick items. need is the goal's `needs` weight (max over the student population's goals in that programme); for ME and Econ, 1 + the skill's later-semester dependents. Direct dependents count `requires` edges in, at depth 1 (DAT-01). Ties break on id.

**Tiers, in order of trust** (`research/02b` §5.2):

| Tier | Source | Key from | First targets |
| --- | --- | --- | --- |
| Q1 | Past papers, tutorials, assignments | A model solves, G3 and G4 confirm | ME and Econ: 2,214 department questions with no key |
| Q2 | Families and parametric variants | Code | Numeric and procedural CS, maths and ME skills |
| Q3 | Derived from one note or licensed resource | Model, grounded in the cited chunk | Empty units that have notes |
| Q4 | Rubric tasks (Founder, Designer) | Rubric, graded as `04e` §9 | The 0-question goals |
| Q5 | Live in conversation | Model | Practice only |

**Distractors carry a diagnosis.** Every MCQ option is `{label, correct, signals, why}`. `signals` must be a direct `requires` prerequisite of a tested skill or null; the build rejects any other id. Picking a signalling option logs a misconception event on that prerequisite, and DAT-03's walk-back can fire on the first miss instead of the second.

## 4. The gates (QB-02, QB-05)

A release runs every gate on every new or changed item and on a stored key when its text changes. Starting thresholds are [untested]; tech-pm sets the bars.

| Gate | Check | Pass when | Runs on | Model calls per item |
| --- | --- | --- | --- | --- |
| G1 Shape | Schema; one key on an MCQ; options distinct; `needs_figure` set when the text says "figure", "shown", "circuit below" or "part (a)" with no image (R-039) | All rules hold | All | 0 |
| G2 Grounding | Cites a note chunk; the stem's key terms appear in it; one yes/no call "does this chunk support this key?" | Both pass | Q3, Q4 | 1 |
| G3 Two blind solves | Luna and Terra at low effort solve without the key | Both match (numeric within a relative 10⁻⁶ or the stated rounding; MCQ exact) | Q1, Q3 | 2 |
| G4 Code check | SymPy for numeric and symbolic; unit tests for code; the family's `check` | Pass | Q1 and Q2 numeric and code | 0 |
| G5 One right answer | A judge scores every option 0 to 10, twice, options shuffled | The key leads the next option by 3 or more both times | MCQ, MSQ | 2 |
| G6 Not a duplicate | Cosine on the 768-dimension vectors (threshold re-tuned at 768) against the unit's bank; token Jaccard | Cosine < 0.92 and Jaccard < 0.8 | All | 0 (embedding only) |
| G7 Model examinees | Luna, Terra and Sol at none, low and medium effort answer the item | Not answered wrong by all 9 (held for a person); not "weaker cells beat stronger" by 3 or more (suspect) | New items | 9 |
| G8 Person sample | A stratified 10% per release in the admin review queue | Sampled error ≤ 3%, else the release fails (M-31) | All | 0 |
| G9 After launch | Item health (`04e` §6): share correct, point-biserial, 2 student reports | Not flagged | Live bank | 0 |

**Why these.** Measured on our own keys (715 sampled): about 1% wrong keys, about 9% unusable as they stand, 15% of past papers, mostly missing figures (`research/02b` §5.4); G3 caught every confirmed wrong key in that sample (n = 6 wrong or incomplete keys of 715, so a small base). A GPT-4 majority answer agreed with the key on 97.9% of 1,335 medical-education MCQs (arXiv 2412.01955), which is why two blind solvers are the floor, not one. G7's pass pattern seeds difficulty (`04e` §6); model-examinee patterns correlated with real students at up to ρ 0.59 in isomorphic physics banks (arXiv 2602.05114, abstract), and simulated classrooms fit with IRT reached r 0.75 to 0.82 (arXiv 2601.09953), so the seed's variance stays wide (1.0).

**Plan for about half to fail** on raw generated items (`research/02b` §5.3) and measure our own rate on the first batch.

## 5. Trust and releases

- **Trust ladder** (R-026): `proposed` → `machine-checked` (G1 to G7 pass) → `person-checked` (in a passed G8 sample) → `calibrated` (30 counted answers, `04e` §6). Only `machine-checked` or better proves. A key that fails is retired, never fixed silently (QB-05).
- **A release** is `build.py --release` (stream 4) writing a manifest: version, item counts per tier and status, the gate report (counts passing and failing each gate), the quality table of `research/02b` §5.4 on a fresh sample (R-047, KG-19), the difficulty band of each item, and the sha of the bank file. `build.py --load` loads one version; admin shows which is live.
- **Bands are frozen per version** (MOD-07). A new version may move an item's band; old answers keep the band they were given.
- **Student-written items** (DAT-07) enter as `proposed` with no author field and go through the same gates plus the admin queue; they never count as their author's proof.

## 5b. The fast lane and the go/no-go (the bank is on the critical path)

Proof needs `machine-checked` items, and today none are. So:

- **By 25 Nov, a fast lane for keyed past-paper and `derived` items:** G1 + G3 + G4 only grants `machine-checked`. G5 to G7 run after and can demote. This puts proof on screen in S2.
- **27 Nov go/no-go** (tech-pm and tech-1): the release report's share of deep-goal units at 3 or more machine-checked quick items. At 60% or more, the D019 switch applies (`04e` §1). Below it, fast-K stays, thin units show DAT-02's honest card, and the demo leads with the units that pass.
- **29 Nov** stays the date for R-027 on every deep-goal unit.

## 6. Founder and Designer

No past papers, so Q1 and Q2 don't apply. Q3 on the CC0 and CC-BY material already linked, and Q4 rubric tasks ("Here is a pricing page. Which metric would you track first, and why?"). Each Q4 rubric needs a gold set of 20 hand-scored answers before its grader is trusted (`research/02b` §5.5), and grades follow `04e` §9. Until then those cards stay read-only (DAT-02).

## 7. Cost and throughput [untested; prices from `06` §6.4, to re-check]

At about 800 input and 400 output tokens a call and the read prices (Luna $0.20 / $1.20, Terra $2 / $12, Sol $4 / $20 per million), one item through G2, G3, G5 and G7 costs roughly $0.05 to $0.15, most of it G7's Sol cells and reasoning tokens. About 2,000 items for R-027 is therefore about $100 to $300. **To keep inside S2**, G7 runs on Luna and Terra only (6 cells) until 29 Nov, and Sol's 3 cells are added in S3 if the budget allows (proposed cut, Q-BANK-COST). A batch of 500 items runs offline in about an hour at 10 calls in flight [untested].

## 8. Failure modes

| Failure | Guard |
| --- | --- |
| Two solvers share a blind spot | G4 where code can check; G8's person sample puts a number on it |
| A family's code is wrong in the same way twice | `check` must be an independent method where one exists (simulate the insert, not re-read it); the 20 pinned seeds are reviewed by a person once |
| A generated item leaks its answer in the stem | G5 and G7 (every cell right at no effort is a flag) |
| Near-copies flood a unit | G6; at most 3 variants of one family per unit in a release's fixed set [untested] |
| An item needs a figure it doesn't have | G1's `needs_figure`; held from selection (R-039) |
| A release lowers quality | The quality report compares with the last release; a rise in sampled error fails it |
| The institute's original course code is inside a stored solution | The anonymity check reads decompressed seeds before submission (`10` §10.5) |

## 9. Evals (bars in `06` §6.9)

| Mechanism | Eval | Bar |
| --- | --- | --- |
| Families | Pinned seeds; `solve` against `check` on 1,000 seeds | 100% |
| Gates | A planted-fault fixture: 20 wrong keys, 10 ambiguous MCQs, 10 duplicates, 10 missing figures | G3 or G4 catch all 20 wrong keys; G5 ≥ 8 of 10; G6 10 of 10; G1 10 of 10 |
| Release | Same inputs, same release sha | Byte-identical |
| Coverage | Units per goal at 3+ machine-checked quick items (R-027) | Every deep-goal unit by 29 Nov |
| Distractor tags | Every `signals` id is a direct prerequisite | 100% at build |
| Queue | The top 50 of the queue are all empty or thin units with dependents | 100% |
