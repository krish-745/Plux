/*
 * Plan (PRD 7.2), round 2. One plan, read at every distance: today's steps, the week, cards by semester, the degree.
 * Every variant shows the cards, short and long term together, readiness, and one reshape with undo.
 *   Lens       real semantic zoom: scroll or pick a distance, and the detail changes with the scale
 *   Path       a winding trail of cards, you-are-here, checkpoints, the provisional future fading out
 *   Territory  the cards as a map: branches are regions, prerequisites are roads, your plan is the route
 *   Shuffle    the same cards, four arrangements that morph into each other
 *   Horizon    one line from tonight to August 2027, near cards big and far ones small, magnified under the pointer
 */
import { useEffect, useMemo, useRef, useState, type CSSProperties, type PointerEvent as RPointerEvent, type ReactNode } from 'react'
import { Bar, D, Dots, Ico, In, Pin, Plux, Tile, type CardState, type Screen } from '../kit'
import './plan.css'

/* ── The plan's data (the /mvp seed's Backend engineer journey) ─────────── */
type BranchId = 'dsa' | 'sys' | 'build' | 'int'
type Sem = 5 | 6 | 7
interface Card { id: string; t: string; b: BranchId; p: CardState; n: number; ev: string; sem: Sem; stretch?: boolean }

const BRANCHES: { id: BranchId; t: string; why: string }[] = [
  { id: 'dsa', t: 'Data structures', why: 'Round one of almost every interview' },
  { id: 'sys', t: 'Systems', why: 'Asked as theory in most tests' },
  { id: 'build', t: 'Building', why: 'The thing you talk about in the room' },
  { id: 'int', t: 'Interviews', why: 'Where the rest gets tested for real' },
]
const CARDS: Card[] = [
  { id: 'arrays', t: 'Arrays', b: 'dsa', p: 'proven', n: 4, ev: '5 of 5 without hints', sem: 5 },
  { id: 'recursion', t: 'Recursion', b: 'dsa', p: 'shaky', n: 2, ev: 'Proven in August, 2 of 4 since', sem: 5 },
  { id: 'bst', t: 'Search trees', b: 'dsa', p: 'progress', n: 1, ev: 'One right after a walk-through', sem: 5 },
  { id: 'graphs', t: 'Graphs', b: 'dsa', p: 'new', n: 0, ev: 'Not tested yet', sem: 6 },
  { id: 'sched', t: 'Scheduling', b: 'sys', p: 'progress', n: 2, ev: '3 of 5 on the last set', sem: 5 },
  { id: 'sql', t: 'Databases', b: 'sys', p: 'new', n: 0, ev: 'No course taken yet', sem: 5 },
  { id: 'net', t: 'Networks', b: 'sys', p: 'new', n: 0, ev: 'Not tested yet', sem: 6 },
  { id: 'git', t: 'Code review', b: 'build', p: 'proven', n: 3, ev: 'Two reviewed pull requests', sem: 5 },
  { id: 'project', t: 'A deployed project', b: 'build', p: 'new', n: 0, ev: 'Nothing shipped yet', sem: 6 },
  { id: 'design', t: 'System design', b: 'build', p: 'new', n: 0, ev: 'A deeper chapter on scaling', sem: 7, stretch: true },
  { id: 'timed', t: 'Timed sets', b: 'int', p: 'new', n: 0, ev: '70% on a timed medium set is the bar', sem: 6 },
  { id: 'mock', t: 'Mock rounds', b: 'int', p: 'new', n: 0, ev: 'Two cleared on the rubric', sem: 7 },
]
const card = (id: string) => CARDS.find((c) => c.id === id)!
const STATE_WORD: Record<CardState, string> = { proven: 'Proven', shaky: 'Shaky', fading: 'Shaky', progress: 'In progress', new: 'Not started' }
const SEM_WORD: Record<Sem, [string, string]> = { 5: ['Sem 5', 'Now · Aug–Dec 2026'], 6: ['Sem 6', 'Jan–May 2027 · provisional'], 7: ['Summer and Sem 7', 'Jun–Aug 2027 · provisional'] }
/** The order the plan takes them in (next.ts's ranking, frozen for the wireframe) */
const ROUTE = ['arrays', 'git', 'recursion', 'bst', 'sched', 'sql', 'graphs', 'net', 'project', 'timed', 'mock', 'design']

/* The trail's ending (TRL-04 to 08, R-207): the cup, the letter written at goal start, what's left out, a peek past it */
const LETTER = 'Future me: you were scared of trees. Look at you now.'
const PEEK = ['Your first on-call shift', 'Owning a service', 'Senior engineer']
const SKIPS = [{ id: 'rbt', t: 'Red-black trees', n: 1 }, { id: 'fft', t: 'Fast Fourier transform', n: 0 }]
const NEXT_GOAL = 'System design for senior roles'
/** CPI runway (OUT-14): 7.9 over 84 credits, 8.5 wanted, 80 credits left → the same SPI every term */
const RUNWAY = { cpi: 7.9, target: 8.5, spi: 9.13, terms: 4 }

/** The cup at the end of the trail, filled to readiness */
function Cup({ v, size = 96 }: { v: number; size?: number }) {
  const id = `cup${size}`
  return (
    <svg width={size} height={size * 1.1} viewBox="0 0 100 110" aria-label={`Cup, ${v}% full`}>
      <defs><clipPath id={id}><path d="M22 12 H78 V40 C78 62 64 72 50 72 C36 72 22 62 22 40 Z" /></clipPath></defs>
      <rect x={0} y={12 + 60 * (1 - v / 100)} width={100} height={60} fill="var(--w-4)" clipPath={`url(#${id})`} />
      <path d="M22 12 H78 V40 C78 62 64 72 50 72 C36 72 22 62 22 40 Z M22 20 H10 C10 38 16 46 24 48 M78 20 H90 C90 38 84 46 76 48 M50 72 V88 M34 98 H66 L62 88 H38 Z" fill="none" stroke="var(--w-text)" strokeWidth={3.5} strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  )
}
function Letter({ w = 360 }: { w?: number }) {
  return (
    <blockquote className="pl-letter" style={{ maxWidth: w }}>
      <p>{LETTER}</p>
      <span className="c">You wrote this when you picked the goal</span>
    </blockquote>
  )
}

/* ── Shared pieces ─────────────────────────────────────────────────────── */
function Head({ likely = D.likely, sub }: { likely?: string; sub?: ReactNode }) {
  return (
    <div className="pl-head">
      <div className="pl-journeys">
        <span className="chip" data-on="">Backend engineer</span>
        <span className="chip">Product founder</span>
        <span className="chip line">Explore another</span>
      </div>
      <h1 className="d2" style={{ marginTop: 6 }}>Backend engineer, by August 2027</h1>
      <div className="pl-ready">
        <span className="s num" style={{ fontWeight: 640 }}>{D.ready}% ready now</span>
        <Bar v={D.ready} w={140} />
        <span className="s soft num">likely {likely} by then, at 6 hours a week</span>
        {sub}
      </div>
    </div>
  )
}

type Toast = { msg: string; act: string; fn: () => void; k: number }
function useToast(): [ReactNode, (msg: string, act: string, fn: () => void) => void] {
  const [t, setT] = useState<Toast | null>(null)
  useEffect(() => {
    if (!t) return
    const id = setTimeout(() => setT(null), 6000)
    return () => clearTimeout(id)
  }, [t])
  const node = t && (
    <div key={t.k} className="pl-toast" role="status">
      <span>{t.msg}</span>
      <button className="btn sec sm" onClick={() => { t.fn(); setT(null) }}>{t.act}</button>
    </div>
  )
  return [node, (msg, act, fn) => setT({ msg, act, fn, k: Date.now() })]
}

/* A camera over a world: wheel or pinch zooms around the pointer, drag pans, fly() eases to a stop.
   Only transform changes, so a zoom never relays out the page. Direct input is instant; a jump eases. */
