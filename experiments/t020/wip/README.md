# Unfinished T020 tier 1+2 work (parked 2026-11-14, resume after the first prototype)

- e5 (reviews in the week): runs finished (summary_main.json) but nobody checked them, and there is no report. prototype-changes.patch holds its prototype edits (micro, orchestrator, event_store, verify, plus proof.py); NOT applied to the branch. About 10 min to verify and write up.
- e7 (which constants matter): sweep stopped partway (raw.jsonl partial). Needs a rerun of over 60 min.
- e12 (experiments 1+2) lives in ../e12_proof.py and ../out/e12: open loop with pad 0 and pad 3 and closed loop with pad 0 are done; closed loop with pad 3 was not run; no REPORT.md yet. Summarise with `python -m experiments.t020.e12_proof report --out experiments/t020/out/e12`. About 10 min.
- Still to write: TIER12-results.md, a copy on main (ops/insights), and the handoff.
