/**
 * What PRD v2 still needs from design, view by view. Generated from `ops/design-gaps-prd-v2.md` (section 2) on
 * 2026-11-30; regenerate when that note changes, don't edit rows here. The review strip and the Studio read it.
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
        "status": "Partial",
        "rows": "PLX-01, R-041",
        "lacking": "\"Meet your professor\" exists; no fixed \"Plux is an AI\" line; still says professor",
        "pri": "D0"
      },
      {
        "id": "onboarding-teach-a-junior-opener-and-test-out",
        "name": "Teach-a-junior opener and test-out",
        "status": "Missing",
        "rows": "LOOP-23, R-021",
        "lacking": "The first screen after hello. 3-question test-out on the named topic, first proof under 3 min. Needs a \"claim nothing\" path to a micro-lesson",
        "pri": "D0"
      },
      {
        "id": "onboarding-rapid-fire",
        "name": "Rapid fire",
        "status": "Partial",
        "rows": "LOOP-20, LOOP-21, R-020",
        "lacking": "check step has 2 questions. Needs 3 to 8, early stop, no score shown, voice or text, a \"found one gap\" moment",
        "pri": "D0"
      },
      {
        "id": "onboarding-goal-pick-not-sure-yet",
        "name": "Goal pick, \"Not sure yet\"",
        "status": "Partial",
        "rows": "YAP-01",
        "lacking": "Goal tiles exist. \"Not sure yet\" must open Just talk and end in 2 or 3 trial journeys",
        "pri": "D1"
      },
      {
        "id": "onboarding-interest-vs-evidence-fit-band",
        "name": "Interest vs evidence, fit band",
        "status": "Missing",
        "rows": "IVE-01, R-022, R-340",
        "lacking": "Side-by-side per goal, no fit score; \"how much your courses cover\"",
        "pri": "D1"
      },
      {
        "id": "onboarding-when-then-moment-week-target",
        "name": "When-then moment, week target",
        "status": "Missing",
        "rows": "WHEN-01, ECO-04, R-160",
        "lacking": "Moment chips (\"after dinner\"), 2 to 7 proof-days a week",
        "pri": "D2"
      },
      {
        "id": "onboarding-first-screen-is-a-question",
        "name": "First screen is a question",
        "status": "Missing",
        "rows": "LOOP-28, R-197",
        "lacking": "Every later open starts on one loaded question, with \"Not now\"",
        "pri": "D1"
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
        "status": "Partial",
        "rows": "NAV-07, R-227",
        "lacking": "Today has hand cards, Coming up, change cards, readiness. PRD wants one question, one next step, one \"Also waiting\" line with counts, and one number (proofs this week) plus the weekly ring. Today has more than that and needs cutting down",
        "pri": "D1"
      },
      {
        "id": "today-daily-deck-swipe",
        "name": "Daily Deck (swipe)",
        "status": "Missing",
        "rows": "DLY-01 to DLY-07, R-032, R-031",
        "lacking": "Swipe cards: recall, teach-back, chocolate problem, outside check-in, insider, quest. Confidence tap. Finished-deck state. Exam-week quiet",
        "pri": "D0"
      },
      {
        "id": "today-proactive-to-dos",
        "name": "Proactive to-dos",
        "status": "Partial",
        "rows": "TODO-01 to TODO-04, R-038, R-125",
        "lacking": "Coming up rows exist. Needs the to-do card (kind, why, place, time, how it's checked), Accept / Skip this with a reason, \"Why this?\", and the return check",
        "pri": "D0"
      },
      {
        "id": "today-comeback",
        "name": "Comeback",
        "status": "Missing",
        "rows": "CMB-01 to CMB-04, R-048, R-195",
        "lacking": "\"Glad you're back\" pose, warm-up question, optional \"what got in the way?\", smaller Today. Never a missed-day count",
        "pri": "D0"
      },
      {
        "id": "today-streak-weekly-ring-stop-line",
        "name": "Streak, weekly ring, stop line",
        "status": "Partial",
        "rows": "ECO-04, ECO-06, R-035, R-156, R-196",
        "lacking": "Points and streak in the top bar. Needs the weekly ring with a 4-day target, the stop line with \"Keep going\", exam-day freeze",
        "pri": "D1"
      },
      {
        "id": "today-packs",
        "name": "Packs",
        "status": "Elsewhere (holo branch)",
        "rows": "PACK-01 to PACK-09, R-150",
        "lacking": "Holo pack opening is built. Needs charging and charged states, long-press contents, bronze, silver and gold looks, exam-week quiet",
        "pri": "D1"
      },
      {
        "id": "today-exam-countdown",
        "name": "Exam countdown",
        "status": "Partial",
        "rows": "EXM-02, R-192",
        "lacking": "A hard-coded mid-sem line. Needs real dates only, \"When's your DS mid-sem?\" ask, the after-exam \"Which topics came up?\"",
        "pri": "D1"
      },
      {
        "id": "today-continuity-lines",
        "name": "Continuity lines",
        "status": "Missing",
        "rows": "KNW-20 to KNW-29, R-313, R-314",
        "lacking": "Session-start line, promise-due chips, exam-passed chips, life-event line. One line, once, by code",
        "pri": "D1"
      },
      {
        "id": "today-weekly-reckoning",
        "name": "Weekly reckoning",
        "status": "Missing",
        "rows": "OUT-13, KNW-25, PLX-10",
        "lacking": "Monday: planned, proven, changed, one pattern, \"anything outside?\"",
        "pri": "D2"
      },
      {
        "id": "today-campus-weather",
        "name": "Campus weather",
        "status": "Missing",
        "rows": "OUT-12, R-143",
        "lacking": "\"This week is mad\" link, 5-minute dose, what slips",
        "pri": "D2"
      },
      {
        "id": "today-class-recap-ics-booking",
        "name": "Class recap, .ics, booking",
        "status": "Missing",
        "rows": "CLS-01, REM-01, REM-02, R-161, R-162, R-220",
        "lacking": "Recap card after a class; end-of-session \"Next: {moment}?\" with a download",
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
        "status": "Missing",
        "rows": "TRL-01 to TRL-07, R-037",
        "lacking": "Today's Journey is a left-to-right tree of tiles. Needs a vertical trail: stops, \"you are here\", the cup filling with readiness, head start. Q-TRAIL: does it replace Plan's main view or sit as a tab?",
        "pri": "D0"
      },
      {
        "id": "plan-trail-extras",
        "name": "Trail extras",
        "status": "Missing",
        "rows": "TRL-03 to TRL-06, TRL-08, R-157, R-207, R-225",
        "lacking": "Cup facts, the peek past the cup, the 404, letter to future you, skip list",
        "pri": "D2"
      },
      {
        "id": "plan-plan-nodes-and-cards-with-levels",
        "name": "Plan nodes and cards with levels",
        "status": "Partial",
        "rows": "MOD-01 to MOD-08, R-023, R-024, R-190, R-229",
        "lacking": "See G3. Also \"Counts for {n} goals\", \"Opens {n} cards\", \"In {n} of our {m} past papers\", the honest radar tag",
        "pri": "D0"
      },
      {
        "id": "plan-change-cards",
        "name": "Change cards",
        "status": "Partial",
        "rows": "R-014, R-254",
        "lacking": "Exist. Need plain words always, before and after, the factor that moved, Undo",
        "pri": "D0"
      },
      {
        "id": "plan-degree-skills-fork",
        "name": "Degree, Skills, Fork",
        "status": "Exists",
        "rows": "PLAN-01, v0.2 §5",
        "lacking": "Fork and Degree exist. Fit band, interest vs evidence and override (R-340 to R-343) are new",
        "pri": "D1"
      },
      {
        "id": "plan-deep-goal-maps",
        "name": "Deep-goal maps",
        "status": "Missing",
        "rows": "03g §4, KG-04",
        "lacking": "Quant, Designer, Founder, UPSC and higher-studies maps. Today only the software journey is drawn in full",
        "pri": "D1"
      },
      {
        "id": "plan-cpi-runway",
        "name": "CPI runway",
        "status": "Missing",
        "rows": "OUT-14, R-142",
        "lacking": "SPI needed per term, or \"not reachable\"",
        "pri": "D2"
      },
      {
        "id": "plan-exam-view-what-this-paper-asks",
        "name": "Exam view: what this paper asks",
        "status": "Missing",
        "rows": "EXM-03, R-199",
        "lacking": "Topics by count with the student's proof word, \"Mock this paper\"",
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
        "lacking": "8 components, 10 stock scenes, side question, Save to notes",
        "pri": "—"
      },
      {
        "id": "board-pointer-and-focus-tags",
        "name": "Pointer and focus tags",
        "status": "Missing",
        "rows": "BRD-22, BT-01 to BT-13, R-044",
        "lacking": "Pencil points at the element before the word",
        "pri": "D0"
      },
      {
        "id": "board-check-first-then-the-lesson",
        "name": "Check first, then the lesson",
        "status": "Partial (stock lessons only, one fixed question)",
        "rows": "LOOP-29",
        "lacking": "Opening check; a pass proves the card and skips the lesson; a miss starts at the right step",
        "pri": "D1"
      },
      {
        "id": "board-generated-lesson-states",
        "name": "Generated lesson states",
        "status": "Partial (loading steps; no thinking pose, no generator wired)",
        "rows": "BRD-20, R-045, R-139",
        "lacking": "\"Drawing it out\" thinking pose past 600 ms, fallback to stock without a seam, cached replay",
        "pri": "D1"
      },
      {
        "id": "board-new-components",
        "name": "New components",
        "status": "Missing",
        "rows": "BRD-21, R-140",
        "lacking": "Timeline, source quote, argument map, case card, flowchart, chart, code runner, in the Board look",
        "pri": "D1"
      },
      {
        "id": "board-level-up-moment-stamps",
        "name": "Level-up moment, stamps",
        "status": "Partial (+points float; no stamp, no level-up)",
        "rows": "ECO-09, ECO-11",
        "lacking": "\"+{points}\" and stamp after a pass; level-up moment",
        "pri": "D1"
      },
      {
        "id": "board-plux-gets-quieter-catch-it",
        "name": "Plux gets quieter, Catch it",
        "status": "Missing",
        "rows": "BRD-24, BRD-25, R-223, R-224",
        "lacking": "P2",
        "pri": "D2"
      }
    ]
  },
  {
    "id": "arena",
    "label": "Arena",
    "isNew": true,
    "screen": null,
    "views": [
      {
        "id": "arena-arena-home",
        "name": "Arena home",
        "status": "Exists",
        "rows": "03 §3.14, MOD-10, MOD-11, R-106",
        "lacking": "What's offered for this goal, past results with feedback. The place itself doesn't exist",
        "pri": "D1"
      },
      {
        "id": "arena-timed-mock",
        "name": "Timed mock",
        "status": "Exists",
        "rows": "MOCK-01, R-028",
        "lacking": "Works with a server lock in a plain kit. Needs the Board look, the results screen, Save on flagged and wrong (R-181), the sprint card on a weak mock",
        "pri": "D0"
      },
      {
        "id": "arena-practice-hints",
        "name": "Practice, hints",
        "status": "Exists",
        "rows": "R-034, R-130, R-165",
        "lacking": "Hints free on goal cards (nudge, worked step, \"just show me\"), source labels \"past paper, {year}\"",
        "pri": "D0"
      },
      {
        "id": "arena-voice-mock-interview",
        "name": "Voice mock interview",
        "status": "Partial (scripted answers, no mic)",
        "rows": "M5, R-105",
        "lacking": "Interview mode, step-out line, per-criterion report with quotes, text mode with no mic",
        "pri": "D1"
      },
      {
        "id": "arena-role-play-viva-answer-writing-teach-back",
        "name": "Role play, viva, answer writing, teach-back",
        "status": "Partial (viva and two role plays; no teach-back, no answer writing)",
        "rows": "M6 to M9, R-107 to R-110, R-371",
        "lacking": "Scenario card, 12-turn cap, rubric report",
        "pri": "D1"
      },
      {
        "id": "arena-studio-canvas-pad-sheet-talk-game",
        "name": "Studio: Canvas, Pad, Sheet, Talk, Game",
        "status": "Missing",
        "rows": "STU-01 to STU-05, M12 to M23, R-355 to R-368",
        "lacking": "Five workspaces, the report card, \"Practised\" never \"Proven\" before the gate. Build order: Game (quant), Canvas (designer), Sheet (founder)",
        "pri": "D1 (Game), D2 (rest)"
      },
      {
        "id": "arena-timed-set-ghost-run-chocolate-problem",
        "name": "Timed set, ghost run, chocolate problem",
        "status": "Missing",
        "rows": "M3, M10, R-151, R-159",
        "lacking": "\"Your best\", spoiler-free copyable result",
        "pri": "D2"
      }
    ]
  },
  {
    "id": "notebook",
    "label": "Notebook",
    "isNew": true,
    "screen": null,
    "views": [
      {
        "id": "notebook-course-notebook-slice-a",
        "name": "Course notebook (slice A)",
        "status": "Partial (closed-during-checks state not wired)",
        "rows": "NB-01 to NB-04, NB-06, R-178 to R-181, R-185",
        "lacking": "Only an in-memory \"Words and notes\" drawer. Needs the page, blocks drawn by code, live scenes, empty state, pane closed during checks",
        "pri": "D1"
      },
      {
        "id": "notebook-plux-s-edits-as-a-diff",
        "name": "Plux's edits as a diff",
        "status": "Partial (older versions can't be restored)",
        "rows": "NB-05, R-182",
        "lacking": "Proposal, diff, Accept, Decline, Edit, version history",
        "pri": "D2"
      },
      {
        "id": "notebook-make-me-notes-cheat-sheet",
        "name": "Make me notes, cheat sheet",
        "status": "Partial (download from blocks; on-screen sheet is fixed text)",
        "rows": "NB-08, NB-09, R-184, R-186",
        "lacking": "One-page download, drafts with citations",
        "pri": "D2"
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
        "status": "Partial",
        "rows": "YOU-10, R-221",
        "lacking": "\"What I know about you\" and \"Correct this\" exist. Needs the four proof words, why (\"2 passes, last 18 days ago\"), \"That's wrong\" starting a 60-second check",
        "pri": "D1"
      },
      {
        "id": "you-what-plux-knows-memory",
        "name": "What Plux knows (memory)",
        "status": "Partial",
        "rows": "KNW-33, KNW-34, YOU-12, R-305",
        "lacking": "\"What I've noticed\" exists. Needs sections, source line per row, Edit, Forget, Keep, Pick-ups and Memory switches, Forget everything with its one confirmation, the empty state",
        "pri": "D1"
      },
      {
        "id": "you-stamp-book-chalk-tiers-shop",
        "name": "Stamp book, chalk tiers, shop",
        "status": "Missing",
        "rows": "ECO-02, ECO-11, ECO-12, R-194",
        "lacking": "Stamps, tiers, wallet, shop with limits",
        "pri": "D2"
      },
      {
        "id": "you-sure-and-right-solo-rate",
        "name": "Sure and right, solo rate",
        "status": "Missing",
        "rows": "DLY-06, AIR-05, R-033, R-127",
        "lacking": "Two small reads after enough data",
        "pri": "D0 (R-033)"
      },
      {
        "id": "you-settings",
        "name": "Settings",
        "status": "Partial",
        "rows": "PLX-09, MDL-01 to MDL-04, R-046",
        "lacking": "Tone exists (VoicePick). Needs Quick, Balanced, Deep with a speed hint; model menu only when more than one model; language",
        "pri": "D0 (R-046)"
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
        "status": "Partial (no streaming, no tool step)",
        "rows": "NAV-02, R-042, R-188",
        "lacking": "Prompt bar with talk, photo and file, sample replies. Needs streaming with a tool-made card, answers about what's selected, quick capture, /btw",
        "pri": "D0 (R-042)"
      },
      {
        "id": "dock-dock-fallbacks",
        "name": "Dock fallbacks",
        "status": "Partial (blocked requests name the rule; no slow-model or out-of-words reply)",
        "rows": "R-011, R-012, R-260, R-271, R-374",
        "lacking": "Blocked request names the rule and offers the nearest option; slow or no model gets a code-led reply; \"Out of words for today\"",
        "pri": "D0"
      },
      {
        "id": "dock-changes-tray",
        "name": "Changes tray",
        "status": "Partial (on Today as a subpage; no badge)",
        "rows": "NAV-03, NAV-04, R-189",
        "lacking": "Everything Plux changed today, Accept or Undo, the one badge",
        "pri": "D1"
      },
      {
        "id": "dock-just-talk-full-screen",
        "name": "Just talk (full screen)",
        "status": "Missing",
        "rows": "YAP-01 to YAP-05, R-120, R-122",
        "lacking": "Talk mode, trial journeys, switch rehearsal with carry-over and hours",
        "pri": "D1"
      },
      {
        "id": "dock-voice-states",
        "name": "Voice states",
        "status": "Partial (listening only)",
        "rows": "VOX-01 to VOX-05, R-101 to R-104",
        "lacking": "Talk button and listening state exist. Needs reflex line, thinking, speaking, barge-in, voice failed so text takes over, spoken \"yes\" leaves the card proposed",
        "pri": "D1 (if the spike passed)"
      },
      {
        "id": "dock-off-the-record-keep-this-abuse-and-distr",
        "name": "Off the record, Keep this, abuse and distress lines",
        "status": "Missing",
        "rows": "KNW-32, KNW-35, PLX-02, PLX-06, R-303, R-306",
        "lacking": "Toggle and chip states; Steady pose",
        "pri": "D1"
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
        "status": "Elsewhere (MVP 1.1, 10 pages)",
        "rows": "R-007, R-025 to R-027, R-036, R-039, R-053, R-246",
        "lacking": "Works in a plain kit. Judges see it, so it needs one pass on hierarchy and the judge presets' before and after diff, not the Board look",
        "pri": "D1"
      },
      {
        "id": "admin-eval-lab",
        "name": "Eval lab",
        "status": "Missing",
        "rows": "EVL-01 to EVL-06",
        "lacking": "Model grid, bars, held-out, review queue. Readable tables are enough",
        "pri": "D2"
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
