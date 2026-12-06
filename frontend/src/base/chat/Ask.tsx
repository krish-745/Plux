'use client'
/*
 * The four forms the composer becomes (AskSpec in types.ts). Each draws its body and hands the dock its foot: the key
 * (the one primary action, glass), an optional Skip, and a hint. The dock keeps the foot in one place across every
 * form, so the key is the constant the eye follows while the body around it changes (MOTION.md).
 */
import { useEffect, useId, useMemo, useRef, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { GlassCheckbox } from '@/base/glass'
import MathText from '@/base/MathText'
import type { Answer, AskSpec, Opt, StepQ } from './types'

export type Foot = {
  /** The key's words. Changing them plays the glass letter swap. */
  label: string
  ready: boolean
  go: () => void
  /** A quiet line beside the key: a count. */
  hint?: string
  /** Show the arrow keys beside the key. */
  keys?: boolean
}

type FormProps<K extends AskSpec['kind']> = { spec: Extract<AskSpec, { kind: K }>; onFoot: (f: Foot) => void; onAnswer: (a: Answer) => void }

/** Rows that take the arrow keys: up and down move, Home and End jump. */
export function rove(e: KeyboardEvent<HTMLElement>, list: HTMLElement | null) {
  if (!list || !['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) return
  const rows = [...list.querySelectorAll<HTMLElement>('[data-row]:not([disabled]), .cht-check [role=checkbox]')]
  if (!rows.length) return
  const at = rows.indexOf(document.activeElement as HTMLElement)
  const to = e.key === 'Home' ? 0 : e.key === 'End' ? rows.length - 1 : Math.max(0, Math.min(rows.length - 1, at + (e.key === 'ArrowDown' ? 1 : -1)))
  e.preventDefault()
  rows[to]?.focus()
}

/** A number key (1 to 9) presses that row. */
export function numberKey(e: KeyboardEvent<HTMLElement>, count: number, press: (i: number) => void) {
  if (e.target instanceof HTMLInputElement) return false
  const n = Number(e.key)
  if (!Number.isInteger(n) || n < 1 || n > Math.min(9, count)) return false
  e.preventDefault()
  press(n - 1)
  return true
}

function Head({ title, note, extra }: { title: string; note?: string; extra?: ReactNode }) {
  return (
    <header className="cht-ask-head">
      <div>
        <h3 className="cht-ask-title">{title}</h3>
        {note && <p className="cht-ask-note">{note}</p>}
      </div>
      {extra}
    </header>
  )
}

/**
 * One option row: its number key, its label and hint, and its mark on the right. Pick-one's mark is a radio dot;
 * pick-many's is the glass checkbox (GlassCheckbox, the design system's own), so both rows line up the same way.
 */
/** One answer row, the same part every pick in the app uses (the chat's forms, a mock's question). */
/**
 * `mark` shows a checked answer once it is settled: the right row's key fills with pistachio and gets a tick, a wrong pick
 * gets the amber edge. A marked list is read-only: its rows stay focusable but don't change the pick.
 */
export function Row({ opt, i, on, multi, mark, onPress }: { opt: Opt; i: number; on: boolean; multi?: boolean; mark?: 'right' | 'wrong'; onPress: () => void }) {
  if (multi)
    return (
      <div className={cx('cht-row cht-check', { on })} style={{ '--i': i } as CSSProperties} onClick={onPress}>
        <kbd className="cht-row-key" aria-hidden="true">{i + 1}</kbd>
        <span className="cht-row-text">
          <b><MathText text={opt.label} /></b>
          {opt.hint && <small>{opt.hint}</small>}
        </span>
        {/* The box answers its own click and keys; the row's click covers the rest of the row. */}
        <span className="cht-check-box" onClick={(e) => e.stopPropagation()}>
          <GlassCheckbox size="sm" checked={on} onChange={() => onPress()} label="" aria-label={opt.label} />
        </span>
      </div>
    )
  return (
    <button type="button" data-row="" role="radio" aria-checked={on} data-mark={mark} aria-description={mark === 'right' ? 'The right answer' : mark === 'wrong' ? 'Your pick, not right' : undefined} className={cx('cht-row', { on })} style={{ '--i': i } as CSSProperties} onClick={onPress}>
      <kbd className="cht-row-key" aria-hidden="true">{mark === 'right' ? <Icon name="check" size={12} /> : i + 1}</kbd>
      <span className="cht-row-text">
        <b><MathText text={opt.label} /></b>
        {opt.hint && <small>{opt.hint}</small>}
      </span>
      <span className="cht-row-mark dot" aria-hidden="true" />
    </button>
  )
}

export function FieldForm({ spec, onFoot, onAnswer }: FormProps<'field'>) {
  const [value, setValue] = useState(spec.value ?? '')
  const id = useId()
  const field = useRef<HTMLInputElement>(null)
  const ready = value.trim().length > 0
  const go = () => ready && onAnswer({ text: value.trim() })
  useEffect(() => onFoot({ label: 'Save', ready, go }))
  useEffect(() => field.current?.focus({ preventScroll: true }), [])
  return (
    <div className="cht-ask">
      <Head title={spec.title} note={spec.note} />
      <label className="cht-label" htmlFor={id}>
        {spec.label}
      </label>
      <input
        id={id}
        ref={field}
        className="ui-input cht-input"
        value={value}
        placeholder={spec.placeholder}
        autoComplete="off"
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Enter') {
            e.preventDefault()
            go()
          }
        }}
      />
    </div>
  )
}

