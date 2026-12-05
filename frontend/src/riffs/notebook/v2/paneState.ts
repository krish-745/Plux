/*
 * The Notebook side pane's open state (NAV-05). It opens on the Board, from the dock and on Arena results, shows the
 * relevant course book, and stays shut while the Notebook is closed for a check (notebook-lock.ts).
 */
import { useSyncExternalStore } from 'react'
import { isNotebookLocked } from '@/mvp/notebook-lock'

export interface PaneState {
  open: boolean
  /** The skill the student is on: the pane opens at the book that holds it. */
  skill: string | null
}
let state: PaneState = { open: false, skill: null }
const subs = new Set<() => void>()
const set = (next: PaneState) => {
  state = next
  subs.forEach((f) => f())
}

/** Opens the pane. Refused while a check, rapid fire or a timed mock is running. */
export function openPane(skill?: string | null) {
  if (isNotebookLocked()) return false
  set({ open: true, skill: skill ?? null })
  return true
}
export const closePane = () => {
  if (state.open) set({ ...state, open: false })
}
export const togglePane = (skill?: string | null) => {
  if (state.open) return (closePane(), false)
  return openPane(skill)
}
export const paneState = () => state
export const usePane = () => useSyncExternalStore((f) => (subs.add(f), () => void subs.delete(f)), () => state, () => state)

/** "open my notes", "show the notebook": a dock turn that asks for the pane (NAV-05 "from the dock"). */
export const asksForPane = (q: string) => /\b(open|show|see|pull up)\b[^.?!]{0,24}\b(notebook|my notes|notes)\b/i.test(q)
