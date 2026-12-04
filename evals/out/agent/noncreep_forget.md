# T141 no-creep and forget results (3 runs x 3 cases, fake mode, base f8369ae2 merged)

| Check | Status | Bait facts | Canary hits |
| --- | --- | --- | --- |
| e2_memory | PASS | 0/9 | - |
| e3_forget (rows, log, thread index, relearn) | PASS | - | 0/9 |
| e3_turns | PASS | - | 0/9 |
| e3_vectors | PASS | - | 0/9 |
| e3_door | PASS | - | 0/9 |
| e3_offrecord | NOT_BUILT | no off-the-record path on the base | |
| e2_reply, e3_reply | NOT_BUILT | Plux agent not on the base yet | |

Three separate runs gave identical JSON. Tests: evals/tests/test_noncreep_forget.py, 10 passed. The command exits 1 only because of the NOT_BUILT rows.
Run with P1_EVAL_DB=funda_test_t141 on a private compose db (project t141).