interface Cam { x: number; y: number; z: number }
interface Rect { x: number; y: number; w: number; h: number }
const VIEW = { top: 200, bottom: 110, left: 60, right: 230 }
function fit(r: Rect, zMax = 3): Cam {
  const vw = window.innerWidth
  const vh = window.innerHeight
  const aw = vw - VIEW.left - VIEW.right
  const ah = vh - VIEW.top - VIEW.bottom
  const z = Math.min(zMax, aw / r.w, ah / r.h)
  return { z, x: VIEW.left + aw / 2 - (r.x + r.w / 2) * z, y: VIEW.top + ah / 2 - (r.y + r.h / 2) * z }
}
function useCamera(initial: () => Cam, min = 0.3, max = 3) {
  const ref = useRef<HTMLDivElement>(null)
  const [cam, setCam] = useState<Cam>(initial)
  const [instant, setInstant] = useState(true)
  const [dragging, setDragging] = useState(false)
  const drag = useRef<{ px: number; py: number; x: number; y: number } | null>(null)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const onWheel = (e: WheelEvent) => {
      e.preventDefault()
      const mx = e.clientX
      const my = e.clientY
      setInstant(true)
      setCam((c) => {
        if (!e.ctrlKey && Math.abs(e.deltaX) > Math.abs(e.deltaY)) return { ...c, x: c.x - e.deltaX }
        const z = Math.min(max, Math.max(min, c.z * Math.exp(-e.deltaY * (e.ctrlKey ? 0.012 : 0.0018))))
        const k = z / c.z
        return { z, x: mx - (mx - c.x) * k, y: my - (my - c.y) * k }
      })
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return
      if (e.key !== '+' && e.key !== '=' && e.key !== '-') return
      setInstant(false)
      setCam((c) => {
        const z = Math.min(max, Math.max(min, c.z * (e.key === '-' ? 0.75 : 1.33)))
        const k = z / c.z
        const mx = window.innerWidth / 2
        const my = window.innerHeight / 2
        return { z, x: mx - (mx - c.x) * k, y: my - (my - c.y) * k }
      })
    }
    el.addEventListener('wheel', onWheel, { passive: false })
    window.addEventListener('keydown', onKey)
    return () => { el.removeEventListener('wheel', onWheel); window.removeEventListener('keydown', onKey) }
  }, [min, max])
  const fly = (c: Cam) => { setInstant(false); setCam(c) }
  const step = (f: number) => {
    setInstant(false)
    setCam((c) => {
      const z = Math.min(max, Math.max(min, c.z * f))
      const k = z / c.z
      const mx = (window.innerWidth + VIEW.left - VIEW.right) / 2
      const my = (window.innerHeight + VIEW.top - VIEW.bottom) / 2
      return { z, x: mx - (mx - c.x) * k, y: my - (my - c.y) * k }
    })
  }
  const handlers = {
    onPointerDown: (e: RPointerEvent<HTMLDivElement>) => {
      if ((e.target as HTMLElement).closest('button, a, input, [data-nodrag]')) return
      drag.current = { px: e.clientX, py: e.clientY, x: cam.x, y: cam.y }
      e.currentTarget.setPointerCapture(e.pointerId)
      setInstant(true)
      setDragging(true)
    },
    onPointerMove: (e: RPointerEvent<HTMLDivElement>) => {
      const d = drag.current
      if (!d) return
      setCam((c) => ({ ...c, x: d.x + e.clientX - d.px, y: d.y + e.clientY - d.py }))
    },
    onPointerUp: () => { drag.current = null; setDragging(false) },
  }
  const style: CSSProperties = {
    transform: `translate3d(${cam.x}px, ${cam.y}px, 0) scale(${cam.z})`,
    transformOrigin: '0 0',
    transition: instant ? 'none' : 'transform 520ms cubic-bezier(0.22, 1, 0.36, 1)',
  }
  return { ref, cam, fly, step, style, handlers, dragging }
}

/* The distance control: named stops plus − and +. The lit stop follows the real zoom, wherever it came from. */
function ZoomRail({ stops, z, onStop, onStep, hint }: { stops: { label: string; z: number }[]; z: number; onStop: (i: number) => void; onStep: (f: number) => void; hint: string }) {
  let near = 0
  stops.forEach((s, i) => { if (Math.abs(Math.log(s.z / z)) < Math.abs(Math.log(stops[near]!.z / z))) near = i })
  const close = Math.abs(Math.log(stops[near]!.z / z)) < 0.22
  return (
    <nav className="pl-zoom" aria-label="Distance" data-nodrag="">
      <span className="pl-zoom-hi" style={{ transform: `translateY(${near * 38}px)`, opacity: close ? 1 : 0.25 }} aria-hidden />
      {stops.map((s, i) => <button key={s.label} data-on={close && i === near ? '' : undefined} onClick={() => onStop(i)}>{s.label}</button>)}
      <hr />
      <div className="pl-zoom-pm">
        <button aria-label="Zoom out" onClick={() => onStep(0.75)}>−</button>
        <button aria-label="Zoom in" onClick={() => onStep(1.33)}>+</button>
      </div>
      <small>{hint}</small>
    </nav>
  )
}

/* ════════════════════════════════════════════════════════════════════════
   1 ─ Lens: real zoom. Semesters are bands, branches are columns, this week sits between now and later.
   Far: semesters as words. Middle: the cards. Close: each day's sessions and today's three ways in.
   ════════════════════════════════════════════════════════════════════════ */
const LN = { cardW: 112, step: 124, col: 380, band: 200 }
const BAND_Y: Record<Sem, number> = { 5: 110, 6: 650, 7: 900 }
const WEEK_Y = 370
const lensPos = (c: Card, sem: Sem, all: { c: Card; sem: Sem }[]) => {
  const b = BRANCHES.findIndex((x) => x.id === c.b)
  const k = all.filter((o) => o.sem === sem && o.c.b === c.b).findIndex((o) => o.c.id === c.id)
  return { x: b * LN.col + k * LN.step, y: BAND_Y[sem] + 22 }
}
const LENS_WORLD: Rect = { x: -300, y: 0, w: 1900, h: 1520 }
const LENS_STOPS: { label: string; r: Rect }[] = [
  { label: 'Today', r: { x: -30, y: WEEK_Y - 20, w: 420, h: 280 } },
  { label: 'This week', r: { x: -20, y: WEEK_Y - 20, w: 1400, h: 280 } },
  { label: 'Semester', r: { x: -290, y: 20, w: 1520, h: 560 } },
  { label: 'Degree', r: LENS_WORLD },
]

