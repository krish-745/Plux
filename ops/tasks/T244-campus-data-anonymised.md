---
id: T244
type: task
owner: tech-1
status: blocked
stream: 4
approver: tech-lead
links: [T209, T124, T126, R-369, KG-09, 03g]
feeds: [5, 6, 1]
assigned_by: tech-3 (proposed)
updated: 2026-12-04
---
# T244: Campus data, with neutral names (faculty areas, clubs, incubation cell, events)

**Why:** PRD `03g` §5 says "Yes, we collect it", and R-369 requires it. It makes two PS Appendix A personas real:
- The higher-studies student, who should be "matched to faculty whose research fits their interests".
- The startup student, who should be "pointed to the incubation cell and relevant clubs".

The organisers also said the buddy may recommend clubs if the data is in our knowledge base and doesn't identify the institute. I searched all 245 branches: no faculty, club, incubation-cell or event data exists anywhere. T209 covers support contacts and admin how-tos, not this.

**Blocked on:** the product lead's yes. The 3 Dec decision (T126, T124) says no further data collection, and that conflicts with `03g` §5. One line from the product lead settles which one wins.

**What to collect (public pages only, no login):**

| Data | What ships |
| --- | --- |
| Faculty | A neutral label plus research areas and the course codes they teach, for example "Prof. A (machine learning, robotics), teaches CSX15". No names, photos, paper titles or links. |
| Incubation cell | "The entrepreneurship cell": its programmes, application months, eligibility, and what each stage asks for |
| Clubs and competitions | "The robotics club", "a design club", "an annual hackathon": domain, activities, recruitment month |
| Events | Placement season, internship drives, fests: months only, as plan constraints |

**Do:**
1. Reuse stream 3's site scraper (`wbs/3.2-site-scraper`). Keep real snapshots, and the map from labels to real names, in the gitignored private folder only.
2. Ship JSON seed files with neutral labels, `as_of` and a masked source row (T243).
3. Link faculty areas to graph skills, so the MS goal can say "Two faculty work on {area}".
4. Run `scripts/anonymity-check.sh` on the uncompressed seed.

**Done when:** the anonymity check passes, an MS profile gets at least one faculty-area match by skill, and a founder profile's plan names the entrepreneurship cell, with the buddy saying it sits outside what it tracks.

**Codex note (4 Dec):** if Codex stops with "model at capacity" or "Reconnecting", press Esc, wait about 6 minutes, then type "continue". If it stops twice, switch model with /model, and commit after every step. Full steps: [codex capacity workaround](../handoffs/2026-12-04-codex-capacity-workaround.md).
**Tests (4 Dec):** no heavy test runs (no full suite, no green-line sweep, no container test slot). Run only the 1-2 crucial test files for your change. A Claude session (coordinator or reviewer) decides which tests are crucial; Codex doesn't pick them.
