---
id: D017
type: decision
owner: tech-pm
status: agreed
stream: 2
feeds: [5, 4, 1]
links: [T020, T010, I-502]
updated: 2026-11-14
---
# D017: engine picks from T020 (checks budget, struggle, review)

Decided by tech-pm on 2026-11-14, after T020's rerun (`wbs/5.1-research` f0e9041, b101a6b).

1. **Over-practice gate is +4 checks per card over the baseline, not +2.** The bar + Elo ≥ 0.85 proof rule cuts false-Proven from about 45% to 8% (sim-1) and 12% to 6.5% (sim1b), but needs about 3.5 more checks than today. Under +2, no safe arm could pass. `evals/plans/scorecard.yaml` changed with this.
2. **Struggle detection: wheel-spin** ("10 tries without 3 right in a row"). 0.7 false alarms per 100 answers against 18 for the built 2-of-3, at about 9 answers of lead time instead of 2. Lowest false-Proven of the 16 round-2 paths with bar + Elo + HLR (5.7%).
3. **Review timing: the fixed ladder** 1, 3, 7, 14, 30, 60, 120 days, locked for now. Revisit when real review data measures the spacing effect, which decides the scheduler winner (T020 spacing 1.3 vs 2.5).

**Effect.** With +4, P-best is the scorecard winner on sim1b (+0.134). On sim-1 P-B is OUT (+5.8 checks) and P-best leads (+0.074), but the verdict is still "leads' call" because round 3's results don't export correct-Proven share, reached goal or lapsed days, so the weight check flips. Stream 5 to add those metrics to `rounds.py`'s output.
