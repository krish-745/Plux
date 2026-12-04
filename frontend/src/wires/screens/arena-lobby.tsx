/* Arena round 3: what every Home variant shares. The lobby data (goal, offers, results, solo rate, ghost) and the
   page router inside a variant: home → room → report → back, with the result kept in the store. */
import { useState, type ReactNode } from 'react'
import { GOALS, OFFERS, ROOMS, STUDIO, STUDIO_KIND, TRIES, UPCOMING, type Result } from '../fixtures/arena'
import { ReportCard, RunRoom } from './arena-flows'
import { setGoal, useArena } from './arena-store'

export function useLobby() {
  const s = useArena()
  const o = OFFERS[s.goal]
  const tries = [...TRIES, ...s.tries]
  return {
    ...s,
    goalT: GOALS.find((g) => g.id === s.goal)!,
    next: ROOMS[o.next]!,
    first: o.first.map((id) => ROOMS[id]!),
    also: o.also.map((id) => ROOMS[id]!),
    ask: o.ask.map((id) => ROOMS[id]!),
    studio: STUDIO.map((id) => ROOMS[id]!),
    upcoming: UPCOMING[s.goal],
    solo: { alone: tries.filter((t) => t.ok && !t.hints).length, tried: tries.length },
  }
}
export type Lobby = ReturnType<typeof useLobby>
export interface Nav { open: (roomId: string) => void; report: (r: Result) => void }

/** Wraps one variant's home with the real room and report pages */
export function Pages({ home, board }: { home: (nav: Nav) => ReactNode; board?: boolean }) {
  const [route, setRoute] = useState<{ p: 'home' } | { p: 'room'; id: string } | { p: 'report'; r: Result }>({ p: 'home' })
  const back = () => { setRoute({ p: 'home' }); window.scrollTo(0, 0) }
  if (route.p === 'room') return <RunRoom key={route.id} roomId={route.id} board={board} onLeave={back} onDone={(r) => setRoute({ p: 'report', r })} />
  if (route.p === 'report') return <ReportCard r={route.r} onBack={back} onAgain={() => setRoute({ p: 'room', id: route.r.room })} />
  return <>{home({ open: (id) => { setRoute({ p: 'room', id }); window.scrollTo(0, 0) }, report: (r) => setRoute({ p: 'report', r }) })}</>
}

export function GoalSwitch() {
  const { goal } = useArena()
  return (
    <div className="row" style={{ ['--g' as string]: '4px' }} role="radiogroup" aria-label="Goal">
      {GOALS.map((g) => <button key={g.id} role="radio" aria-checked={goal === g.id} className="chip" data-on={goal === g.id ? '' : undefined} onClick={() => setGoal(g.id)} title={g.depth}>{g.t}</button>)}
    </div>
  )
}

/** The last run's changes, said once at the top until another run replaces them */
export function Changed() {
  const { lastChanged } = useArena()
  if (!lastChanged.length) return null
  return <div className="ar3-changed"><b>Since your last run</b>{lastChanged.map((c) => <span key={c}>{c}</span>)}</div>
}

export const kindOf = (id: string) => STUDIO_KIND[id] ?? (ROOMS[id]!.flow === 'mock' ? 'Mock' : ROOMS[id]!.flow === 'practice' ? 'Practice' : 'Talk')
export const countsAs = (id: string) => {
  const f = ROOMS[id]!.flow
  return f === 'mock' || f === 'sprint' || f === 'customer' || f === 'sheet' || f === 'canvas' ? 'Counts as proof' : f === 'market' || f === 'quant' ? 'Fixture' : f === 'pad' || id === 'pitch' ? 'Practised' : 'Practice, capped'
}
