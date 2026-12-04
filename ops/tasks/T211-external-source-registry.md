---
id: T211
type: task
owner: product-lead
status: doing
stream: 4
approver: tech-lead
links: [T124, T224, T212, D016]
assigned_by: product-lead
updated: 2026-12-03
---
# T211: Archive identity and licence on every held external file

Run by: ext_orch

**Why:** `kg/<g>/ext/sources.json` keeps a sha256 and a label but no zip path, licence or doc type (`pipeline/ext_apply.py:76-84`), so only 15 of 6,675 zip files can be traced to a held source (gap report 2026-12-03, gap 2). The two new zips carry full manifests (`More Data V2/_index/manifest.csv`: path, field, sub_area, doc_type, licence_id, status, nc, attribution, sha256, skills).

**Do:** add `archive` (zip name), `archive_path`, `doc_type`, `licence_id`, `status` (`ship`/`ship_nc`/`link`), `attribution`, `sub_area` to each source row. Fill by sha256: hash the first zip's External members by streaming (`zipfile`, no full extract) and join; take V2 fields from its manifest. Never print file contents. Existing rows keep their ids. Any source that is a copyrighted book from the internal zips gets licence `internal_only` and is kept out of the PS §6 shipped data list (product lead, 3 Dec).

**Check first:** `kg/tests/test_ext_registry.py`: every row in `kg/*/ext/sources.json` has a sha256, an archive path that exists in the zip index, and a licence; `ship_nc` rows carry `nc: true`; `link` rows have no stored text.

**Done when:** the test passes on all graphs, and T224 reports archive → held matched by sha256 instead of by name.

**Built (3 Dec, ext_orch):** Registry fields are on every held source. 12,348 rows match the first zip by sha256; tech-1's 1,146 rows were recovered by hash. 13 tests pass. Branch `wbs/4.14-ext-combined` (9faf86ee) holds it, with question files identical to 5.27 `c96b348a`. DB checks pending: `/tmp/funda-orch-pl/DB-CHECKS-PENDING.txt`.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
