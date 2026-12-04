/* Arena state shared by every round 3 variant: results, the ghost, notebook saves, quant path progress.
   Persisted to localStorage so a finished run survives reload; every access is guarded. */
import { useSyncExternalStore } from 'react'
import { SEED_RESULTS, type GoalId, type Result } from '../fixtures/arena'

export interface ArenaState {
  goal: GoalId
  results: Result[]
  ghost: number | null
  saved: string[]
  quant: { learned: boolean; practised: number; mocked: boolean }
  tries: { ok: boolean; hints: number }[]
  lastChanged: string[]
}
const KEY = 'wires-arena-r3'
const fresh = (): ArenaState => ({ goal: 'backend', results: SEED_RESULTS, ghost: 55, saved: [], quant: { learned: false, practised: 0, mocked: false }, tries: [], lastChanged: [] })

let state: ArenaState = (() => {
  try {
    const raw = typeof localStorage !== 'undefined' ? localStorage.getItem(KEY) : null
    if (raw) return { ...fresh(), ...(JSON.parse(raw) as Partial<ArenaState>) }
  } catch { /* private window or blocked storage: start fresh */ }
  return fresh()
})()
const subs = new Set<() => void>()
function commit(next: ArenaState) {
  state = next
  try { localStorage.setItem(KEY, JSON.stringify(state)) } catch { /* not persisted; still works this session */ }
  subs.forEach((f) => f())
}
export const useArena = () => useSyncExternalStore((f) => (subs.add(f), () => subs.delete(f)), () => state, () => state)
export const getArena = () => state

export const setGoal = (goal: GoalId) => commit({ ...state, goal })
export function addResult(r: Omit<Result, 'id' | 'when'>) {
  const full: Result = { ...r, id: `r${Date.now()}`, when: 'Just now' }
  commit({ ...state, results: [full, ...state.results], lastChanged: r.changed })
  return full
}
export const setGhost = (score: number) => commit({ ...state, ghost: state.ghost == null ? score : Math.max(state.ghost, score) })
export const saveToNotebook = (ids: string[]) => commit({ ...state, saved: Array.from(new Set([...state.saved, ...ids])) })
export const setQuant = (q: Partial<ArenaState['quant']>) => commit({ ...state, quant: { ...state.quant, ...q } })
export const logTry = (ok: boolean, hints: number) => commit({ ...state, tries: [...state.tries, { ok, hints }] })
export const resetArena = () => commit(fresh())
