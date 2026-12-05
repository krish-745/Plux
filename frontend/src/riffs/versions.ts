import type { RiffVersion } from 'visual-riffs'

/**
 * The onboarding's riffs, oldest first; the last one is the latest. Every version listed is pinned: the one we go ahead with for its place
 * (onboarding v4 on 4 Dec 2026, the rest on 5 Dec 2026). v1 to v3 were removed. A new riff copies the latest folder (src/riffs/onboarding/vN and
 * app/riffs/onboarding/vN), changes only the copy, and appends one line here. Workflow: frontend/CLAUDE.md, "Riffs".
 */
export const versions: RiffVersion[] = [
  { label: 'Onboarding (pinned)', note: 'The onboarding we go ahead with: lanyard talk on the chat layer\'s parts, no mascot beside replies, streamed text, tool calls you can open, times, feedback.', url: '/riffs/onboarding/v4' },
  { label: 'Notebook v2 (pinned)', note: 'Notebook v1 on PRD v2 section 3.15: remove asks first and keeps history, units in each course, a side pane beside the Board, closed during checks, a failed save marked Not saved yet, and Download my notebook.', url: '/riffs/notebook/v2' },
  { label: 'Cards v2', note: 'The whole card system from the design system (src/base/cards): the skill card, task cards on paper with a frame and clay emblem per kind, sealed Plux packs that charge on proof-days and tear open, and the Arena rooms as places with their own scenes. No art means two things.', url: '/riffs/cards/v2' },
  { label: 'Plan v3', note: 'Card-centric: big skill cards down the trail, the week as its task cards, the semester\'s topics as cards, creatures sized alike, and any card opens to its full face to tilt and put back.', url: '/riffs/plan/v3' },
  { label: 'Arena v2', note: 'Arena v1 with the skills it tests as their coins; rooms keep their icons in a tint (the isometric room scenes were dropped, lead 6 Dec).', url: '/riffs/arena/v2' },
  { label: 'Today v3', note: 'Today on the design system\'s cards: the wheel turns task cards (each kind its field and clay emblem, the skill as its creature), and the packs shelf holds the restyled pouch, whose tear lifts out the skill card itself.', url: '/riffs/today/v3' },
  { label: 'You v2', note: 'You with the design system\'s pack: the shop\'s extra pack shows the bronze pouch, and a pack opened here lifts out the skill card itself.', url: '/riffs/you/v2' },
]

/** Archived 6 Dec 2026 (product lead): superseded versions. Their routes moved to frontend/archive/routes and no longer
    open; their code stays in src/riffs because current versions still import parts of it. Onboarding v4 came back as the
    live onboarding and v5 was archived (6 Dec, tech-3 with the tech lead's call): v4 holds the round-4 work (transcript
    upload, maths in the check, typed CGPA, the in-place hand-off to Today) and v5 was an earlier wired copy. */
export const archived: RiffVersion[] = [
  { label: 'Onboarding v5 (wired)', note: 'v4 on the real backend: every answer saved, the test-out and rapid fire on checked questions the server grades, the pass written by the model, and finish makes the student, their starting skills and the first plan.', url: '/riffs/onboarding/v5' },
  { label: 'Today v2 (pinned)', note: 'In the real /mvp shell: the deck as agentiquette\'s wheel with Plux on its top card (hold and drag to spin it till it\'s dizzy), the step under it, then Waiting on you, This week and Packs as chest slots.', url: '/riffs/today/v2' },
  { label: 'Notebook v1 (pinned)', note: 'The wires\' Shelf + Library in the real /mvp shell: everything you kept beside a shelf of books. Hover a book and it slides out and turns its cover to you, its part of the log lighting up; click and it opens beside its contents. Saves from elsewhere sit in the dev bar.', url: '/riffs/notebook/v1' },
  { label: 'Plan v1 (pinned)', note: 'The wires\' Trail at Today v2\'s bar: Today, This week, Semester and Degree, each scrolled through fully before a resisted pull (its pill traces a ring) steps out to the next. Goals, Exams, Every card and History in side sheets.', url: '/riffs/plan/v1' },
  { label: 'Arena v1 (pinned)', note: 'The wires\' Pre-match on Arena kit v2, in the real /mvp shell: your pass and the opponent as two cards facing each other, the tape between them (your level beside its push, the gap in amber), the roster as a rack that deals onto the stage, a slide that starts the clock, then the ripple into the room.', url: '/riffs/arena/v1' },
  { label: 'You v1 (pinned)', note: 'The onboarding pass in your hand, in the real /mvp shell: the front is what you\'d show anyone (you pick every line, saved as an image); tap it or press T and the pass and the page turn over to Plux\'s side, the record you can correct in place.', url: '/riffs/you/v1' },
  { label: 'Cards v1', note: 'The skill card: Pokémon anatomy on Funda\'s stock, shard foil in the art window, the clay creature lifted off the card, a chalkboard back. Proof is the rarity (chalk sketch, colour, faded, family band, gold full art). All 53 cards below, by family.', url: '/riffs/cards/v1' },
  { label: 'Plan v2', note: 'Plan v1 with the design system\'s skill cards on the trail, in the sheets and the deck (the student\'s own score and record on each); a fan or a chip shows the creature alone. Layout, motion and the pen unchanged.', url: '/riffs/plan/v2' },
]