function Lens() {
  const [movedUp, setMovedUp] = useState(true)
  const [toast, show] = useToast()
  const camera = useCamera(() => fit(LENS_STOPS[2]!.r), 0.3, 3.2)
  const z = camera.cam.z
  const lod = z < 0.55 ? 'far' : z < 0.8 ? 'mid' : 'near'
  const placed = CARDS.map((c) => ({ c, sem: (c.id === 'sql' && !movedUp ? 6 : c.sem) as Sem }))
  const undo = () => {
    setMovedUp(false)
    show('Databases is back in Sem 6. Likely by August: 58–71%', 'Move it up again', () => setMovedUp(true))
  }
  const stops = LENS_STOPS.map((s) => ({ label: s.label, z: fit(s.r).z }))
  return (
    <>
      <div style={{ height: '100vh' }} aria-hidden />
      <div className="pl-canvas" ref={camera.ref} data-lod={lod} data-dragging={camera.dragging ? '' : undefined} {...camera.handlers}>
        <div className="pl-world" style={camera.style}>
          {/* bands */}
          {([5, 6, 7] as Sem[]).map((s) => (
            <div key={s}>
              <div className="ln-band" data-prov={s !== 5 ? '' : undefined} style={{ left: -300, top: BAND_Y[s] - 10, width: 1900, height: LN.band + 20 }} />
              <div className="ln-gutter lz-mid" style={{ left: -270, top: BAND_Y[s] + 20 }}>
                <b>{SEM_WORD[s][0]}</b>
                <span>{SEM_WORD[s][1]}</span>
                {s === 5 && <span className="num" style={{ marginTop: 10 }}>2 of 6 proven</span>}
              </div>
            </div>
          ))}
          {/* the goal */}
          <div className="ln-band" style={{ left: -300, top: 1150, width: 1900, height: 190, background: 'var(--w-2)' }} />
          <div className="lz-mid" style={{ position: 'absolute', left: -270, top: 1180, display: 'flex', gap: 28, alignItems: 'center' }}>
            <Cup v={D.ready} size={110} />
            <div className="col" style={{ ['--g' as string]: '4px' }}>
              <b style={{ fontSize: 30, fontWeight: 740 }}>Placements open, August 2027</b>
              <span style={{ fontSize: 17, color: 'var(--w-soft)' }} className="num">Likely {movedUp ? D.likely : '58–71%'} ready by then, at 6 hours a week</span>
              <span style={{ fontSize: 15, color: 'var(--w-soft)', marginTop: 8 }} className="num">CPI {RUNWAY.cpi} now. {RUNWAY.target} needs a {RUNWAY.spi} SPI in each of the {RUNWAY.terms} terms left</span>
            </div>
          </div>
          <div className="lz-near" style={{ position: 'absolute', left: 760, top: 1190 }}><Letter w={420} /></div>
          <div className="ln-band" data-prov="" style={{ left: -300, top: 1370, width: 1900, height: 130, opacity: 0.5 }} />
          <div className="lz-mid">
            <div style={{ position: 'absolute', left: -270, top: 1398, opacity: 0.55, display: 'flex', gap: 40, alignItems: 'baseline' }}>
              <b style={{ fontSize: 22, fontWeight: 720 }}>A peek, not a plan</b>
              {PEEK.map((t) => <span key={t} style={{ fontSize: 17 }}>{t}</span>)}
            </div>
            <div style={{ position: 'absolute', left: -270, top: 1440, opacity: 0.4, fontSize: 15 }}>Past the cup you’re on your own. Next, if you want it: {NEXT_GOAL}</div>
          </div>
          {/* branch heads */}
          {BRANCHES.map((b, i) => (
            <div key={b.id} className="ln-branch lz-mid" style={{ left: i * LN.col, top: 30 }}><b>{b.t}</b><span>{b.why}</span></div>
          ))}
          {/* this week */}
          <div className="ln-gutter lz-mid" style={{ left: -270, top: WEEK_Y + 10 }}>
            <b>This week</b>
            <span className="num">5 sessions · 58 of 360 min</span>
          </div>
          <div className="ln-day" data-today="" style={{ left: 0, top: WEEK_Y, width: 340, height: 236 }}>
            <b>Today, Tue</b>
            <div className="lz-mid-only s soft">Three ways in, by the time you have</div>
            <div className="lz-near col" style={{ ['--g' as string]: '6px' }}>
              {[
                { m: 5, w: 'Between classes', t: 'What’s true of every left child?' },
                { m: 10, w: 'A bus ride', t: 'Keep your Recursion card', best: true },
                { m: 30, w: 'A free period', t: 'Trees, then four past papers' },
              ].map((s) => (
                <div key={s.m} className="ln-step" data-best={s.best ? '' : undefined}>
                  <b>{s.m}′</b>
                  <span>{s.t}<small>{s.w}</small></span>
                  <button>Start</button>
                </div>
              ))}
            </div>
          </div>
          {[
            { d: 'Wed', x: 356, s: [{ t: 'Scheduling set', m: '30 min' }] },
            { d: 'Thu', x: 548, s: [{ t: 'Search trees', m: '10 min' }, { t: 'Timed sets?', m: 'Plux proposes', ghost: true }] },
            { d: 'Fri', x: 740, s: [{ t: 'CS 201 quiz', m: 'Trees and heaps' }] },
            { d: 'Weekend', x: 932, s: [{ t: 'Review 2 cards', m: '8 min' }] },
          ].map((d) => (
            <div key={d.d} className="ln-day" style={{ left: d.x, top: WEEK_Y, width: 176, height: 236 }}>
              <b>{d.d}</b>
              <div className="lz-mid-only">{d.s.map((s) => <div key={s.t} className="line-ph" style={{ width: '80%', marginTop: 8 }} />)}</div>
              <div className="lz-near col" style={{ ['--g' as string]: '6px' }}>
                {d.s.map((s) => <div key={s.t} className="ln-sess" data-ghost={'ghost' in s ? '' : undefined}><span>{s.t}</span><small>{s.m}</small></div>)}
              </div>
            </div>
          ))}
          <div className="lz-near" style={{ position: 'absolute', left: 1130, top: WEEK_Y + 10, width: 300 }}>
            <p style={{ fontSize: 14, color: 'var(--w-soft)', lineHeight: 1.45 }}>OS mid-sem in 19 days. CPU scheduling was in 4 of our 4 past papers, so Scheduling gets two sessions a week until then.</p>
            <button className="btn sec sm" style={{ marginTop: 10 }}>Mock this paper · 25 min</button>
          </div>
          {/* cards */}
          {placed.map(({ c, sem }) => {
            const p = lensPos(c, sem, placed)
            const prov = sem !== 5
            return (
              <div key={c.id} className="ln-card lz-dim" tabIndex={0} data-p={c.p} data-prov={prov ? '' : undefined} style={{ transform: `translate(${p.x}px, ${p.y}px)` }}>
                <div className="art" />
                <span className="t lz-mid">{c.t}</span>
                <span className="row lz-mid" style={{ ['--g' as string]: '4px' }}><span className="st grow">{STATE_WORD[c.p]}</span><Dots n={c.n} /></span>
                <span className="ln-ev lz-near">{c.ev}</span>
                {c.id === 'sql' && movedUp && (
                  <span className="ln-badge lz-mid" data-nodrag="">Moved up for backend <button onClick={(e) => { e.stopPropagation(); undo() }}>Undo</button></span>
                )}
              </div>
            )
          })}
          {/* far: the semesters as words */}
          {[
            { y: BAND_Y[5], a: 'Sem 5, now', b: '2 of 6 proven · Recursion shaky' },
            { y: WEEK_Y + 10, a: 'This week', b: '5 sessions, quiz on Friday' },
            { y: BAND_Y[6], a: 'Sem 6', b: `${placed.filter((o) => o.sem === 6).length} cards · provisional` },
            { y: BAND_Y[7], a: 'Sem 7', b: '2 cards · provisional' },
            { y: 1160, a: 'August 2027', b: `Likely ${movedUp ? D.likely : '58–71%'} ready` },
            { y: 1370, a: 'Then?', b: 'A peek, not a plan' },
          ].map((f) => (
            <div key={f.a} className="ln-far lz-far" style={{ left: -280, top: f.y + 10 }}><b>{f.a}</b><span className="num">{f.b}</span></div>
          ))}
        </div>
      </div>
      <div className="pl-float"><Head likely={movedUp ? D.likely : '58–71%'} /></div>
      <ZoomRail
        stops={stops}
        z={z}
        onStop={(i) => camera.fly(fit(LENS_STOPS[i]!.r))}
        onStep={camera.step}
        hint="Scroll to zoom, drag to move"
      />
      {toast}
      <Pin n={1} float style={{ left: 40, bottom: 40 }}>Zoom is the distance. Far: semesters as words. Middle: cards. Close: each day’s sessions and today’s three ways in.</Pin>
    </>
  )
}

/* ════════════════════════════════════════════════════════════════════════
   2 ─ Path: the plan as a winding trail. Done behind you, Recursion is where you stand, the far future fades.
   ════════════════════════════════════════════════════════════════════════ */
type PathItem =
  | { k: 'card'; id: string }
  | { k: 'flag'; t: string; s: string }
  | { k: 'sem'; sem: Sem }
  | { k: 'goal' }
