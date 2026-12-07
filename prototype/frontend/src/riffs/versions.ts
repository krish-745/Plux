import type { RiffVersion } from 'visual-riffs'

/**
 * The onboarding's riffs, oldest first; the last one is the latest. Every version listed is pinned: the one we go ahead with for its place
 * (onboarding v4 on 4 Dec 2026, the rest on 5 Dec 2026). Each url is the page's route (app/<route>/page.tsx); its code
 * is the folder scripts/gen-kept.mjs names for it (src/riffs/<flow>/vN).
 */
export const versions: RiffVersion[] = [
  { label: 'Onboarding (pinned)', note: 'The onboarding we go ahead with: lanyard talk on the chat layer\'s parts, no mascot beside replies, streamed text, tool calls you can open, times, feedback.', url: '/onboarding' },
  { label: 'Notebook v2 (pinned)', note: 'Notebook v1 on PRD v2 section 3.15: remove asks first and keeps history, units in each course, a side pane beside the Board, closed during checks, a failed save marked Not saved yet, and Download my notebook.', url: '/notebook' },
  { label: 'Cards v2', note: 'The whole card system from the design system (src/base/cards): the skill card, task cards on paper with a frame and clay emblem per kind, sealed Plux packs that charge on proof-days and tear open, and the Arena rooms as places with their own scenes. No art means two things.', url: '/cards' },
  { label: 'Plan v3', note: 'Card-centric: big skill cards down the trail, the week as its task cards, the semester\'s topics as cards, creatures sized alike, and any card opens to its full face to tilt and put back.', url: '/plan' },
  { label: 'Arena v2', note: 'Arena v1 with the skills it tests as their coins; rooms keep their icons in a tint (the isometric room scenes were dropped, lead 6 Dec).', url: '/arena' },
  { label: 'Today v3', note: 'Today on the design system\'s cards: the wheel turns task cards (each kind its field and clay emblem, the skill as its creature), and the packs shelf holds the restyled pouch, whose tear lifts out the skill card itself.', url: '/today' },
  { label: 'You v2', note: 'You with the design system\'s pack: the shop\'s extra pack shows the bronze pouch, and a pack opened here lifts out the skill card itself.', url: '/you' },
]
