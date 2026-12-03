# T121 course facts

`seed_data/course_facts.json` has one row per internal course in the six
packaged graphs. It sits alongside `seed_data/kg/`, outside the graph export.
Rebuild it with `python -m kg.build_course_facts` from the repository root.
`kg.course_facts.is_known(code)` accepts internal and external
catalogue codes. It also accepts an alias that resolves to a catalogue code
through the optional local map produced by `course_alias.py`
(`experiments/prototype_1_3/course_alias.py:24-50`).

`fact(code, field)` returns the literal `"not published"` for an unpublished
field and raises `KeyError` for an unknown course. Published values include a
basis. For example, `fact("CSX06", "semester_offered")` returns
`{"value": "Odd", "basis": "derived from curriculum semester"}`
(`seed_data/course_facts.json`).

- `semester` is stated in the packaged curriculum. `semester_offered`
  records the parity of that curriculum semester.
- `prerequisites` lists earlier internal courses that own skills required by a
  skill taught in the course. The derivation uses at least one skill edge and
  expands topic targets to leaves. The list describes skill dependencies
  (`experiments/prototype_1_3/realdata.py:289-316`). Official academic rules
  for cases 2 and 3 remain blocked on T033 (`docs/backend/DECISIONS.md:70`).
- `delivery_mode` and `effective_date` are unpublished in the checked course
  files. Missing facts use the same literal string in the seed and the lookup.
- `source_ids` identifies material registered for the course
  (`kg/SCHEMA.md:64`). Each published field has its own `basis`.

## Baseline

| Check | Outcome before the course-facts change |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider app/planner/tests/test_adobe_cases.py --tb=short --basetemp <fresh-temp-dir>` | 11 passed, 0 failed, 0 errors. |
| `python -m pytest -q -p no:cacheprovider experiments/prototype_1_3/tests --tb=short --basetemp <fresh-temp-dir>` | 228 passed, 0 failed, 0 errors, 23 skipped. |
| `python -X utf8 -m evals data_quality --out-dir <fresh-temp-dir>` | Incomplete, exit 1. One pass, three failures (DQ-10, DQ-13, DQ-14), four partial, eight blocked, zero execution errors. |

The Windows baseline used the project virtual environment and cached pytest.
The first pytest attempts could not access the shared temporary directory
(`WinError 5`). A fresh `--basetemp` allowed both suites to run. UTF-8 mode
allowed the audit to print its report (`evals/data_quality.py:465`).
