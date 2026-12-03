'use client'
/*
 * The cards Plux puts in the conversation, as assistant-ui tool UIs (MessagePrimitive.Parts `tools.by_name`). Each one
 * draws itself from its args and plays its own small motion once, at the pace the provider sets. Matte card stock;
 * only the buttons on them are glass (the .pill ladder).
 *
 *   ask       a form, once answered: the question and what was picked (the form itself lives in the composer)
 *   steps     worked steps: "Thinking", one line at a time, then "Took 3 seconds" and the result
 *   progress  a count that fills row by row: Waiting, Adding, done
 *   summary   what Plux would build, as chips to remove or add, then one key (answers the card)
 *   did       what Plux did, doing then done, with Undo
 */
import { useEffect, useId, useRef, useState, type CSSProperties } from 'react'
import type { ToolCallMessagePartProps } from '@assistant-ui/react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { GlassTicker } from '@/base/glass/glass-ticker'
import { labelsOf } from './script'
import { useChat } from './runtime'
import type { Answer, AskSpec } from './types'

type Card<A> = ToolCallMessagePartProps<A, unknown>

/** Runs `step` every `ms` (scaled by the provider's pace) until it returns false. Once, on mount. */
function useTicks(ms: number, step: (n: number) => boolean) {
  const { pace } = useChat()
  const fn = useRef(step)
  fn.current = step
  useEffect(() => {
    let n = 0
    if (pace === 0) {
      while (fn.current(++n));
      return
    }
    const t = window.setInterval(() => {
      if (!fn.current(++n)) window.clearInterval(t)
    }, ms * pace)
    return () => window.clearInterval(t)
  }, [ms, pace])
}

/** An answered form: its question and the answer, as chips. Nothing while it is open (the composer is the form). */
export function AskRecord({ args, result }: Card<AskSpec>) {
  if (result === undefined) return null
  const a = result as Answer
  const skipped = 'skipped' in a
  const rows: { q: string; picks: string[] }[] =
    args.kind === 'steps'
      ? args.questions.map((q) => {
          const s = 'steps' in a ? a.steps[q.id] : undefined
          return { q: q.q, picks: [...q.options.filter((o) => s?.picks.includes(o.id)).map((o) => o.label), ...(s?.own?.trim() ? [s.own.trim()] : [])] }
        })
      : [{ q: '', picks: labelsOf(a, args.kind === 'field' ? [] : args.options) }]
  return (
    <section className="ch-card ch-record" aria-label={args.title}>
      <h4>{args.title}</h4>
      {skipped ? (
        <p className="ch-faint">Skipped</p>
      ) : (
        rows.map((r, i) => (
          <div key={i} className="ch-record-row">
            {r.q && <small>{r.q}</small>}
            <span className="ch-chips">
              {r.picks.length ? r.picks.map((p) => <span key={p} className="ch-chip">{p}</span>) : <span className="ch-faint">No answer</span>}
            </span>
          </div>
        ))
      )}
    </section>
  )
}

/** Worked steps. Lines arrive one at a time under "Thinking"; when they're all in, the head says how long it took. */
export function StepsCard({ args }: Card<{ title: string; steps: string[]; done: string; took?: number }>) {
  const [shown, setShown] = useState(0)
  const [open, setOpen] = useState(true)
  const all = args.steps.length
  const finished = shown > all
  useTicks(560, (n) => {
    setShown(n)
    return n <= all
  })
  const body = useId()
  return (
    <section className={cx('ch-card ch-steps', { finished })} aria-label={args.title} aria-busy={!finished}>
      <button type="button" className="ch-steps-head" aria-expanded={open} aria-controls={body} onClick={() => setOpen((o) => !o)}>
        <Icon name="chev" size={14} className={cx('ch-caret', { open })} />
        <span>{finished ? `Took ${args.took ?? all} seconds` : 'Thinking'}</span>
      </button>
      <ol id={body} className="ch-steps-list" hidden={!open}>
        {args.steps.slice(0, Math.min(shown, all)).map((s, i) => (
          <li key={s} className={cx({ now: !finished && i === shown - 1 })}>
            {s}
          </li>
        ))}
      </ol>
      {finished && (
        <p className="ch-steps-done">
          <span className="ch-tick" aria-hidden="true">
            <Icon name="check" size={12} />
          </span>
          {args.done}
        </p>
      )}
    </section>
  )
}

type Row = { id: string; label: string; total: number }

