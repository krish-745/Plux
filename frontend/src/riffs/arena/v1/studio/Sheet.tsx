/**
 * Studio: Sheet (M16 numbers case, 03g §2–3, R-355). A real spreadsheet, small: column letters, row numbers, a formula
 * bar with the active cell's address and what's in it, cells you move between with the arrows and type numbers or
 * formulas into (Enter goes down, Tab goes right, F2 edits, Esc backs out). While a formula is open, a click on
 * another cell points at it, and every cell a formula reads takes a coloured box, the way a sheet shows it.
 *
 * Code recomputes every cell (STU-02, sheet.ts). The case comes from the student's goal and Plux's comment, pinned to
 * one cell, from their own record.
 *
 * The moment: the recompute ripple. Change an assumption and the change runs down the sheet through every cell that
 * reads it, nearest first, each one flashing as it takes the new number, and the check cells in the bar flip as
 * they pass. Handing it in, code walks the sheet cell by cell, dropping a pin on each place it checks, then the
 * report card (STU-05) shows the sheet as handed in with those pins.
 */
import { useEffect, useMemo, useRef, useState, type CSSProperties, type KeyboardEvent, type MouseEvent } from 'react'
import Icon from '@/base/Icon'
import Face from '@/base/Face'
import { cx } from '@/base/cx'
import { toast } from '@/base/glass'
import { useHandIn } from '../Wait'
import { Pin, StudioBar, StudioReport } from '@/base/arena'
import type { GoalId } from '../data'
import {
  CASES, COLS, FIXED, HEAD_ROWS, PLACEHOLDER, ROWS, UNITS, VERDICT,
  addr, checks as checksOf, dependents, editable, evaluate, isErr, parseAddr, refsOf, show, startCells, truthOf, worth,
  type SheetCheck, type Value,
} from './sheet-model'
import './sheet.css'

/** the boxes a formula's references take, in turn, as a sheet colours them */
const REF_TINTS = ['var(--c-blue)', 'var(--c-lav)', 'var(--c-pis)', 'var(--c-mar)']
/** ms between one check and the next while code marks the sheet */
const MARK = 280

type Pins = Record<string, { n: number; state: 'pass' | 'fail' | 'blank' }>

function pinsOf(cs: SheetCheck[], upTo = cs.length): Pins {
  const out: Pins = {}
  cs.forEach((c, i) => { if (i < upTo) out[c.at] = { n: i + 1, state: c.pass ? 'pass' : 'fail' } })
  return out
}

