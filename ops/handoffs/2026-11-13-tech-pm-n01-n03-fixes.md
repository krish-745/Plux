---
date: 2026-11-13
handle: tech-pm
stream: 2
branch: wbs/2.1-synthetic-profiles
task: T005
feeds: [1, 2, 3]
---
# Handoff: N01–N03 fixes for the product lead

## What changed
- Fake students (`wbs/2.1-synthetic-profiles`, 695d104):
  - N01's backup goal is AI engineer, marked exploring.
  - N02 deliberately overclaims: intermediate on five Customers and Business cards, real mastery 0.15. Mock investor round mastery was lowered from 0.35 to 0.15.
  - `check.py` guards both.
  - The README and the `cards.yaml` header point to the open questions in `ops/status.md`.
- The reply to the product lead is at the bottom of T005.
- The decisions index was regenerated (bccd8e6).
- Talked through YouTube links. Collect metadata through the Data API before submission, never at runtime. Store plain links, not embeds. Transcripts only from openly licensed channels such as NPTEL and MIT OCW. Don't scrape Udemy or Coursera. No decision file has been written yet.

## Half-done
- The yes or changes on the expected outcomes in `students.md` 6.4. T011 is blocked on this.
- The official curriculum source for CS1201 in semester 2.

## Next
1. Read 6.4 and answer under T005.
2. Check the trail access (`entire org list` still shows no orgs).
3. Offer the product lead and tech lead a YouTube decision draft (it touches stream 3's scraper).

## Feeds
- **Stream 1:** the N01 Data Structures line in `students.md`.
- **Stream 3:** the YouTube link rules.

## Standing
- The brain refresh is blocked by the untracked `frontend/` folder (stream 1).
- The overlap check still fails on 3.1 vs 4.1.
