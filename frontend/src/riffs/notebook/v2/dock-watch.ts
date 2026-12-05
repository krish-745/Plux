/*
 * The dock's prompts reach the Notebook here. A prompt typed in the dock is a turn in the agent's conversation
 * (src/agent/agent.ts); the Notebook reads each new turn once. "Open my notes" opens the side pane (NAV-05); with a notebook
 * open, a request for an edit ("make the trees part shorter") makes ONE proposal (store.askFromDock). The agent code is
 * not touched, and nothing here calls a model.
 */
import { subscribe } from 'valtio/vanilla'
import { agent } from '@/agent/agent'
import { askFromDock } from './store'
import { asksForPane, openPane } from './paneState'

let stop: (() => void) | null = null
let seen = 0
/** Starts listening (idempotent). The listener lives for the page and is cheap. */
export function watchDock() {
  if (stop || typeof window === 'undefined') return
  seen = agent.turns.length
  stop = subscribe(agent.turns, () => {
    if (agent.turns.length < seen) seen = agent.turns.length
    while (seen < agent.turns.length) {
      const q = agent.turns[seen++]!.q
      if (asksForPane(q)) openPane()
      else askFromDock(q)
    }
  })
}
