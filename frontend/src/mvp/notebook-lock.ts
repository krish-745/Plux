/**
 * The Notebook is closed during checks (NB-06, NAV-05): rapid fire, a check, a timed mock. A screen that starts one calls
 * `lockNotebook(reason)` and `unlockNotebook()` when it ends. Locks stack: two checks at once keep it closed until both end.
 * The Notebook screen and its side pane show the design system's closed state while `isNotebookLocked()`.
 */
import { useSyncExternalStore } from 'react'

export type LockReason = 'rapid-fire' | 'check' | 'mock'

let held: LockReason[] = []
const subs = new Set<() => void>()
const emit = () => subs.forEach((f) => f())

export function lockNotebook(reason: LockReason) {
  held = [...held, reason]
  emit()
}
export function unlockNotebook() {
  if (!held.length) return
  held = held.slice(0, -1)
  emit()
}
export const isNotebookLocked = () => held.length > 0
/** Why it is closed, newest first, or null when open. */
export const notebookLockReason = (): LockReason | null => held.at(-1) ?? null
/** For tests: open it whatever is held. */
export function resetNotebookLock() {
  held = []
  emit()
}

const sub = (f: () => void) => (subs.add(f), () => void subs.delete(f))
export const useNotebookLocked = () => useSyncExternalStore(sub, isNotebookLocked, isNotebookLocked)
