/**
 * The three states every live room has besides its content: loading, a call that failed (with a retry), and a room with
 * nothing to ask. Plus `useMoved`, which reads the record again after a graded run so "what it changed" is the server's
 * level before and after, never a rule in the browser.
 */
import { useEffect, useState } from 'react'
import { StepLoader } from '@/base/ds/States'
import { handIn, loadHome, type ApiLevel, type ApiStudioCheck } from './api'
import { LEVELS, type GoalId } from './data'

export function Loading({ steps }: { steps: { label: string; secs: number }[] }) {
  return (
    <main className="ar1-room is-end" aria-busy="true">
      <div className="ar1-marking"><StepLoader steps={steps} at={0} /></div>
    </main>
  )
}

export function Notice({ title, line, onRetry, onLeave, go }: { title: string; line: string; onRetry?: () => void; onLeave: () => void; go?: { href: string; label: string } }) {
  return (
    <main className="ar1-room is-end">
      <section className="ar1-end" role="alert">
        <h1>{title}</h1>
        <p className="ar1-end-sub">{line}</p>
        <div className="ar1-end-out">
          {go && <a className="pill small accent" href={go.href}>{go.label}</a>}
          {onRetry && <button type="button" className="pill small" onClick={onRetry}>Try again</button>}
          <button type="button" className="pill small ghosted" onClick={onLeave}>Back to Arena</button>
        </div>
      </section>
    </main>
  )
}

export interface Moved { k: string; from: number; to: number }

/** The levels as the server last said them after a run. A second round in the same room starts from these, not from what the
 *  room opened with; the page clears it whenever it reads the record again. */
export const fresh: { levels: Record<string, ApiLevel> | null } = { levels: null }

/** The level of each axis this run scored, before it (what the room opened with) and after it (read from the server now). */
export function useMoved(goal: GoalId, scored: string[], before: Record<string, ApiLevel>, enabled: boolean): Moved[] | null {
  const [rows, setRows] = useState<Moved[] | null>(null)
  useEffect(() => {
    if (!enabled) return
    let alive = true
    loadHome()
      .then((h) => {
        if (!alive) return
        const mine = scored.filter((k) => k in LEVELS[goal])
        const was = fresh.levels ?? before
        setRows(mine.map((k) => ({ k, from: was[k]?.level ?? 0, to: h.levels[k]?.level ?? was[k]?.level ?? 0 })))
        fresh.levels = h.levels
      })
      .catch(() => alive && setRows([]))
    return () => {
      alive = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled])
  return rows
}

/** A Studio room's hand-in: sent once, the server's checks (or 'failed') come back for the report card to show. */
export function useHandIn(ws: Parameters<typeof handIn>[0], goal: GoalId) {
  const [graded, setGraded] = useState<ApiStudioCheck[] | 'failed' | null>(null)
  const send = (body: Omit<Parameters<typeof handIn>[1], 'goal'>) => {
    setGraded(null)
    handIn(ws, { goal, ...body }).then((r) => setGraded(r.checks)).catch(() => setGraded('failed'))
  }
  return { graded, send, reset: () => setGraded(null) }
}
