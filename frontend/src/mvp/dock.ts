/**
 * The dock's turn, as code (R-042, R-011, R-012, R-271, R-374, PRN-12). The frontend never calls a model: every reply is
 * worked out from the plan (`professor.ts`). What this adds is the shape of a live turn: the tool step Plux takes first,
 * then the words arriving, then the card the tool made. And the four ways a turn can go wrong, each with a code-led reply.
 *
 * Which way a turn goes comes from an unsaved URL flag, `?dock=slow|down|cap|offline`, so every state can be shown and
 * tested. With no flag the turn is live, unless the browser says it is offline.
 */
import type { Reply } from './professor'

export type DockMode = 'live' | 'slow' | 'down' | 'cap' | 'offline'
const MODES: DockMode[] = ['live', 'slow', 'down', 'cap', 'offline']

export function dockMode(search = typeof location === 'undefined' ? '' : location.search, online = typeof navigator === 'undefined' ? true : navigator.onLine): DockMode {
  const flag = new URLSearchParams(search).get('dock') as DockMode | null
  if (flag && MODES.includes(flag)) return flag
  return online ? 'live' : 'offline'
}

/** The one tool a reply needed, named while it runs and after it lands. The count is the reply's own. */
export function toolStep(r: Reply): { doing: string; done: string } {
  switch (r.kind) {
    case 'cards':
      return { doing: 'Reading your cards', done: r.cards.length ? `Read your cards, ${r.cards.length} found` : 'Read your cards' }
    case 'change':
      return { doing: 'Checking your plan’s rules', done: 'Drafted a change' }
    case 'decline':
      return { doing: 'Checking your plan’s rules', done: r.cites.length ? 'A rule says no' : 'Outside your plan' }
    case 'step':
      return { doing: 'Ranking what’s next', done: 'Picked one step' }
    case 'lesson':
      return { doing: 'Finding a board lesson', done: 'Found a lesson' }
    default:
      return { doing: 'Reading your plan', done: r.cites.length ? `Read your plan, ${r.cites.length} ${r.cites.length === 1 ? 'source' : 'sources'}` : 'Read your plan' }
  }
}

/** The rule a "not possible" reply names (R-011): the id and its words, from the reply's first cite. */
export function blockingRule(r: Reply): { id: string; source: string } | null {
  if (r.kind !== 'decline' || !r.cites[0]) return null
  const [id, ...rest] = r.cites[0].split(', ')
  return { id: id!, source: rest.join(', ') }
}

/** Words, keeping their trailing spaces, so a streamed reply wraps the same at every frame as the finished one. */
export const tokens = (text: string) => text.match(/\S+\s*/g) ?? []

/** How the turn's beats are timed, in ms. Slow mode waits past the patience line before code takes over (R-012). */
export const BEAT = { tool: 650, land: 220, word: 26, patience: 1400, giveUp: 2600 } as const

/** The cap's line, word for word from 05c R-271. */
export const CAP_LINE = { title: 'Out of words for today.', body: 'Your plan still works. Open it?' } as const
