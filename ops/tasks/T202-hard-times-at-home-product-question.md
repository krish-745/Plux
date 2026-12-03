---
id: T202
type: task
owner: product-lead
status: doing
stream: 1
approver: product-lead
links: [T200, PLX-06, PLX-11, MOOD-05, "03f"]
assigned_by: tech-lead
updated: 2026-12-03
---
# T202: Product decision: a student going through a hard time at home

**Why (tech lead, 3 Dec):** a student who is going through something hard at home (a family member's illness or
surgery, money trouble, tension at home) won't learn the way they normally do. People learn worse when they're
unhappy or stretched. The tech lead wants the product to decide how Funda takes that into account, if at all. It
came up in T200: the memory gate now refuses the student's own health facts, but "my aunt is having surgery next
week, I'll miss two days" is still saved today, as a life event.

**What the PRD already says:**
- PLX-06 (`03b`): distress language goes to human help, and is never stored as a memory.
- PLX-11 (`03b`): Plux knows only what the student told her or proved. Nothing about a student's life or feelings is
  inferred from timestamps, misses or silence; a life event is acknowledged once.
- MOOD-05 (`03b`): what never triggers a mood (distress gets a steady face and no reaction).
- `03f`: memory horizons and consent for sensitive categories (the tech lead's T149 M4 lists "consent for sensitive
  categories; today they're refused").

**Questions for the product lead:**
1. Should Funda respond to a hard time at all, beyond PLX-06 (human help for distress)? Or is it out of scope?
2. If yes, does the student say it (for example a "rough week" choice they tap), or can Plux offer it when the student
   mentions it? (PLX-11 says never inferred.)
3. What changes for that student, and for how long? Options to weigh:
   - a lighter week: fewer minutes, no new topics, reviews only;
   - no lost streak or points (`03d` comebacks);
   - a gentler tone for a set time;
   - the plan's dates shift, and the change card says why in neutral words.
4. Is the life event remembered? If so, as what (a dated note that expires, never the health detail itself), and with
   what consent? Or is nothing stored, and the student re-states it?
5. What must never happen: Plux bringing it up again unprompted, any score or mastery effect, telling anyone.

**Engineering note:** whatever is decided, the engine's levers can already lighten a week (hours, deferral) through a
checked plan change; memory can hold a dated, expiring fact behind consent. What's missing is the product rule.

**Done when:** a decision row (or a PRD line in `03f`/`03b`) answers 1 to 5, and the tech lead turns it into a
ticket for the memory gate and the plan.

## Product lead's answers (3 Dec)
1. **Yes, Funda responds.** PLX-06 (distress goes to human help) stays as it is; this adds a lighter path for a hard time that isn't distress.
2. **The student says it; Plux offers.** No "rough week" button. When the student mentions a hard time, Plux offers a lighter week once, in that reply. It is never inferred (PLX-11).
3. **What changes** (the product lead delegated the detail to DATA; the tech lead may refine it):
   - A lighter week of 7 days: about half the daily minutes, reviews only, no new topics.
   - Streak and points are frozen, never lost (`03d` comebacks).
   - Plan dates shift through a checked plan change. The change card says "You asked for a lighter week", nothing more.
   - Plux's tone is steadier and gentler for those 7 days.
   - The student can end it any time, or extend it once by 7 days (14 at most). It ends on its own, shown on the plan card, not as a message about the event.
4. **Remembered as a dated note that expires**, only with consent. Plux asks once ("Want me to remember this for the week?"). The note holds only "lighter week until <date>, student asked": never the event, the family member or any health detail. It is deleted when the lighter week ends. If the student says no, nothing is stored and the plan change still applies.
5. **Never:** Plux bringing it up again unprompted; any effect on scores, mastery, proof or levels; telling anyone (there are no outbound calls, and the admin view shows only the plan change reason).
6. **Support contacts (new):** with the offer, Plux also gives the campus counsellor or wellness centre and a national line (Tele-MANAS 14416), read from a seeded support-contacts table, never from the model. Emergencies show 112 and the ambulance number. The data request is T209.