const PATH: PathItem[] = [
  { k: 'card', id: 'arrays' }, { k: 'card', id: 'git' }, { k: 'card', id: 'recursion' }, { k: 'card', id: 'bst' },
  { k: 'flag', t: 'CS 201 quiz', s: 'Fri · trees and heaps' },
  { k: 'card', id: 'sched' },
  { k: 'flag', t: 'OS mid-sem', s: 'In 19 days' },
  { k: 'card', id: 'sql' },
  { k: 'sem', sem: 6 },
  { k: 'card', id: 'graphs' }, { k: 'card', id: 'net' }, { k: 'card', id: 'project' }, { k: 'card', id: 'timed' },
  { k: 'sem', sem: 7 },
  { k: 'card', id: 'mock' }, { k: 'card', id: 'design' },
  { k: 'goal' },
]
const HERE = 'recursion'
function pathLayout() {
  const cx = 560
  let y = 70
  let j = 0
  const out: { it: PathItem; x: number; y: number }[] = []
  for (const it of PATH) {
    if (it.k === 'card') {
      const big = it.id === HERE
      const done = card(it.id).p === 'proven'
      y += big ? 30 : 0
      out.push({ it, x: cx + Math.sin(j * 1.05) * 170, y })
      y += big ? 230 : done ? 140 : 180
      j++
    } else if (it.k === 'flag') {
      out.push({ it, x: cx + Math.sin((j - 0.5) * 1.05) * 170, y: y - 90 })
    } else if (it.k === 'sem') {
      out.push({ it, x: 0, y: y - 30 })
      y += 60
    } else {
      out.push({ it, x: cx + Math.sin(j * 1.05) * 170, y: y + 10 })
      y += 220
    }
  }
  return { nodes: out, h: y }
}
function curve(pts: { x: number; y: number }[]) {
  if (!pts.length) return ''
  let d = `M ${pts[0]!.x} ${pts[0]!.y}`
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1]!
    const b = pts[i]!
    const dy = (b.y - a.y) / 2
    d += ` C ${a.x} ${a.y + dy}, ${b.x} ${b.y - dy}, ${b.x} ${b.y}`
  }
  return d
}

function Path() {
  const { nodes, h } = useMemo(pathLayout, [])
  const [open, setOpen] = useState<string | null>(null)
  const [archived, setArchived] = useState<string[]>([])
  const [mins, setMins] = useState(10)
  const [toast, show] = useToast()
  const [scroll, setScroll] = useState({ top: 0, vh: 900 })
  const wrapRef = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const on = () => setScroll({ top: window.scrollY, vh: window.innerHeight })
    on()
    window.addEventListener('scroll', on, { passive: true })
    return () => window.removeEventListener('scroll', on)
  }, [])
  const stops = nodes.filter((n) => n.it.k === 'card' || n.it.k === 'goal')
  const hereI = stops.findIndex((n) => n.it.k === 'card' && n.it.id === HERE)
  const sem6Y = nodes.find((n) => n.it.k === 'sem' && n.it.sem === 6)!.y
  const past = curve(stops.slice(0, hereI + 1))
  const nearF = curve(stops.slice(hereI).filter((n) => n.y <= sem6Y + 200))
  const farF = curve(stops.filter((n, i) => i >= hereI && n.y >= sem6Y - 220).filter((_, i, a) => i >= 0 && a.length > 0))
  const likely = archived.length ? '57–70%' : D.likely
  const archive = (id: string) => {
    setArchived((a) => [...a, id])
    setOpen(null)
    show(`${card(id).t} archived. Likely by August: 57–70%`, 'Undo', () => setArchived((a) => a.filter((x) => x !== id)))
  }
  const wrapTop = wrapRef.current ? wrapRef.current.getBoundingClientRect().top + window.scrollY : 300
  const mini = 470 / (h + 40)
  const step = STEP_FOR[mins]!
  return (
    <div className="page" style={{ paddingTop: 96 }}>
      <In i={0}><div style={{ maxWidth: 760, marginInline: 'auto', textAlign: 'start' }}><Head likely={likely} /></div></In>
      <div ref={wrapRef} className="pa-wrap" style={{ height: h, marginTop: 8 }}>
        <svg width={1120} height={h} style={{ position: 'absolute', inset: 0 }} aria-hidden>
          <path d={farF} fill="none" stroke="var(--w-3)" strokeWidth={6} strokeLinecap="round" strokeDasharray="2 14" />
          <path d={nearF} fill="none" stroke="var(--w-4)" strokeWidth={6} strokeLinecap="round" />
          <path d={past} fill="none" stroke="var(--w-text)" strokeWidth={6} strokeLinecap="round" />
        </svg>
        {nodes.map((n, i) => {
          const it = n.it
          if (it.k === 'sem') {
            return (
              <div key={i} className="pa-sem" style={{ top: n.y, right: 120 }}>
                <div><span className="h3">{SEM_WORD[it.sem][0]}</span><span className="c">{SEM_WORD[it.sem][1]}</span></div>
              </div>
            )
          }
          if (it.k === 'flag') {
            return <span key={i} className="pa-flag" style={{ left: n.x, top: n.y }}><Ico />{it.t}<span className="c">{it.s}</span></span>
          }
          if (it.k === 'goal') {
            return (
              <div key={i} className="pa-node" style={{ left: n.x - 160, top: n.y - 40, width: 320 }}>
                <Cup v={D.ready} size={96} />
                <span className="h2" style={{ textAlign: 'center' }}>Placements open, August 2027</span>
                <span className="c num">Likely {likely} ready by then</span>
              </div>
            )
          }
          const c = card(it.id)
          const here = c.id === HERE
          const done = c.p === 'proven'
          const w = here ? 132 : done ? 92 : 100
          const far = n.y > sem6Y
          const gone = archived.includes(c.id)
          const right = n.x > 560
          return (
            <div key={i} className="pa-node" data-far={far ? '' : undefined} data-done={done ? '' : undefined} style={{ left: n.x - w / 2, top: n.y - (w * 1.4) / 2, zIndex: open === c.id ? 5 : 1 }}>
              {gone ? (
                <div className="pa-ghost">{c.t} archived</div>
              ) : (
                <button className={here ? 'pa-here' : undefined} onClick={() => setOpen(open === c.id ? null : c.id)} aria-expanded={open === c.id}>
                  <Tile t={c.t} s={c.p} n={c.n} w={w} />
                </button>
              )}
              {here && <span className="h3">You are here</span>}
              {open === c.id && !gone && (
                <div className="pa-pop" style={{ [right ? 'right' : 'left']: w + 20, top: 0, ['--o' as string]: right ? 'right center' : 'left center' }}>
                  <span className="h3">{c.t}</span>
                  <span className="c">{c.ev}</span>
                  <div className="row" style={{ ['--g' as string]: '6px', marginTop: 4 }}>
                    <button className="btn pri sm">Practise · 10 min</button>
                    <button className="btn txt" onClick={() => archive(c.id)}>Archive</button>
                  </div>
                </div>
              )}
              {here && (
                <>
                  <span style={{ position: 'absolute', [right ? 'left' : 'right']: w + 16, top: 18 }}><Plux size={46} /></span>
                  <div className="pa-today" style={{ [right ? 'right' : 'left']: w + 36, top: -10 }}>
                    <span className="h3">How long have you got?</span>
                    <div className="row" style={{ ['--g' as string]: '6px' }}>
                      {[5, 10, 30].map((m) => <button key={m} className="chip" data-on={m === mins ? '' : undefined} onClick={() => setMins(m)}>{m} min</button>)}
                    </div>
                    <span className="h2">{step.t}</span>
                    <span className="c">{step.why}</span>
                    <button className="btn pri" style={{ alignSelf: 'flex-start' }}>Start</button>
                  </div>
                </>
              )}
            </div>
          )
        })}
      </div>
      <PathEnd />
      {/* the whole trail, small, with where you're looking */}
      <aside className="pa-mini">
        <div className="col" style={{ ['--g' as string]: '4px' }}>
          <span className="h3">The whole trail</span>
          <span className="c num">{CARDS.filter((c) => c.p === 'proven').length} of {CARDS.length} cards proven · {D.ready}% ready</span>
        </div>
        <div
          className="pa-mini-map"
          onClick={(e) => {
            const r = e.currentTarget.getBoundingClientRect()
            const worldY = (e.clientY - r.top - 10) / mini
            window.scrollTo({ top: wrapTop + worldY - window.innerHeight / 2, behavior: 'smooth' })
          }}
        >
          <svg width={200} height={470} viewBox={`0 0 1120 ${h + 40}`} preserveAspectRatio="xMidYMin meet" style={{ position: 'absolute', inset: '10px 0 0 0' }} aria-hidden>
            <path d={farF} fill="none" stroke="var(--w-3)" strokeWidth={28} strokeLinecap="round" strokeDasharray="4 40" />
            <path d={nearF} fill="none" stroke="var(--w-4)" strokeWidth={28} strokeLinecap="round" />
            <path d={past} fill="none" stroke="var(--w-text)" strokeWidth={28} strokeLinecap="round" />
            {stops.map((s, i) => <circle key={i} cx={s.x} cy={s.y} r={i === hereI ? 52 : 30} fill={i <= hereI ? 'var(--w-text)' : 'var(--w-4)'} />)}
          </svg>
          <span className="pa-mini-view" style={{ top: 10 + Math.max(0, (scroll.top - wrapTop) * mini), height: Math.max(24, scroll.vh * mini) }} />
        </div>
        <button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0 }}>How has my plan changed?</button>
      </aside>
      {toast}
      <Pin n={1} float style={{ left: 40, top: 300 }}>Past is solid, this semester is a road, the provisional future is dotted and faded. Tap any card to practise or archive it.</Pin>
    </div>
  )
}
function PathEnd() {
  const [added, setAdded] = useState<string[]>([])
  const left = SKIPS.filter((x) => !added.includes(x.id))
  return (
    <div className="pa-end">
      <Letter w={460} />
      <section className="col" style={{ ['--g' as string]: '10px', width: 460 }}>
        <span className="h3">Left out on purpose</span>
        {left.map((x) => (
          <div key={x.id} className="row between pa-skip">
            <span className="col" style={{ ['--g' as string]: '2px' }}><span className="b">{x.t}</span><span className="c">In {x.n} of 10 papers, and your goal doesn’t need it</span></span>
            <button className="btn txt" onClick={() => setAdded((a) => [...a, x.id])}>Add it back</button>
          </div>
        ))}
        {added.length > 0 && <span className="c">{added.length === 1 ? 'Added to Sem 6' : `${added.length} added to Sem 6`}</span>}
      </section>
      <section className="pa-peek">
        <span className="h3">A peek, not a plan</span>
        {PEEK.map((t, i) => <span key={t} style={{ opacity: 0.6 - i * 0.16 }}>{t}</span>)}
      </section>
      <section className="pa-404">
        <b>404</b>
        <p className="b">You’re on your own from here.</p>
        <p className="c">Or pick the next goal: {NEXT_GOAL}</p>
      </section>
    </div>
  )
}
const STEP_FOR: Record<number, { t: string; why: string }> = {
  5: { t: 'What’s true of every left child?', why: 'One question from yesterday, then you’re free.' },
  10: { t: 'Keep your Recursion card', why: 'It’s gone shaky, and Search trees and Graphs stand on it.' },
  30: { t: 'Trees, then four past papers', why: 'Enough practice to count this one as proven.' },
}

