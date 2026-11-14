# Handoff: tech-2, 2026-11-14, T020 engine paths

## What changed
- Ops: the duplicate T019 on `wbs/5.1-research` is now **T021** on main. T020 is **doing**. I-501 (A3 round 1) is on main.
- T020 phases 1 and 2 ran in `experiments/t020/` on `wbs/5.1-research` (last commit 0f6e645). Round 1 covered A3, A1, A6, A2, R1 and A4; round 2 crossed 16 paths; round 3 ran the named pipelines plus "as built today". Everything ran on sim-1 (harness 47df556) and a labelled stand-in second simulator (`sim1b`). No LLM key, so the LLM arms and P-D are "not run".
- Draft report with every table, pick and plain-words summary: `experiments/t020/T020-results.md` (I-502). **Its numbers are from before the loop fix below, so don't quote it yet.**

## Half-done (do first next time)
1. **Reruns were in flight at wrap-up** (`/tmp/.../scratchpad/rerun.sh`; the scratchpad may be gone). They follow the advisor's fixes: the loop acts on the first Proven call, CARD-11 demotion, hardest unseen check first, full-state strong-vs-weak, a measured rerun gate. Check that `experiments/t020/out/*_log.txt` are complete and `out/guess0/` and `out/spacing13|25/` exist. If not, rerun with `HARNESS_PATH=<wbs/2.2-harness checkout>`:
   - `python3 -m experiments.t020.a1_mastery`
   - `a6_struggle`
   - `rounds round2|round3 --sim sim1|sim1b --best fixed,bar_plus_elo@0.85,fixed,engine_2of3`
   - plus `T020_GUESS=0` (round 3) and `T020_SPACING=1.3|2.5` (A2).
2. **A4 run** (`.venv/bin/python -m experiments.t020.a4_replan --seeds 0 1 2 --students N01,S028,S004 --weeks 4`, about 1 h). Check whether `remediation_digest` differs between `ra4kt` and `local_patch`. If not, write "no measurable difference".
3. **Update the report from the new outputs.**
   - Early smoke on the fixed loop (sim-1, 10 students): as-built false-Proven 0.37, P-best 0.12, P-B 0.07. Strong-vs-weak now passes for all.
   - The advisor's still-open points, all to fix in the text:
     - say the Elo gate is confirmed on sim-1 only;
     - relabel KT as "fed per answer (off-design)" and withdraw "not reproduced";
     - make the A2 pick depend on the 1.3 / 2.5 spacing reruns;
     - give one A3 pick and one A6 pick in both §0 and §8;
     - the fixed diagnostic asks 5 questions, not 6;
     - show answers per run beside "reached goal";
     - save the scorecard outputs to `out/*_scorecard.txt` and paste them verbatim;
     - say the held-out seed reuses the same 63 students.
4. Then move the report to `ops/insights/I-502-t020-engine-paths.md` on main (delete the branch copy) and post it on trails #3 and #5. My login had no trail access (same blocker as T013).

## Findings that stand (with any numbers)
- The CARD-09 bar alone calls cards Proven too early. Gating it with Elo ≥ 0.85 cuts false-Proven by several times, at about +4 checks per card. That **breaks the scorecard's +2 checks gate**, so it's a leads' call.
- The scorecard has no metric for cards never proven and no outcome metric. The "+2 checks" gate rules out every strict arm. For tech-pm.
- sim-1 has no spacing effect (reviews can't hold mastery), check questions teach as much as practice, and its 0.2 guess floor is misread by logistic models. For tech-pm before the 17 Nov freeze.
- The usable-diagnosis band (±0.15) is beaten by a constant guess on this cohort (I-501). The definition needs tech-2's and the tech lead's yes; my answer is "not as defined".

## Still open (left from today's standup)
- `overlap-check` FAIL on this branch: the tracing branches (6.1, 7.1) were started from it at a880c0b, not merged into it. It looks like a false alarm in the check.
- Four decision files exist on this branch but not on main (D001, D002, D006, D010): move them to main, or delete them from the branch?

## Feeds
Stream 2 (scorecard and sim fixes), 4 (a non-CS goal map), 6 (LLM key for R1-a/b/d and P-D), 7 (`update_mastery` / `schedule_review` build later).

## Addendum (later on 14 Nov)
- Pushed: rerun outputs after the loop fix (f0e9041) and A4 re-plan results (b101a6b) on `wbs/5.1-research`. A4: per-event, local-patch and full re-plan gave identical plans (churn 0); RA4KT remediation picked different items in 7 of 9 runs with the same outcomes.
- Reviewed two outside proposals for the pipeline. Corrections made: the schedulers did not tie under weak spacing; the count is 216 topics, not 252; CARD-11 demotes on two failed reviews, not one; re-plan cadence doesn't follow from A4; fast-K Elo is only inspired by Sigfrid's estimator.
- Wrote a self-contained prompt for tier 1 (proof rule on the real graph, question-bank feasibility, fair guess-aware scoring, struggle on real counts) and tier 2 (reviews in the week, re-plan cadence, sensitivity of assumed numbers, explanation checker and timeout). It targets a new branch, `wbs/5.2-t020-tier12`, cut from `wbs/5.1-research`, and may be run on another laptop.
- **First next time:** the I-502 report update above is still not done. If the tier 1/2 branch exists, read its `TIER12-results.md` before writing I-502, so the two reports don't contradict each other.
