/**
 * Studio: Canvas (M12, fix this screen; PRD 03g §2/§3), drawn as the design tool it is. A file bar with the view
 * toggles, the layers on the left, the artboard in the middle on a dotted canvas with rulers, the inspector on the
 * right for the selected layer. Click a layer (on the artboard or in the list) to select it: handles at its corners,
 * redlines for the space around it. The screen is the student's own (a sign-up for the thing their next test needs),
 * with five planted flaws; code measures each fix as it's made, and a pin on the artboard marks where each check lives.
 *
 * The authored moment is the measure pass. Hand it in, the tool chrome dims, and a scan line runs down the artboard:
 * each pin turns over to its result as the line crosses it, then the report card (STU-05) shows the screen as handed
 * in, with the same pins.
 */
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { cx } from '@/base/cx'
import Icon from '@/base/Icon'
import Face from '@/base/Face'
import { toast } from '@/base/glass'
import { useHandIn } from '../Wait'
import { Pin, StudioBar, StudioReport, type StudioCheck } from '@/base/arena'
import type { GoalId } from '../data'
import { BG, CHECKS, COPY, GRID, INKS, PLANTED, contrastOf, measure, nextStep, type CheckId, type Spec } from './canvas-spec'
import './canvas.css'

type LayerId = 'frame' | 'title' | 'body' | 'email' | 'error' | 'cta' | 'second'
type Copy = (typeof COPY)[GoalId]

const LAYERS: { id: LayerId; kind: 'frame' | 'text' | 'input' | 'button'; name: (c: Copy, s: Spec) => string; depth: number }[] = [
  { id: 'frame', kind: 'frame', name: () => 'Sign up', depth: 0 },
  { id: 'title', kind: 'text', name: () => 'Title', depth: 1 },
  { id: 'body', kind: 'text', name: () => 'Body', depth: 1 },
  { id: 'email', kind: 'input', name: () => 'Email field', depth: 1 },
  { id: 'error', kind: 'text', name: () => 'Error message', depth: 2 },
  { id: 'cta', kind: 'button', name: (c) => c.cta, depth: 1 },
  { id: 'second', kind: 'button', name: (_, s) => (s.secondary === 'link' ? 'Learn more, link' : 'Learn more'), depth: 1 },
]
const GLYPH = { frame: '#', text: 'T', input: '▭', button: '▢' } as const
const PIN_OF = Object.fromEntries(CHECKS.map((c, i) => [c.layer, { n: i + 1, id: c.id }])) as Partial<Record<LayerId, { n: number; id: CheckId }>>
const pinState = (c?: StudioCheck): 'pass' | 'fail' | 'blank' => (!c ? 'blank' : c.pass ? 'pass' : c.tried ? 'fail' : 'blank')
const WORD = ['None', 'One', 'Two', 'Three', 'Four', 'Five']
const KIND_WORD = { frame: 'Frame, auto layout', text: 'Text', input: 'Input', button: 'Button' } as const

/* ── The artboard: the spec drawn by our own parts. Live (selectable, redlines) on the canvas; still in the report ── */

