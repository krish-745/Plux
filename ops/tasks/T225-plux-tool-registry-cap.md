---
id: T225
type: task
owner: tech-lead
status: done
stream: 6
approver: tech-lead
links: [T201, T221, E17]
assigned_by: product-lead
updated: 2026-12-04
---
# T225: Decide the Plux tool-registry cap (12 or more) before new tools land

**Why:** E17 sets 12 tool schemas (`docs/backend/DECISIONS.md`), but the default main turn now offers 13 (backend audit 3 Dec, `/tmp/funda-orch-pl/reports/S10-backend-audit.md` §D). T221 adds `learn_this` and `source_passages`, and T218 adds Quant format offers, so the count will grow.

**Do:** decide the cap, or a rule such as tools offered per turn by context, and record it as a §6 row. Add a regression test that fails when the offered schema count goes over the cap.

**Done when:** the §6 row exists and the test passes on the base.

4 Dec: the tool cap landed on the base with its regression test (`plux/tests/test_tool_cap.py`), merge 74ae3d47.
