# T110 pre-check: wbs/6.4-merge-codex-rest (e8765b9a, 100 commits ahead of base 9deb8a30), 3 Dec
Own DB funda_test_t110, fake LLM. Candidate is NOT ready for the 17:00 window as it stands.
- FAIL base-check: candidate lacks the 29 newer commits on the base (merge-base 58546839). Merge the base in first.
- FAIL pytest prototype/api/tests: 991 passed, 17 failed. Same 9 test files rerun on the base (9deb8a30): 15 of the 17 fail there too (pre-existing, incl. test_egress). 2 are new on the candidate: `prototype/api/tests/test_d1_time.py::test_strong_beats_struggling`, `prototype/api/tests/test_part4_changes.py::test_the_guide_falls_back_to_the_form_with_no_model_and_answers_asides`.
- PASS pytest tests/: 86 passed, 9 skipped.
- FAIL evals.behaviour: UniqueViolation creating schema llm (`prototype/api/pgshim.py:124`), twice. Could be a test-DB race; not checked on base.
- PASS evals.journey (3 goals), PASS evals.routing 38/38.
- Privacy (paths only): PASS no local paths, keys, .env, co-author trailers, big files; no member name in added lines (the first scan's name hits in ops/tasks etc. did not reproduce).
- FAIL git identity: 61 of the 100 commits carry a non-anonymous author (34 more already on the base). `scripts/anonymity-check.sh` fails on this; needs a history rewrite before submission.
- NOTE new hosts, data references only: `docs/sources/deep-goals/source-map.yaml` (3 hosts), `evals/learning_loop/fixtures/scale_sources.json` (2 hosts). No new code egress seen, but test_egress is red on base and candidate.