function Board({ spec, copy, checks, sel, hover, onSel, onHover, grid, redlines, scan, still }: {
  spec: Spec
  copy: Copy
  checks: StudioCheck[]
  sel?: LayerId | null
  hover?: LayerId | null
  onSel?: (l: LayerId) => void
  onHover?: (l: LayerId | null) => void
  grid?: boolean
  redlines?: boolean
  /** the measure pass: the pins wait face down until the scan line crosses them */
  scan?: boolean
  still?: boolean
}) {
  const byId = Object.fromEntries(checks.map((c) => [c.id, c])) as Record<string, StudioCheck>
  const handles = <><i className="cv1-h is-tl" /><i className="cv1-h is-tr" /><i className="cv1-h is-bl" /><i className="cv1-h is-br" /></>
  const pin = (id: LayerId, cls?: string) => {
    const p = PIN_OF[id]
    if (!p) return null
    const c = byId[p.id]
    return <Pin key={`${p.id}-${c?.pass}-${c?.tried}`} n={p.n} state={pinState(c)} className={cx('cv1-pin', cls)} label={c ? `${c.label}${c.note ? `: ${c.note}` : ''}` : undefined} />
  }
  const layer = (id: LayerId, node: ReactNode) => (
    <div
      className={cx('cv1-l', sel === id && 'is-sel', hover === id && sel !== id && 'is-hover')}
      data-layer={id}
      onPointerEnter={still ? undefined : () => onHover?.(id)}
      onPointerLeave={still ? undefined : () => onHover?.(null)}
      onClick={still ? undefined : (e) => { e.stopPropagation(); onSel?.(id) }}
    >
      {node}
      {sel === id && !still && handles}
      {id === 'cta' && !still && (sel === 'cta' || hover === 'cta' || redlines) && <span className="cv1-rl-h" aria-hidden="true"><b>{spec.buttonH}</b></span>}
      {pin(id)}
    </div>
  )
  /* the space between blocks is its own spacer, so a redline can stand in it and say its size */
  const gap = (k: string, near: LayerId[]) => {
    const on = !still && (redlines || sel === 'frame' || near.includes(sel as LayerId) || near.includes(hover as LayerId))
    return (
      <i key={k} className={cx('cv1-gap', on && 'is-on', spec.gap % GRID !== 0 && 'is-off')} style={{ height: spec.gap }} aria-hidden="true">
        <b>{spec.gap}</b>
      </i>
    )
  }
  return (
    <div
      className={cx('cv1-frame', sel === 'frame' && 'is-sel', hover === 'frame' && sel !== 'frame' && 'is-hover', scan && 'is-scan', still && 'is-still')}
      style={{ '--cv1-ink': spec.bodyInk, '--cv1-btn-h': `${spec.buttonH}px`, background: BG } as CSSProperties}
      data-layer="frame"
      onPointerEnter={still ? undefined : () => onHover?.('frame')}
      onClick={still ? undefined : (e) => { e.stopPropagation(); onSel?.('frame') }}
    >
      <span className="cv1-frame-name">{copy.app} / Sign up</span>
      {grid && <span className="cv1-grid" aria-hidden="true" />}
      {sel === 'frame' && !still && handles}
      {pin('frame', 'is-frame')}
      {layer('title', <h3 className="cv1-title">{copy.title}</h3>)}
      {gap('g1', ['title', 'body'])}
      {layer('body', <p className="cv1-body">{copy.body}</p>)}
      {gap('g2', ['body', 'email'])}
      {layer('email', (
        <span className={cx('cv1-field', spec.error && 'is-error')}>
          <span className="cv1-field-k">College email</span>
          <span className="cv1-input">{spec.error ? 'me@gmail.com' : 'you@college.ac.in'}</span>
          {spec.error && <span className="cv1-err">{copy.error}</span>}
        </span>
      ))}
      {gap('g3', ['email', 'cta'])}
      {layer('cta', <span className="cv1-btn">{copy.cta}</span>)}
      {gap('g4', ['cta', 'second'])}
      {layer('second', <span className={spec.secondary === 'link' ? 'cv1-link' : 'cv1-btn'}>Learn more</span>)}
    </div>
  )
}

/* ── The inspector: the selected layer's properties, and its check measured as it changes ── */

function Stepper({ value, min, max, step = 1, onChange, unit = 'px', label }: { value: number; min: number; max: number; step?: number; onChange: (v: number) => void; unit?: string; label: string }) {
  return (
    <div className="cv1-step" role="group" aria-label={label}>
      <button type="button" aria-label={`Less ${label.toLowerCase()}`} onClick={() => onChange(Math.max(min, value - step))}>−</button>
      <input
        type="number"
        value={value}
        min={min}
        max={max}
        aria-label={label}
        onChange={(e) => { const n = Number(e.target.value); if (Number.isFinite(n)) onChange(Math.min(max, Math.max(min, Math.round(n)))) }}
      />
      <span>{unit}</span>
      <button type="button" aria-label={`More ${label.toLowerCase()}`} onClick={() => onChange(Math.min(max, value + step))}>+</button>
    </div>
  )
}

function Measured({ c, n }: { c?: StudioCheck; n?: number }) {
  if (!c || !n) return <p className="cv1-measure is-none">Nothing measured on this layer. It’s fine as it is.</p>
  return (
    <p className="cv1-measure" data-pass={c.pass ? '' : undefined}>
      <Pin n={n} state={c.pass ? 'pass' : 'fail'} />
      <span><b>{c.pass ? 'Passes' : 'Not yet'}</b>{c.label}{c.note && <small>{c.note}</small>}</span>
    </p>
  )
}