/** The grid: column letters, row numbers and the cells. Read-only when no handlers come in (the report's copy). */
function Grid({ vals, at, edit, editInCell, refs, flash, pins, note, mini, onCellDown, onCellDouble, onDraft, onEditKey, inputRef }: {
  cells: Record<string, string>
  vals: Record<string, Value>
  at?: string
  edit?: string | null
  editInCell?: boolean
  refs?: string[]
  flash?: { n: number; d: Record<string, number> }
  pins?: Pins
  note?: string
  mini?: boolean
  onCellDown?: (a: string, e: MouseEvent) => void
  onCellDouble?: (a: string) => void
  onDraft?: (s: string) => void
  onEditKey?: (e: KeyboardEvent<HTMLInputElement>) => void
  inputRef?: React.Ref<HTMLInputElement>
}) {
  const cur = at ? parseAddr(at) : null
  return (
    <div className={cx('sh1-grid', mini && 'is-mini')} role="grid" aria-label="Sheet" aria-readonly={!onCellDown || undefined}>
      <div className="sh1-corner" aria-hidden="true" />
      {COLS.map((c, i) => <div key={c} className={cx('sh1-colh', cur?.col === i && 'on')} aria-hidden="true">{c}</div>)}
      {Array.from({ length: ROWS }, (_, r0) => {
        const r = r0 + 1
        return [
          <div key={`h${r}`} className={cx('sh1-rowh', cur?.row === r && 'on')} aria-hidden="true">{r}</div>,
          ...COLS.map((_c, ci) => {
            const a = addr(ci, r)
            const fixed = FIXED[a]
            const can = editable(a)
            const v = vals[a]
            const isNum = typeof v === 'number'
            const ref = refs?.indexOf(a) ?? -1
            const d = flash?.d[a]
            const pin = pins?.[a]
            const editing = a === at && edit != null
            return (
              <div
                key={a}
                role="gridcell"
                aria-label={`${a}${fixed ? `, ${fixed}` : ''}`}
                aria-selected={a === at || undefined}
                className={cx(
                  'sh1-cell',
                  HEAD_ROWS.has(r) && 'is-head',
                  fixed && ci === 2 && !HEAD_ROWS.has(r) && 'is-how',
                  can && 'is-input',
                  can && ci === 1 && 'is-val',
                  isNum && 'is-num',
                  v != null && isErr(v) && 'is-err',
                  a === at && 'on',
                  ci === 3 && 'is-spare',
                  r === ROWS && 'is-last',
                )}
                data-ref={ref >= 0 ? '' : undefined}
                data-flash={d != null ? '' : undefined}
                style={{ ...(ref >= 0 ? { '--sh1-ref': REF_TINTS[ref % REF_TINTS.length] } : {}), ...(d != null ? { '--sh1-d': d } : {}) } as CSSProperties}
                onMouseDown={onCellDown && ((e) => onCellDown(a, e))}
                onDoubleClick={onCellDouble && (() => onCellDouble(a))}
              >
                {editing && editInCell ? (
                  <input
                    ref={inputRef}
                    className="sh1-in"
                    value={edit ?? ''}
                    onChange={(e) => onDraft?.(e.target.value)}
                    onKeyDown={onEditKey}
                    spellCheck={false}
                    autoComplete="off"
                    aria-label={`Editing ${a}`}
                  />
                ) : (
                  <span key={d != null ? `${a}-${flash!.n}` : a} className="sh1-v">
                    {editing ? edit : fixed ?? (show(v, UNITS[a]) || (PLACEHOLDER[a] && <i className="sh1-ph">{PLACEHOLDER[a]}</i>))}
                  </span>
                )}
                {a === note && <span className="sh1-noted" aria-hidden="true" />}
                {a === VERDICT && !editing && <Icon name="chev" size={12} className="sh1-dd" style={{ rotate: '90deg' }} />}
                {pin && <Pin n={pin.n} state={pin.state} className="sh1-pin" />}
                {a === at && !mini && <span className="sh1-handle" aria-hidden="true" />}
              </div>
            )
          }),
        ]
      })}
    </div>
  )
}

