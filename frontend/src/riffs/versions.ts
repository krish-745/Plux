import type { RiffVersion } from 'visual-riffs'

/**
 * The onboarding's riffs, oldest first; the last one is the latest. v4 is the pinned onboarding: the one we go ahead
 * with (4 Dec 2026). v1 to v3 were removed. A new riff copies the latest folder (src/riffs/onboarding/vN and
 * app/riffs/onboarding/vN), changes only the copy, and appends one line here. Workflow: frontend/CLAUDE.md, "Riffs".
 */
export const versions: RiffVersion[] = [
  { label: 'Onboarding (pinned)', note: 'The onboarding we go ahead with: lanyard talk on the chat layer\'s parts, no mascot beside replies, streamed text, tool calls you can open, times, feedback.', url: '/riffs/onboarding/v4' }
]
