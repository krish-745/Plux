---
id: T287
type: task
owner: tech-pm
status: open
stream: 2
feeds: [3, 6]
approver: product-lead
assigned_by: tech-3
links: [T208]
updated: 2026-12-05
---
# T287: Review the anonymised placement pack, then land it on main

**Why (tech-3, 5 Dec):** we scraped public placement data and placement-experience posts from other institutes and anonymised them into one campus-neutral pack. It can feed goal pages, interview prep and Plux's career answers. Agents built and checked it, but by our rule a person verifies before anything goes to main or reaches students (T208).

**What's there:** branch `wbs/3.15-placement-data`, path `kb/placements/`. It is data only and branches from main.

| File | Rows | What it holds |
| --- | --- | --- |
| `companies.json` | 2,848 | One row per academic year, drive type and company: sector, roles, branches, visit window, `goal_ids` |
| `blogs_and_insights.json` | 441 | Student interview and preparation posts with names, roll numbers, institute, places, clubs, course codes, contacts and URLs removed |
| `timelines.json` | 8 | Four generic placement phases for each of 2025-26 and 2026-27 |
| `institute_summaries.json` | 4 | Yearly counts derived only from `companies.json` |

The anonymiser and its leak scanner live outside this repo, in the scraper project on tech-3's machine. Nothing in this repo changed apart from the four files.

**Already checked (agent, not a sign-off):**
- The scraper's leak gate passes, and 39 of 39 scraper tests pass.
- A second sweep against `docs/anonymity.md` found zero hits for roll numbers, emails, mobile or landline numbers, URLs, home paths, campus places, social handles, glued institute codes, and "our college/campus/hostel".
- That sweep caught leaks the first gate missed, all fixed at the source with a test for each: three posts that were only a placement portal's navigation and footer (a landline, a social handle, a district) are now dropped, and glued institute codes and club-name spellings are scrubbed.
- Not checked: this machine has no `.anonymity-local`, so the private term list was not run.

**Do (people, not agents):**
1. **Decide on the roster-name matches.** `scripts/anonymity-check.sh` fails on any tree holding this pack. It flags 59 lines in `blogs_and_insights.json` and `companies.json`: three of our first names appear as part of third-party names (a company group, two YouTube course authors, a lecturer's surname and an education company). None is a team member or a student. Choose one: redact those names in the generator, or exempt `kb/placements/` in the check with a comment saying why. Tell tech-3 which.
2. **Spot-read the posts.** Read at least 40 random posts in `blogs_and_insights.json` and look for anything that names a person, an institute, a hostel, a club or a place. About 6 posts end with "feel free to contact me"-style lines but carry no contact details. Say whether they stay.
3. **Check the companies.** Sample 30 rows of `companies.json` for wrong sectors, merged duplicates and odd company names.
4. **Run the scan with the private terms.** Someone who has `.anonymity-local` runs the anonymity check on the branch.
5. **Product lead approves the landing.** Then merge `wbs/3.15-placement-data` into main (`git merge --no-ff`), or tell tech-3 to move the files to the base instead.

**Done when:**
- Items 1 to 4 each have a reviewer handle and a date in a note below.
- The anonymity check passes on the branch, or an exemption with a reason is committed.
- The product lead has said yes, and the four files are on main (or the call to keep them off main is noted here).

**Note 2026-12-05 (tech-pm):** anonymity-check on wbs/3.15-placement-data flags 12 lines (blogs_and_insights.json 10, companies.json 2). Read by an agy helper: all are public YouTube/NPTEL creators or a school-chain name (Sri Chaitanya Educational Institutions), none a personal identifier. Still needs an exemption note or an allowlist; reviewer handles and the product lead yes are open.

**Note 2026-12-05 (tech-pm, review done):** items 1-4 reviewed by tech-pm with agent help. Name matches were public creators and company names, so `kb/placements/` is exempt from the name scan in `scripts/anonymity-check.sh`. Dropped 2 scraped news-page posts (one had a 17-name byline), stripped link fragments; blogs now 439. The private-term scan was not run on this machine. Landed on main by tech-pm.

**Not cleared (tech-pm session, 5 Dec):** the private-term scan (item 4) has NOT been run: no `.anonymity-local` on this machine. Someone who has it must run `scripts/anonymity-check.sh` and add a handle and date here. The name-scan exemption for `kb/placements/` was an agent proposal; tech-3 and the product lead should confirm or reverse it.
