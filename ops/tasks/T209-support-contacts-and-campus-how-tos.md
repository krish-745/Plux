---
id: T209
type: task
owner: tech-1
status: open
stream: 4
approver: product-lead
links: [T202, PLX-06, PLX-11, T208]
assigned_by: product-lead
updated: 2026-12-03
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
