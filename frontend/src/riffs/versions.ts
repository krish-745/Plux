import type { RiffVersion } from 'visual-riffs'

/**
 * Every riff of the onboarding, oldest first; the last one is the latest. The archive: never edit a version
 * that's here. A new riff copies the latest folder (src/riffs/onboarding/vN and app/riffs/onboarding/vN),
 * changes only the copy, and appends one line here. Workflow: frontend/CLAUDE.md, "Riffs".
 */
export const versions: RiffVersion[] = [
  { label: 'Card steps', note: 'The onboarding as built on /mvp: teach first, test-out, goal, rapid fire, in one card.', url: '/riffs/onboarding/v1' },
  { label: 'Lanyard talk', note: 'Splash with Plux, a guided chat that builds your lanyard, then the diagnostic.', url: '/riffs/onboarding/v2' },
  { label: 'Lanyard talk, chat layer', note: 'v2 on the design system\'s assistant-ui chat: Plux\'s questions turn the composer into the form.', url: '/riffs/onboarding/v3' },
  { label: 'Lanyard talk, chat parts', note: 'v3 on the chat layer\'s own parts: no mascot beside replies, streamed text, tool calls you can open, times, feedback, the design system\'s send key.', url: '/riffs/onboarding/v4' }
]