function Inspector({ sel, spec, set, checks, rects, copy }: { sel: LayerId; spec: Spec; set: (p: Partial<Spec>, why: CheckId) => void; checks: StudioCheck[]; rects: Partial<Record<LayerId, number[]>>; copy: Copy }) {
  const L = LAYERS.find((l) => l.id === sel)!
  const p = PIN_OF[sel === 'error' ? 'email' : sel]
  const c = p ? checks.find((x) => x.id === p.id) : undefined
  const r = rects[sel] ?? [0, 0, 0, 0]
  return (
    <aside className="cv1-inspect" aria-label="Inspector">
      <header className="cv1-ins-head">
        <span className="cv1-glyph">{GLYPH[L.kind]}</span>
        <span><b>{L.name(copy, spec)}</b><small>{sel === 'second' && spec.secondary === 'link' ? 'Link' : KIND_WORD[L.kind]}</small></span>
      </header>
      <section className="cv1-sec">
        <div className="cv1-xywh">{(['X', 'Y', 'W', 'H'] as const).map((k, i) => <span key={k} className="cv1-num"><small>{k}</small>{r[i]}</span>)}</div>
      </section>

      {sel === 'body' && (
        <section className="cv1-sec">
          <h4>Text colour <span>on white</span></h4>
          <div className="cv1-inks" role="radiogroup" aria-label="Text colour">
            {INKS.map((ink) => {
              const k = contrastOf(ink)
              return (
                <button key={ink} type="button" role="radio" aria-checked={spec.bodyInk === ink} className={cx('cv1-ink', spec.bodyInk === ink && 'on')} onClick={() => set({ bodyInk: ink }, 'contrast')}>
                  <span className="cv1-ink-sw" style={{ color: ink }}>Aa</span>
                  <code>{ink}</code>
                  <em data-pass={k >= 4.5 ? '' : undefined}>{k} : 1</em>
                </button>
              )
            })}
          </div>
        </section>
      )}
      {sel === 'cta' && (
        <section className="cv1-sec">
          <h4>Height</h4>
          <Stepper label="Height" value={spec.buttonH} min={12} max={64} step={4} onChange={(v) => set({ buttonH: v }, 'target')} />
          <div className="cv1-chips">{[24, 32, 44].map((v) => <button key={v} type="button" className={cx('cv1-chip', spec.buttonH === v && 'on')} onClick={() => set({ buttonH: v }, 'target')}>{v}</button>)}</div>
        </section>
      )}
      {sel === 'frame' && (
        <section className="cv1-sec">
          <h4>Auto layout <span>vertical, padding 24</span></h4>
          <div className="cv1-row"><span>Gap between</span><Stepper label="Gap" value={spec.gap} min={0} max={48} onChange={(v) => set({ gap: v }, 'grid')} /></div>
          <div className="cv1-chips">{[8, 16, 24].map((v) => <button key={v} type="button" className={cx('cv1-chip', spec.gap === v && 'on')} onClick={() => set({ gap: v }, 'grid')}>{v}</button>)}</div>
        </section>
      )}
      {sel === 'second' && (
        <section className="cv1-sec">
          <h4>Style</h4>
          <div className="cv1-seg" role="radiogroup" aria-label="Style">
            {(['primary', 'link'] as const).map((v) => (
              <button key={v} type="button" role="radio" aria-checked={spec.secondary === v} className={cx(spec.secondary === v && 'on')} onClick={() => set({ secondary: v }, 'primary')}>{v === 'primary' ? 'Primary button' : 'Text link'}</button>
            ))}
          </div>
        </section>
      )}
      {(sel === 'email' || sel === 'error') && (
        <section className="cv1-sec">
          <h4>States</h4>
          <div className="cv1-states">
            <span className="cv1-state"><i /> Default</span>
            <span className="cv1-state"><i /> Focused</span>
            {spec.error ? (
              <span className="cv1-state is-on"><i /> Error
                <button type="button" className="cv1-x" aria-label="Remove the error state" onClick={() => set({ error: false }, 'error')}><Icon name="close" size={12} /></button>
              </span>
            ) : (
              <button type="button" className="cv1-add" onClick={() => set({ error: true }, 'error')}><Icon name="plus" size={13} /> Add an error state</button>
            )}
          </div>
          {spec.error && <p className="cv1-said">“{copy.error}”</p>}
        </section>
      )}
      {sel === 'title' && (
        <section className="cv1-sec">
          <h4>Type</h4>
          <div className="cv1-row"><span>Size, weight</span><span className="cv1-ro">24, bold</span></div>
          <div className="cv1-row"><span>Colour</span><span className="cv1-ro"><i className="cv1-dot" /> #1a1a1a</span></div>
        </section>
      )}

      <section className="cv1-sec cv1-check">
        <h4>Measured</h4>
        <Measured c={c} n={p?.n} />
      </section>
    </aside>
  )
}

