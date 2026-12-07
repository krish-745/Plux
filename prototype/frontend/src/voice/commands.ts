/**
 * Voice (and typed) control of the Board: a short line that is only a command runs a Board action and never reaches
 * Plux's agent. Whole-line match, at most 5 words, so "pause the lesson" works and "what does pause mean" doesn't.
 */
export type BoardCmd = 'next' | 'skip' | 'show' | 'pause' | 'resume' | 'faster' | 'slower' | 'mute' | 'unmute' | 'notes' | 'close' | 'lessons' | 'typing'

const RULES: [BoardCmd, RegExp][] = [
  ['next', /^(next|go on|continue|carry on|keep going|next (step|one|line)|move on)$/],
  ['skip', /^(skip|skip (it|this|that|practice)|finish|i am done|im done|done)$/],
  ['show', /^(show me|show (me )?the answer|just show me|reveal|tell me the answer)$/],
  ['pause', /^(pause|stop|wait|hold on|hold up|pause (the )?lesson|stop talking|be quiet|quiet)$/],
  ['resume', /^(resume|play|go ahead|start again|carry on talking|resume (the )?lesson|unpause)$/],
  ['faster', /^((go |talk |speak )?faster|speed up|too slow)$/],
  ['slower', /^((go |talk |speak )?slower|slow down|too fast)$/],
  ['mute', /^(mute|mute (yourself|voice|plux)|turn off (the )?voice)$/],
  ['unmute', /^(unmute|turn on (the )?voice|talk to me|speak up)$/],
  ['notes', /^((open|show) (my )?(notes|chat)|notes)$/],
  ['close', /^(close|close (the )?(notes|chat|panel)|hide (the )?(notes|chat))$/],
  ['lessons', /^(new lesson|(show|all|other) lessons|lessons|go back to lessons|back to (the )?(board|lessons)|start over)$/],
  ['typing', /^(type|let me type|keyboard)$/]
]

/** What a heard or typed line asks the Board to do, or null when it's something to say to Plux. */
export function boardCommand(text: string): BoardCmd | null {
  const t = text.toLowerCase().replace(/[^a-z\s]/g, ' ').replace(/\b(please|plux|hey|ok|okay|now|can you|could you)\b/g, ' ').replace(/\s+/g, ' ').trim()
  if (!t || t.split(' ').length > 5) return null
  return RULES.find(([, re]) => re.test(t))?.[0] ?? null
}

/** The few words the Board shows when it obeys. */
export const CMD_SAID: Record<BoardCmd, string> = {
  next: 'Next step',
  skip: 'Skipped',
  show: 'Here’s the answer',
  pause: 'Paused',
  resume: 'Going on',
  faster: 'Faster',
  slower: 'Slower',
  mute: 'Voice off. Say “unmute” to hear me.',
  unmute: 'Voice on',
  notes: 'Notes open',
  close: 'Closed',
  lessons: 'Back to all lessons',
  typing: 'Type away'
}
