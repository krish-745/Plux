'use client'
/*
 * Plux's plan for this answer, in the tool-call box (Box.tsx). While a step runs the box is open: waiting steps faint,
 * the running one shimmers, a tick lands as each finishes. When the plan is done it folds to "Did 4 steps".
 * A failed step says so in words; a skipped one is struck quietly.
 */
import Icon from '@/base/Icon'
import { PartBox } from './Box'
import type { Todo } from './types'

const STATE_WORDS: Record<Todo['state'], string> = { pending: 'Waiting', running: 'Working on it', done: 'Done', failed: 'Didn’t work', skipped: 'Skipped' }

export function TodoList({ items, title = 'Plux’s plan' }: { items: readonly Todo[]; title?: string }) {
  const done = items.filter((t) => t.state === 'done' || t.state === 'skipped').length
  const n = items.length
  const finished = n > 0 && done === n
  const running = items.find((t) => t.state === 'running')
  const failed = items.filter((t) => t.state === 'failed').length
  const head = n === 0 ? `${title}: nothing to do` : finished ? `Did ${n} ${n === 1 ? 'step' : 'steps'}` : running ? running.label : `${title}, ${n} steps`
  return (
    <PartBox
      className="cht-todo"
      icons={['list']}
      title={head}
      label={title}
      shine={!!running}
      end={failed > 0 && <span className="cht-pbox-bad">{failed} didn’t work</span>}
      meta={n && !finished ? `${done} of ${n}` : undefined}
      open={!!running || failed > 0}
    >
      {n > 0 &&
        items.map((t) => (
          <li key={t.id} className="cht-prow cht-todo-row" data-state={t.state}>
            <span className="cht-todo-mark" aria-hidden="true">
              {t.state === 'running' ? <i className="cht-spin" /> : t.state === 'done' ? <Icon name="check" size={12} /> : t.state === 'failed' ? <Icon name="alert" size={13} /> : <i className="cht-todo-dot" />}
            </span>
            <span className="cht-prow-text">
              <span className="cht-todo-label">{t.label}</span>
              {t.note && <small>{t.note}</small>}
              <span className="tw:sr-only">, {STATE_WORDS[t.state]}</span>
            </span>
          </li>
        ))}
    </PartBox>
  )
}