export default function SheetRoom({ goal, onLeave }: { goal: GoalId; onLeave: () => void }) {
  const kase = CASES[goal]
  const [cells, setCells] = useState<Record<string, string>>(() => startCells(kase))
  const [at, setAt] = useState('B8')
  const [edit, setEdit] = useState<string | null>(null)
  const [src, setSrc] = useState<'cell' | 'bar'>('cell')
  const [flash, setFlash] = useState<{ n: number; d: Record<string, number> }>({ n: 0, d: {} })
  const [phase, setPhase] = useState<'work' | 'marking' | 'done'>('work')
  const [step, setStep] = useState(0)
  const grid = useRef<HTMLDivElement>(null)
  const cellIn = useRef<HTMLInputElement>(null)
  const barIn = useRef<HTMLInputElement>(null)

  const vals = useMemo(() => evaluate(cells), [cells])
  const live = useMemo(() => checksOf(cells, vals), [cells, vals])
  const { graded, send, reset } = useHandIn('sheet', goal)
  /* the report card shows what the server worked out from the cells as handed in */
  const cs: SheetCheck[] = phase === 'done' && Array.isArray(graded) ? (graded as unknown as SheetCheck[]) : live
  const all = cs.every((c) => c.pass)
  const raw = cells[at] ?? FIXED[at] ?? ''
  const refs = refsOf(edit ?? cells[at])
  const nFormulas = Object.values(cells).filter((s) => s.startsWith('=')).length
  const nErrors = Object.values(vals).filter((v) => isErr(v)).length
  const editing = edit != null

  useEffect(() => { grid.current?.focus({ preventScroll: true }) }, [])
  useEffect(() => { if (editing) (src === 'cell' ? cellIn : barIn).current?.focus({ preventScroll: true }) }, [editing, src])

  /* marking: code walks the sheet, a pin on each place it checks, then the report */
  useEffect(() => {
    if (phase !== 'marking') return
    if (step < cs.length) {
      setAt(cs[step]!.at)
      const t = setTimeout(() => setStep((s) => s + 1), MARK)
      return () => clearTimeout(t)
    }
    if (graded === null) return /* code is still checking: the pins wait on the server */
    if (graded === 'failed') { toast('The hand-in didn’t reach the server. Your sheet is still here.'); setPhase('work'); return }
    const t = setTimeout(() => setPhase('done'), 640)
    return () => clearTimeout(t)
  }, [phase, step, cs, graded])

  const move = (dc: number, dr: number) => {
    const { col, row } = parseAddr(at)
    setAt(addr(Math.max(0, Math.min(COLS.length - 1, col + dc)), Math.max(1, Math.min(ROWS, row + dr))))
  }
  const commit = (a: string, text: string) => {
    const next = { ...cells, [a]: text.trim() }
    if (!next[a]) delete next[a]
    setCells(next)
    /* the ripple: the cell itself, then everything that reads it, nearest first */
    setFlash((f) => ({ n: f.n + 1, d: { [a]: 0, ...dependents(next, a) } }))
  }
  const begin = (text: string, from: 'cell' | 'bar' = 'cell') => {
    if (phase !== 'work' || !editable(at)) return
    setSrc(from)
    setEdit(text)
  }
  const finish = (dc: number, dr: number) => {
    if (edit != null) commit(at, edit)
    setEdit(null)
    move(dc, dr)
    grid.current?.focus({ preventScroll: true })
  }
  const cancel = () => { setEdit(null); grid.current?.focus({ preventScroll: true }) }

  const onEditKey = (e: KeyboardEvent<HTMLInputElement>) => {
    e.stopPropagation()
    if (e.key === 'Enter') { e.preventDefault(); finish(0, e.shiftKey ? -1 : 1) }
    else if (e.key === 'Tab') { e.preventDefault(); finish(e.shiftKey ? -1 : 1, 0) }
    else if (e.key === 'Escape') { e.preventDefault(); cancel() }
  }
  const onGridKey = (e: KeyboardEvent<HTMLDivElement>) => {
    if (phase !== 'work' || edit != null || e.metaKey || e.ctrlKey || e.altKey) return
    const arrows: Record<string, [number, number]> = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }
    if (arrows[e.key]) { e.preventDefault(); move(...arrows[e.key]!) }
    else if (e.key === 'Enter') { e.preventDefault(); move(0, e.shiftKey ? -1 : 1) }
    else if (e.key === 'Tab') { e.preventDefault(); move(e.shiftKey ? -1 : 1, 0) }
    else if (e.key === 'F2') { e.preventDefault(); begin(cells[at] ?? '') }
    else if ((e.key === 'Backspace' || e.key === 'Delete') && editable(at)) { e.preventDefault(); commit(at, '') }
    else if (e.key.length === 1 && editable(at)) { e.preventDefault(); begin(e.key) }
  }
  const onCellDown = (a: string, e: MouseEvent) => {
    if (phase !== 'work') return
    /* pointing: a click while a formula waits for a cell puts that cell's address in */
    if (edit != null && edit.startsWith('=') && /[=+\-*/(×÷−]\s*$/.test(edit) && a !== at) {
      e.preventDefault()
      setEdit(edit + a)
      ;(src === 'cell' ? cellIn : barIn).current?.focus({ preventScroll: true })
      return
    }
    if ((e.target as HTMLElement).closest('input')) return
    if (edit != null) commit(at, edit)
    setEdit(null)
    setAt(a)
    e.preventDefault()
    grid.current?.focus({ preventScroll: true })
  }

  const hand = () => {
    if (edit != null) { commit(at, edit); setEdit(null) }
    setStep(0)
    send({ cells })
    setPhase('marking')
  }
  const barChecks = phase === 'marking' ? cs.map((c, i) => (i < step ? c : { ...c, pass: false, tried: false })) : cs

  if (phase === 'done') return <Report kase={kase} cells={cells} vals={vals} cs={cs} onBack={() => { reset(); setPhase('work'); setAt('B8') }} onLeave={onLeave} />

  const t = truthOf(vals)
  const note = kase.note

  return (
    <main className="ar1-room sh1-room" data-phase={phase}>
      <StudioBar
        icon="cells"
        word="Sheet"
        brief={kase.brief}
        checks={barChecks}
        ready={all}
        onLeave={() => { onLeave(); toast('Left the sheet. Nothing was handed in.') }}
        onHand={phase === 'work' ? hand : undefined}
        end={phase === 'marking' ? <span className="ui-status" data-state="busy">Code is checking</span> : undefined}
      />

      <div className="sh1-body">
        <div className="sh1-book">
          {/* the formula bar: where you are, and what's really in the cell */}
          <div className="sh1-fbar">
            <span className="sh1-addr" aria-label="Active cell">{at}</span>
            <span className="sh1-fx" aria-hidden="true">fx</span>
            {phase === 'marking' ? (
              <span className="sh1-fmark">Code is checking {at}{cs[step] ? `: ${cs[step]!.label.toLowerCase()}` : ''}</span>
            ) : (
              <input
                ref={barIn}
                className={cx('sh1-fin', (edit ?? raw).startsWith('=') && 'is-formula')}
                value={edit ?? raw}
                readOnly={!editable(at)}
                onFocus={() => { if (edit == null && editable(at)) begin(cells[at] ?? '', 'bar') }}
                onChange={(e) => { setSrc('bar'); setEdit(e.target.value) }}
                onKeyDown={onEditKey}
                spellCheck={false}
                autoComplete="off"
                aria-label={`What's in ${at}`}
                placeholder={editable(at) ? 'A number, or = for a formula' : ''}
              />
            )}
          </div>

          <div ref={grid} className="sh1-gridwrap" tabIndex={0} onKeyDown={onGridKey} aria-label={`Sheet, ${kase.tab}. Arrows move, type to fill, = starts a formula.`}>
            <Grid
              cells={cells}
              vals={vals}
              at={at}
              edit={edit}
              editInCell={src === 'cell'}
              refs={refs}
              flash={flash}
              pins={phase === 'marking' ? pinsOf(cs, step) : undefined}
              note={note.at}
              onCellDown={onCellDown}
              onCellDouble={(a) => { if (a === at) begin(cells[a] ?? '') }}
              onDraft={setEdit}
              onEditKey={onEditKey}
              inputRef={cellIn}
            />
          </div>

          {/* the foot: the sheet's tab, and what code is doing */}
          <footer className="sh1-foot">
            <span className="sh1-tab"><Icon name="cells" size={13} /> {kase.tab}</span>
            <span className="sh1-stat">
              {nFormulas} formula{nFormulas === 1 ? '' : 's'}
              <i aria-hidden="true">·</i>
              <span className={nErrors ? 'is-err' : undefined}>{nErrors} error{nErrors === 1 ? '' : 's'}</span>
              <i aria-hidden="true">·</i>
              Code works out every cell
            </span>
          </footer>
        </div>

        <aside className="sh1-side">
          {/* Plux's comment, on its cell, the way a sheet keeps one */}
          <figure className="sh1-note">
            <figcaption><Face mood="listening" size={26} tone="Paper" /> <b>Plux</b> <span>on {note.at}</span></figcaption>
            <p>{note.text}</p>
          </figure>
          <dl className="sh1-keys">
            <div><dt><kbd className="ui-kbd">=</kbd></dt><dd>starts a formula</dd></div>
            <div><dt>Click</dt><dd>a cell to point at it</dd></div>
            <div><dt><kbd className="ui-kbd">↵</kbd></dt><dd>down, <kbd className="ui-kbd">Tab</kbd> right</dd></div>
            <div><dt><kbd className="ui-kbd">F2</kbd></dt><dd>edits, <kbd className="ui-kbd">Esc</kbd> backs out</dd></div>
          </dl>
          <p className="sh1-live" aria-live="polite">
            {Number.isFinite(t.ratio) ? <>From your inputs, one {kase.who} pays back <b>{show(t.ratio, '×')}</b> what they cost.</> : 'Fill the inputs to see what one customer pays back.'}
          </p>
        </aside>
      </div>
    </main>
  )
}

