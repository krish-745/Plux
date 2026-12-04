---
id: T196
type: task
owner: tech-pm
status: doing
stream: 1
links: [T123, T145, T173, T195]
assigned_by: product-lead
updated: 2026-12-04
---
# T196: One human-label sprint for every gate that needs people

**Why:** Many gates wait on labels only people can give, and today there are zero: judged-reply κ, open-answer marks, rubric calibration, graph edges and tags, figure flags, source rights, question drafts.

**Do:**
1. One plan with every label set, its size and its owner (any teammate by handle):
   - judge calibration: about 50 replies per judged type, κ ≥ 0.6 ([T145](T145-judge-calibration-with-human-labels.md))
   - E8 open answers: 20–30 team-marked answers per kind ([T173](T173-phase-l-studio-and-open-work-marking.md))
   - Studio rubrics: 50 per rubric type, κ ≥ 0.6 and exact agreement ≥ 65%; M13: 100 answers at 0.9 ([T195](T195-studio-role-play-and-viva-assets.md))
   - G-EDGE: 50 edges per programme, 45 or more sensible; G-TAG samples ([T126](T126-graphs-for-every-programme-and-goal.md))
   - G1 figure and context flags ([T192](T192-quick-check-supply-for-every-goal.md))
   - the 14 source rows marked verify ([T124](T124-one-source-path-with-rights-checked.md))
   - learning-loop drafts ([T190](T190-review-the-learning-loop-drafts.md))
   - to-do relevance ratings ([T194](T194-real-dated-data-for-plans-and-to-dos.md))
   - Plux safety: 20 abuse prompts and 5 honest-disclosure prompts; gold graph paths; ambiguous claim matches; T089's 85 draft agent cases ([T197](T197-plux-eval-sets.md))
2. Codex lanes prepare blinded, stratified batches and score agreement; people label. Agents never label for a gate.
3. Keep tuning examples and held-out labels apart.

**Done when:**
- Every listed set has its labels, a recorded agreement score and a reviewer handle per batch.

**Data work:** the product lead runs Codex lanes that generate with a code verifier, port from a branch, or source from the manifest. People do the labels; agents never label for a gate. Stream 4 paths need tech-1's sign-off (D007). Never open or send exam papers, answer scripts or student data.

**Codex:** the product lead runs Codex lanes on this (rules in `AGENTS.md`; branch from the base, never `codex/...`). Codex never writes `frontend/` code.

**Base:** `origin/wbs/6.4-unified-backend` ([D021](../decisions/D021-one-backend-base.md), `ops/branches.md`). Run `scripts/base-check.sh` before your first commit. Merges go through the windows with the tech lead's yes (E18). `docs/backend/DECISIONS.md` and `docs/backend/PLAN.md` on the base beat any line here.

**Note 2026-12-03 (product lead):** tech-pm owns the human labelling now, including T145, T190 and T123's sample. The packs and sheets are built; people only need to label. Agents never label for a gate.
- Judge replies (T145): blinded packs on `wbs/2.20-label-packs` (059f6811); live reply gathering on `wbs/2.27-t145-live-pack` (07ccfb0a), `python -m evals.labels.gather`.
- Question drafts (T190): `python -m evals.t190.run`, then the blinded review pack and ship gate on `wbs/2.21-t190-draft-checks` (a89ecb21). Only drafts that pass the code checks and are approved by people ship, as practice, never proof.
- Graph edges and tags (T123): `evals/t123/v52/g_edge_labels.csv` (50 direct edges per programme, 45 sensible to pass) and `g_tag_labels.csv` (18 of 20) on `wbs/2.29-dq-scorecard` (0f9a6e8d). Instructions are in `evals/t123/README.md`. A second reviewer fills `label_b` for agreement.

**Note 2026-12-04 (tech-pm):** labelled on the review page (`wbs/2.30-label-review`, `evals/labels/T196-SPRINT.md`). tech-pm and the product lead labelled every item together: one consensus answer each, marked `joint`. With no independent second rating, κ isn't measured. Results on bank v55: G-TAG PASS (20/20); G-EDGE CSE PASS (45), AI & DS PASS (49), Economics FAIL (41), Mechanical FAIL (38), so the 21 bad links go to [T234](T234-fix-the-21-prerequisite-links.md). T190: all 494 reviewed, 406 approved to ship as practice, 88 rejected. The Plux packs are labelled on draft choices. The κ gates (Plux, T145 calibration) still need an independent second pass.

**Note 2026-12-04 (tech-pm), status → doing:** All sets labelled jointly and scored (see the 4 Dec note). Left: the κ gates. **Asked of the product lead:** the independent pass described on T145.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.

**Note 2026-12-04 (tech-pm):** The product lead's independent pass is done on the T145 pack and the Plux sets (65 items, labelled without seeing tech-pm's answers). Raw agreement with tech-pm's labels: T145 pilot 15 of 18, guard 13 of 26 (50%, the weak spot: 15 allow / 11 block by the product lead), help copy 1 of 1, Hindi 2 of 2, side-span 17 of 18; 48 of 65 overall (74%). **κ is not scored:** the scorer needs at least 50 items per type and the largest set has 26, so every κ is null and no gate can be called from these. Guard needs more items or a rubric look; held-out answers stay sealed and untouched. An earlier bulk first-choice file from the product-lead handle was set aside (not used) before this pass.
