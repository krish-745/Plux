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
 *
 * Any other tool is a plain tool call (ToolCall, assistant-ui's Fallback): one invocation, its request and its result
 * tucked behind a disclosure.
 */
import { useEffect, useId, useRef, useState, type CSSProperties } from 'react'
import type { ToolCallMessagePartProps } from '@assistant-ui/react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { GlassTicker } from '@/base/glass/glass-ticker'
import { GlassActionButton } from '@/base/glass'
import { labelsOf } from './script'
import { useChat } from './runtime'
import type { Answer, AskSpec, Call } from './types'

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
    <section className="cht-card cht-record" aria-label={args.title}>
      <h4>{args.title}</h4>
      {skipped ? (
        <p className="cht-faint">Skipped</p>
      ) : (
        rows.map((r, i) => (
          <div key={i} className="cht-record-row">
            {r.q && <small>{r.q}</small>}
            <span className="cht-chips">
              {r.picks.length ? r.picks.map((p) => <span key={p} className="cht-chip">{p}</span>) : <span className="cht-faint">No answer</span>}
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
    <section className={cx('cht-card cht-steps', { finished })} aria-label={args.title} aria-busy={!finished}>
      <button type="button" className="cht-steps-head" aria-expanded={open} aria-controls={body} onClick={() => setOpen((o) => !o)}>
        <Icon name="chev" size={14} className={cx('cht-caret', { open })} />
        <span>{finished ? `Took ${args.took ?? all} seconds` : 'Thinking'}</span>
      </button>
      <ol id={body} className="cht-steps-list" hidden={!open}>
        {args.steps.slice(0, Math.min(shown, all)).map((s, i) => (
          <li key={s} className={cx({ now: !finished && i === shown - 1 })}>
            {s}
          </li>
        ))}
      </ol>
      {finished && (
        <p className="cht-steps-done">
          <span className="cht-tick" aria-hidden="true">
            <Icon name="check" size={12} />
          </span>
          {args.done}
        </p>
      )}
    </section>
  )
}

type CallState = 'run' | 'done' | 'failed' | 'asking' | 'denied'
export type CallsResult = { allowed: boolean; ms: number }

const secs = (ms: number) => `${(ms / 1000).toFixed(1)}s`

/**
 * Plux at work, in one quiet group: what it looks at, a line at a time. The running line shimmers; a finished line
 * says what it found and how long it took. A line can fail (Retry) or wait for the student (Don't, Allow). When the
 * last line is in, the group folds to "Checked 4 things · 3.1s" and answers itself, so Plux goes on.
 */
export function CallsCard({ args, result, addResult }: Card<{ id: string; calls: Call[] }>) {
  const { pace } = useChat()
  const calls = args.calls
  const done = result !== undefined
  const [at, setAt] = useState(done ? calls.length : 0)
  const [kick, setKick] = useState(0)
  const [state, setState] = useState<Record<string, CallState>>(() => (done ? Object.fromEntries(calls.map((c) => [c.id, 'done' as CallState])) : {}))
  const [took, setTook] = useState<Record<string, number>>({})
  const tried = useRef(new Set<string>())
  const allowed = useRef(new Set<string>())
  const [open, setOpen] = useState(!done)
  const body = useId()
  const finished = done || at >= calls.length
  const total = done ? (result as CallsResult).ms : Object.values(took).reduce((a, b) => a + b, 0)
  const put = (id: string, st: CallState) => setState((s) => ({ ...s, [id]: st }))

  // Run the line at `at`. A failure or a question holds the group until the student acts (that bumps `kick`).
  useEffect(() => {
    const c = calls[at]
    if (done || !c) return
    if (c.asks && !allowed.current.has(c.id)) return put(c.id, 'asking')
    put(c.id, 'run')
    const fail = !!c.fails && !tried.current.has(c.id)
    tried.current.add(c.id)
    const t = window.setTimeout(() => {
      put(c.id, fail ? 'failed' : 'done')
      if (fail) return
      setTook((m) => ({ ...m, [c.id]: c.ms }))
      setAt((n) => n + 1)
    }, c.ms * pace)
    return () => window.clearTimeout(t)
  }, [at, kick, done, calls, pace])

  // The last line is in: fold, then let Plux go on.
  const ms = useRef(0)
  ms.current = total
  const denied = Object.values(state).includes('denied')
  useEffect(() => {
    if (done || at < calls.length) return
    const t = window.setTimeout(() => {
      setOpen(false)
      addResult({ allowed: !denied, ms: ms.current } satisfies CallsResult)
    }, 420 * pace)
    return () => window.clearTimeout(t)
  }, [at, done, calls.length, pace, denied, addResult])

  const decide = (c: Call, yes: boolean) => {
    if (yes) {
      allowed.current.add(c.id)
      setKick((k) => k + 1)
    } else {
      put(c.id, 'denied')
      setAt((n) => n + 1)
    }
  }
  const shown = calls.slice(0, Math.min(at + 1, calls.length))
  const failed = shown.filter((c) => state[c.id] === 'failed').length
  const waiting = shown.some((c) => state[c.id] === 'asking')
  const head = finished ? `Checked ${calls.length} things` : waiting ? 'Waiting for you' : `Checking ${Math.min(at + 1, calls.length)} of ${calls.length}`

  return (
    <section className={cx('cht-calls', { finished })} aria-label={head} aria-busy={!finished}>
      <button type="button" className="cht-calls-head" aria-expanded={open} aria-controls={body} onClick={() => setOpen((o) => !o)}>
        <span className={cx('cht-calls-title', { 'cht-shine': !finished && !waiting && !failed })}>{head}</span>
        {failed > 0 && <span className="cht-calls-bad">{failed} didn’t work</span>}
        {finished && <span className="cht-calls-meta">{secs(total)}</span>}
        <Icon name="chev" size={12} className={cx('cht-caret cht-calls-caret', { open })} />
      </button>
      <div id={body} className="cht-calls-body" data-open={open} inert={!open}>
        <ol className="cht-calls-list">
          {shown.map((c) => {
            const st = state[c.id] ?? 'run'
            const label = st === 'failed' ? c.fails!.title : st === 'asking' ? c.asks!.title : st === 'denied' ? c.asks!.no : st === 'done' ? c.done : c.doing
            return (
              <li key={c.id} data-state={st}>
                <Icon name={c.icon} size={13} className="cht-call-icon" />
                <span className="cht-call-text">
                  <span key={label} className={cx('cht-call-label', { 'cht-shine': st === 'run' })}>
                    {label}
                  </span>
                  {st === 'failed' && <small>{c.fails!.why}</small>}
                  {st === 'asking' && <small>{c.asks!.note}</small>}
                  {st === 'failed' && (
                    <span className="cht-call-do">
                      <button type="button" className="pill small ghosted" onClick={() => setKick((k) => k + 1)}>
                        Retry
                      </button>
                    </span>
                  )}
                  {st === 'asking' && (
                    <span className="cht-call-do">
                      <button type="button" className="pill small accent" onClick={() => decide(c, true)}>
                        Allow
                      </button>
                      <button type="button" className="pill small ghosted" onClick={() => decide(c, false)}>
                        Don’t
                      </button>
                    </span>
                  )}
                </span>
                {st === 'done' && <span className="cht-calls-meta">{[c.meta, secs(took[c.id] ?? c.ms)].filter(Boolean).join(' · ')}</span>}
                <span className="cht-call-mark" aria-hidden="true">
                  {st === 'run' ? <i className="cht-spin" /> : st === 'done' ? <Icon name="check" size={12} /> : st === 'failed' ? <Icon name="close" size={12} /> : null}
                </span>
              </li>
            )
          })}
        </ol>
      </div>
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
    <section className="cht-card cht-progress" aria-label={args.title}>
      <h4 className="cht-progress-head">
        <GlassTicker className="cht-big" value={sum} />
        <span className="cht-progress-title">{args.title}</span>
      </h4>
      <ul>
        {args.rows.map((r, i) => {
          const state = i < row ? 'done' : i === row ? 'now' : 'next'
          return (
            <li key={r.id} data-state={state}>
              <span className="cht-progress-mark" aria-hidden="true">
                {state === 'done' ? <Icon name="check" size={12} /> : <i />}
              </span>
              <span className="cht-progress-label">{r.label}</span>
              <span className="cht-progress-state">{state === 'done' ? `${r.total} added` : state === 'now' ? 'Adding…' : 'Waiting'}</span>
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
    <section className="cht-card cht-summary" aria-label={args.title}>
      <h4>{args.title}</h4>
      {args.note && !done && <p className="cht-card-note">{args.note}</p>}
      <div className="cht-chips">
        {args.items.map((it, i) => {
          const has = kept.includes(it.id)
          if (done && !has) return null
          return done ? (
            <span key={it.id} className="cht-chip">
              {it.label}
            </span>
          ) : (
            <button key={it.id} type="button" className={cx('cht-chip cht-chip-btn', { off: !has })} style={{ '--i': i } as CSSProperties} aria-pressed={has} aria-label={has ? `Remove ${it.label}` : `Add ${it.label}`} onClick={() => flip(it.id)}>
              {it.label}
              <Icon name={has ? 'close' : 'plus'} size={12} />
            </button>
          )
        })}
      </div>
      {done ? (
        <p className="cht-steps-done">
          <span className="cht-tick" aria-hidden="true">
            <Icon name="check" size={12} />
          </span>
          Building
        </p>
      ) : (
        <div className="cht-card-foot">
          <GlassActionButton
            material="tinted"
            size="sm"
            className="cht-key"
            disabled={!on.length}
            pendingLabel="Building"
            onAction={() => new Promise<void>((done) => window.setTimeout(() => (addResult({ picks: args.items.filter((i) => on.includes(i.id)).map((i) => i.id) }), done()), 420))}
          >
            Build my week
          </GlassActionButton>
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
    <div className={cx('cht-card cht-did', `is-${phase}`, { undone })} role="status">
      <span className="cht-did-mark" aria-hidden="true">
        {phase === 'doing' ? <span className="ui-status" data-state="working" /> : <Icon name={undone ? 'undo' : 'check'} size={16} />}
      </span>
      <span className="cht-did-text">{undone ? 'Taken back.' : phase === 'doing' ? args.doing : args.done}</span>
      {phase === 'done' && (
        <button type="button" className="pill small ghosted" onClick={() => setUndone((u) => !u)}>
          {undone ? 'Redo' : 'Undo'}
        </button>
      )}
    </div>
  )
}

/** "search_notes" → "Search notes". A tool's name as words, for its header. */
export const toolWords = (name: string) => {
  const w = name.replace(/[_-]+/g, ' ').replace(/([a-z])([A-Z])/g, '$1 $2').trim().toLowerCase()
  return w.charAt(0).toUpperCase() + w.slice(1)
}

/** A request or result, as the lines a person reads: `key  value` for a flat object, indented JSON for anything deeper. */
function Payload({ value }: { value: unknown }) {
  if (value && typeof value === 'object' && !Array.isArray(value) && Object.values(value).every((v) => v === null || typeof v !== 'object')) {
    const rows = Object.entries(value as Record<string, unknown>)
    if (!rows.length) return <p className="cht-faint">Nothing</p>
    return (
      <dl className="cht-tool-kv">
        {rows.map(([k, v]) => (
          <div key={k}>
            <dt>{toolWords(k)}</dt>
            <dd>{String(v)}</dd>
          </div>
        ))}
      </dl>
    )
  }
  return <pre className="cht-tool-pre">{typeof value === 'string' ? value : JSON.stringify(value, null, 2)}</pre>
}

/**
 * Tool call: one tool invocation, with its request and result tucked behind a disclosure (assistant-ui's ToolFallback,
 * in our look). The head names the tool and its state: running (the label shimmers, a spinner), done (a tick and how
 * long), or didn't work. Opening it shows what Plux sent and what came back. Closed by default: a margin note.
 */
export function ToolCall({ toolName, args, result, isError, status }: Card<Record<string, unknown>> & { isError?: boolean }) {
  const [open, setOpen] = useState(false)
  const body = useId()
  const running = result === undefined && status?.type !== 'incomplete'
  const failed = !!isError || status?.type === 'incomplete'
  const name = toolWords(toolName)
  const head = running ? `Using ${name.toLowerCase()}` : failed ? `${name} didn’t work` : `Used ${name.toLowerCase()}`
  return (
    <section className={cx('cht-calls cht-tool', { finished: !running })} data-state={running ? 'run' : failed ? 'failed' : 'done'} aria-label={head} aria-busy={running}>
      <button type="button" className="cht-calls-head" aria-expanded={open} aria-controls={body} onClick={() => setOpen((o) => !o)}>
        <span className="cht-call-mark" aria-hidden="true">
          {running ? <i className="cht-spin" /> : failed ? <Icon name="close" size={12} /> : <Icon name="check" size={12} />}
        </span>
        <span className={cx('cht-calls-title', { 'cht-shine': running })}>{head}</span>
        <Icon name="chev" size={12} className={cx('cht-caret cht-calls-caret', { open })} />
      </button>
      <div id={body} className="cht-calls-body" data-open={open} inert={!open}>
        <div className="cht-tool-body">
          <div className="cht-tool-sec">
            <small>Request</small>
            <Payload value={args} />
          </div>
          <div className="cht-tool-sec">
            <small>Result</small>
            {running ? <p className="cht-faint">Waiting</p> : <Payload value={result} />}
          </div>
        </div>
      </div>
    </section>
  )
}

/** Kept for older imports: any tool this layer doesn't draw as a card is a plain tool call. */
export const ToolFallback = ToolCall

export const TOOL_CARDS = { ask: AskRecord, calls: CallsCard, steps: StepsCard, progress: ProgressCard, summary: SummaryCard, did: DidCard }
