# Anonymity check findings (run 2026-12-06 on wbs/7.4-interviews-coded)

For the tech lead. Not in my stream (D007), so filed, not fixed. `scripts/anonymity-check.sh` must pass before a submission push.

1. **Co-author trailers in commit messages:** 35 commits on main carry one (e.g. 572567c2, 36e77727, 2b15c365). Needs a history rewrite on the submission branch, so it is the tech lead's call. Check `origin/v2-final` on its own.
2. **A person's name in a path** in `experiments/t020/out/a1_log.txt` and `experiments/deterministic_engine/experiments/t020/out/a1_log.txt` (home-directory path). Delete the logs or strip the path (owner: stream 5.2).
3. **Author names inside `seed/rules/*_syllabus.jsonl`:** matches in published reading lists. Likely false positives. Add to an allowlist rather than edit source text (owner: KB stream).
4. **`pipeline/more_data_internal.py:181`:** lists the GitHub no-reply domain as a term to scrub. False positive: exclude the file or pattern.
5. **`kb/tests/test_ingest*.py`:** planted fake name, roll number and email for the privacy tests. False positives: exclude `kb/tests/`.
6. **No `.anonymity-local`:** surnames, usernames and institute names are not checked at all. Add the file (kept out of the repo).

The two interview files (`ops/insights/interviews-coded-30.json` and the interview handoff) are clean.
