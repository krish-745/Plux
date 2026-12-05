/**
 * Plux explains in its sidebar, not in an accordion: tapping a belief or a kept fact asks Plux about it, and the answer
 * is a real turn in the agent sidebar (the same conversation the dock writes to), while the page stays as
 * it is. Offline, the answer is written by code from the record.
 */
import { agent, ask } from '@/agent/agent'
import type { Subject, Turn } from '@/mvp/dock'
import type { CardRef } from '@/mvp/professor'
import type { Proof } from '@/base/journey'

const PROOF_OF: Record<string, Proof> = { proven: 'proven', practising: 'practising', review_due: 'fading', you_said_so: 'claimed', not_started: 'new' }

/** One question about a row, asked of the real Professor with the row as the subject (`page.subject`). The words
 *  written from the record (`text`) show only when the backend can't be reached, labelled offline. Asking the same
 *  thing twice in a row just opens the sidebar. */
export function explain(q: string, text: string, cites: string[], card?: { id: string; t: string; state: string; line: string }) {
  agent.open = true
  const last = agent.turns[agent.turns.length - 1]
  if (last?.q === q) return
  const c: CardRef[] = card ? [{ id: card.id, t: card.t, proof: PROOF_OF[card.state] ?? 'new', ev: card.line }] : []
  const offline: Turn = { kind: 'reply', r: c.length ? { kind: 'cards', text, cards: c, cites } : { kind: 'words', text, cites }, tool: null, plain: false }
  const subject: Subject = card ? { kind: 'card', label: card.t, id: card.id, detail: card.line } : { kind: 'text', label: q, detail: text.slice(0, 400) }
  ask(q, subject, offline)
}
