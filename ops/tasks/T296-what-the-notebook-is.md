---
id: T296
type: decision
owner: tech-pm
status: open
stream: 6
approver: product-lead
assigned_by: tech-3
updated: 2026-12-05
links: [T295]
---
# T296: What the Notebook is, and what makes the demo

**What it is (PRD v2, 03-experience:276):** the student's own study binder. They save lines, mistakes and notes while learning; each is filed under its course and skill; Plux keeps it tidy and changes it only when asked. It's called Notebook so it isn't mixed up with the institute's class notes.

**What's built (3.14, 8b29d949):** blocks save, edit and delete on the server with versions; Make me notes drafts from class notes (`POST /notebook/draft`); the dock and Arena mock saves now reach it. Still sample: the books and their skills, Plux's tidy-up proposals, mixes, restore, and the exam one-pager.

**Mismatches with PRD v2:** proposals don't go through `propose_change` (NB-05); no restore (NB-05 undo); Goal and Mix views use a sample book list (NB-03); mixes live in the browser; the one-pager uses sample paper counts (NB-08); the "never served as proof" rule (NB-06) isn't verified; the dock doesn't read the selected block (NAV-02); notebook text feeds no model call, which NB-05 will need.

**Decision needed (product lead, with tech-pm):** which of mixes, Plux tidy-ups, restore and the one-pager make the demo. The rest stay hidden. Backend asks are in T295.

**Done when:** the call is written here and T295 is trimmed to match.
