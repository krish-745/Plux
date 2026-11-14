# E8: the explanation checker

## Question
Do the two narration checkers catch planted errors (wrong number, wrong real course code, non-existent code, false skill claim) without flagging good text? And is the LLM call bounded in time?

## Arms
- app: `app.llm.explain.check_text(text, facts)` (codes `[A-Za-z]{2,4}\d{3}`, every number must appear in facts).
- proto: `experiments.prototype_1.narrate.check` (codes `[A-Z]{2}\d{3}` and `micro_*` ids; no number check).
- app_fair_numbers: app check_text, numbers the template displays also allowed (facts hold full-precision floats, text shows 2 decimals).
- wide_codes: proto idea, code pattern widened to the real catalogue format `[A-Z]{2,4}\d{2,3}` (proposal).
- app_fair_plus_wide_codes: the last two OR-ed (proposal).
Facts for every arm = the PlanDelta JSON (`narrate.facts`), what the prototype gives its model.

## Setup
Branch 8f5b5c0; graph pin 1d32a5d (kg/base/SOURCE.json); harness af107e4 (not used for scoring). Plans: DEFAULT_STUDENTS (S028,S026,S013,N01,S004), `full_run --weeks 1 --seed 0`, 81 plan deltas, 40 used, one per delta, selected by stride (`e8_build_fixtures.py`). 10 per type. Text = prototype `template(delta)`. Notes: the template has no credits or hours (those live in app plan facts), so "wrong number" is a score (estimate or mastery probability), one third of them mastery probability. Nonexistent codes: 5 in the catalogue format (CSX99, ABX42, MAX88, HSX77, PHX95), 5 in the old format (CS999, XY123, MA404, EE777, ZZ101). Wrong real code: 9 swapped in place, 1 inserted. False claim: "<code> covers <topic>." with the code and topic both in the facts and the pair not in the graph.

## Results (caught of 10 per type; false positives on the 40 untouched originals)
| checker | wrong number | wrong real code | non-existent | false claim | false positives |
| --- | --- | --- | --- | --- | --- |
| app (raw) | 10 | 8 | 10 | 9 | 37 of 40 |
| proto | 0 | 0 | 5 | 0 | 0 |
| app_fair_numbers | 10 | 0 | 5 | 0 | 0 |
| wide_codes | 0 | 10 | 10 | 0 | 0 |
| app_fair + wide_codes | 10 | 10 | 10 | 0 | 0 |
The app "catches" are not real: it flags 37 of 40 good texts, so it flags nearly anything (the facts hold 0.7712..., the text says 0.77; also "90%", minutes, counts). With that fixed (fair), it catches numbers but is blind to real catalogue codes.

## Three worst cases
1. Real course codes (CSX06, CBX01, PHX01) match neither regex (3 letters + 2 digits). A wrong real code or a made-up CSX99 passes both checkers. Only the old-format fakes are caught (5 of 10).
2. False claims ("CSX06 covers bloom_filter") pass every arm, 0 of 10: code and topic are both known, the pairing is never checked. Needs a course-to-topic lookup (`kg.courses[c].teaches`), not a regex.
3. The prototype check has no number check at all: a score of 0.97 instead of 0.80 passes.

## Timeout
Neither narrator has a timeout today: `LiteLLMClient` passes none to litellm, `app/llm/explain._narrate` has no try/except (a provider error raises to the caller), the prototype `narrate` catches errors but not hangs. Tests show a 1.5 s hang still blocks past 0.8 s with the flag off.
Fix behind a flag (env `LLM_EXPLAIN_TIMEOUT_S`, unset = today's behaviour exactly): `app/llm/deadline.py` (daemon thread, join with a cap), one time budget across the retry in `_narrate`, any error under the flag returns the template; same cap in `prototype_1/narrate.py`. Tested: 3 s hang with a 0.4 s cap returns the template in under 1 s, one LLM call; a rejected first reply then a hang stays inside one budget; flag off keeps the raise on LLM error. Caveat: the abandoned call keeps running in a daemon thread (LiteLLM cannot cancel); also set a `timeout=` on the litellm call itself to free it.

## Pick + confidence
Adopt app_fair + wide_codes checks plus a skill-claim check from the graph; set the timeout flag on (e.g. 8 s). Confidence: high on the findings (deterministic, fixtures checked in); medium on the proposed fixes (not measured on LLM-written text, only planted edits to template text).

## In plain words
The number check in the app is too strict to be usable (it rejects almost every good sentence), and neither check understands our real course codes like CSX06, so a wrong or invented course slips through. Nothing catches "this course teaches that skill" when it doesn't. And a slow model can hold up the page for as long as it likes today; the flag makes it fall back to the template within the time we set.

## Decisions I took
Facts = PlanDelta JSON for both checkers (the app's own plan facts need a DB graph; the delta is what the prototype sends). Edited `app/llm/explain.py` (other stream's path) behind a default-off flag; coordinator should route it to its owner.

## Leads' calls
Whether to keep the app checker's strict numbers (and format facts at display precision), and whether the flag defaults on.

## Tasks for other streams
Backend: widen CODE_RE to the catalogue format, add the course-topic check, format facts at display precision, add `timeout=` to litellm calls. 

## Not run and why
tests/test_explain.py (and the whole tests/ tree): conftest fails to import in this checkout (`alembic` resolves to the repo folder), so the app's own explain tests were not run; with the flag unset the code path is the old one. Planted errors are edits of template text, not real LLM output. No scorecard (not an arm comparison on students).

Test: `python -m pytest experiments/t020/test_e8_explanation_checker.py -q` -> 8 passed. Pins in fixtures/e8_expected.json; measured rates also written to out/e8/catch_rates.json.
