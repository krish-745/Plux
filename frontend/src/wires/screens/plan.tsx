/*
 * Plan, round 3. Five concepts, each a different way to hold the same plan, and each carrying every /mvp Plan
 * feature: today by the time you have, this week with the sprint and budget, the cards in 4 proof states with the
 * radar tag, branches, every semester with courses and topics (T042), the CPI runway, the exam view with Mock this
 * paper, goals with interest beside evidence and the probe sprint (predict, then check), deep-goal maps, the trail
 * ending (cup, letter, left out on purpose with Add it back, the peek, the 404), journeys, and plan versions with
 * what moved between them (T042). The working flows live in plan-parts.tsx on one shared store.
 *   Trail      one winding trail, read at four snapped distances (Today, Week, Semester, Degree)
 *   Atlas      the cards as a map: roads show what stands on what; layers for route, courses, exams, other goals
 *   Deck       one set of cards that re-deals into six arrangements, each for a job
 *   Term board the semester as lanes and weeks, a version scrubber on top, zoom out to the degree
 *   Questions  the student's questions down the side, one answer object at a time
 */
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { Plux, type Screen } from '../kit'
import {
  BRANCHES, card, CARDS, DEEP, EXAMS, GOAL, GOALS, HERE, holdsUp, INTEREST_STEP, PAPERS, PROBE, PROOF_WORD, ROUTE, SKIPS,
  standsOn, TERMS, usePlan, versionsOf, weekMinutes, weekOf, type PCard,
} from '../fixtures/plan'
import {
  Budget, CardDetail, CardObj, Cup, CupEnd, cx, DeepMaps, DiffView, ExamAsks, Facts, GoalSignals, JourneyTabs, LeftOut, Letter,
  Peek, Probe, ProofKey, Runway, Semesters, Sheet, SprintNote, TimeStep, Toasts, Versions, WeekDays,
} from './plan-parts'
import './plan.css'

type SheetKind = { k: 'card'; id: string } | { k: 'course'; term?: string } | { k: 'exam'; paper?: string } | { k: 'goals' } | { k: 'probe' } | { k: 'history'; v?: number } | { k: 'runway' } | { k: 'end' } | { k: 'cards' } | { k: 'deep'; id?: string } | null

/** Every variant opens the same working flows in a sheet when it doesn't hold them inline */
function Sheets({ s, set }: { s: SheetKind; set: (s: SheetKind) => void }) {
  if (!s) return null
  const close = () => set(null)
  const see = (v: number) => set({ k: 'history', v })
  switch (s.k) {
    case 'card': return <Sheet title={card(s.id)?.t ?? 'Card'} onClose={close}><CardDetail id={s.id} /></Sheet>
    case 'course': return <Sheet title={s.term ? `${s.term}, course by course` : 'Every semester'} onClose={close} wide><Semesters only={s.term ? [s.term] : undefined} onCard={(id) => set({ k: 'card', id })} /></Sheet>
    case 'exam': return <Sheet title="What the paper asks" onClose={close} wide><ExamAsks start={s.paper ?? 'os'} /></Sheet>
    case 'goals': return <Sheet title="Your goals, side by side" onClose={close} wide><div className="col" style={{ ['--g' as string]: '28px' }}><JourneyTabs /><GoalSignals onProbe={() => set({ k: 'probe' })} /><div className="col" style={{ ['--g' as string]: '10px' }}><span className="h3">Other goals, mapped</span><DeepMaps /></div></div></Sheet>
    case 'probe': return <Sheet title="Probe sprint: Product or founder" onClose={close} wide><Probe /></Sheet>
    case 'history': return <Sheet title="How your plan has changed" onClose={close} wide><Versions focus={s.v} /></Sheet>
    case 'runway': return <Sheet title="CPI runway" onClose={close}><Runway bare /></Sheet>
    case 'end': return <Sheet title="Where the trail ends" onClose={close} wide><CupEnd onSee={see} /></Sheet>
    case 'deep': return <Sheet title="Other goals, mapped" onClose={close} wide><DeepMaps start={s.id} /></Sheet>
    case 'cards': return <Sheet title="Every card" onClose={close} wide><AllCards onCard={(id) => set({ k: 'card', id })} /></Sheet>
  }
}
function AllCards({ onCard }: { onCard: (id: string) => void }) {
  return (
    <div className="col" style={{ ['--g' as string]: '20px' }}>
      <ProofKey />
      {BRANCHES.map((b) => (
        <section key={b.id} className="col" style={{ ['--g' as string]: '8px' }}>
          <span className="row between"><b className="h3">{b.t}</b><span className="c">{b.why}</span></span>
          <div className="row wrap" style={{ ['--g' as string]: '10px' }}>{CARDS.filter((c) => c.b === b.id).map((c) => <CardObj key={c.id} c={c} w={112} radar onClick={() => onCard(c.id)} />)}</div>
        </section>
      ))}
    </div>
  )
}

/* Curves through points, for trails and roads */
type Pt = { x: number; y: number }
function curveV(p: Pt[]) {
  if (!p.length) return ''
  let d = `M ${p[0]!.x} ${p[0]!.y}`
  for (let i = 1; i < p.length; i++) { const a = p[i - 1]!; const b = p[i]!; const dy = (b.y - a.y) / 2; d += ` C ${a.x} ${a.y + dy}, ${b.x} ${b.y - dy}, ${b.x} ${b.y}` }
  return d
}
function curveH(p: Pt[]) {
  if (!p.length) return ''
  let d = `M ${p[0]!.x} ${p[0]!.y}`
  for (let i = 1; i < p.length; i++) { const a = p[i - 1]!; const b = p[i]!; const dx = (b.x - a.x) / 2; d += ` C ${a.x + dx} ${a.y}, ${b.x - dx} ${b.y}, ${b.x} ${b.y}` }
  return d
}
/** Past solid, near ahead grey, far ahead dotted: the trail's one grammar in every variant */
function TrailLine({ pts, here, far, h }: { pts: Pt[]; here: number; far?: number; h?: boolean }) {
  const c = h ? curveH : curveV
  const f = far ?? pts.length
  return (
    <g fill="none" strokeLinecap="round">
      <path d={c(pts.slice(Math.max(0, f - 1)))} stroke="var(--w-3)" strokeWidth={6} strokeDasharray="2 14" />
      <path d={c(pts.slice(here, f))} stroke="var(--w-4)" strokeWidth={6} />
      <path d={c(pts.slice(0, here + 1))} stroke="var(--w-text)" strokeWidth={6} />
    </g>
  )
}

/* ════════════════════════════════════════════════════════════════════════
   1 ─ Trail: one winding trail at four snapped distances. A scroll step, the rail or +/− moves one distance;
   nothing free-floats, so you always land somewhere that reads. Detours (goals, exams, history) branch off.
   ════════════════════════════════════════════════════════════════════════ */
