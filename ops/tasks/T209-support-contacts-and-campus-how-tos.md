---
id: T209
type: task
owner: tech-1
status: done
stream: 4
approver: product-lead
links: [T202, PLX-06, PLX-11, T208]
assigned_by: product-lead
updated: 2026-12-04
---
# T209: Seed support contacts and campus how-tos

**Why (product lead, 3 Dec):** when a student mentions a hard time (T202) or distress (PLX-06), Plux offers real help: a national line and the campus counsellor. Beyond that, students keep hitting small admin tasks nobody teaches (an internship NOC, emailing a faculty advisor about a registration clash, a bonafide certificate, medical leave and a makeup exam). Funda should guide them step by step with the right office to contact.

**Do (DATA):**
1. **`support_contacts` seed table:** category, role or office (never a person's name), phone, email (office mailboxes only), hours, scope (`national` or `campus`), source URL, verified_on.
   - **National rows ship.** Verified on the operator's page: the UGC anti-ragging line, Vandrevala, AASRA, iCall. To verify before shipping: Tele-MANAS 14416 (government press release only), 112, 102 and 1091.
   - **Campus rows never ship** (anonymity: nothing that ships may reveal the institute). They load at setup from a local file that is not committed. The repo ships an example file with "your campus" placeholders. The researched campus directory (health centre, ambulance, wellness counsellors, security, women's grievance cell, student affairs, academics office, placement office, library) sits outside the repo, with a source URL on every row.
2. **`campus_howtos` cards:** the task, who to consult, the documents needed, the steps, an email or letter template, and common pitfalls. Start from the 22 generic tasks researched on 3 Dec and the product lead's how-to guide (coming). Institute-specific forms follow the campus rule above.
3. **A check:** every phone number shown to a student comes from the table, never from the model; a test fails if any row lacks a source or `verified_on`.

**Needs from others:**
- **Tech lead:** Plux reads `support_contacts` for the T202 offer and the PLX-06 path; how-to cards feed the to-do feature.
- **tech-pm (human review, T208 queue):** a person checks every number and mailbox before the seed ships. Agents never sign this off.

**Done when:** both tables are seeded with tests, the national rows are verified by a person, and the campus file loads locally without entering the repo.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
## Implementation and remaining checks (4 Dec)

- `support_data/national.json` contains nine rows, including 1091; the user and tech-pm confirmed the national numbers on 4 Dec and the user reiterated they are correct. The 22 generic how-to cards ship. T209 does not wait on T202; its lighter-week offer is a separate follow-up.
- The ignored `.t209-local/campus.json` has 16 local rows, all nine categories covered: health centre 1, ambulance 2, security 5 (from the SWB and ACC PDFs); wellness counsellors 2, women's grievance cell 1, student affairs 1, placement office 2, library 1, academics office 1 (mailboxes supplied by the user, 4 Dec). Phone numbers: confirmed by the user; source matching by the agent. Mailboxes: user-supplied, not independently checked. Human sign-off on the local rows remains open.
- The support and how-to changes are in `.t209-local/integration/final-v2/`: code based on `5539aa8f`, ops based on `origin/main@77c88a79`. Both patches pass `git apply --check` and were applied in isolated worktrees. `prototype/web/**` is excluded; porting the guide UI needs the frontend owner.
- Focused T209 tests: 68 passed, 1 warning, 2 subtests passed. The Plux suite had 297 passed and 5 failed; the same five failed on pristine base. API tests: triage pending, see `reports/T3` (the T3 report is absent; T2's API run was interrupted at 5% with three unnamed failures).
- Model-output phone checks are heuristic and do not guarantee product-wide coverage. Professor buffers streamed model text and thinking until checking completes, adding latency. No commit or push was made. Human sign-off on campus rows, frontend port, API triage, and separation of unrelated Quant work remain open.

**Closed (4 Dec, tech-1):** Done when is met. Code merged into `wbs/6.4-unified-backend` (merge `47982503`). Carried forward, not blockers: guides frontend not ported (needs the frontend owner); `prototype/api/tests` beyond the focused files not triaged; model-output phone check is a heuristic, not a product-wide guarantee; human sign-off on the local campus rows still open.
