/**
 * The changes tray (NAV-03, NAV-04, R-189): everything Plux changed or proposed today, newest first, each with Accept or
 * Undo. It reads the stores that already hold those changes (the plan's log, the notebook's proposal, kept memories)
 * and adds nothing of its own, so the tray and the places can never disagree. Pure apart from the actions it calls.
 */
import { journey } from '@/base/journey'
import { approve, decline, keep, log, NOT_THIS, redo, undo, type Change } from './log'
import { answerLive, bar, isLive } from './barLive'
import { accept as nbAccept, decline as nbDecline, edits, notebook, undo as nbUndo, undoEdit, unkeep } from './notebook'

export type TrayKind = 'plan' | 'notebook' | 'memory'
export type TrayState = 'waiting' | 'done' | 'undone' | 'settled'
export interface TrayItem {
  id: string
  kind: TrayKind
  title: string
  why: string
  /** Waiting for a yes, done by Plux and undoable, taken back, or settled by the student. */
  state: TrayState
  /** What the settled state says ("You approved"). */
  said?: string
  href?: string
  /** Done by the student (a save or an edit), not by Plux. */
  you?: boolean
}
export const KIND_WORD: Record<TrayKind, string> = { plan: 'Plan', notebook: 'Notebook', memory: 'Memory' }

const planState = (c: Change): TrayState => (c.state === 'proposed' ? 'waiting' : c.state === 'applied' ? 'done' : c.state === 'undone' ? 'undone' : 'settled')
const SAID: Partial<Record<Change['state'], string>> = { approved: 'You approved', declined: 'You said not this' }

/** Today's changes, newest first. */
export function trayItems(): TrayItem[] {
  if (bar.itemsLive) return bar.items
  const plan = log.changes
    .filter((c) => c.persona === journey.personaId && c.day === log.today)
    .map<TrayItem>((c) => ({ id: c.id, kind: 'plan', title: c.title, why: c.why, state: planState(c), said: SAID[c.state], href: c.href }))
    .reverse()
  const p = notebook.proposal
  const nb: TrayItem[] = journey.personaId === 'sde' ? [{ id: `nb-${p.id}`, kind: 'notebook', title: p.title, why: p.why, state: p.state === 'proposed' || p.state === 'editing' ? 'waiting' : p.state === 'accepted' ? 'done' : 'settled', said: p.state === 'declined' ? 'You declined' : undefined, href: '#notebook' }] : []
  const mem = log.memories.filter((m) => m.persona === journey.personaId && m.day === log.today).map<TrayItem>((m) => ({ id: m.id, kind: 'memory', title: m.what, why: m.detail, state: 'done' })).reverse()
  /* NB-01, NAV-03: what the student kept this visit and what they edited, each with Undo. Not saved yet says so. */
  const saved = notebook.blocks.filter((b) => b.fresh && b.sync).map<TrayItem>((b) => ({ id: `nbs-${b.src}`, kind: 'notebook', title: b.text.length > 60 ? `${b.text.slice(0, 59)}…` : b.text, why: b.sync === 'unsent' ? 'Not saved yet. It will try again.' : b.from.replace(/ · just now$/, ''), state: 'done', you: true, href: '#notebook' })).reverse()
  const edited = edits.list.map<TrayItem>((e) => ({ id: e.id, kind: 'notebook', title: `Edited “${e.after.length > 48 ? `${e.after.slice(0, 47)}…` : e.after}”`, why: 'Your edit. Undo puts the old words back.', state: e.state, said: 'You undid it', you: true, href: '/riffs/notebook/v2' })).reverse()
  /* What waits for a yes comes first; then the rest, newest first. */
  const all = [...plan, ...nb, ...edited, ...saved, ...mem]
  return [...all.filter((x) => x.state === 'waiting'), ...all.filter((x) => x.state !== 'waiting')]
}
/** NAV-04: one badge at most, and only for what waits for a yes. */
export const waiting = () => trayItems().filter((x) => x.state === 'waiting').length

export function trayAccept(it: TrayItem) {
  if (isLive(it)) return void answerLive(it, true).catch(() => {})
  if (it.kind === 'plan') approve(it.id)
  else if (it.kind === 'notebook') nbAccept()
}
export function trayDecline(it: TrayItem) {
  if (isLive(it)) return void answerLive(it, false).catch(() => {})
  if (it.kind === 'plan') decline(it.id, NOT_THIS[2]!)
  else if (it.kind === 'notebook') nbDecline()
}
export function trayUndo(it: TrayItem) {
  if (it.kind === 'plan') undo(it.id)
  else if (it.id.startsWith('nbs-')) void unkeep(it.id.slice(4))
  else if (it.id.startsWith('nbe-')) void undoEdit(it.id)
  else if (it.kind === 'notebook') nbUndo()
  else log.memories = log.memories.filter((m) => m.id !== it.id)
}
export function trayRedo(it: TrayItem) {
  if (it.kind === 'plan') redo(it.id)
}
export function trayKeep(it: TrayItem) {
  if (it.kind === 'plan') keep(it.id)
}