const DIST = ['Today', 'This week', 'Semester', 'Degree'] as const
function Trail() {
  const [lv, setLv] = useState(0)
  const [dir, setDir] = useState<'in' | 'out'>('in')
  const [sheet, setSheet] = useState<SheetKind>(null)
  const lock = useRef(0)
  const acc = useRef(0)
  const go = (n: number) => { const v = Math.max(0, Math.min(3, n)); if (v === lv) return; setDir(v > lv ? 'out' : 'in'); setLv(v) }
  const stage = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = stage.current
    if (!el) return
    const on = (e: WheelEvent) => {
      if (sheet) return
      // The degree is the farthest distance and scrolls like a page; only a scroll up from its top steps back in
      if (lv === 3 && (e.deltaY > 0 || window.scrollY > 0)) return
      e.preventDefault()
      const now = Date.now()
      if (now < lock.current) return
      acc.current += e.deltaY
      if (Math.abs(acc.current) > 70) { lock.current = now + 700; go(lv + (acc.current > 0 ? 1 : -1)); acc.current = 0 }
    }
    const key = (e: KeyboardEvent) => { if ((e.target as HTMLElement).closest('input')) return; if (e.key === '-') go(lv + 1); if (e.key === '+' || e.key === '=') go(lv - 1) }
    el.addEventListener('wheel', on, { passive: false })
    window.addEventListener('keydown', key)
    return () => { el.removeEventListener('wheel', on); window.removeEventListener('keydown', key) }
  })
  return (
    <div className="tr">
      <nav className="tr-rail" aria-label="Distance">
        <span className="tr-rail-hi" style={{ transform: `translateY(${lv * 44}px)` }} aria-hidden />
        {DIST.map((d, i) => <button key={d} data-on={i === lv ? '' : undefined} onClick={() => go(i)}>{d}</button>)}
        <span className="c tr-hint">Scroll to step out or in</span>
        <hr />
        <span className="c">Off the trail</span>
        <button onClick={() => setSheet({ k: 'goals' })}>Goals</button>
        <button onClick={() => setSheet({ k: 'exam' })}>Exams</button>
        <button onClick={() => setSheet({ k: 'cards' })}>Every card</button>
        <button onClick={() => setSheet({ k: 'history' })}>History</button>
      </nav>
      <div ref={stage} className="tr-stage">
        <div key={lv} className={cx('tr-level', dir)}>
          {lv === 0 && <TrailToday open={setSheet} />}
          {lv === 1 && <TrailWeek open={setSheet} />}
          {lv === 2 && <TrailSem open={setSheet} />}
          {lv === 3 && <TrailDegree open={setSheet} />}
        </div>
      </div>
      <Sheets s={sheet} set={setSheet} />
      <Toasts />
    </div>
  )
}
function TrailToday({ open }: { open: (s: SheetKind) => void }) {
  const s = usePlan()
  const ids = ['arrays', 'git', 'recursion', 'bst', 'sched']
  const Y = [80, 222, 398, 574, 716]
  const pts: Pt[] = ids.map((_, i) => ({ x: 300 + Math.sin(i * 1.2 - 1.1) * 150, y: Y[i]! }))
  return (
    <div className="tr-today">
      <header className="tr-head">
        <span className="h1">Today on your trail</span>
        <span className="s soft">Recursion is where you stand. Two cards behind you are proven.</span>
      </header>
      <div className="tr-canvas" style={{ width: 620, height: 820 }}>
        <svg width={620} height={820} aria-hidden><TrailLine pts={pts} here={2} /></svg>
        {ids.map((id, i) => {
          const c = card(id)!
          const here = id === HERE
          const w = here ? 132 : 84
          return (
            <div key={id} className="tr-node" style={{ left: pts[i]!.x - w / 2, top: pts[i]!.y - w * 0.7, opacity: i > 3 ? 0.5 : 1 }}>
              <CardObj c={c} w={w} here={here} onClick={() => open({ k: 'card', id })} />
            </div>
          )
        })}
        {s.added.map((id, i) => (
          <span key={id} className="tr-spur" style={{ left: pts[3]!.x + 70, top: pts[3]!.y - 40 + i * 40 }}>+ {SKIPS.find((x) => x.id === id)!.t} · Thu</span>
        ))}
        <span className="tr-flag" style={{ left: pts[3]!.x - 210, top: pts[3]!.y - 20 }}>CS201 quiz · Fri</span>
      </div>
      <aside className="tr-side">
        <div className="row" style={{ ['--g' as string]: '12px' }}><Plux size={44} /><span className="s soft">How long have you got?</span></div>
        <TimeStep />
        <div className="hair" />
        <span className="c">Recursion stands on Arrays, and holds up {holdsUp('recursion').map((x) => x.t).join(' and ')}.</span>
        <button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0 }} onClick={() => open({ k: 'card', id: HERE })}>Open the card</button>
      </aside>
    </div>
  )
}
function TrailWeek({ open }: { open: (s: SheetKind) => void }) {
  const s = usePlan()
  const days = weekOf(s)
  const pts: Pt[] = days.map((_, i) => ({ x: 70 + i * 160, y: 70 + Math.sin(i * 1.3) * 40 }))
  return (
    <div className="tr-week">
      <header className="tr-head row between" style={{ alignItems: 'flex-end' }}>
        <div className="col" style={{ ['--g' as string]: '8px' }}><span className="h1">This week on your trail</span><Budget /></div>
        <SprintNote />
      </header>
      <div className="tr-canvas" style={{ width: 1120, height: 440 }}>
        <svg width={1120} height={140} aria-hidden><TrailLine pts={pts} here={0} h /></svg>
        {days.map((d, i) => (
          <div key={d.d} className="tr-day" data-now={i === 0 ? '' : undefined} style={{ left: pts[i]!.x - 9, top: pts[i]!.y - 9 }}>
            <span className="tr-station" />
            <b className="s">{d.d} <span className="c">{d.date}</span></b>
            <div className="col" style={{ ['--g' as string]: '6px' }}>
              {d.s.length ? d.s.map((x, j) => (
                <button key={j} className={cx('tr-pebble', x.added && 'added')} data-k={x.kind} onClick={() => (card(x.card) ? open({ k: 'card', id: x.card }) : open({ k: 'end' }))}>
                  <b>{x.t}</b><span className="c">{x.m} min{x.kind === 'sprint' ? ' · sprint' : x.added ? ' · added back' : ''}</span>
                </button>
              )) : <span className="c faint">Free</span>}
            </div>
          </div>
        ))}
      </div>
      <p className="c">Sessions come from the same ranking Today uses, so the two never disagree. Tap one to open its card.</p>
    </div>
  )
}
function TrailSem({ open }: { open: (s: SheetKind) => void }) {
  const sem5 = TERMS.find((t) => t.state === 'now')!
  const lanes = [...sem5.courses.map((c) => ({ code: c.code, t: c.t })), { code: '', t: 'Outside your courses' }]
  const at = (id: string) => { const c = card(id)!; const i = lanes.findIndex((l) => l.code === (c.course ?? '')); return i === -1 ? lanes.length - 1 : i }
  const ids = ['arrays', 'git', 'recursion', 'bst', 'sched', 'sql']
  const LH = 92
  const pts: Pt[] = ids.map((id, i) => ({ x: 260 + i * 120, y: 40 + at(id) * LH + LH / 2 }))
  const months = ['Aug', 'Sep', 'Oct', 'Nov', 'Dec']
  return (
    <div className="tr-sem">
      <header className="tr-head row between" style={{ alignItems: 'flex-end' }}>
        <div className="col" style={{ ['--g' as string]: '4px' }}><span className="h1">Sem 5, the stretch you’re in</span><span className="s soft">The trail runs through your courses. A lane is a course; tap it for every topic.</span></div>
        <button className="btn sec sm" onClick={() => open({ k: 'course' })}>Every semester</button>
      </header>
      <div className="tr-canvas" style={{ width: 1140, height: 40 + lanes.length * LH + 20 }}>
        {lanes.map((l, i) => (
          <button key={l.t} className="tr-lane" style={{ top: 40 + i * LH, height: LH - 6 }} onClick={() => open({ k: 'course', term: 'Sem 5' })}>
            <span className="num c">{l.code}</span><b className="s">{l.t}</b>
          </button>
        ))}
        {months.map((w, i) => <span key={w} className="tr-month c" style={{ left: 230 + i * 180 }}>{w}</span>)}
        <svg width={1140} height={40 + lanes.length * LH} style={{ position: 'absolute', inset: 0 }} aria-hidden><TrailLine pts={pts} here={2} h /></svg>
        {ids.map((id, i) => <div key={id} className="tr-node" style={{ left: pts[i]!.x - 40, top: pts[i]!.y - 44 }}><CardObj c={card(id)!} w={80} here={id === HERE} onClick={() => open({ k: 'card', id })} /></div>)}
        {EXAMS.map((e, i) => (
          <button key={e.t} className="tr-exam" style={{ left: 900 + i * 76, top: 30, height: lanes.length * LH + 10 }} onClick={() => open({ k: 'exam', paper: e.paper ?? undefined })}><span>{e.t}</span></button>
        ))}
      </div>
      <div className="row" style={{ ['--g' as string]: '10px' }}><span className="c">Sem 6 and 7 are provisional: they move as you prove cards.</span><button className="btn txt" onClick={() => open({ k: 'history' })}>What moved this month</button></div>
    </div>
  )
}
function TrailDegree({ open }: { open: (s: SheetKind) => void }) {
  const pts: Pt[] = TERMS.map((_, i) => ({ x: 80 + i * 170, y: 90 + Math.sin(i * 1.1) * 40 }))
  const all = [...pts, { x: 80 + 6 * 170, y: 90 }]
  const nowI = TERMS.findIndex((t) => t.state === 'now')
  return (
    <div className="tr-deg">
      <header className="tr-head row between" style={{ alignItems: 'flex-end' }}>
        <div className="col" style={{ ['--g' as string]: '4px' }}><span className="h1">Your whole degree, to the cup</span><span className="s soft num">{GOAL.ready}% ready now · likely {GOAL.likely[0]}–{GOAL.likely[1]}% by {GOAL.by}, at {GOAL.hours} hours a week</span></div>
        <div className="row" style={{ ['--g' as string]: '8px' }}><JourneyTabs /><button className="btn sec sm" onClick={() => open({ k: 'runway' })}>CPI runway</button></div>
      </header>
      <div className="tr-canvas" style={{ width: 1200, height: 250 }}>
        <svg width={1200} height={250} aria-hidden><TrailLine pts={all} here={nowI} far={nowI + 2} h /></svg>
        {TERMS.map((t, i) => (
          <button key={t.n} className="tr-term" data-state={t.state} style={{ left: pts[i]!.x - 9, top: pts[i]!.y - 9 }} onClick={() => open({ k: 'course', term: t.n })}>
            <span className="tr-station" /><b className="s">{t.n}</b><span className="c">{t.spi ? `SPI ${t.spi}` : t.state === 'now' ? 'You are here' : 'Provisional'}</span>
            <span className="tr-term-cards">{CARDS.filter((c) => `Sem ${c.sem}` === t.n).map((c) => <i key={c.id} data-p={c.p} title={`${c.t}: ${PROOF_WORD[c.p]}`} />)}</span>
          </button>
        ))}
        <button className="tr-cup" style={{ left: 80 + 6 * 170 - 43, top: 20 }} onClick={() => open({ k: 'end' })} aria-label="The cup"><Cup size={86} /></button>
      </div>
      <div className="tr-end-grid">
        <div className="col" style={{ ['--g' as string]: '14px' }}><Facts /><Letter /></div>
        <LeftOut onSee={(v) => open({ k: 'history', v })} />
        <Peek />
      </div>
    </div>
  )
}

