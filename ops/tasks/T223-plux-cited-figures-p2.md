---
id: T223
type: task
owner: product-lead
status: doing
stream: 6
approver: tech-lead
priority: P2
links: [T203, T212, T220]
assigned_by: product-lead
updated: 2026-12-03
---
# T223 (P2, build last): Plux shows a cited figure from its sources

Run by: ext_orch

**Why:** once text, linking and Quant are done, Plux should show a figure while talking ("Fig. 3.2, page 41") from a course note or an outside book.

**Do:** share T203 step 2's image store and image field (coordinate, don't fork); retrieval returns figure chunks with caption and page; a Plux tool attaches one. Figures come only from local crops: the product lead's figure runs for internal files and an OCR batch they arrange for external books. Nothing goes to an outside service except what the product lead clears. A person checks every crop shown to students first (institute names and logos), as T203 says.

**Check first:** a test that a figure chunk carries source, page, caption and a reviewed flag, and that an unreviewed crop is never returned.

**Done when:** Plux attaches a reviewed, cited figure in one internal and one external case.

**Built (3 Dec, ext_orch):** Branch `wbs/4.16-cited-figures` (51e42a76). figure.v1 contract, plus `attach_figure` behind `PLUX_FIGURES`, off by default. Only reviewed crops are returned. 0 figures are live, and 5 unreviewed samples remain. It touches `prototype/api/plux/{agent,lanes,tools}.py` (tech-3) behind the flag. Waiting: crop review, the T203 image store, and external OCR.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