/* ════════════════════════════════════════════════════════════════════════
   3 ─ Territory: branches are regions, prerequisites are roads, the plan is your route across them.
   ════════════════════════════════════════════════════════════════════════ */
type Pt = [number, number]
function closedSmooth(pts: Pt[]) {
  const n = pts.length
  let d = `M ${pts[0]![0]} ${pts[0]![1]}`
  for (let i = 0; i < n; i++) {
    const p0 = pts[(i - 1 + n) % n]!
    const p1 = pts[i]!
    const p2 = pts[(i + 1) % n]!
    const p3 = pts[(i + 2) % n]!
    d += ` C ${p1[0] + (p2[0] - p0[0]) / 6} ${p1[1] + (p2[1] - p0[1]) / 6}, ${p2[0] - (p3[0] - p1[0]) / 6} ${p2[1] - (p3[1] - p1[1]) / 6}, ${p2[0]} ${p2[1]}`
  }
  return d + ' Z'
}
function openSmooth(pts: Pt[]) {
  if (pts.length < 2) return ''
  let d = `M ${pts[0]![0]} ${pts[0]![1]}`
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)]!
    const p1 = pts[i]!
    const p2 = pts[i + 1]!
    const p3 = pts[Math.min(pts.length - 1, i + 2)]!
    d += ` C ${p1[0] + (p2[0] - p0[0]) / 6} ${p1[1] + (p2[1] - p0[1]) / 6}, ${p2[0] - (p3[0] - p1[0]) / 6} ${p2[1] - (p3[1] - p1[1]) / 6}, ${p2[0]} ${p2[1]}`
  }
  return d
}
function blob(cx: number, cy: number, rx: number, ry: number, seed: number) {
  const pts: Pt[] = Array.from({ length: 11 }, (_, i) => {
    const a = (i / 11) * Math.PI * 2
    const r = 1 + 0.11 * Math.sin(i * 2.3 + seed) + 0.06 * Math.cos(i * 4.1 + seed * 2)
    return [cx + Math.cos(a) * rx * r, cy + Math.sin(a) * ry * r]
  })
  return closedSmooth(pts)
}
const REGIONS: { id: BranchId; c: Pt; rx: number; ry: number; seed: number; label: Pt }[] = [
  { id: 'dsa', c: [400, 470], rx: 340, ry: 260, seed: 1, label: [130, 250] },
  { id: 'sys', c: [1080, 330], rx: 300, ry: 210, seed: 3, label: [860, 130] },
  { id: 'build', c: [980, 840], rx: 330, ry: 190, seed: 5, label: [700, 680] },
  { id: 'int', c: [1580, 640], rx: 220, ry: 250, seed: 7, label: [1420, 380] },
]
const TOWN: Record<string, Pt> = {
  arrays: [220, 380], recursion: [400, 520], bst: [590, 390], graphs: [560, 660],
  sched: [920, 280], sql: [1130, 420], net: [1250, 250],
  git: [780, 840], project: [1010, 900], design: [1220, 860],
  timed: [1520, 540], mock: [1620, 760],
}
const ROADS: [string, string][] = [['arrays', 'recursion'], ['recursion', 'bst'], ['bst', 'graphs'], ['recursion', 'graphs'], ['sched', 'net'], ['sched', 'sql'], ['sql', 'project'], ['git', 'project'], ['project', 'design'], ['bst', 'timed'], ['graphs', 'mock'], ['timed', 'mock']]
const GOAL: Pt = [1860, 640]
const TR_WORLD: Rect = { x: 20, y: 120, w: 2280, h: 900 }