/* ════════════════════════════════════════════════════════════════════════
   2 ─ Atlas: branches are regions, cards are towns, roads are "stands on". Pick a town and the map lights what it
   stands on and what it holds up. Layers answer different questions over the same ground.
   ════════════════════════════════════════════════════════════════════════ */
const TOWN: Record<string, Pt> = {
  arrays: { x: 140, y: 190 }, recursion: { x: 300, y: 150 }, bst: { x: 460, y: 110 }, graphs: { x: 520, y: 260 },
  sched: { x: 220, y: 430 }, sql: { x: 380, y: 480 }, net: { x: 520, y: 530 },
  git: { x: 720, y: 140 }, project: { x: 760, y: 330 }, design: { x: 900, y: 470 },
  timed: { x: 700, y: 640 }, mock: { x: 940, y: 660 },
}
const REGION: { id: string; t: string; d: string; lx: number; ly: number }[] = [
  { id: 'dsa', t: 'Data structures', d: 'M70 120 C140 40 520 30 600 120 C640 200 620 330 520 330 C400 330 300 260 180 270 C90 270 40 200 70 120 Z', lx: 90, ly: 80 },
  { id: 'sys', t: 'Systems', d: 'M120 380 C200 330 420 360 560 440 C620 500 600 590 500 600 C360 610 200 550 140 500 C90 450 90 400 120 380 Z', lx: 130, ly: 365 },
  { id: 'build', t: 'Building', d: 'M650 80 C760 40 900 90 960 200 C1010 300 1000 520 880 540 C780 550 680 420 660 300 C640 200 610 120 650 80 Z', lx: 800, ly: 64 },
  { id: 'int', t: 'Interviews', d: 'M600 600 C680 560 900 580 1010 630 C1050 680 1000 740 900 740 C760 740 640 720 600 680 C580 650 580 620 600 600 Z', lx: 1000, ly: 615 },
]
const ISLES: { id: string; x: number; y: number }[] = [
  { id: 'quant', x: 80, y: 720 }, { id: 'founder', x: 1110, y: 330 }, { id: 'higher', x: 330, y: 720 }, { id: 'designer', x: 1110, y: 140 }, { id: 'upsc', x: 1110, y: 740 },
]
type Layer = 'route' | 'courses' | 'exams' | 'goals'
function chain(id: string, dir: 'up' | 'down', acc = new Set<string>()) {
  const next = dir === 'down' ? standsOn(id).map((c) => c.id) : holdsUp(id).map((c) => c.id)
  next.forEach((n) => { if (!acc.has(n)) { acc.add(n); chain(n, dir, acc) } })
  return acc
}
function Atlas() {
  const [layer, setLayer] = useState<Layer>('route')
  const [sel, setSel] = useState<string | null>(HERE)
  const [hover, setHover] = useState<string | null>(null)
  const [sheet, setSheet] = useState<SheetKind>(null)
  const [paper, setPaper] = useState('os')
  const s = usePlan()
  const focus = hover ?? sel
  const below = useMemo(() => (focus ? chain(focus, 'down') : new Set<string>()), [focus])
  const above = useMemo(() => (focus ? chain(focus, 'up') : new Set<string>()), [focus])
  const lit = (id: string) => !focus || id === focus || below.has(id) || above.has(id)
  const p = PAPERS.find((x) => x.id === paper)!
  const askN = (id: string) => p.topics.find((t) => t.card === id)?.n ?? 0
  const routePts = ROUTE.map((id) => TOWN[id]!)
  const hereI = ROUTE.indexOf(HERE)
  const fc = focus ? card(focus) : null
  const onRoad = (a: string, b: string) => !!focus && (((b === focus || below.has(b)) && (a === focus || below.has(a))) || ((b === focus || above.has(b)) && (a === focus || above.has(a))))
  return (
    <div className="at">
      <header className="at-head">
        <div className="col" style={{ ['--g' as string]: '2px' }}><span className="h2">The map to {GOAL.t}</span><span className="c num">{CARDS.filter((c) => c.p === 'proven').length} of {CARDS.length} towns proven · {GOAL.ready}% there, likely {GOAL.likely[0]}–{GOAL.likely[1]}% by {GOAL.by}</span></div>
        <div className="row" role="radiogroup" aria-label="Layer" style={{ ['--g' as string]: '6px' }}>
          {([['route', 'Your route'], ['courses', 'Courses'], ['exams', 'Exams'], ['goals', 'Other goals']] as [Layer, string][]).map(([k, t]) => <button key={k} role="radio" aria-checked={layer === k} className="chip" data-on={layer === k ? '' : undefined} onClick={() => setLayer(k)}>{t}</button>)}
        </div>
      </header>
      <div className="at-body">
        <div className="at-map" data-layer={layer}>
          <svg viewBox="0 0 1200 780" className="at-svg" aria-hidden>
            {REGION.map((r) => <g key={r.id}><path d={r.d} className="at-region" /><text x={r.lx} y={r.ly} className="at-rl">{r.t}</text></g>)}
            {CARDS.flatMap((c) => c.needs.map((n) => {
              const a = TOWN[n]!; const b = TOWN[c.id]!
              const on = onRoad(n, c.id)
              return <path key={n + c.id} d={`M${a.x} ${a.y} Q ${(a.x + b.x) / 2} ${(a.y + b.y) / 2 - 40} ${b.x} ${b.y}`} className={cx('at-road', on && 'on', !!focus && !on && 'off')} />
            }))}
            {layer === 'route' && <><path d={curveV(routePts.slice(hereI))} className="at-route" /><path d={curveV(routePts.slice(0, hereI + 1))} className="at-route done" /></>}
            {layer === 'goals' && ISLES.flatMap((i) => DEEP.find((x) => x.id === i.id)!.shares.map((sh) => <path key={i.id + sh} d={`M${i.x} ${i.y} L${TOWN[sh]!.x} ${TOWN[sh]!.y}`} className="at-bridge" />))}
            {layer === 'exams' && CARDS.map((c) => (askN(c.id) ? <circle key={c.id} cx={TOWN[c.id]!.x} cy={TOWN[c.id]!.y} r={24 + askN(c.id) * 12} className="at-heat" /> : null))}
            <text x={1090} y={540} textAnchor="middle" className="at-rl">Placements, Aug 2027</text>
          </svg>
          {CARDS.map((c) => {
            const t = TOWN[c.id]!
            const r = ROUTE.indexOf(c.id)
            return (
              <button key={c.id} className={cx('at-town', !lit(c.id) && 'dim', c.id === focus && 'sel', c.id === HERE && 'here')} data-p={c.p} style={{ left: `${(t.x / 1200) * 100}%`, top: `${(t.y / 780) * 100}%` }}
                onMouseEnter={() => setHover(c.id)} onMouseLeave={() => setHover(null)} onClick={() => setSel(c.id === sel ? null : c.id)}>
                <i />
                <b>{c.t}</b>
                <span>{layer === 'route' ? `Stop ${r + 1} · ${PROOF_WORD[c.p]}` : layer === 'courses' ? (c.course ? `${c.course} · Sem ${c.sem}` : 'Outside courses') : layer === 'exams' ? (askN(c.id) ? `in ${askN(c.id)} of ${p.papers} papers` : 'Not asked') : c.radar}</span>
              </button>
            )
          })}
          {layer === 'goals' && ISLES.map((i) => { const d = DEEP.find((x) => x.id === i.id)!; return <button key={i.id} className="at-isle" style={{ left: `${(i.x / 1200) * 100}%`, top: `${(i.y / 780) * 100}%` }} onClick={() => setSheet({ k: 'deep', id: i.id })}><b>{d.t}</b><span>{d.shares.length ? `${d.shares.length} shared town${d.shares.length > 1 ? 's' : ''}` : 'No shared towns'}</span></button> })}
          <button className="at-cupbtn" style={{ left: `${(1090 / 1200) * 100}%`, top: `${(470 / 780) * 100}%` }} onClick={() => setSheet({ k: 'end' })} aria-label="Open the end of the trail"><Cup size={54} /></button>
          {s.added.length > 0 && layer === 'route' && <span className="at-spur">+ {s.added.map((id) => SKIPS.find((x) => x.id === id)!.t).join(', ')} added back · Thu</span>}
        </div>
        <aside className="at-panel">
          {fc ? (
            <section className="col" style={{ ['--g' as string]: '10px' }}>
              <div className="row between"><b className="h3">{fc.t}</b><span className="tag">{PROOF_WORD[fc.p]}</span></div>
              <span className="c">{fc.ev}</span>
              <div className="at-conn">
                <span className="c">Stands on</span><span className="s">{standsOn(fc.id).map((x) => x.t).join(', ') || 'Nothing first'}</span>
                <span className="c">Holds up</span><span className="s">{[...chain(fc.id, 'up')].map((x) => card(x)!.t).join(', ') || 'Nothing yet'}</span>
              </div>
              <button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0 }} onClick={() => setSheet({ k: 'card', id: fc.id })}>Practise or open the card</button>
            </section>
          ) : <span className="c">Hover a town to light its roads.</span>}
          <div className="hair" />
          {layer === 'route' && <><span className="h3">Today’s stop</span><TimeStep compact /><div className="hair" /><span className="h3">This week</span><Budget /><SprintNote /><WeekDays vertical /></>}
          {layer === 'courses' && <><span className="h3">Sem 5 courses</span><Semesters only={['Sem 5']} onCard={(id) => setSel(id)} /><div className="row" style={{ ['--g' as string]: '6px' }}><button className="btn sec sm" onClick={() => setSheet({ k: 'course' })}>Every semester</button><button className="btn sec sm" onClick={() => setSheet({ k: 'runway' })}>CPI runway</button></div></>}
          {layer === 'exams' && <><span className="h3">Rings show how often a paper asked it</span><ExamAsks key={paper} start={paper} /><div className="row" style={{ ['--g' as string]: '6px' }}><span className="c">Rings follow:</span>{PAPERS.map((x) => <button key={x.id} className="chip line" data-on={paper === x.id ? '' : undefined} onClick={() => setPaper(x.id)}>{x.t}</button>)}</div></>}
          {layer === 'goals' && <GoalSignals compact onProbe={() => setSheet({ k: 'probe' })} />}
          <div className="hair" />
          <button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0 }} onClick={() => setSheet({ k: 'history' })}>Older maps: how the plan changed</button>
        </aside>
      </div>
      <Sheets s={sheet} set={setSheet} />
      <Toasts />
    </div>
  )
}

