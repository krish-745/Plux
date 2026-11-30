# Flow exercises report

Fifteen invented products each have a screen graph, with five exercises at each difficulty. Easy graphs plant two flaws, medium graphs three, and hard graphs four. `flows.json` records the answer key as screen and kind pairs; `flows_fixed.json` contains the corresponding repaired graphs. The exercises share a list, detail, edit, help and removal structure so their differences isolate navigation and state failures.

`check.py` derives findings from screens and transitions without reading the answer key. A success screen is terminal. A non-terminal with no outgoing transition is a dead end. A form with a `submit` transition needs an outgoing error screen; a list needs an outgoing empty screen. Reachability starts at the specified start screen. For each reachable non-terminal with outgoing transitions, a back path means a path to its first breadth-first predecessor; dead ends are reported separately. A `delete` or `pay` transition must lead directly to a confirm screen. These conventions describe this exercise's graph vocabulary; alternate triggers or terminal kinds require extending the checker.

`score(flow, student_flags)` takes dictionaries with `kind` and `screen`, deduplicates flags, validates them, and reports found, missed, false flags, recall and precision. Zero denominators yield zero. Regenerate both JSON files with `kb/.venv/Scripts/python.exe bank/scripts/flows/generate.py`.

Verification:

- `kb/.venv/Scripts/python.exe -m pytest -q bank/scripts/flows bank/test_common.py -p no:cacheprovider`: 9 passed in 0.09s.
- `kb/.venv/Scripts/python.exe -m pytest -q bank -p no:cacheprovider`: 82 passed in 1.94s.

Commit: `bank: add flow review exercises (tech-1)`.
