/**
 * The three states every live room has besides its content: loading, a call that failed (with a retry), and a room with
 * nothing to ask. Plus `useMoved`, which reads the record again after a graded run so "what it changed" is the server's
 * level before and after, never a rule in the browser.
 */
import { useEffect, useState } from 'react'
import { StepLoader } from '@/base/ds/States'
import { loadHome, type ApiLevel } from './api'
import { LEVELS, type GoalId } from './data'

export function Loading({ steps }: { steps: { label: string; secs: number }[] }) {
  return (
    <main className="ar1-room is-end" aria-busy="true">
      <div className="ar1-marking"><StepLoader steps={steps} at={0} /></div>
    </main>
  )
}

export function Notice({ title, line, onRetry, onLeave }: { title: string; line: string; onRetry?: () => void; onLeave: () => void }) {
  return (
    <main className="ar1-room is-end">
      <section className="ar1-end" role="alert">
        <h1>{title}</h1>
        <p className="ar1-end-sub">{line}</p>
        <div className="ar1-end-out">
          {onRetry && <button type="button" className="pill small" onClick={onRetry}>Try again</button>}
          <button type="button" className="pill small ghosted" onClick={onLeave}>Back to Arena</button>
        </div>
      </section>
    </main>
  )
}

export interface Moved { k: string; from: number; to: number }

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
        setRows(mine.map((k) => ({ k, from: before[k]?.level ?? 0, to: h.levels[k]?.level ?? before[k]?.level ?? 0 })))
      })
      .catch(() => alive && setRows([]))
    return () => {
      alive = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled])
  return rows
}