/* ── The room ── */

export default function CanvasRoom({ goal, onLeave }: { goal: GoalId; onLeave: () => void }) {
  const copy = COPY[goal]
  const [spec, setSpec] = useState<Spec>(PLANTED)
  const [past, setPast] = useState<Spec[]>([])
  const [tried, setTried] = useState<Set<CheckId>>(() => new Set())
  const [sel, setSel] = useState<LayerId | null>('body')
  const [hover, setHover] = useState<LayerId | null>(null)
  const [grid, setGrid] = useState(false)
  const [redlines, setRedlines] = useState(false)
  const [phase, setPhase] = useState<'work' | 'marking' | 'done'>('work')
  const [rects, setRects] = useState<Partial<Record<LayerId, number[]>>>({})
  const stage = useRef<HTMLDivElement>(null)

  const live = useMemo(() => measure(spec, phase === 'work' ? tried : undefined), [spec, tried, phase])
  const { graded, send, reset } = useHandIn('canvas', goal)
  const [pen, setPen] = useState(false)
  /* the report card shows what the server measured on the spec as handed in */
  const checks: StudioCheck[] = phase === 'done' && Array.isArray(graded) ? (graded as StudioCheck[]) : live
  const all = checks.every((c) => c.pass)

  const set = useCallback((p: Partial<Spec>, why: CheckId) => {
    setPast((h) => [...h.slice(-40), spec])
    setSpec((s) => ({ ...s, ...p }))
    setTried((t) => new Set(t).add(why))
  }, [spec])
  const undo = useCallback(() => {
    if (!past.length) return
    setSpec(past[past.length - 1]!)
    setPast(past.slice(0, -1))
  }, [past])

  /* the inspector's X Y W H, measured off the drawn artboard, relative to the frame */
  useLayoutEffect(() => {
    const f = stage.current?.querySelector<HTMLElement>('.cv1-frame')
    if (!f) return
    const fr = f.getBoundingClientRect()
    const out: Partial<Record<LayerId, number[]>> = { frame: [0, 0, Math.round(fr.width), Math.round(fr.height)] }
    f.querySelectorAll<HTMLElement>('.cv1-l[data-layer]').forEach((el) => {
      const r = el.getBoundingClientRect()
      out[el.dataset.layer as LayerId] = [Math.round(r.left - fr.left), Math.round(r.top - fr.top), Math.round(r.width), Math.round(r.height)]
    })
    const er = f.querySelector('.cv1-err')?.getBoundingClientRect()
    if (er) out.error = [Math.round(er.left - fr.left), Math.round(er.top - fr.top), Math.round(er.width), Math.round(er.height)]
    setRects(out)
  }, [spec, phase])

  /* keys, as a design tool has them: ⌘Z undo, G the layout grid, R every redline, Esc back to the frame */
  useEffect(() => {
    if (phase !== 'work') return
    const key = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest('input, textarea, [contenteditable]')) return
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); undo() }
      else if (e.metaKey || e.ctrlKey || e.altKey || e.repeat) return
      else if (e.key === 'g' || e.key === 'G') { e.preventDefault(); setGrid((g) => !g) }
      else if (e.key === 'r' || e.key === 'R') { e.preventDefault(); setRedlines((g) => !g) }
      else if (e.key === 'Escape') setSel('frame')
    }
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  }, [phase, undo])

  /* Hand it in: the measure pass runs down the artboard, then the report */
  const hand = () => {
    setSel(null)
    setHover(null)
    setGrid(false)
    setRedlines(false)
    send({ spec: { ...spec } })
    setPhase('marking')
    setTimeout(() => setPen(true), matchMedia('(prefers-reduced-motion: reduce)').matches ? 300 : 2100)
  }
  useEffect(() => {
    if (phase !== 'marking' || !pen || graded === null) return
    setPen(false)
    if (graded === 'failed') { toast('The hand-in didn’t reach the server. Your screen is still here.'); setPhase('work') } else setPhase('done')
  }, [phase, pen, graded])
  const restart = () => { reset(); setSpec(PLANTED); setPast([]); setTried(new Set()); setSel('body'); setPhase('work') }

  if (phase === 'done') {
    const n = checks.filter((c) => c.pass).length
    return (
      <main className="ar1-room cv1-room is-report">
        <StudioReport
        saved="Recorded in your Arena record"
          title={n === checks.length ? 'Every fix measures right.' : `${WORD[n]} fixed, ${WORD[checks.length - n]!.toLowerCase()} still off.`}
          sub={<>{copy.app}’s sign-up, as you handed it in. Each pin marks where code measured.</>}
          artefact={<div className="cv1-mini"><Board spec={spec} copy={copy} checks={checks} still /></div>}
          checks={checks}
          next={nextStep(checks)}
          acts={<>
            {n < checks.length && <button type="button" className="pill small" onClick={() => { reset(); setPhase('work'); setSel('frame') }}>Keep fixing</button>}
            <button type="button" className="pill small ghosted" onClick={restart}>Start over</button>
          </>}
          onLeave={onLeave}
        />
      </main>
    )
  }

  const marking = phase === 'marking'
  return (
    <main className={cx('ar1-room cv1-room', marking && 'is-marking')}>
      <StudioBar
        icon="pen"
        word="Canvas"
        brief={<><b>{copy.app}</b>’s sign-up, the one your prep group sends round. Five things are off; code measures each fix as you make it.</>}
        checks={checks}
        ready={all}
        onLeave={() => { onLeave(); toast('Left the canvas. Nothing was handed in.') }}
        onHand={marking ? undefined : hand}
      />

      <div className="cv1-app">
        <div className="cv1-bar">
          <span className="cv1-file"><Icon name="pen" size={14} /> {copy.app} <i>/</i> <b>Sign up</b></span>
          <div className="cv1-tools" role="toolbar" aria-label="View">
            <button type="button" className={cx('cv1-tool', grid && 'on')} aria-pressed={grid} data-tip="The 8 px layout grid" onClick={() => setGrid((g) => !g)}>Grid <kbd className="ui-kbd">G</kbd></button>
            <button type="button" className={cx('cv1-tool', redlines && 'on')} aria-pressed={redlines} data-tip="Every measurement at once" onClick={() => setRedlines((g) => !g)}>Redlines <kbd className="ui-kbd">R</kbd></button>
            <button type="button" className="cv1-tool" disabled={!past.length} data-tip="Undo the last change" onClick={undo}><Icon name="undo" size={14} /> <kbd className="ui-kbd">⌘Z</kbd></button>
          </div>
          <span className="cv1-zoom">100%</span>
        </div>

        <aside className="cv1-layers" aria-label="Layers">
          <h4>Layers</h4>
          <ul>
            {LAYERS.map((l) => {
              if (l.id === 'error' && !spec.error) return null
              const p = PIN_OF[l.id]
              const c = p ? checks.find((x) => x.id === p.id) : undefined
              return (
                <li key={l.id}>
                  <button
                    type="button"
                    aria-pressed={sel === l.id}
                    className={cx('cv1-layer', sel === l.id && 'on', hover === l.id && 'is-hover')}
                    style={{ paddingLeft: 10 + l.depth * 16 }}
                    onClick={() => setSel(l.id)}
                    onPointerEnter={() => setHover(l.id)}
                    onPointerLeave={() => setHover(null)}
                  >
                    <span className="cv1-glyph">{GLYPH[l.kind]}</span>
                    <span className="cv1-layer-name">{l.name(copy, spec)}</span>
                    {p && <i className="cv1-lint" data-state={pinState(c)} data-tip={c?.label}>{p.n}</i>}
                  </button>
                </li>
              )
            })}
          </ul>
          <div className="cv1-plux">
            <Face mood={all ? 'proven' : 'looking'} size={30} tone="Paper" />
            <p>{all ? 'That reads fine on a phone at midnight. Hand it in.' : `It goes out tonight, and ${copy.why.split(', and ')[0]}. Start with what you can’t read.`}</p>
          </div>
        </aside>

        <div ref={stage} className="cv1-stage" onClick={() => !marking && setSel('frame')} onPointerLeave={() => setHover(null)}>
          <span className="cv1-ruler is-x" aria-hidden="true" />
          <span className="cv1-ruler is-y" aria-hidden="true" />
          <div className="cv1-board-wrap">
            <Board spec={spec} copy={copy} checks={checks} sel={marking ? null : sel} hover={marking ? null : hover} onSel={setSel} onHover={setHover} grid={grid} redlines={redlines} scan={marking} />
            {marking && <span className="cv1-scan" aria-hidden="true" />}
          </div>
          {marking && <p className="cv1-measuring" role="status">Measuring</p>}
        </div>

        {sel && !marking ? <Inspector sel={sel} spec={spec} set={set} checks={checks} rects={rects} copy={copy} /> : (
          <aside className="cv1-inspect is-empty"><p>{marking ? 'Code is measuring the screen' : 'Select a layer'}</p></aside>
        )}
      </div>
    </main>
  )
}