export function PickForm({ spec, onFoot, onAnswer }: FormProps<'pick'>) {
  const [pick, setPick] = useState<string | null>(null)
  const list = useRef<HTMLDivElement>(null)
  const chosen = spec.options.find((o) => o.id === pick)
  const go = () => pick && onAnswer({ pick })
  useEffect(() => onFoot({ label: chosen ? `Start with ${chosen.label}` : 'Pick one', ready: !!chosen, go }))
  useEffect(() => list.current?.querySelector<HTMLElement>('[data-row], .cht-check [role=checkbox]')?.focus({ preventScroll: true }), [])
  return (
    <div className="cht-ask">
      <Head title={spec.title} note={spec.note} />
      <div
        ref={list}
        className="cht-rows"
        role="radiogroup"
        aria-label={spec.title}
        onKeyDown={(e) => {
          rove(e, list.current)
          numberKey(e, spec.options.length, (i) => setPick(spec.options[i]?.id ?? null))
          if (e.key === 'Enter' && pick && !(e.target as HTMLElement).matches('[data-row]')) go()
        }}
      >
        {spec.options.map((o, i) => (
          <Row key={o.id} opt={o} i={i} on={pick === o.id} onPress={() => setPick(o.id)} />
        ))}
      </div>
    </div>
  )
}

export function MultiForm({ spec, onFoot, onAnswer }: FormProps<'multi'>) {
  const [picks, setPicks] = useState<string[]>([])
  const [q, setQ] = useState('')
  const list = useRef<HTMLDivElement>(null)
  const search = useRef<HTMLInputElement>(null)
  const id = useId()
  const shown = useMemo(() => {
    const t = q.trim().toLowerCase()
    return t ? spec.options.filter((o) => o.label.toLowerCase().includes(t) || o.hint?.toLowerCase().includes(t)) : spec.options
  }, [q, spec.options])
  const toggle = (oid: string) => setPicks((p) => (p.includes(oid) ? p.filter((x) => x !== oid) : [...p, oid]))
  const n = picks.length
  const go = () => n && onAnswer({ picks: spec.options.filter((o) => picks.includes(o.id)).map((o) => o.id) })
  useEffect(() => onFoot({ label: n ? `Add ${n === 1 ? 'this one' : `these ${n}`}` : 'Pick any', ready: n > 0, go, hint: n ? `${n} of ${spec.options.length}` : undefined }))
  useEffect(() => search.current?.focus({ preventScroll: true }), [])
  return (
    <div className="cht-ask">
      <Head title={spec.title} note={spec.note} />
      <div className="cht-search">
        <Icon name="magnifier" size={16} />
        <label className="mv-sr" htmlFor={id}>
          {spec.search}
        </label>
        <input
          id={id}
          ref={search}
          value={q}
          placeholder={spec.search}
          autoComplete="off"
          onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'ArrowDown') {
              e.preventDefault()
              list.current?.querySelector<HTMLElement>('[data-row], .cht-check [role=checkbox]')?.focus()
            }
            if (e.key === 'Enter') {
              e.preventDefault()
              if (shown.length === 1 && shown[0]) toggle(shown[0].id)
              else if (n) go()
            }
          }}
        />
      </div>
      <div ref={list} className="cht-rows cht-rows-scroll" role="group" aria-label={spec.title} onKeyDown={(e) => {
        rove(e, list.current)
        numberKey(e, shown.length, (i) => shown[i] && toggle(shown[i].id))
      }}>
        {shown.map((o, i) => (
          <Row key={o.id} opt={o} i={i} multi on={picks.includes(o.id)} onPress={() => toggle(o.id)} />
        ))}
        {!shown.length && (
          <p className="cht-none" role="status">
            Nothing called “{q.trim()}”. Check the spelling, or clear the search.
          </p>
        )}
      </div>
    </div>
  )
}

