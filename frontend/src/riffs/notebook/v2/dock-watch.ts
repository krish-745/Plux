/*
 * The dock's prompts reach the Notebook here. A prompt typed in the dock is a turn in the agent's conversation
 * (src/agent/agent.ts); with a notebook open, the Notebook reads each new turn once and, if it asks for an edit
 * ("make the trees part shorter"), makes ONE proposal (store.askFromDock). The agent code is not touched, and nothing here
 * calls a model.
 */
import { subscribe } from 'valtio/vanilla'
import { agent } from '@/agent/agent'
import { askFromDock } from './store'

let stop: (() => void) | null = null
let seen = 0
/** Starts listening (idempotent). Returns nothing to undo: the listener lives for the page, and is cheap. */
export function watchDock() {
  if (stop || typeof window === 'undefined') return
  seen = agent.turns.length
  stop = subscribe(agent.turns, () => {
    if (agent.turns.length < seen) seen = agent.turns.length
    while (seen < agent.turns.length) askFromDock(agent.turns[seen++]!.q)
  })
}