function Territory() {
  const camera = useCamera(() => fit(TR_WORLD, 1.6), 0.32, 2.6)
  const [sel, setSel] = useState<string | null>(null)
  const [gone, setGone] = useState<string[]>([])
  const [toast, show] = useToast()
  const z = camera.cam.z
  const lod = z < 0.5 ? 'far' : z < 1.15 ? 'mid' : 'near'
  const route = ROUTE.filter((id) => !gone.includes(id))
  const hereI = route.indexOf('recursion')
  const pts = route.map((id) => TOWN[id]!)
  // Code review is proven too, but on its own branch: the done line only runs where you walked to get here
  const done = openSmooth([TOWN.arrays!, TOWN.recursion!])
  const week = openSmooth(pts.slice(hereI, hereI + 3))
  const sqlI = route.indexOf('sql')
  const later = sqlI > 0 ? openSmooth([TOWN.sched!, TOWN.sql!]) : ''
  const order = (id: string) => { const i = route.indexOf(id); return sqlI > 0 && i > sqlI ? i - sqlI : 0 }
  const archive = (id: string) => {
    setGone((g) => [...g, id])
    setSel(null)
    show(`${card(id).t} archived. Your route goes around it.`, 'Undo', () => setGone((g) => g.filter((x) => x !== id)))
  }
  const stops = [
    { label: 'This week', r: { x: 120, y: 200, w: 1220, h: 480 } },
    { label: 'This sem', r: { x: 60, y: 140, w: 1340, h: 900 } },
    { label: 'Whole map', r: TR_WORLD },
  ]
  return (
    <>
      <div style={{ height: '100vh' }} aria-hidden />
      <div className="pl-canvas" ref={camera.ref} data-lod={lod} data-dragging={camera.dragging ? '' : undefined} {...camera.handlers} onClick={(e) => { if (!(e.target as HTMLElement).closest('button, [data-nodrag]')) setSel(null) }}>
        <div className="pl-world" style={camera.style}>
          <svg width={2000} height={1200} style={{ position: 'absolute', left: 0, top: 0, overflow: 'visible' }} aria-hidden>
            {REGIONS.map((r) => <path key={r.id} d={blob(r.c[0], r.c[1], r.rx, r.ry, r.seed)} fill={r.id === 'int' ? 'none' : 'var(--w-1)'} stroke="var(--w-line-2)" strokeWidth={2} strokeDasharray={r.id === 'int' ? '6 10' : undefined} />)}
            {lod !== 'far' && ROADS.map(([a, b]) => {
              const p = TOWN[a]!
              const q = TOWN[b]!
              const mx = (p[0] + q[0]) / 2 + (q[1] - p[1]) * 0.12
              const my = (p[1] + q[1]) / 2 - (q[0] - p[0]) * 0.12
              return <path key={a + b} d={`M ${p[0]} ${p[1]} Q ${mx} ${my} ${q[0]} ${q[1]}`} fill="none" stroke="var(--w-2)" strokeWidth={3} />
            })}
            <path d={blob(2160, 640, 170, 230, 9)} fill="none" stroke="var(--w-line)" strokeWidth={2} strokeDasharray="3 9" />
            <path d={later} fill="none" stroke="var(--w-soft)" strokeWidth={5} strokeLinecap="round" strokeDasharray="1 12" />
            <path d={week} fill="none" stroke="var(--w-text)" strokeWidth={7} strokeLinecap="round" strokeDasharray="14 10" />
            <path d={done} fill="none" stroke="var(--w-text)" strokeWidth={7} strokeLinecap="round" />
          </svg>
          {/* the fog over what isn't open yet */}
          <div className="lz-mid" style={{ position: 'absolute', left: 1390, top: 440, width: 380, display: 'flex', justifyContent: 'center' }}>
            <span className="tag" style={{ height: 28, fontSize: 13 }}>Opens once Data structures and Systems are proven</span>
          </div>
          {REGIONS.map((r) => {
            const b = BRANCHES.find((x) => x.id === r.id)!
            return (
              <div key={r.id}>
                <div className="tr-region lz-mid" style={{ left: r.label[0], top: r.label[1] }}><b>{b.t}</b><span className="lz-near">{b.why}</span></div>
                <div className="tr-region big lz-far" style={{ left: r.c[0], top: r.c[1], transform: 'translate(-50%, -50%)' }}><b>{b.t}</b></div>
              </div>
            )
          })}
          {CARDS.map((c) => {
            const p = TOWN[c.id]!
            const fog = c.b === 'int' || c.sem === 7
            return (
              <div key={c.id} className="tr-town" data-p={c.p} data-gone={gone.includes(c.id) ? '' : undefined} data-sel={sel === c.id ? '' : undefined} style={{ left: p[0], top: p[1], opacity: fog ? 0.55 : 1 }}>
                <button onClick={() => setSel(sel === c.id ? null : c.id)} aria-label={c.t}><span className="art" /><Dots n={c.n} /></button>
                <span className="tr-name lz-mid">{c.t}</span>
                <span className="tr-ev lz-near">{c.ev}</span>
                {c.id === 'recursion' && <span style={{ position: 'absolute', left: 50, top: -36 }}><Plux size={44} /></span>}
                {order(c.id) > 0 && <span className="tr-n num">{order(c.id)}</span>}
              </div>
            )
          })}
          <div className="tr-town" style={{ left: GOAL[0], top: GOAL[1] }}>
            <Cup v={D.ready} size={110} />
            <span className="tr-name">Placements</span>
            <span className="tr-ev" style={{ marginTop: 0 }}>August 2027 · likely {D.likely}</span>
          </div>
          <div className="lz-mid" style={{ position: 'absolute', left: 2060, top: 480, width: 220 }}><div style={{ display: 'flex', flexDirection: 'column', gap: 12, opacity: 0.5 }}>
            <b style={{ fontSize: 20 }}>A peek, not a plan</b>
            {PEEK.map((t) => <span key={t} style={{ fontSize: 15 }}>{t}</span>)}
            <span style={{ fontSize: 13, marginTop: 14, color: 'var(--w-faint)' }}>Past here the map ends. You’re on your own.</span>
          </div></div>
          <span className="tr-route-label lz-mid" style={{ left: 760, top: 300 }}>This week</span>
          <span className="tr-route-label lz-mid" style={{ left: 1040, top: 300, color: 'var(--w-soft)' }}>By the OS mid-sem</span>
          <span className="tr-route-label lz-mid" style={{ left: 1260, top: 1000, color: 'var(--w-soft)' }}>Numbered: Sem 6 and 7, provisional</span>
          {sel && (() => {
            const c = card(sel)
            const p = TOWN[sel]!
            return (
              <div key={sel} className="tr-pop" data-nodrag="" style={{ left: p[0] + 54, top: p[1] - 60, transform: `scale(${1 / z})` }}>
                <span className="h2">{c.t}</span>
                <span className="c">{BRANCHES.find((b) => b.id === c.b)!.t} · {STATE_WORD[c.p]} · {SEM_WORD[c.sem][0]}</span>
                <span className="s soft">{c.ev}</span>
                <div className="row wrap" style={{ ['--g' as string]: '6px', marginTop: 6 }}>
                  <button className="btn pri sm">Practise · 10 min</button>
                  <button className="btn sec sm">I know this</button>
                  {!gone.includes(c.id) && <button className="btn txt" onClick={() => archive(c.id)}>Archive</button>}
                </div>
              </div>
            )
          })()}
        </div>
      </div>
      <div className="pl-float"><Head /></div>
      <ZoomRail stops={stops.map((s) => ({ label: s.label, z: fit(s.r, 1.6).z }))} z={z} onStop={(i) => camera.fly(fit(stops[i]!.r, 1.6))} onStep={camera.step} hint="Scroll to zoom, drag to move" />
      <div className="tr-legend">
        <span><svg width={28} height={8} aria-hidden><line x1={0} y1={4} x2={28} y2={4} stroke="var(--w-text)" strokeWidth={4} strokeLinecap="round" /></svg> Done</span>
        <span><svg width={28} height={8} aria-hidden><line x1={0} y1={4} x2={28} y2={4} stroke="var(--w-text)" strokeWidth={4} strokeDasharray="7 5" /></svg> This week</span>
        <span><svg width={28} height={8} aria-hidden><line x1={0} y1={4} x2={28} y2={4} stroke="var(--w-soft)" strokeWidth={4} strokeLinecap="round" strokeDasharray="1 7" /></svg> Mid-sem</span>
        <span><span className="tr-n num" style={{ position: 'static' }}>1</span> Later, in order</span>
        <span><svg width={28} height={8} aria-hidden><line x1={0} y1={4} x2={28} y2={4} stroke="var(--w-4)" strokeWidth={3} /></svg> Builds on</span>
      </div>
      {toast}
      <Pin n={1} float style={{ left: 40, bottom: 90 }}>Regions are branches, roads are “builds on”, the bright line is your route. Click a card to practise, test out or archive it.</Pin>
    </>
  )
}

/* ════════════════════════════════════════════════════════════════════════
   4 ─ Shuffle: the cards are the objects; Up next, Trail, Branches and Semesters are arrangements of them.
   ════════════════════════════════════════════════════════════════════════ */
