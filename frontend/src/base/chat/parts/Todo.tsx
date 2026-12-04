'use client'
/*
 * Plux's plan for this answer, as a tool call (tools.tsx ToolBox and ToolRow). Steps land one at a time like tool rows:
 * the running one shimmers with a spinner, a tick lands as each finishes, the box is open while it works and folds to
 * "Did 4 steps" once done. The head counts "2 of 4". A failed step holds it open; a skipped one is struck quietly.
 */
import { ToolBox, ToolRow, type RowState } from '../tools'
import type { Todo } from './types'

const ROW: Record<Exclude<Todo['state'], 'pending'>, RowState> = { running: 'run', done: 'done', failed: 'failed', skipped: 'denied' }

export function TodoList({ items, title = 'Plux’s plan' }: { items: readonly Todo[]; title?: string }) {
  const n = items.length
  const done = items.filter((t) => t.state === 'done' || t.state === 'skipped').length
  const finished = n > 0 && done === n
  const running = items.find((t) => t.state === 'running')
  const failed = items.filter((t) => t.state === 'failed').length
  const started = items.filter((t) => t.state !== 'pending')
  const head = n === 0 ? 'Nothing to plan' : finished ? `Did ${n} ${n === 1 ? 'step' : 'steps'}` : started.length ? `Working through the plan, ${done} of ${n}` : `Planned ${n} steps`
  return (
    <div className="cht-pt cht-todo">
      <ToolBox icons={['list']} title={head} label={title} shine={!!running} bad={failed} open={(started.length > 0 && !finished) || failed > 0}>
        {started.map((t, i) => (
          <ToolRow key={t.id} icon="list" label={t.label} note={t.note} state={ROW[t.state as keyof typeof ROW]} meta={`Step ${items.indexOf(t) + 1}`} request={{ step: `${i + 1} of ${n}`, plan: title }} result={t.state === 'done' ? { status: 'Done' } : undefined} />
        ))}
      </ToolBox>
    </div>
  )
}