type StepAns = Record<string, { picks: string[]; own?: string }>

export function StepsForm({ spec, onFoot, onAnswer }: FormProps<'steps'>) {
  const [at, setAt] = useState(0)
  const [ans, setAns] = useState<StepAns>({})
  const [dir, setDir] = useState<1 | -1>(1)
  const list = useRef<HTMLDivElement>(null)
  const q: StepQ = spec.questions[at] ?? spec.questions[0]!
  const total = spec.questions.length
  const mine = ans[q.id] ?? { picks: [] }
  const last = at === total - 1
  const ready = mine.picks.length > 0 || !!mine.own?.trim()
  const set = (next: { picks: string[]; own?: string }) => setAns((a) => ({ ...a, [q.id]: next }))
  const press = (oid: string) => set({ ...mine, picks: q.multi ? (mine.picks.includes(oid) ? mine.picks.filter((x) => x !== oid) : [...mine.picks, oid]) : [oid] })
  const move = (by: 1 | -1) => {
    setDir(by)
    setAt((x) => Math.max(0, Math.min(total - 1, x + by)))
  }
  const go = () => {
    if (!ready) return
    if (last) onAnswer({ steps: ans })
    else move(1)
  }
  useEffect(() => onFoot({ label: last ? 'Finish' : 'Next', ready, go, keys: true }))
  useEffect(() => list.current?.querySelector<HTMLElement>('[data-row], .cht-check [role=checkbox]')?.focus({ preventScroll: true }), [at])
  const ownIndex = q.options.length
  return (
    <div className="cht-ask">
      <Head
        title={q.q}
        extra={
          <span className="cht-step-nav">
            <button type="button" className="cht-icon" aria-label="Previous question" disabled={at === 0} onClick={() => move(-1)}>
              <Icon name="chev" size={16} className="flip" />
            </button>
            <span className="cht-count" aria-live="polite">
              {at + 1} of {total}
            </span>
            <button type="button" className="cht-icon" aria-label="Next question" disabled={last || !ready} onClick={() => move(1)}>
              <Icon name="chev" size={16} />
            </button>
          </span>
        }
      />
      <div
        key={q.id}
        ref={list}
        className="cht-rows cht-step"
        data-dir={dir}
        role={q.multi ? 'group' : 'radiogroup'}
        aria-label={q.q}
        onKeyDown={(e) => {
          rove(e, list.current)
          numberKey(e, q.options.length + (q.own ? 1 : 0), (i) => (i === ownIndex ? list.current?.querySelector<HTMLInputElement>('input')?.focus() : q.options[i] && press(q.options[i].id)))
          if (e.key === 'Enter' && (e.target as HTMLElement).matches('input')) {
            e.preventDefault()
            go()
          }
        }}
      >
        {q.options.map((o, i) => (
          <Row key={o.id} opt={o} i={i} multi={q.multi} on={mine.picks.includes(o.id)} onPress={() => press(o.id)} />
        ))}
        {q.own && (
          <label className={cx('cht-row cht-own', { on: !!mine.own?.trim() })} style={{ '--i': ownIndex } as CSSProperties}>
            <kbd className="cht-row-key" aria-hidden="true">{ownIndex + 1}</kbd>
            <span className="mv-sr">Your own answer</span>
            <input data-row="" value={mine.own ?? ''} placeholder="Type your own" autoComplete="off" onChange={(e) => set({ picks: q.multi ? mine.picks : [], own: e.target.value })} />
          </label>
        )}
      </div>
    </div>
  )
}

/** The form for a spec. */
export function AskBody(props: { spec: AskSpec; onFoot: (f: Foot) => void; onAnswer: (a: Answer) => void }) {
  const { spec } = props
  if (spec.kind === 'field') return <FieldForm {...props} spec={spec} />
  if (spec.kind === 'pick') return <PickForm {...props} spec={spec} />
  if (spec.kind === 'multi') return <MultiForm {...props} spec={spec} />
  return <StepsForm {...props} spec={spec} />
}