/** A count that fills row by row. One row works at a time; the rest wait, the done ones say what they hold. */
export function ProgressCard({ args }: Card<{ title: string; rows: Row[] }>) {
  const [tick, setTick] = useState(0)
  const PER = 6
  const end = args.rows.length * PER
  useTicks(120, (n) => {
    setTick(n)
    return n < end
  })
  const row = Math.floor(tick / PER)
  const sum = args.rows.reduce((s, r, i) => s + (i < row ? r.total : i === row ? Math.round((r.total * (tick % PER)) / PER) : 0), 0)
  return (
    <section className="ch-card ch-progress" aria-label={args.title}>
      <h4 className="ch-progress-head">
        <GlassTicker className="ch-big" value={sum} />
        <span>{args.title}</span>
      </h4>
      <ul>
        {args.rows.map((r, i) => {
          const state = i < row ? 'done' : i === row ? 'now' : 'next'
          return (
            <li key={r.id} data-state={state}>
              <span className="ch-progress-mark" aria-hidden="true">
                {state === 'done' ? <Icon name="check" size={12} /> : <i />}
              </span>
              <span className="ch-progress-label">{r.label}</span>
              <span className="ch-progress-state">{state === 'done' ? `${r.total} added` : state === 'now' ? 'Adding…' : 'Waiting'}</span>
            </li>
          )
        })}
      </ul>
    </section>
  )
}

type Item = { id: string; label: string; on: boolean }

/** What Plux would build: chips the student keeps or drops, then one key. Answering it continues the conversation. */
export function SummaryCard({ args, result, addResult }: Card<{ id: string; title: string; note?: string; items: Item[] }>) {
  const [on, setOn] = useState(() => args.items.filter((i) => i.on).map((i) => i.id))
  const done = result !== undefined
  const kept = done ? ((result as { picks: string[] }).picks ?? []) : on
  const flip = (id: string) => setOn((o) => (o.includes(id) ? o.filter((x) => x !== id) : [...o, id]))
  return (
    <section className="ch-card ch-summary" aria-label={args.title}>
      <h4>{args.title}</h4>
      {args.note && !done && <p className="ch-card-note">{args.note}</p>}
      <div className="ch-chips">
        {args.items.map((it, i) => {
          const has = kept.includes(it.id)
          if (done && !has) return null
          return done ? (
            <span key={it.id} className="ch-chip">
              {it.label}
            </span>
          ) : (
            <button key={it.id} type="button" className={cx('ch-chip ch-chip-btn', { off: !has })} style={{ '--i': i } as CSSProperties} aria-pressed={has} aria-label={has ? `Remove ${it.label}` : `Add ${it.label}`} onClick={() => flip(it.id)}>
              {it.label}
              <Icon name={has ? 'close' : 'plus'} size={12} />
            </button>
          )
        })}
      </div>
      {done ? (
        <p className="ch-steps-done">
          <span className="ch-tick" aria-hidden="true">
            <Icon name="check" size={12} />
          </span>
          Building
        </p>
      ) : (
        <div className="ch-card-foot">
          <button type="button" className="pill accent small" disabled={!on.length} onClick={() => addResult({ picks: args.items.filter((i) => on.includes(i.id)).map((i) => i.id) })}>
            Build my week
          </button>
        </div>
      )}
    </section>
  )
}

/** What Plux did, named: doing, then done, with Undo. */
export function DidCard({ args }: Card<{ doing: string; done: string }>) {
  const [phase, setPhase] = useState<'doing' | 'done'>('doing')
  const [undone, setUndone] = useState(false)
  useTicks(900, () => {
    setPhase('done')
    return false
  })
  return (
    <div className={cx('ch-card ch-did', `is-${phase}`, { undone })} role="status">
      <span className="ch-did-mark" aria-hidden="true">
        {phase === 'doing' ? <span className="ui-status" data-state="working" /> : <Icon name={undone ? 'undo' : 'check'} size={16} />}
      </span>
      <span className="ch-did-text">{undone ? 'Taken back.' : phase === 'doing' ? args.doing : args.done}</span>
      {phase === 'done' && (
        <button type="button" className="pill small ghosted" onClick={() => setUndone((u) => !u)}>
          {undone ? 'Redo' : 'Undo'}
        </button>
      )}
    </div>
  )
}

/** Any card this layer doesn't know: its name, so nothing vanishes silently. */
export function ToolFallback({ toolName }: Card<unknown>) {
  return (
    <div className="ch-card ch-did is-done" role="status">
      <span className="ch-did-mark" aria-hidden="true">
        <Icon name="bolt" size={16} />
      </span>
      <span className="ch-did-text">{toolName}</span>
    </div>
  )
}

export const TOOL_CARDS = { ask: AskRecord, steps: StepsCard, progress: ProgressCard, summary: SummaryCard, did: DidCard }