/* ════════════════════════════════════════════════════════════════════════
   3 ─ Deck: one set of cards that re-deals into six arrangements, one per job. The cards fly between places,
   so you see the same Recursion card become a Tuesday session, a stop, a branch member and an exam topic.
   ════════════════════════════════════════════════════════════════════════ */
type Deal = 'week' | 'trail' | 'branches' | 'terms' | 'exam' | 'goals'
const DEALS: { id: Deal; t: string; job: string }[] = [
  { id: 'week', t: 'This week', job: 'When each card gets its time' },
  { id: 'trail', t: 'Trail', job: 'The order you take them in, to the cup' },
  { id: 'branches', t: 'Branches', job: 'What kind of skill each one is' },
  { id: 'terms', t: 'Semesters', job: 'Which course teaches it, and when' },
  { id: 'exam', t: 'Exam', job: 'What the OS mid-sem asks, by count' },
  { id: 'goals', t: 'Goals', job: 'Which goals share a card' },
]
const CW = 104
type Label = { t: string; sub?: string; x: number; y: number; act?: SheetKind }
function dealOut(deal: Deal, wk: ReturnType<typeof weekOf>): { pos: Record<string, Pt & { dim?: boolean }>; labels: Label[] } {
  const pos: Record<string, Pt & { dim?: boolean }> = {}
  const labels: Label[] = []
  if (deal === 'week') {
    const placed = new Set<string>()
    wk.forEach((d, i) => {
      labels.push({ t: d.d, sub: `${d.s.reduce((a, x) => a + x.m, 0)} min`, x: i * 124, y: 0 })
      let j = 0
      d.s.forEach((x) => { if (card(x.card) && !placed.has(x.card)) { placed.add(x.card); pos[x.card] = { x: i * 124, y: 60 + j * 156 }; j++ } })
    })
    CARDS.filter((c) => !placed.has(c.id)).forEach((c, i) => { pos[c.id] = { x: i * 116, y: 420, dim: true } })
    labels.push({ t: 'Not this week', x: 0, y: 400 })
  } else if (deal === 'trail') {
    ROUTE.forEach((id, i) => { const row = Math.floor(i / 6); const col = row % 2 ? 5 - (i % 6) : i % 6; pos[id] = { x: col * 140, y: row * 230 + 30 + (col % 2) * 24 } })
    labels.push({ t: 'Start', x: 0, y: 0 }, { t: 'To the cup', x: 0, y: 230, act: { k: 'end' } })
  } else if (deal === 'branches') {
    BRANCHES.forEach((b, i) => { labels.push({ t: b.t, sub: b.why, x: i * 236, y: 0 }); CARDS.filter((c) => c.b === b.id).forEach((c, j) => { pos[c.id] = { x: i * 236 + (j % 2) * 112, y: 70 + Math.floor(j / 2) * 170 } }) })
  } else if (deal === 'terms') {
    ;([5, 6, 7] as const).forEach((sem, i) => {
      const t = TERMS.find((x) => x.n === `Sem ${sem}`)!
      labels.push({ t: t.n, sub: `${t.when}${t.state === 'now' ? ' · now' : ' · provisional'}`, x: 0, y: i * 170 + 40, act: { k: 'course', term: t.n } })
      CARDS.filter((c) => c.sem === sem).forEach((c, j) => { pos[c.id] = { x: 190 + j * 116, y: i * 170 } })
    })
  } else if (deal === 'exam') {
    const os = PAPERS[0]!
    const hit = CARDS.filter((c) => os.topics.some((t) => t.card === c.id))
    hit.forEach((c, i) => { pos[c.id] = { x: i * 130, y: 50 } })
    labels.push({ t: 'Asked in the OS mid-sem', sub: 'Counted from 4 past papers', x: 0, y: 0, act: { k: 'exam', paper: 'os' } })
    CARDS.filter((c) => !hit.includes(c)).forEach((c, i) => { pos[c.id] = { x: (i % 7) * 116, y: 260 + Math.floor(i / 7) * 160, dim: true } })
    labels.push({ t: 'Not on this paper', x: 0, y: 230 })
  } else {
    const groups: [string, (c: PCard) => boolean, number][] = [
      ['Backend only', (c) => c.goals.length === 1, 0],
      ['Shared with Product', (c) => c.goals.includes('pm'), 360],
      ['Shared with AI', (c) => c.goals.includes('ai') && !c.goals.includes('pm'), 600],
    ]
    groups.forEach(([t, f, x]) => {
      labels.push({ t, x, y: 0, act: { k: 'goals' } })
      CARDS.filter((c) => f(c) && !pos[c.id]).forEach((c, j) => { pos[c.id] = { x: x + (j % (x === 0 ? 3 : 2)) * 112, y: 50 + Math.floor(j / (x === 0 ? 3 : 2)) * 160 } })
    })
  }
  return { pos, labels }
}
function Deck() {
  const [deal, setDeal] = useState<Deal>('week')
  const [sheet, setSheet] = useState<SheetKind>(null)
  const s = usePlan()
  const wk = weekOf(s)
  const { pos, labels } = dealOut(deal, wk)
  const last = versionsOf(s).at(-1)!
  const changed = new Set((last.diff?.week ?? []).map((w) => CARDS.find((c) => w.t.startsWith(c.t))?.id).filter(Boolean) as string[])
  const d = DEALS.find((x) => x.id === deal)!
  const ask = (id: string) => PAPERS[0]!.topics.find((t) => t.card === id)
  return (
    <div className="dk">
      <header className="dk-head">
        <div className="dk-deals" role="tablist">
          {DEALS.map((x) => <button key={x.id} role="tab" aria-selected={deal === x.id} data-on={deal === x.id ? '' : undefined} onClick={() => setDeal(x.id)}>{x.t}</button>)}
        </div>
        <span className="s soft">{d.job}</span>
      </header>
      <div className="dk-body">
        <div className="dk-table">
          {labels.map((l) => (
            <div key={deal + l.t} className="dk-label" style={{ left: l.x, top: l.y }}>
              {l.act ? <button className="h3 dk-link" onClick={() => setSheet(l.act!)}>{l.t} →</button> : <b className="h3">{l.t}</b>}
              {l.sub && <span className="c">{l.sub}</span>}
            </div>
          ))}
          {CARDS.map((c) => {
            const p = pos[c.id]
            return (
              <div key={c.id} className="dk-slot" style={{ transform: `translate(${p?.x ?? 0}px, ${(p?.y ?? 0) + 40}px)`, opacity: p ? (p.dim ? 0.38 : 1) : 0 }}>
                <CardObj c={c} w={CW} here={c.id === HERE} radar={deal === 'branches'} onClick={() => setSheet({ k: 'card', id: c.id })} badge={deal === 'exam' && ask(c.id) ? `${ask(c.id)!.n} of 4` : changed.has(c.id) ? `v${last.v}` : undefined} />
              </div>
            )
          })}
          {deal === 'trail' && <button className="dk-cup" style={{ left: 5 * 140 - 10, top: 230 + 210 }} onClick={() => setSheet({ k: 'end' })} aria-label="The cup"><Cup size={80} /></button>}
        </div>
        <aside className="dk-side">
          <div className="row" style={{ ['--g' as string]: '10px' }}><Plux size={36} /><div className="col" style={{ ['--g' as string]: '0' }}><b className="s">{GOAL.t}</b><span className="c num">{GOAL.ready}% · likely {GOAL.likely[0]}–{GOAL.likely[1]}%</span></div></div>
          {deal === 'week' && <><TimeStep compact /><Budget /><SprintNote /></>}
          {deal === 'trail' && <><LeftOut onSee={(v) => setSheet({ k: 'history', v })} /><button className="btn sec sm" style={{ alignSelf: 'flex-start' }} onClick={() => setSheet({ k: 'end' })}>The cup, the letter, the peek</button></>}
          {deal === 'branches' && <><ProofKey /><span className="c">Each card wears its radar tag: where AI speeds you up, where judgement matters, and what you need to check AI.</span></>}
          {deal === 'terms' && <><Runway bare /><button className="btn sec sm" style={{ alignSelf: 'flex-start' }} onClick={() => setSheet({ k: 'course' })}>Every semester, course by course</button></>}
          {deal === 'exam' && <ExamAsks />}
          {deal === 'goals' && <><GoalSignals compact onProbe={() => setSheet({ k: 'probe' })} /><button className="btn sec sm" style={{ alignSelf: 'flex-start' }} onClick={() => setSheet({ k: 'deep' })}>Other goals, mapped</button></>}
          <div className="hair" />
          <div className="col" style={{ ['--g' as string]: '6px' }}>
            <span className="c">Last change, v{last.v}: {last.why}</span>
            <button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0 }} onClick={() => setSheet({ k: 'history', v: last.v })}>See what moved</button>
          </div>
          <JourneyTabs />
        </aside>
      </div>
      <Sheets s={sheet} set={setSheet} />
      <Toasts />
    </div>
  )
}

