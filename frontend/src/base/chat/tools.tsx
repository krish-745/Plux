'use client'
/*
 * Tool calls, the way the reference recording (taste: tool_call.mp4) shows them: one bordered group under Plux's line.
 *
 *   head   the tools' icons, stacked; "Using 3 tools", "Waiting for you", "Used 4 tools"; "1 didn't work"; the total
 *          time once done; a chevron
 *   rows   one per call: icon, what it's doing or did ("Reading the syllabus" → "Read the syllabus"), what it found and
 *          how long ("6 units · 0.9s"), a spinner / tick / alert, and its own chevron that opens the request and result
 *
 * The group is open while it works or waits on the student (Retry, Allow), and folds to its head once every call is in.
 * A row's request and result stay closed until tapped. Nothing opens by itself after the work is done.
 *
 * Plain tool calls (assistant-ui's Fallback, grouped by its ToolGroup) and Plux's scripted work group (CallsCard) both
 * draw with ToolBox and ToolRow, so every tool call in the app looks the same.
 */
import { createContext, useContext, useEffect, useId, useRef, useState, type ReactNode } from 'react'
import { useAuiState, type ToolCallMessagePartProps } from '@assistant-ui/react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { TOOL_CARD_NAMES } from './tool-names'

export type RowState = 'run' | 'done' | 'failed' | 'asking' | 'denied'

export const secs = (ms: number) => (ms < 1000 ? `${Math.round(ms)}ms` : `${(ms / 1000).toFixed(1)}s`)

/** "search_notes" → "Search notes". */
export const toolWords = (name: string) => {
  const w = name.replace(/[_-]+/g, ' ').replace(/([a-z])([A-Z])/g, '$1 $2').trim().toLowerCase()
  return w.charAt(0).toUpperCase() + w.slice(1)
}

/** How a tool reads in a row. Screens add their own tools with `TOOL_LABELS.my_tool = {…}`. */
export type ToolLabel = {
  icon: string
  doing: (args: Record<string, unknown>) => string
  done: (args: Record<string, unknown>) => string
  /** What it found, from its result: "6 units". */
  meta?: (result: unknown, args: Record<string, unknown>) => string | undefined
}
const r = (v: unknown) => (v && typeof v === 'object' ? (v as Record<string, unknown>) : {})
export const TOOL_LABELS: Record<string, ToolLabel> = {
  read_syllabus: { icon: 'notes', doing: () => 'Reading the syllabus', done: () => 'Read the syllabus', meta: (res) => (r(res).units ? `${r(res).units} units` : undefined) },
  update_pass: { icon: 'ticket', doing: () => 'Adding it to your pass', done: () => 'Added it to your pass', meta: (_, a) => Object.keys(a)[0] },
  save_consent: { icon: 'lock', doing: () => 'Saving your yes', done: () => 'Saved your yes', meta: () => 'on this device' },
  look_up_programme: {
    icon: 'book',
    doing: (a) => `Looking up ${a.programme ?? 'your programme'}`,
    done: (a) => `Looked up ${a.programme ?? 'your programme'}`,
    meta: (res) => (r(res).cores_so_far !== undefined ? `${r(res).cores_so_far} cores so far` : undefined)
  },
  /* The Professor's own tools (backend tools.py), named as the sidebar's reply shows them. */
  search_notes: { icon: 'magnifier', doing: () => 'Reading your notes', done: () => 'Read your notes' },
  show_cards: { icon: 'card-pair', doing: () => 'Reading your cards', done: () => 'Read your cards' },
  show_lesson: { icon: 'board', doing: () => 'Finding a board lesson', done: () => 'Found a board lesson' },
  propose_change: { icon: 'list', doing: () => 'Drafting a plan change', done: () => 'Drafted a plan change' },
  start_check: { icon: 'checked-doc', doing: () => 'Starting a check', done: () => 'Started a check' },
  recall: { icon: 'bulb', doing: () => 'Recalling what you told me', done: () => 'Recalled what you told me' },
  remember: { icon: 'notes', doing: () => 'Noting what you told me', done: () => 'Noted what you told me' },
  update_profile: { icon: 'check', doing: () => 'Updating your profile', done: () => 'Updated your profile' }
}
export const labelFor = (name: string): ToolLabel =>
  TOOL_LABELS[name] ?? { icon: /search|find/.test(name) ? 'magnifier' : /read|get|look/.test(name) ? 'notes' : /save|update|add|set/.test(name) ? 'check' : 'bolt', doing: () => `Running ${toolWords(name).toLowerCase()}`, done: () => toolWords(name) }