type Mode = 'next' | 'trail' | 'branches' | 'sems'
const MODES: { id: Mode; t: string; q: string }[] = [
  { id: 'next', t: 'Up next', q: 'What do I do now?' },
  { id: 'trail', t: 'Trail', q: 'Where am I on the way?' },
  { id: 'branches', t: 'Branches', q: 'What does the goal need?' },
  { id: 'sems', t: 'Semesters', q: 'When does it happen?' },
]
type Spot = { x: number; y: number; s: number; r: number; z: number }
function arrange(mode: Mode, sems: Record<string, Sem>): Record<string, Spot> {
  const out: Record<string, Spot> = {}
  if (mode === 'next') {
    const order = ['recursion', 'bst', 'sched', ...ROUTE.filter((id) => !['recursion', 'bst', 'sched'].includes(id))]
    order.forEach((id, i) => {
      if (i === 0) out[id] = { x: 60, y: 120, s: 1.75, r: 0, z: 30 }
      else if (i < 3) out[id] = { x: 340 + (i - 1) * 168, y: 120, s: 1.2, r: 0, z: 20 }
      else {
        const k = i - 3
        out[id] = { x: 720 + k * 46, y: 150 + Math.abs(k - 4) * 5, s: 0.92, r: (k - 4) * 2.5, z: 10 + k }
      }
    })
  } else if (mode === 'trail') {
    ROUTE.forEach((id, i) => {
      const row = Math.floor(i / 6)
      const k = i % 6
      out[id] = { x: 40 + (row ? 5 - k : k) * 178, y: 50 + row * 232, s: 1, r: 0, z: 1 }
    })
  } else if (mode === 'branches') {
    BRANCHES.forEach((b, bi) => {
      CARDS.filter((c) => c.b === b.id).forEach((c, k) => { out[c.id] = { x: 30 + bi * 280 + (k % 2) * 124, y: 96 + Math.floor(k / 2) * 172, s: 1, r: 0, z: 1 } })
    })
  } else {
    ;([5, 6, 7] as Sem[]).forEach((s, si) => {
      CARDS.filter((c) => sems[c.id] === s).forEach((c, k) => { out[c.id] = { x: 210 + k * 132, y: 18 + si * 208, s: 1, r: 0, z: 1 } })
    })
  }
  return out
}

function Shuffle() {
  const [mode, setMode] = useState<Mode>('next')
  const [sems, setSems] = useState<Record<string, Sem>>(() => Object.fromEntries(CARDS.map((c) => [c.id, c.sem])))
  const [toast, show] = useToast()
  const spots = arrange(mode, sems)
  const move = (id: string, d: 1 | -1) => {
    const from = sems[id]!
    const to = (from + d) as Sem
    setSems((s) => ({ ...s, [id]: to }))
    show(`${card(id).t} moved to ${SEM_WORD[to][0]}. ${d > 0 ? 'Likely by August: 59–72%' : 'Sem 5 is now 7 cards'}`, 'Undo', () => setSems((s) => ({ ...s, [id]: from })))
  }
  const i = MODES.findIndex((m) => m.id === mode)
  const trailPts: Pt[] = ROUTE.map((id) => { const p = arrange('trail', sems)[id]!; return [p.x + 56, p.y + 78] })
  return (
    <div className="page">
      <In i={0}><Head /></In>
      <In i={1} className="row between" style={{ marginTop: 28 }}>
        <div className="tabs-text" role="tablist" aria-label="Arrange the cards" style={{ display: 'flex', gap: 4, padding: 4, borderRadius: 999, background: 'var(--w-2)', position: 'relative' }}>
          {MODES.map((m) => (
            <button key={m.id} role="tab" aria-selected={m.id === mode} data-on={m.id === mode ? '' : undefined} onClick={() => setMode(m.id)} style={m.id === mode ? { background: 'var(--w-hi)', color: 'var(--w-hi-ink)' } : undefined}>{m.t}</button>
          ))}
        </div>
        <span key={mode} className="s soft in">{MODES[i]!.q}</span>
      </In>
      <div className="sh-stage">
        {mode === 'sems' && ([5, 6, 7] as Sem[]).map((s, si) => (
          <div key={s} className="sh-lane in" data-prov={s !== 5 ? '' : undefined} style={{ top: si * 208 }}>
            <div className="col" style={{ position: 'absolute', left: 24, top: 24, ['--g' as string]: '2px', width: 160 }}>
              <span className="h2">{SEM_WORD[s][0]}</span>
              <span className="c">{SEM_WORD[s][1]}</span>
              <span className="c num" style={{ marginTop: 8 }}>{CARDS.filter((c) => sems[c.id] === s).length} cards</span>
            </div>
          </div>
        ))}
        {mode === 'branches' && BRANCHES.map((b, bi) => (
          <div key={b.id} className="sh-cap in" style={{ left: 30 + bi * 280, top: 0, width: 250, ['--i' as string]: bi }}>
            <span className="h2">{b.t}</span>
            <p className="c">{b.why}</p>
          </div>
        ))}
        {mode === 'trail' && (
          <svg className="in" width={1120} height={620} style={{ position: 'absolute', inset: 0 }} aria-hidden>
            <path d={openSmooth(trailPts)} fill="none" stroke="var(--w-3)" strokeWidth={4} strokeDasharray="2 10" strokeLinecap="round" />
            <path d={openSmooth(trailPts.slice(0, 3))} fill="none" stroke="var(--w-text)" strokeWidth={4} strokeLinecap="round" />
          </svg>
        )}
        {mode === 'next' && (
          <>
            <div className="sh-cap in" style={{ left: 60, top: 40 }}><span className="h2">Now, 10 minutes</span><p className="c">Shaky, 2 of 4 since August</p></div>
            <div className="sh-cap in" style={{ left: 340, top: 40, ['--i' as string]: 1 }}><span className="h2">Then, this week</span><p className="c">Before Friday’s CS 201 quiz</p></div>
            <div className="sh-cap in" style={{ left: 720, top: 40, ['--i' as string]: 2 }}><span className="h2">Later</span><p className="c">9 more cards to August 2027</p></div>
            <div className="sh-cap in" style={{ left: 60, top: 430, ['--i' as string]: 3 }}><button className="btn pri lg">Start Recursion</button></div>
          </>
        )}
        {CARDS.map((c, k) => {
          const p = spots[c.id]!
          const s = sems[c.id]!
          return (
            <div key={c.id} className="sh-card" style={{ transform: `translate(${p.x}px, ${p.y}px) rotate(${p.r}deg) scale(${p.s})`, zIndex: p.z, transitionDelay: `${(k % 12) * 16}ms`, transformOrigin: 'left top' }}>
              <Tile t={c.t} s={c.p} n={c.n} w={112} />
              {mode === 'trail' && c.id === 'recursion' && <span style={{ position: 'absolute', right: -20, top: -20 }}><Plux size={36} /></span>}
              {mode === 'sems' && (
                <div className="sh-move">
                  {s > 5 && <button onClick={() => move(c.id, -1)}>Sooner</button>}
                  {s < 7 && <button onClick={() => move(c.id, 1)}>Later</button>}
                </div>
              )}
            </div>
          )
        })}
      </div>
      {toast}
      <Pin n={1} float style={{ right: 40, top: 120 }}>Same twelve cards, four questions. Switching moves the cards themselves, so you see where a card went. In Semesters, hover a card to move it.</Pin>
    </div>
  )
}

/* ════════════════════════════════════════════════════════════════════════
   5 ─ Horizon: one line from tonight to August 2027. Time is squeezed with distance, so near cards are big
   and far ones small, and whatever is under the pointer grows.
   ════════════════════════════════════════════════════════════════════════ */