/* ════════════════════════════════════════════════════════════════════════
   4 ─ Term board: the semester as lanes (courses) across weeks, the version scrubber on top so any change can be
   read in place, and a step out to the whole degree with the runway under it.
   ════════════════════════════════════════════════════════════════════════ */
const WEEKS = ['3 Aug', '17 Aug', '31 Aug', '14 Sep', '28 Sep', '12 Oct', '26 Oct', '9 Nov', '23 Nov', '7 Dec', '21 Dec']
const NOW_W = 8.6
const BLOCKS: { lane: string; card: string; a: number; b: number }[] = [
  { lane: 'CS201', card: 'arrays', a: 0, b: 2 }, { lane: 'CS301', card: 'recursion', a: 2, b: 9.4 }, { lane: 'CS301', card: 'bst', a: 7, b: 10.4 },
  { lane: 'CS310', card: 'sched', a: 4, b: 10 }, { lane: 'CS315', card: 'sql', a: 9, b: 11 }, { lane: 'out', card: 'git', a: 0, b: 3 },
]
function TermBoard() {
  const s = usePlan()
  const all = versionsOf(s)
  const [v, setV] = useState(all.at(-1)!.v)
  const [zoom, setZoom] = useState<'term' | 'degree'>('term')
  const [sheet, setSheet] = useState<SheetKind>(null)
  const [week, setWeek] = useState(false)
  const cur = all.find((x) => x.v === v) ?? all.at(-1)!
  const lanes = [...TERMS.find((t) => t.state === 'now')!.courses.map((c) => ({ id: c.code, t: c.t })), { id: 'CS201', t: 'Programming and data (done, kept fresh)' }, { id: 'out', t: 'Outside your courses' }]
  const W = 84
  const LH = 66
  const moved = new Set((cur.diff?.week ?? []).map((w) => CARDS.find((c) => w.t.startsWith(c.t))?.id))
  return (
    <div className="tm">
      <header className="tm-head">
        <div className="col" style={{ ['--g' as string]: '8px' }}>
          <div className="row" style={{ ['--g' as string]: '6px' }}>{(['term', 'degree'] as const).map((z) => <button key={z} className="chip" data-on={zoom === z ? '' : undefined} onClick={() => setZoom(z)}>{z === 'term' ? 'This term' : 'The degree'}</button>)}</div>
          <span className="h1">{zoom === 'term' ? 'Sem 5, week by week' : 'Six semesters to the cup'}</span>
        </div>
        <div className="tm-scrub" aria-label="Plan versions">
          <ol>{all.map((x) => <li key={x.v}><button data-on={x.v === v ? '' : undefined} onClick={() => setV(x.v)} title={x.why}><i /><b>v{x.v}</b><span className="c">{x.when}</span></button></li>)}</ol>
        </div>
      </header>
      <div className="tm-diff">
        <span className="s"><b>v{cur.v}</b> · {cur.why}{cur.said ? `. You said ${cur.said}` : ''}</span>
        {cur.diff ? <DiffView d={cur.diff} compact /> : <span className="c">The first plan: 8 hours a week.</span>}
      </div>
      {zoom === 'term' ? (
        <div className="tm-grid" style={{ height: 30 + lanes.length * LH + 20 }}>
          <div className="tm-weeks">{WEEKS.map((w, i) => <span key={w} className="c num" style={{ left: 240 + i * W }}>{w}</span>)}</div>
          {lanes.map((l, li) => (
            <div key={l.id} className="tm-lane" style={{ top: 30 + li * LH, height: LH - 6 }}>
              <button className="tm-lane-t" onClick={() => l.id !== 'out' && setSheet({ k: 'course', term: l.id === 'CS201' ? 'Sem 3' : 'Sem 5' })}><span className="c num">{l.id === 'out' ? '' : l.id}</span><b className="s">{l.t}</b></button>
            </div>
          ))}
          <span className="tm-sprint" style={{ left: 240 + NOW_W * W, width: (10.1 - NOW_W) * W, top: 30, height: lanes.length * LH - 6 }}><span className="c">Mid-sem sprint</span></span>
          {BLOCKS.map((b) => {
            const li = lanes.findIndex((l) => l.id === b.lane)
            const c = card(b.card)!
            return (
              <button key={b.card} className={cx('tm-block', moved.has(b.card) && 'moved')} data-p={c.p} style={{ left: 240 + b.a * W, width: (b.b - b.a) * W - 6, top: 30 + li * LH + 8 }} onClick={() => setSheet({ k: 'card', id: b.card })}>
                <b>{c.t}</b><span>{PROOF_WORD[c.p]}{c.id === HERE ? ' · you are here' : ''}{moved.has(b.card) ? ` · moved in v${cur.v}` : ''}</span>
              </button>
            )
          })}
          {s.added.map((id, i) => <span key={id} className="tm-block added" style={{ left: 240 + NOW_W * W + 8, width: 170, top: 30 + 5 * LH + 8 + i * 28 }}><b>+ {SKIPS.find((x) => x.id === id)!.t}, Thu</b></span>)}
          {EXAMS.map((e, i) => <button key={e.t} className="tm-exam" style={{ left: 240 + (9 + i * 0.7) * W, top: 4, height: lanes.length * LH + 30 }} onClick={() => setSheet({ k: 'exam', paper: e.paper ?? undefined })}><span>{e.t}</span></button>)}
          <div className="tm-now" style={{ left: 240 + NOW_W * W, top: 22, height: lanes.length * LH + 14 }}>
            <button className="tm-now-flag" onClick={() => setWeek(!week)} aria-expanded={week}>Now · {week ? 'hide this week' : 'open this week'}</button>
          </div>
          {week && (
            <div className="tm-weekpop">
              <div className="row between"><b className="h3">This week</b><Budget /></div>
              <SprintNote />
              <WeekDays />
              <div className="hair" />
              <TimeStep compact />
            </div>
          )}
        </div>
      ) : (
        <div className="tm-deg">
          {TERMS.map((t) => (
            <button key={t.n} className="tm-term" data-state={t.state} onClick={() => setSheet({ k: 'course', term: t.n })}>
              <span className="row between"><b className="h3">{t.n}</b>{t.state === 'now' && <span className="tag">Now</span>}</span>
              <span className="c">{t.when}</span>
              {t.courses.map((c) => <span key={c.code} className="tm-course"><span className="num c">{c.code}</span><span className="s">{c.t}</span>{c.kind !== 'Compulsory' && <span className="c">{c.kind}</span>}</span>)}
              <span className="c num">{t.spi ? `SPI ${t.spi}` : 'Ahead'}</span>
            </button>
          ))}
          <button className="tm-cupcol" onClick={() => setSheet({ k: 'end' })}><Cup size={80} /><b className="s">{GOAL.t}</b><span className="c num">{GOAL.ready}% · likely {GOAL.likely[0]}–{GOAL.likely[1]}%</span><span className="c">The letter, left out, the peek</span></button>
          <div className="tm-run"><span className="h3">CPI runway</span><Runway bare /></div>
        </div>
      )}
      <footer className="tm-goals">
        <span className="h3">Goals in this plan</span>
        {GOALS.slice(0, 3).map((g) => (
          <button key={g.id} className="tm-goal" onClick={() => setSheet({ k: 'goals' })}>
            <b className="s">{g.t}</b>
            <span className="c">Interest <span className="pp-steps sm">{[1, 2, 3].map((n) => <i key={n} data-on={n <= INTEREST_STEP[g.interest] ? '' : undefined} />)}</span></span>
            <span className="c num">Evidence {g.proven}/{g.of}</span>
          </button>
        ))}
        <button className="btn sec sm" onClick={() => setSheet({ k: 'probe' })}>Probe Product</button>
        <button className="btn txt" onClick={() => setSheet({ k: 'deep' })}>Other goals, mapped</button>
        <span className="grow" />
        <JourneyTabs />
      </footer>
      <Sheets s={sheet} set={setSheet} />
      <Toasts />
    </div>
  )
}

