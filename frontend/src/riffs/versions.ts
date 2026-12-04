import type { RiffVersion } from 'visual-riffs'

/**
 * The onboarding's riffs, oldest first; the last one is the latest. v4 is the pinned onboarding: the one we go ahead
 * with (4 Dec 2026). v1 to v3 were removed. A new riff copies the latest folder (src/riffs/onboarding/vN and
 * app/riffs/onboarding/vN), changes only the copy, and appends one line here. Workflow: frontend/CLAUDE.md, "Riffs".
 */
export const versions: RiffVersion[] = [
  { label: 'Onboarding (pinned)', note: 'The onboarding we go ahead with: lanyard talk on the chat layer\'s parts, no mascot beside replies, streamed text, tool calls you can open, times, feedback.', url: '/riffs/onboarding/v4' },
  { label: 'Today v1', note: 'One centred column: the day\'s deck fans into an arc with Plux in its bowl, the picked card plays under it, the rest in two hairline lists. Arc and Stack behind the dev bar.', url: '/riffs/today/v1' },
  { label: 'Today v2', note: 'In the real /mvp shell: the deck as agentiquette\'s wheel with Plux on its top card (hold and drag to spin it till it\'s dizzy), the step under it, then Waiting on you, This week and Packs as chest slots.', url: '/riffs/today/v2' },
  { label: 'Notebook v1', note: 'The wires\' Shelf + Library in the real /mvp shell: everything you kept beside a shelf of books. Hover a book and it slides out and turns its cover to you, its part of the log lighting up; click and it opens beside its contents. Saves from elsewhere sit in the dev bar.', url: '/riffs/notebook/v1' },
]