/** A request or result, as the lines a person reads: `key  value` for a flat object, indented JSON for anything deeper. */
export function Payload({ value }: { value: unknown }) {
  if (value === undefined) return <p className="cht-faint">Nothing yet</p>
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

/** The group: head and rows. `open` is the group's own state; the student's tap wins over it from then on. */
export function ToolBox({ icons, title, shine, bad, took, open: auto, children, label }: { icons: string[]; title: string; shine?: boolean; bad?: number; took?: number; open: boolean; children: ReactNode; label?: string }) {
  const [mine, setMine] = useState<boolean | null>(null)
  const open = mine ?? auto
  const body = useId()
  return (
    <section className="cht-tb" data-open={open} aria-label={label ?? title} aria-busy={!!shine}>
      <button type="button" className="cht-tb-head" aria-expanded={open} aria-controls={body} onClick={() => setMine(!open)}>
        <span className="cht-tb-stack" aria-hidden="true">
          {[...new Set(icons)].slice(0, 4).map((i) => (
            <span key={i} className="cht-tb-chip">
              <Icon name={i} size={12} />
            </span>
          ))}
        </span>
        <span key={title} className={cx('cht-tb-title', { 'cht-shine': shine })}>
          {title}
        </span>
        <span className="cht-tb-end">
          {!!bad && <span className="cht-tb-bad">{bad} didn’t work</span>}
          {took !== undefined && <span className="cht-tb-meta">{secs(took)}</span>}
          <Icon name="chev" size={12} className={cx('cht-tb-caret', { open })} />
        </span>
      </button>
      <div id={body} className="cht-tb-body" data-open={open} inert={!open}>
        <div>
          <ol className="cht-tb-rows">{children}</ol>
        </div>
      </div>
    </section>
  )
}

/** One call. Its chevron opens what was sent and what came back; `plain` rows (a plan's steps) have nothing to open. */
export function ToolRow({ icon, label, state, meta, note, actions, request, result, plain }: { icon: string; label: string; state: RowState; meta?: string; note?: string; actions?: ReactNode; request?: unknown; result?: unknown; plain?: boolean }) {
  const [open, setOpen] = useState(false)
  const body = useId()
  return (
    <li className="cht-tr" data-state={state} data-open={open}>
      <div className="cht-tr-line">
        <Icon name={icon} size={14} className="cht-tr-icon" />
        <span className="cht-tr-text">
          <span key={label} className={cx('cht-tr-label', { 'cht-shine': state === 'run' })}>
            {label}
          </span>
          {note && <small>{note}</small>}
        </span>
        {actions && <span className="cht-tr-do">{actions}</span>}
        {meta && <span className="cht-tb-meta">{meta}</span>}
        <span className="cht-tr-mark" aria-hidden="true">
          {state === 'run' ? <i className="cht-spin" /> : state === 'done' ? <Icon name="check" size={12} /> : state === 'failed' ? <Icon name="alert" size={13} /> : state === 'asking' ? <Icon name="lock" size={12} /> : <Icon name="close" size={12} />}
        </span>
        {!plain && (
        <button type="button" className="cht-tr-open" aria-expanded={open} aria-controls={body} aria-label={open ? `Hide details: ${label}` : `Details: ${label}`} onClick={() => setOpen((o) => !o)}>
          <Icon name="chev" size={12} className={cx('cht-tb-caret', { open })} />
        </button>
        )}
      </div>
      {!plain && (
      <div id={body} className="cht-tb-body" data-open={open} inert={!open}>
        <div>
        <div className="cht-tool-body">
          <div className="cht-tool-sec">
            <small>Request</small>
            <Payload value={request} />
          </div>
          <div className="cht-tool-sec">
            <small>Result</small>
            <Payload value={state === 'run' || state === 'asking' ? undefined : result} />
          </div>
        </div>
        </div>
      </div>
      )}
    </li>
  )
}

/* ---------- Plain tool calls: assistant-ui's Fallback, grouped by its ToolGroup ---------- */

type Report = (id: string, ms: number | null) => void
const Group = createContext<{ report: Report } | null>(null)

type Card<A> = ToolCallMessagePartProps<A, unknown>

/** How long a call ran, measured here: from when its row first showed running to when its result landed. */
function useTook(id: string, running: boolean) {
  const start = useRef<number | null>(running ? performance.now() : null)
  const [took, setTook] = useState<number | null>(null)
  useEffect(() => {
    if (running) start.current ??= performance.now()
    else if (start.current !== null && took === null) setTook(performance.now() - start.current)
  }, [running, took])
  const g = useContext(Group)
  useEffect(() => g?.report(id, took), [g, id, took])
  return took
}

/** A plain tool call as a row. Outside a ToolGroup (a screen that doesn't group) it draws its own one-row box. */
export function ToolCall({ toolName, toolCallId, args, result, isError, status }: Card<Record<string, unknown>> & { isError?: boolean }) {
  const running = result === undefined && status?.type !== 'incomplete'
  const failed = !!isError || status?.type === 'incomplete'
  const took = useTook(toolCallId, running)
  const l = labelFor(toolName)
  const state: RowState = running ? 'run' : failed ? 'failed' : 'done'
  const found = state === 'done' ? l.meta?.(result, args) : undefined
  const row = <ToolRow icon={l.icon} label={state === 'run' ? l.doing(args) : state === 'failed' ? `${l.done(args)} didn’t work` : l.done(args)} state={state} meta={[found, took !== null ? secs(took) : undefined].filter(Boolean).join(' · ') || undefined} request={args} result={result} />
  if (useContext(Group)) return row
  return (
    <ToolBox icons={[l.icon]} title={running ? 'Using 1 tool' : 'Used 1 tool'} shine={running} bad={failed ? 1 : 0} took={took ?? undefined} open={running}>
      {row}
    </ToolBox>
  )
}

/**
 * assistant-ui's ToolGroup: consecutive tool-call parts in one box. Our cards (forms, the summary, the work group) are
 * tool calls too, but they aren't tools to the student: a run of them is drawn bare, outside any box.
 */
export function ToolGroup({ startIndex, endIndex, children }: { startIndex: number; endIndex: number; children?: ReactNode }) {
  const parts = useAuiState((s) => s.message.parts)
  const calls = parts.slice(startIndex, endIndex + 1).filter((p) => p.type === 'tool-call') as { toolName: string; toolCallId: string; result?: unknown; isError?: boolean }[]
  const [times, setTimes] = useState<Record<string, number | null>>({})
  const ctx = useRef({ report: ((id, ms) => setTimes((t) => (t[id] === ms ? t : { ...t, [id]: ms }))) as Report }).current
  if (calls.some((c) => TOOL_CARD_NAMES.has(c.toolName))) return <>{children}</>
  const running = calls.filter((c) => c.result === undefined && !c.isError).length
  const bad = calls.filter((c) => c.isError).length
  const n = calls.length
  const all = Object.values(times)
  const took = !running && all.length && all.every((t) => t !== null) ? all.reduce<number>((a, b) => a + (b ?? 0), 0) : undefined
  return (
    <Group.Provider value={ctx}>
      <ToolBox icons={calls.map((c) => labelFor(c.toolName).icon)} title={running ? `Using ${n} ${n === 1 ? 'tool' : 'tools'}` : `Used ${n} ${n === 1 ? 'tool' : 'tools'}`} shine={!!running} bad={bad} took={took} open={!!running || !!bad}>
        {children}
      </ToolBox>
    </Group.Provider>
  )
}

/**
 * The tools a reply ran, as one box of finished rows (the sidebar's backend turns, where the names arrive with the
 * answer). `running` is the wait before any words: one row says what it is doing (`doing`, else "Thinking it through").
 * Folds to its head once done; the student's tap opens it.
 */
export function ToolRun({ names, running = false, doing, icon = 'bolt' }: { names: readonly string[]; running?: boolean; doing?: string; icon?: string }) {
  const n = running ? 1 : names.length
  if (!n) return null
  const rows = running
    ? [{ icon, label: doing ?? 'Thinking it through', state: 'run' as const }]
    : names.map((name) => {
        const l = labelFor(name)
        return { icon: l.icon, label: l.done({}), state: 'done' as const }
      })
  return (
    <ToolBox icons={rows.map((x) => x.icon)} title={running ? 'Using 1 tool' : `Used ${n} ${n === 1 ? 'tool' : 'tools'}`} shine={running} open={running}>
      {rows.map((x, i) => (
        <ToolRow key={`${x.label}-${i}`} icon={x.icon} label={x.label} state={x.state} plain />
      ))}
    </ToolBox>
  )
}