/* ════════════════════════════════════════════════════════════════════════
   5 ─ Questions: the plan answers what the student actually asks. Each answer leads with one sentence and one
   object, and the rest opens underneath. Plux speaks up only when something waits on the student.
   ════════════════════════════════════════════════════════════════════════ */
const QS = [
  { id: 'now', q: 'What should I do now?' },
  { id: 'week', q: 'What’s my week?' },
  { id: 'end', q: 'Where does this end?' },
  { id: 'cards', q: 'Which cards are shaky?' },
  { id: 'sem', q: 'What’s in my semesters?' },
  { id: 'cpi', q: 'Will my CPI get there?' },
  { id: 'exam', q: 'What’s on the mid-sem?' },
  { id: 'goal', q: 'Is this the right goal?' },
  { id: 'changed', q: 'What changed?' },
] as const
type QId = (typeof QS)[number]['id']
function Questions() {
  const [q, setQ] = useState<QId>('now')
  const [more, setMore] = useState(false)
  const [sheet, setSheet] = useState<SheetKind>(null)
  const [focusV, setFocusV] = useState<number | undefined>()
  const s = usePlan()
  const pick = (id: QId) => { setQ(id); setMore(false) }
  const probeLeft = PROBE.skills.filter((k) => !(s.probe[k.id]?.pred != null && s.probe[k.id]!.answers.every((a) => a != null))).length
  const ANS: Record<QId, { lead: ReactNode; obj: ReactNode; deeper?: ReactNode; moreWord?: string }> = {
    now: { lead: <>Keep Recursion before it slips further. Search trees and Graphs both stand on it.</>, obj: <div className="row" style={{ ['--g' as string]: '32px', alignItems: 'flex-start' }}><CardObj c={card(HERE)!} w={150} here onClick={() => setSheet({ k: 'card', id: HERE })} /><TimeStep /></div>, deeper: <CardDetail id={HERE} />, moreWord: 'What it stands on and holds up' },
    week: { lead: <>{(weekMinutes(s) / 60).toFixed(1)} hours across 6 days, with the OS sprint on 4 of them.</>, obj: <div className="col" style={{ ['--g' as string]: '14px' }}><Budget /><WeekDays /></div>, deeper: <SprintNote />, moreWord: 'Why the sprint' },
    end: { lead: <>At a cup that’s {GOAL.ready}% full: {GOAL.t} by {GOAL.by}, likely {GOAL.likely[0]}–{GOAL.likely[1]}% ready by then.</>, obj: <QTrail onCard={(id) => setSheet({ k: 'card', id })} />, deeper: <div className="qa-end"><div className="col" style={{ ['--g' as string]: '14px' }}><Facts /><Letter /></div><LeftOut onSee={(v) => { setFocusV(v); pick('changed') }} /><Peek /></div>, moreWord: 'The letter, what’s left out, and past the cup' },
    cards: { lead: <>One is shaky, two are in progress, two are proven, and seven haven’t started.</>, obj: <div className="row wrap" style={{ ['--g' as string]: '12px' }}>{CARDS.filter((c) => c.p !== 'new').map((c) => <CardObj key={c.id} c={c} w={118} radar here={c.id === HERE} onClick={() => setSheet({ k: 'card', id: c.id })} />)}</div>, deeper: <AllCards onCard={(id) => setSheet({ k: 'card', id })} />, moreWord: 'Every card, by branch' },
    sem: { lead: <>Sem 5 has three courses and an open elective slot. Sems 6 to 8 are provisional.</>, obj: <Semesters only={['Sem 5']} onCard={(id) => setSheet({ k: 'card', id })} />, deeper: <Semesters only={['Sem 3', 'Sem 4', 'Sem 6', 'Sem 7', 'Sem 8']} onCard={(id) => setSheet({ k: 'card', id })} />, moreWord: 'The other semesters' },
    cpi: { lead: <>Change the numbers. The runway is worked out by code, the same in every term.</>, obj: <Runway bare /> },
    exam: { lead: <>CPU scheduling was asked in all 4 past OS mid-sems. You’re in progress on it.</>, obj: <ExamAsks /> },
    goal: { lead: <>You lead with Software engineer, and your evidence agrees. Product is where your interest runs ahead.</>, obj: <GoalSignals onProbe={() => setMore(true)} />, deeper: <div className="col" style={{ ['--g' as string]: '28px' }}><div className="card sunk col" style={{ ['--g' as string]: '12px' }}><span className="h3">Probe sprint: Product or founder</span><Probe /></div><div className="col" style={{ ['--g' as string]: '10px' }}><span className="h3">Other goals, mapped</span><DeepMaps /></div></div>, moreWord: 'Run the probe, and see other goals' },
    changed: { lead: <>{versionsOf(s).length} versions since August. The latest: {versionsOf(s).at(-1)!.why.replace(/^You /, 'you ')}.</>, obj: <Versions key={focusV} focus={focusV} /> },
  }
  const a = ANS[q]
  return (
    <div className="qa">
      <aside className="qa-side">
        <div className="col" style={{ ['--g' as string]: '6px' }}><JourneyTabs /><span className="c num">{GOAL.t} · {GOAL.ready}% ready · {GOAL.by}</span></div>
        <ol>{QS.map((x) => <li key={x.id}><button data-on={q === x.id ? '' : undefined} onClick={() => pick(x.id)}>{x.q}</button></li>)}</ol>
        {probeLeft > 0 && probeLeft < 3 && (
          <button className="qa-nudge" onClick={() => { pick('goal'); setMore(true) }}><Plux size={22} /><span className="c">Your Product probe has {probeLeft} check{probeLeft > 1 ? 's' : ''} left.</span></button>
        )}
      </aside>
      <section key={q} className="qa-ans">
        <p className="d2 qa-lead">{a.lead}</p>
        <div className="qa-obj">{a.obj}</div>
        {a.deeper && (
          <>
            <button className="btn txt" style={{ alignSelf: 'flex-start', paddingLeft: 0 }} aria-expanded={more} onClick={() => setMore(!more)}>{more ? 'Less' : a.moreWord ?? 'More'}</button>
            {more && <div className="qa-more">{a.deeper}</div>}
          </>
        )}
      </section>
      <Sheets s={sheet} set={setSheet} />
      <Toasts />
    </div>
  )
}
function QTrail({ onCard }: { onCard: (id: string) => void }) {
  const pts: Pt[] = ROUTE.map((_, i) => ({ x: 30 + i * 64, y: 60 + Math.sin(i * 0.9) * 30 }))
  const hereI = ROUTE.indexOf(HERE)
  const cupX = 30 + 12 * 64
  return (
    <div className="qa-trail">
      <svg width={cupX + 60} height={130} aria-hidden><TrailLine pts={[...pts, { x: cupX, y: 60 }]} here={hereI} far={7} h /></svg>
      {ROUTE.map((id, i) => { const c = card(id)!; return <button key={id} className="qa-stop" data-p={c.p} data-here={id === HERE ? '' : undefined} style={{ left: pts[i]!.x - 9, top: pts[i]!.y - 9 }} title={`${c.t}: ${PROOF_WORD[c.p]}`} onClick={() => onCard(id)} aria-label={c.t} /> })}
      <span className="qa-cup" style={{ left: cupX - 26, top: 14 }}><Cup size={52} /></span>
      <span className="c qa-here" style={{ left: pts[hereI]!.x - 30, top: pts[hereI]!.y + 16 }}>You are here</span>
    </div>
  )
}

export const plan: Screen = {
  id: 'plan',
  label: 'Plan',
  tab: 'Plan',
  variants: [
    { name: 'Trail', axis: 'one winding trail at four snapped distances; goals, exams and history branch off it', render: () => <Trail /> },
    { name: 'Atlas', axis: 'cards as towns, prerequisites as roads; pick a town to light what it stands on and holds up', render: () => <Atlas /> },
    { name: 'Deck', axis: 'one set of cards re-dealt into six arrangements, each for a different job', render: () => <Deck /> },
    { name: 'Term board', axis: 'courses as lanes across weeks, a version scrubber on top, step out to the degree', render: () => <TermBoard /> },
    { name: 'Questions', axis: 'the student’s own questions; one answer object at a time, more on request', render: () => <Questions /> },
  ],
}
