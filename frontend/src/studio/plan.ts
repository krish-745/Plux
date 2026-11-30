/**
 * What PRD v2 still needs from design, view by view. Generated from `ops/design-gaps-prd-v2.md` (section 2) by
 * `node tools/gen-plan.mjs`; regenerate when that note changes, don't edit rows here. The review strip and the Studio read it.
 */
export interface PlannedView {
  id: string
  name: string
  status: string
  rows: string
  lacking: string
  pri: string
}
export interface Place {
  id: string
  label: string
  isNew: boolean
  /** The screen that exists today for this place, if any. */
  screen: string | null
  views: PlannedView[]
}

export const PLACES: Place[] = [
  {
    "id": "onboarding",
    "label": "Onboarding",
    "isNew": false,
    "screen": "welcome",
    "views": [
      {
        "id": "onboarding-hello-ai-disclosure",
        "name": "Hello, AI disclosure",
        "status": "Exists",
        "rows": "PLX-01, R-041",
        "lacking": "\"Meet Plux.\" with the fixed line \"Plux is an AI. It can be wrong…\" on /mvp; \"professor\" stays only on the frozen /",
        "pri": "—"
      },
      {
        "id": "onboarding-teach-a-junior-opener-and-test-out",
        "name": "Teach-a-junior opener and test-out",
        "status": "Exists",
        "rows": "LOOP-23, R-021",
        "lacking": "Built on wbs/1.10 (mvp/onboard.ts): teach tiles, a 3-question test-out with the first-evidence clock, and \"Nothing yet\" into a 3-minute micro-lesson",
        "pri": "—"
      },
      {
        "id": "onboarding-rapid-fire",
        "name": "Rapid fire",
        "status": "Exists",
        "rows": "LOOP-20, LOOP-21, R-020",
        "lacking": "3 to 8 questions, early stop on the first gap, dots with no score, \"Found one\" with its card. Answers are taps; voice answers are deferred (handoff)",
        "pri": "—"
      },
      {
        "id": "onboarding-goal-pick-not-sure-yet",
        "name": "Goal pick, \"Not sure yet\"",
        "status": "Exists",
        "rows": "YAP-01",
        "lacking": "\"I'm not sure yet\" opens a three-question talk (enjoy, tried, afraid) that ends in two or three trial journeys, worked out by code (trialsFrom)",
        "pri": "—"
      },
      {
        "id": "onboarding-interest-vs-evidence-fit-band",
        "name": "Interest vs evidence, fit band",
        "status": "Exists",
        "rows": "IVE-01, R-022, R-340",
        "lacking": "In Plan's Goals view (built with Plan). Day 0 has no evidence yet, so onboarding doesn't repeat it",
        "pri": "—"
      },
      {
        "id": "onboarding-when-then-moment-week-target",
        "name": "When-then moment, week target",
        "status": "Exists",
        "rows": "WHEN-01, ECO-04, R-160",
        "lacking": "Its own step after time: moment chips or a typed one, and 2 to 7 proof-days. The deck is labelled for the moment, and the ring and lapse line use the target",
        "pri": "—"
      },
      {
        "id": "onboarding-first-screen-is-a-question",
        "name": "First screen is a question",
        "status": "Exists",
        "rows": "LOOP-28, R-197",
        "lacking": "Built on wbs/1.10: the door question on Today (doorAsked), once a session, with \"Not now\"",
        "pri": "—"
      }
    ]
  },
  {
    "id": "today",
    "label": "Today",
    "isNew": false,
    "screen": "today",
    "views": [
      {
        "id": "today-today-layout",
        "name": "Today layout",
        "status": "Exists",
        "rows": "NAV-07, R-227",
        "lacking": "Built: one question, one next step, one \"Also waiting\" line with counts (deck, to-dos, changes, packs), proofs this week with the ring. See ops/handoffs/2026-12-01-prd-v2-build.md",
        "pri": "D1"
      },
      {
        "id": "today-daily-deck-swipe",
        "name": "Daily Deck (swipe)",
        "status": "Exists",
        "rows": "DLY-01 to DLY-07, R-032, R-031",
        "lacking": "Built (Today.tsx DailyDeck), plus the class recap card",
        "pri": "D0"
      },
      {
        "id": "today-proactive-to-dos",
        "name": "Proactive to-dos",
        "status": "Exists",
        "rows": "TODO-01 to TODO-04, R-038, R-125",
        "lacking": "Built (Today.tsx TodoList): card, Accept / Skip with a reason, \"Why this?\", return check",
        "pri": "D0"
      },
      {
        "id": "today-comeback",
        "name": "Comeback",
        "status": "Exists",
        "rows": "CMB-01 to CMB-04, R-048, R-195",
        "lacking": "Built, now triggered by the CMB-01 lapse line (rhythm.ts)",
        "pri": "D0"
      },
      {
        "id": "today-streak-weekly-ring-stop-line",
        "name": "Streak, weekly ring, stop line",
        "status": "Exists",
        "rows": "ECO-04, ECO-06, R-035, R-156, R-196",
        "lacking": "Ring with the week target; stop line with \"Keep going\" (points halve, ECO-10); exam and weather days excused from the gap",
        "pri": "D1"
      },
      {
        "id": "today-packs",
        "name": "Packs",
        "status": "Exists",
        "rows": "PACK-01 to PACK-09, R-150",
        "lacking": "Shelf (#today/packs): charging and charged, long-press contents, bronze, silver, gold, exam-week quiet; opens with the holo pack",
        "pri": "D1"
      },
      {
        "id": "today-exam-countdown",
        "name": "Exam countdown",
        "status": "Exists",
        "rows": "EXM-02, R-192",
        "lacking": "Header tile from real dates only, \"When's your DS mid-sem?\" ask, after-exam pick-up (R-313). Exam mode reordering the plan is deferred (handoff)",
        "pri": "D1"
      },
      {
        "id": "today-continuity-lines",
        "name": "Continuity lines",
        "status": "Exists",
        "rows": "KNW-20 to KNW-29, R-313, R-314",
        "lacking": "Exam, promise and life-event lines, one a day, by code (rhythm.ts)",
        "pri": "D1"
      },
      {
        "id": "today-weekly-reckoning",
        "name": "Weekly reckoning",
        "status": "Exists",
        "rows": "OUT-13, KNW-25, PLX-10",
        "lacking": "#today/week: day tiles, kept of planned, one pattern (3+ instances), \"anything outside?\"",
        "pri": "D2"
      },
      {
        "id": "today-campus-weather",
        "name": "Campus weather",
        "status": "Exists",
        "rows": "OUT-12, R-143",
        "lacking": "\"Slammed this week\": 5-minute dose, what slips, Undo",
        "pri": "D2"
      },
      {
        "id": "today-class-recap-ics-booking",
        "name": "Class recap, .ics, booking",
        "status": "Exists",
        "rows": "CLS-01, REM-01, REM-02, R-161, R-162, R-220",
        "lacking": "Recap cards after a timetabled class; \"Book the next one\" downloads an .ics made in the browser",
        "pri": "D2"
      }
    ]
  },
  {
    "id": "plan",
    "label": "Plan",
    "isNew": false,
    "screen": "map",
    "views": [
      {
        "id": "plan-the-trail-top-to-bottom-cup",
        "name": "The trail (top to bottom, cup)",
        "status": "Exists",
        "rows": "TRL-01 to TRL-07, R-037",
        "lacking": "Built (Trail.tsx), Plan's first view on /mvp; Q-TRAIL answered by the product lead 2026-11-30",
        "pri": "D0"
      },
      {
        "id": "plan-trail-extras",
        "name": "Trail extras",
        "status": "Exists",
        "rows": "TRL-03 to TRL-06, TRL-08, R-157, R-207, R-225",
        "lacking": "Sourced cup facts, the letter at the cup, the skip list with Add it back, the peek past the cup (scroll resists), the 404 with the next goal. Cup-full maintenance view deferred (handoff)",
        "pri": "D2"
      },
      {
        "id": "plan-plan-nodes-and-cards-with-levels",
        "name": "Plan nodes and cards with levels",
        "status": "Exists",
        "rows": "MOD-01 to MOD-08, R-023, R-024, R-190, R-229",
        "lacking": "Levels and the four words; \"Counts for\", \"Opens\", \"In n of our m past papers\" (now gated per EXM-01); the honest radar tag on every card",
        "pri": "D0"
      },
      {
        "id": "plan-change-cards",
        "name": "Change cards",
        "status": "Exists",
        "rows": "R-014, R-254",
        "lacking": "ChangeCards: plain words, before and after, the factor, Undo; the Degree move toast on Plan",
        "pri": "D0"
      },
      {
        "id": "plan-degree-skills-fork",
        "name": "Degree, Skills, Fork",
        "status": "Exists",
        "rows": "PLAN-01, v0.2 §5",
        "lacking": "Plus the Goals view: interest and evidence side by side, the fit band, the override line, \"Which do you want to test first?\" (R-340, R-342 copy, R-343)",
        "pri": "D1"
      },
      {
        "id": "plan-deep-goal-maps",
        "name": "Deep-goal maps",
        "status": "Exists",
        "rows": "03g §4, KG-04",
        "lacking": "Quant, Designer, Founder, UPSC and higher studies, drawn in Goals with stops, how each is proven, and the goal mock. Not full personas yet (handoff)",
        "pri": "D1"
      },
      {
        "id": "plan-cpi-runway",
        "name": "CPI runway",
        "status": "Exists",
        "rows": "OUT-14, R-142",
        "lacking": "Under Degree: CPI, credits, target; SPI per term or \"Not reachable\" with the best reachable target",
        "pri": "D2"
      },
      {
        "id": "plan-exam-view-what-this-paper-asks",
        "name": "Exam view: what this paper asks",
        "status": "Exists",
        "rows": "EXM-03, R-199",
        "lacking": "#map/exam, from the exam tile: topics by count, the student's proof word, years on hover, gated; \"Mock this paper\" opens a 25-minute mock in its format",
        "pri": "D1"
      }
    ]
  },
  {
    "id": "board",
    "label": "Board",
    "isNew": false,
    "screen": "board",
    "views": [
      {
        "id": "board-lesson-player-and-stock-scenes",
        "name": "Lesson player and stock scenes",
        "status": "Exists",
        "rows": "BRD-10 to BRD-14, R-043",
        "lacking": "15 components, 17 stock scenes, side question, Save to notes",
        "pri": "—"
      },
      {
        "id": "board-pointer-and-focus-tags",
        "name": "Pointer and focus tags",
        "status": "Exists",
        "rows": "BRD-22, BT-01 to BT-13, R-044",
        "lacking": "Built on wbs/1.10: focus tags in scenes/focus.ts, linted by the validator; the pencil arrives before the word",
        "pri": "—"
      },
      {
        "id": "board-check-first-then-the-lesson",
        "name": "Check first, then the lesson",
        "status": "Exists",
        "rows": "LOOP-29",
        "lacking": "Built on wbs/1.10: openCheck and missStart in scenes/arc.ts, tested in checkfirst.test.ts",
        "pri": "—"
      },
      {
        "id": "board-generated-lesson-states",
        "name": "Generated lesson states",
        "status": "Exists",
        "rows": "BRD-20, R-045, R-139",
        "lacking": "Thinking pose past 600 ms, stock fallback, and now a per-card cached replay that opens in one step, with the next two cards written ahead. R-045's 20-lesson run needs the backend writer (handoff)",
        "pri": "—"
      },
      {
        "id": "board-new-components",
        "name": "New components",
        "status": "Partial",
        "rows": "BRD-21, R-140",
        "lacking": "BRD-21's seven are built with stock scenes (scenes/wide.ts). R-140's audit kinds (graph traversal, sorting trace, probability tree, confusion matrix) are deferred, see the handoff",
        "pri": "D1"
      },
      {
        "id": "board-level-up-moment-stamps",
        "name": "Level-up moment, stamps",
        "status": "Exists",
        "rows": "ECO-09, ECO-11",
        "lacking": "The proven reveal, +points with the level-up bonus paid once (25 or 120), and the First try, Called it and Level up stamps. Other ECO-11 stamps belong to the stamp book on You",
        "pri": "—"
      },
      {
        "id": "board-plux-gets-quieter-catch-it",
        "name": "Plux gets quieter, Catch it",
        "status": "Missing",
        "rows": "BRD-24, BRD-25, R-223, R-224",
        "lacking": "P2, outside every slice (10 line 191). Deferred with its cost in the handoff",
        "pri": "D2"
      }
    ]
  },
  {
    "id": "arena",
    "label": "Arena",
    "isNew": true,
    "screen": "arena",
    "views": [
      {
        "id": "arena-arena-home",
        "name": "Arena home",
        "status": "Exists",
        "rows": "03 §3.14, MOD-10, MOD-11, R-106",
        "lacking": "Up next mock, rooms picked for the goal with the rest on request, a Studio shelf, past results with feedback",
        "pri": "—"
      },
      {
        "id": "arena-timed-mock",
        "name": "Timed mock",
        "status": "Exists",
        "rows": "MOCK-01, R-028",
        "lacking": "In the Board look: brief, the timed set with the notebook closed, results, Save on flagged and wrong (R-181), the sprint card on a weak mock. The server lock is the backend's",
        "pri": "—"
      },
      {
        "id": "arena-practice-hints",
        "name": "Practice, hints",
        "status": "Exists",
        "rows": "R-034, R-130, R-165",
        "lacking": "Hint rungs free on goal cards, \"past paper, {year}\" source labels",
        "pri": "—"
      },
      {
        "id": "arena-voice-mock-interview",
        "name": "Voice mock interview",
        "status": "Exists",
        "rows": "M5, R-105",
        "lacking": "Interview room with the voice orb, step-out line, per-criterion report with quotes, typing with no mic",
        "pri": "—"
      },
      {
        "id": "arena-role-play-viva-answer-writing-teach-back",
        "name": "Role play, viva, answer writing, teach-back",
        "status": "Exists",
        "rows": "M6 to M9, R-107 to R-110, R-371",
        "lacking": "Scenario cards, 12-turn cap, rubric report. Answer writing is the Studio's Pad; teach-back is a card in Today's deck",
        "pri": "—"
      },
      {
        "id": "arena-studio-canvas-pad-sheet-talk-game",
        "name": "Studio: Canvas, Pad, Sheet, Talk, Game",
        "status": "Exists",
        "rows": "STU-01 to STU-05, M12 to M23, R-355 to R-368",
        "lacking": "Five workspaces on Arena's home (Talk is the pitch room), a report card with code's checks and where they point, Practised until the κ gate, Save to notebook. One task each; more tasks per workspace are deferred in the handoff",
        "pri": "—"
      },
      {
        "id": "arena-timed-set-ghost-run-chocolate-problem",
        "name": "Timed set, ghost run, chocolate problem",
        "status": "Exists",
        "rows": "M3, M10, R-151, R-159",
        "lacking": "The Studio's Game: 80 items in 8 minutes, the ghost after the run, a spoiler-free result to copy. The chocolate problem is a card in Today's deck",
        "pri": "—"
      }
    ]
  },
  {
    "id": "notebook",
    "label": "Notebook",
    "isNew": true,
    "screen": "notebook",
    "views": [
      {
        "id": "notebook-course-notebook-slice-a",
        "name": "Course notebook (slice A)",
        "status": "Exists",
        "rows": "NB-01 to NB-04, NB-06, R-178 to R-181, R-185",
        "lacking": "The page filed by code in syllabus order with mastery dots, course, goal and mix shelves, the empty state. Board lines, side answers, scenes and deck misses save into it and survive a reload; a saved scene draws again with its check, as practice; the notes pane shuts during checks",
        "pri": "—"
      },
      {
        "id": "notebook-plux-s-edits-as-a-diff",
        "name": "Plux's edits as a diff",
        "status": "Exists",
        "rows": "NB-05, R-182",
        "lacking": "One proposal beside its block with Accept, Decline, Edit and Undo, and the version history with restore. The dock's propose_change is the backend's",
        "pri": "—"
      },
      {
        "id": "notebook-make-me-notes-cheat-sheet",
        "name": "Make me notes, cheat sheet",
        "status": "Exists",
        "rows": "NB-08, NB-09, R-184, R-186",
        "lacking": "Make me notes drafts from class notes as one proposal, weak skills first, every line cited, a skill with no notes says so, Decline leaves nothing. The one-page view downloads on this computer",
        "pri": "—"
      }
    ]
  },
  {
    "id": "you",
    "label": "You",
    "isNew": false,
    "screen": "you",
    "views": [
      {
        "id": "you-what-plux-thinks-you-know",
        "name": "What Plux thinks you know",
        "status": "Exists",
        "rows": "YOU-10, R-221",
        "lacking": "Four proof words with the why line, \"That's wrong\" opening a 60-second check",
        "pri": "—"
      },
      {
        "id": "you-what-plux-knows-memory",
        "name": "What Plux knows (memory)",
        "status": "Exists",
        "rows": "KNW-33, KNW-34, YOU-12, R-305",
        "lacking": "Sections, a source line per row, Edit, Forget, Keep, Pick-ups and Memory switches, Forget everything with one confirmation, the empty state",
        "pri": "—"
      },
      {
        "id": "you-stamp-book-chalk-tiers-shop",
        "name": "Stamp book, chalk tiers, shop",
        "status": "Exists",
        "rows": "ECO-02, ECO-11, ECO-12, R-194",
        "lacking": "You → Stamps and chalk: the tier from the lifetime total (100 × n², stars past 10), the stamp book with counts (Board and Game stamps collect into it), the shop with its limits; spending never lowers the tier. Kept across reloads",
        "pri": "—"
      },
      {
        "id": "you-sure-and-right-solo-rate",
        "name": "Sure and right, solo rate",
        "status": "Exists",
        "rows": "DLY-06, AIR-05, R-033, R-127",
        "lacking": "Two rings on Your proof, waiting until 20 sure answers and 5 solo tries",
        "pri": "—"
      },
      {
        "id": "you-settings",
        "name": "Settings",
        "status": "Exists",
        "rows": "PLX-09, MDL-01 to MDL-04, LANG-01, R-046",
        "lacking": "Quick, Balanced, Deep with a speed hint and the chat-only line; the model menu only with more than one model; the conversation language (English, Hinglish, Hindi) with teaching kept English; tone",
        "pri": "—"
      }
    ]
  },
  {
    "id": "dock",
    "label": "Dock",
    "isNew": false,
    "screen": "today",
    "views": [
      {
        "id": "dock-dock",
        "name": "Dock",
        "status": "Exists",
        "rows": "NAV-02, R-042, R-188",
        "lacking": "In the left agent sidebar: streaming sentence by sentence with the tool's card, answers about what's selected, quick capture with Undo, /btw side questions kept out of the thread with Keep as a note, talk",
        "pri": "—"
      },
      {
        "id": "dock-dock-fallbacks",
        "name": "Dock fallbacks",
        "status": "Exists",
        "rows": "R-011, R-012, R-260, R-271, R-374",
        "lacking": "Blocked names the rule and offers the nearest option; slow and down models get a code-led reply that says so; \"Out of words for today\" past the cap (dev flags ?dev&model=, ?dev&words=0)",
        "pri": "—"
      },
      {
        "id": "dock-changes-tray",
        "name": "Changes tray",
        "status": "Exists",
        "rows": "NAV-03, NAV-04, R-189",
        "lacking": "Today's changes from the dock, Accept or Undo on each, one badge",
        "pri": "—"
      },
      {
        "id": "dock-just-talk-full-screen",
        "name": "Just talk (full screen)",
        "status": "Exists",
        "rows": "YAP-01 to YAP-05, R-120, R-122",
        "lacking": "Talk opens full screen from the dock: \"Why is this here?\" and a switch rehearsal with carry-over and hours, never changing the plan itself. Trial journeys are in onboarding's \"I'm not sure yet\"",
        "pri": "—"
      },
      {
        "id": "dock-voice-states",
        "name": "Voice states",
        "status": "Exists",
        "rows": "VOX-01 to VOX-05, R-101 to R-104",
        "lacking": "Ready, Listening, Thinking with the reflex line, Speaking, Cut off (barge-in), No voice with typing taking over; a spoken yes never approves a change. Speech to text is the backend's",
        "pri": "—"
      },
      {
        "id": "dock-off-the-record-keep-this-abuse-and-distress-lines",
        "name": "Off the record, Keep this, abuse and distress lines",
        "status": "Exists",
        "rows": "KNW-32, KNW-35, PLX-02, PLX-06, R-303, R-306",
        "lacking": "The sidebar's Off the record switch and line (back on the record drops those turns; nothing drafted); Keep this · Not now on a sensitive thing, kept 14 days; harassment gets the fixed line and a repeat ends the turn, logged; distress goes to the counselling centre and Tele-MANAS, keeps nothing and quiets the continuity line for 24 hours",
        "pri": "—"
      }
    ]
  },
  {
    "id": "admin",
    "label": "Admin",
    "isNew": false,
    "screen": "admin",
    "views": [
      {
        "id": "admin-admin-console",
        "name": "Admin console",
        "status": "Exists",
        "rows": "R-007, R-025 to R-027, R-036, R-039, R-053, R-246",
        "lacking": "On /mvp at #admin, plain tables in five tabs. Students and clock (+1, 3, 7 or 30 days with a simulated student and an event log; injected events); judge presets for six levers with before and after, reasons and the change card that names the edit; the lever suite run live; catalogue edits that re-check plans; the question bank by trust status with the figure flag and R3 coverage; the proof rule beside its shadow. The full MVP 1.1 set (attention feed, funnel, twins, cost) is not ported, see the handoff",
        "pri": "—"
      },
      {
        "id": "admin-eval-lab",
        "name": "Eval lab",
        "status": "Exists",
        "rows": "EVL-01 to EVL-06",
        "lacking": "#admin/evals: bars that rise after two passing runs, the 12-cell model grid per call type with the default picked by code, held-out aggregates and baselines with the oracle share, and the generator-and-judge review queue. Only the lever suite runs live; the rest are sample numbers labelled so until python -m evals is connected",
        "pri": "—"
      }
    ]
  }
]

export const viewById = (id: string) => {
  for (const p of PLACES) {
    const v = p.views.find((x) => x.id === id)
    if (v) return { place: p, view: v }
  }
  return null
}
