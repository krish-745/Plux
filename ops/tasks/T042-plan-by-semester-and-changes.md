---
id: T042
type: task
owner: product-lead
status: superseded
superseded_by: [T160, T162]
stream: 1
feeds: [6]
assigned_by: tech-lead
priority: high
links: [T037]
updated: 2026-12-01
---
# T042: Show the whole plan by semester, and what changed between versions

> **Superseded on 2 Dec 2026 by [T160](T160-freeze-the-wires.md), [T162](T162-wire-mvp-to-the-backend.md).** Kept for history. Its limits, dates, base and plan are not current; the tech lead's register on the base wins.

**Why:** In the 1 Dec lab session the tech lead could not see what is in semester 6 or 7, or what a change did to the plan. The Professor now talks about the long-term plan (every semester ahead, not only this week), and a typed "go ahead" now applies a change. So the screens have to show the whole plan and what moved.

**Recorded blocker:** the tech lead still needs to confirm the shared timeline contract and its delivery handoff. `wbs/6.4-unified-backend` is published and its lab pages are reference implementations.

**Reference, not design:** two dev pages on that branch show the behaviour to copy. They are plain lab pages, not the look we want.
- `/lab/plan`: the full plan for one student, every semester, done and ahead.
- `/lab`, then its **Plan** button: any plan version, and the diff between two.

**Acceptance for the product-lead-selected `/mvp` surface:**
1. **Plan, Semester tab** (`plan?tab=semester`):
   - every semester, done and ahead, with the current one marked;
   - each course with its code, name, credits, and whether it's compulsory, an elective or a slot;
   - a click on a course shows all its topics.

   Data: `GET /api/students/{sid}/plan/semester` (courses, credits, type, compulsory, topics taught, completed courses, CPI line, goal coverage). A course's full topic list is only on a dev route for now (`GET /api/admin/lab/course-topics?code=`). Ask the tech lead for a student route if you need one.
2. **What changed:** after a change is applied, show version n-1 to version n:
   - this week's topics added, removed or resized;
   - planned minutes and the weekly budget;
   - courses added or removed in each semester;
   - the goal, if it changed.

   Data: `GET /api/admin/lab/plan-diff?student_id=&a=&b=` (dev route on 6.4), plus the existing `/api/students/{sid}/history` and plan-log routes.
3. **Change cards in chat:**
   - Accept and Reject call `POST /api/students/{sid}/proposals/{id}/approve` and `/decline`.
   - A typed "go ahead" or "no" does the same from chat: the reply's intent is `approve_change` or `decline_change`, and an applied reply carries `applied.version`.
   - After either, refresh the plan views and offer "See what changed".

**Done when:**
- a student can see every semester's courses and each course's topics;
- after accepting a change, they can see exactly what moved in the week and in each semester.

Check it on S028: hours 8 to 5 gives v1 to v2, with the weekly budget going from 480 to 300 minutes and no course changes.

**Open for product-lead:**
- whether the diff sits in the chat, in the Changes tab, or both;
- how much of a course's topic list to show before "more".

## PRD v2 delivery check

**Delivery prerequisites and decisions** — [T037](T037-profiles-multi-semester.md)/[T056](T056-adobe-cases-planner-and-engine-behaviour.md)/[T058](T058-adobe-cases-explanations-and-infeasible-reply.md) timeline contract and resolve old `6.4` blocker

**Semester plan, changes and live timeline**

**Rows:** R-346. **Owner:** product-lead; tech-2/tech-pm deliver typed timelines, tech lead resolves upstream course-change dependency.
- Goal/boundary: see plan by term, preserved proof and promises, and why a change happened. Reuse `/mvp` Plan work and T042; no choice of UI variant here. Code supplies timeline, text only explains verified state.
- Paths/base: `frontend/*` on lead-selected `/mvp`; T037 snapshots, T056 decision contract, T058 words; T042 lists `6.4` blocking work whose actual handoff must be reconciled with the visible course-change branch, not assumed the same.
- Check F: JDG-17 live on fixed three-semester history; show passed core, rejected elective, goal switch/return and relevant promises; show loading, no history, stale and blocked states; refresh reproduces old/new versions, no added proof or stale claim. Compare each visible term to persisted API read.
- Handoff: UX/Adaptation. Captured replay and contract errors; unblock T093. Fallback: contract-only rendering fixtures supplied for product lead when requested.
