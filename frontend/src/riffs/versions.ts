import type { RiffVersion } from 'visual-riffs'

/**
 * The onboarding's riffs, oldest first; the last one is the latest. Every version listed is pinned: the one we go ahead with for its place
 * (onboarding v4 on 4 Dec 2026, the rest on 5 Dec 2026). v1 to v3 were removed. A new riff copies the latest folder (src/riffs/onboarding/vN and
 * app/riffs/onboarding/vN), changes only the copy, and appends one line here. Workflow: frontend/CLAUDE.md, "Riffs".
 */
export const versions: RiffVersion[] = [
  { label: 'Onboarding (pinned)', note: 'The onboarding we go ahead with: lanyard talk on the chat layer\'s parts, no mascot beside replies, streamed text, tool calls you can open, times, feedback.', url: '/riffs/onboarding/v4' },
  { label: 'Onboarding v5 (wired)', note: 'v4 on the real backend: every answer saved, the test-out and rapid fire on checked questions the server grades, the pass written by the model, and finish makes the student, their starting skills and the first plan.', url: '/riffs/onboarding/v5' },
  { label: 'Today v2 (pinned)', note: 'In the real /mvp shell: the deck as agentiquette\'s wheel with Plux on its top card (hold and drag to spin it till it\'s dizzy), the step under it, then Waiting on you, This week and Packs as chest slots.', url: '/riffs/today/v2' },
  { label: 'Notebook v1 (pinned)', note: 'The wires\' Shelf + Library in the real /mvp shell: everything you kept beside a shelf of books. Hover a book and it slides out and turns its cover to you, its part of the log lighting up; click and it opens beside its contents. Saves from elsewhere sit in the dev bar.', url: '/riffs/notebook/v1' },
  { label: 'Notebook v2 (pinned)', note: 'Notebook v1 aligned with PRD v2 section 3.15: remove asks first and keeps history, units in each course, closed during checks, a failed save marked Not saved yet, Download my notebook, and an edit you ask for in the dock arrives as one diff.', url: '/riffs/notebook/v2' },
  { label: 'Plan v1 (pinned)', note: 'The wires\' Trail at Today v2\'s bar: Today, This week, Semester and Degree, each scrolled through fully before a resisted pull (its pill traces a ring) steps out to the next. Goals, Exams, Every card and History in side sheets.', url: '/riffs/plan/v1' },
  { label: 'Arena v1 (pinned)', note: 'The wires\' Pre-match on Arena kit v2, in the real /mvp shell: your pass and the opponent as two cards facing each other, the tape between them (your level beside its push, the gap in amber), the roster as a rack that deals onto the stage, a slide that starts the clock, then the ripple into the room.', url: '/riffs/arena/v1' },
  { label: 'You v1 (pinned)', note: 'The onboarding pass in your hand, in the real /mvp shell: the front is what you\'d show anyone (you pick every line, saved as an image); tap it or press T and the pass and the page turn over to Plux\'s side, the record you can correct in place.', url: '/riffs/you/v1' },
]