function Report({ kase, cells, vals, cs, onBack, onLeave }: {
  kase: (typeof CASES)[GoalId]
  cells: Record<string, string>
  vals: Record<string, Value>
  cs: SheetCheck[]
  onBack: () => void
  onLeave: () => void
}) {
  const t = truthOf(vals)
  const n = cs.filter((c) => c.pass).length
  const yes = worth(t)
  const reasons = [2, 3, 4, 5].map((r) => cells[`C${r}`] ?? '')
  /* what code marked (Practised, E8): a reason someone could check names a number or a source */
  const sourced = reasons.filter((s) => /\d|rival|compet|survey|asked|quote|bill|invoice|ads?\b|campaign|report|data|pric/i.test(s)).length
  const miss = cs.find((c) => !c.pass)
  const next = !miss
    ? 'Change one assumption and find what it takes to flip the verdict.'
    : miss.id === 'why'
      ? 'Give each assumption a reason someone could check: a rival’s price, a bill, a survey.'
      : miss.id === 'verdict'
        ? 'Read B11 and B12 again, then answer B14. Three times back within a year is the usual bar.'
        : `Write ${miss.at} as a formula (start with =), so it follows when an assumption moves.`
  return (
    <main className="ar1-room is-end sh1-room is-report">
      <StudioReport
        title={n === cs.length ? 'The numbers hold.' : `${n} of ${cs.length} hold up.`}
        sub={<>{kase.tab}: at {show(vals.B2, '₹')} a month, one {kase.who} is worth {show(t.ltv, '₹')} and costs {show(vals.B4, '₹')} to get. That’s {show(t.ratio, '×')} back, earned in {show(t.payback, 'months')} months. {yes ? 'Worth getting.' : 'Not yet worth getting.'}</>}
        artefact={<Grid cells={cells} vals={vals} pins={pinsOf(cs)} mini />}
        checks={cs.map((c) => (c.pass ? { ...c, note: undefined } : c))}
        marked={[{
          label: 'Reasons you could defend',
          level: Math.max(1, Math.min(4, sourced)),
          quote: reasons.find(Boolean) || undefined,
          feedback: sourced >= 3 ? 'Most of your reasons name a source. That’s what an investor asks for next.' : 'Say where each number comes from: a rival’s price, a bill, a survey. “I think” won’t hold up in the room.',
          practised: true,
        }]}
        next={next}
        saved="Saved to your Notebook, under Numbers"
        acts={<button type="button" className="pill small" onClick={onBack}>Back to the sheet</button>}
        onLeave={onLeave}
      />
    </main>
  )
}
