# T020 tier 1+2: status (2026-11-15)

All eight experiments have run. Results are in `../TIER12-results.md`.

- e5: 18 runs (S028, N01). Extending to S026, S013, S004 is about 45 min: `python -m experiments.t020.e5_reviews --students S026,S013,S004 --tag rest`, with the prototype patch applied.
- e7: 171 of 171 runs and the CHECK_READY side sweep are done (`wip/e7/`).
- e12: all four runs are done and reported (`out/e12/report_raw.txt`).
- Still to do: copy TIER12-results.md to main (ops/insights) and write the handoff.
