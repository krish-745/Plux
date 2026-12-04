/**
 * Plux explains in its sidebar, not in an accordion: tapping a belief or a kept fact asks Plux about it, and the answer
 * lands in the agent sidebar as an ordinary turn (the same conversation the dock writes to), while the page stays as
 * it is. The answer is written by code from the record, as every sample reply is; nothing calls a model.
 */
import { ref } from 'valtio/vanilla'
import { agent } from '@/agent/agent'
import type { Turn } from '@/mvp/dock'
import type { CardRef } from '@/mvp/professor'
import type { Proof } from '@/base/journey'

let n = 0
const PROOF_OF: Record<string, Proof> = { proven: 'proven', practising: 'practising', review_due: 'fading', you_said_so: 'claimed', not_started: 'new' }

/** One question and Plux's answer, in the sidebar. Asking the same thing twice in a row just opens the sidebar. */
export function explain(q: string, text: string, cites: string[], card?: { id: string; t: string; state: string; line: string }) {
  agent.open = true
  const last = agent.turns[agent.turns.length - 1]
  if (last?.q === q) return
  const c: CardRef[] = card ? [{ id: card.id, t: card.t, proof: PROOF_OF[card.state] ?? 'new', ev: card.line }] : []
  const t: Turn = { kind: 'reply', r: c.length ? { kind: 'cards', text, cards: c, cites } : { kind: 'words', text, cites }, tool: null, plain: false }
  /* a variable, not a literal: `started` (the wait's clock) is newer than some branches' AgentTurn */
  const at = {
    id: `you-${++n}`, q, t: ref(t), about: card ? { kind: 'card' as const, label: card.t, id: card.id } : null,
    act: null, undone: false, seen: false, started: typeof performance === 'undefined' ? 0 : performance.now(),
  }
  agent.turns.push(at)
}