const HZ = { x0: 60, x1: 1100, axis: 400, max: 280 }
const hx = (t: number) => HZ.x0 + (Math.log(1 + t) / Math.log(1 + HZ.max)) * (HZ.x1 - HZ.x0)
const hw = (t: number) => 120 - 6.5 * Math.log(1 + t)
const HZ_CARDS: { id: string; t: number; when: string }[] = [
  { id: 'recursion', t: 0.25, when: 'Tonight' },
  { id: 'sched', t: 1, when: 'Wed' },
  { id: 'bst', t: 2.2, when: 'Thu' },
  { id: 'sql', t: 24, when: 'December' },
  { id: 'graphs', t: 48, when: 'January' },
  { id: 'net', t: 78, when: 'February' },
  { id: 'project', t: 110, when: 'March' },
  { id: 'timed', t: 150, when: 'April' },
  { id: 'mock', t: 225, when: 'July' },
  { id: 'design', t: 262, when: 'August' },
]
const HZ_TICKS: { t: number; l: string; ev?: boolean }[] = [
  { t: 0, l: 'Now' }, { t: 3, l: 'Fri · CS 201 quiz', ev: true }, { t: 7, l: 'Next week' }, { t: 19, l: 'OS mid-sem', ev: true },
  { t: 40, l: 'Sem 6' }, { t: 120, l: 'April' }, { t: 275, l: 'Placements', ev: true },
]
function Horizon() {
  const [ts, setTs] = useState<Record<string, number>>(() => Object.fromEntries(HZ_CARDS.map((c) => [c.id, c.t])))
  const [mx, setMx] = useState<number | null>(null)
  const [open, setOpen] = useState<string | null>(null)
  const [moving, setMoving] = useState<string | null>(null)
  const [toast, show] = useToast()
  const stageRef = useRef<HTMLDivElement>(null)
  const reschedule = (id: string, f: number) => {
    const from = ts[id]!
    const to = Math.min(270, Math.max(0.25, from * f))
    setMoving(id)
    setTs((s) => ({ ...s, [id]: to }))
    setOpen(null)
    show(`${card(id).t} moved ${f > 1 ? 'later' : 'sooner'}.`, 'Undo', () => { setMoving(id); setTs((s) => ({ ...s, [id]: from })) })
  }
  const sorted = [...HZ_CARDS].sort((a, b) => ts[a.id]! - ts[b.id]!)
  const yNow = 232 - (D.ready / 100) * 190
  const yLo = 232 - 0.61 * 190
  const yHi = 232 - 0.74 * 190
  return (
    <div className="page" style={{ maxWidth: 1200 }}>
      <In i={0} className="row between" style={{ alignItems: 'flex-end' }}>
        <Head />
        <div className="col" style={{ width: 280, ['--g' as string]: '8px' }}>
          <span className="h3">Tonight, 10 minutes</span>
          <span className="c">Recursion has gone shaky. Search trees and Graphs stand on it.</span>
          <button className="btn pri" style={{ alignSelf: 'flex-start' }}>Start Recursion</button>
        </div>
      </In>
      <div
        ref={stageRef}
        className="hz-stage"
        onPointerMove={(e) => { const r = stageRef.current!.getBoundingClientRect(); setMx(e.clientX - r.left) }}
        onPointerLeave={() => setMx(null)}
      >
        {/* readiness, now to August */}
        <svg width={1120} height={HZ.axis} style={{ position: 'absolute', inset: 0 }} aria-hidden>
          <path d={`M ${hx(0)} ${yNow} C ${hx(40)} ${yNow - 10}, ${hx(180)} ${yLo + 4}, ${hx(275)} ${yLo} L ${hx(275)} ${yHi} C ${hx(180)} ${yHi + 10}, ${hx(40)} ${yNow - 24}, ${hx(0)} ${yNow} Z`} fill="rgb(255 255 255 / 0.06)" />
          <path d={`M ${hx(0)} ${yNow} C ${hx(40)} ${yNow - 16}, ${hx(180)} ${(yLo + yHi) / 2 + 6}, ${hx(275)} ${(yLo + yHi) / 2}`} fill="none" stroke="var(--w-soft)" strokeWidth={2} strokeDasharray="4 6" />
          <circle cx={hx(0)} cy={yNow} r={6} fill="var(--w-text)" />
          {HZ_TICKS.filter((t) => t.ev).map((t) => <line key={t.l} x1={hx(t.t)} x2={hx(t.t)} y1={64} y2={HZ.axis} stroke="var(--w-line-2)" strokeDasharray="2 6" />)}
        </svg>
        <span className="h3 num" style={{ position: 'absolute', left: hx(0) + 14, top: yNow - 34 }}>{D.ready}% ready now</span>
        <span className="s soft num" style={{ position: 'absolute', left: hx(275) - 150, top: yHi - 40, width: 200, textAlign: 'end' }}>Likely {D.likely} by August</span>
        {/* the axis */}
        <div style={{ position: 'absolute', left: HZ.x0, width: HZ.x1 - HZ.x0 + 40, top: HZ.axis, height: 2, background: 'var(--w-line-2)' }} />
        {HZ_TICKS.map((t) => (
          <span key={t.l} className="hz-tick" data-event={t.ev ? '' : undefined} style={{ left: hx(t.t), top: HZ.axis - 4 }}><i />{t.l}</span>
        ))}
        {/* the cards */}
        {sorted.map((c, i) => {
          const card0 = card(c.id)
          const t = ts[c.id]!
          const w = hw(t)
          const h = w * 1.4
          const x = hx(t) - w / 2
          const above = i % 2 === 0
          const y = above ? HZ.axis - 24 - h - (i % 4 === 0 ? 0 : 0) : HZ.axis + 38
          const s = mx === null ? 1 : 1 + 0.5 * Math.exp(-(((x + w / 2 - mx) / 120) ** 2))
          return (
            <div
              key={c.id}
              className="hz-card"
              data-moving={moving === c.id ? '' : undefined}
              onTransitionEnd={() => moving === c.id && setMoving(null)}
              style={{ transform: `translate(${x}px, ${y}px) scale(${s})`, transformOrigin: above ? 'center bottom' : 'center top', zIndex: Math.round(s * 10) + (open === c.id ? 20 : 0), opacity: t > 40 ? 0.75 : 1 }}
            >
              <button onClick={() => setOpen(open === c.id ? null : c.id)} aria-expanded={open === c.id}><Tile t={card0.t} s={card0.p} n={card0.n} w={Math.round(w)} /></button>
              {open === c.id && (
                <div className="hz-pop" style={{ left: w + 12, [above ? 'bottom' : 'top']: 0 }}>
                  <span className="h3">{card0.t}</span>
                  <span className="c">{card0.ev}</span>
                  <div className="row" style={{ ['--g' as string]: '6px', marginTop: 4 }}>
                    <button className="btn sec sm" onClick={() => reschedule(c.id, 0.5)}>Sooner</button>
                    <button className="btn sec sm" onClick={() => reschedule(c.id, 2)}>Later</button>
                  </div>
                </div>
              )}
            </div>
          )
        })}
        {/* the spans: short term and long term on one line */}
        {[
          { a: 0, b: 7, l: 'This week' },
          { a: 7, b: 40, l: 'Rest of Sem 5' },
          { a: 40, b: 200, l: 'Sem 6 · provisional' },
          { a: 200, b: 280, l: 'Sem 7' },
        ].map((s) => <span key={s.l} className="hz-span" style={{ left: hx(s.a) + 4, width: hx(s.b) - hx(s.a) - 8, top: 8 }}>{s.l}</span>)}
      </div>
      {toast}
      <Pin n={1} float style={{ right: 40, bottom: 120 }}>Time shrinks with distance, so this week gets most of the line. Move the pointer to magnify; click a card to move it sooner or later.</Pin>
    </div>
  )
}

export const plan: Screen = {
  id: 'plan',
  label: 'Plan',
  tab: 'Plan',
  variants: [
    { name: 'Lens', axis: 'real zoom: scroll from today’s steps out to the degree, detail changes with scale', render: () => <Lens /> },
    { name: 'Path', axis: 'a winding trail of cards; done behind you, the provisional future fades', render: () => <Path /> },
    { name: 'Territory', axis: 'cards as a map: branches are regions, prerequisites roads, the plan your route', render: () => <Territory /> },
    { name: 'Shuffle', axis: 'the cards are the objects; four arrangements morph into each other', render: () => <Shuffle /> },
    { name: 'Horizon', axis: 'one line from tonight to August 2027; near is big, far is small', render: () => <Horizon /> },
  ],
}
