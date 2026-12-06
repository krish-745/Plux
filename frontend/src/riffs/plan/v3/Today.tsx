/**
 * Today, the nearest distance (the wires' Trail, Today): the trail runs down the page through the cards around you.
 * What's behind you sits small and quiet, the card you're on is large, the ones ahead get fainter until they're dots.
 * The line is walked (solid) up to where you stand and drawn in when you arrive. Each card's note sits right beside it.
 * At the right, held while you scroll: tonight. The step comes first. Above it, one short strip of the evening shows
 * now, your free slot, and the step filling it, so picking 5, 10 or 30 minutes shows whether it fits.
 */
import { useEffect, useRef, useState, type CSSProperties, type ReactNode, type RefObject } from 'react'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import Icon from '@/base/Icon'
import { useTrack } from '@/base/store'
import { toast } from '@/base/glass'
import { goPlace } from '@/base/placeNav'
import { cx } from '@/base/cx'
import SaveToNotebook from '@/base/SaveToNotebook'
import { NOW, PROOF_WORD, SHARED, SKIPS, STEP, stop, TIMES } from './data'
import { act, plan, sampleOnly, SAMPLE_WHY } from './state'
import { reloadStep } from './api'

/** The Board, on a card's lesson (#board/<card>), as Today's Start opens it. */
const board = (card?: string) => void goPlace(`/mvp#board${card ? `/${encodeURIComponent(card)}` : ''}`)
import { curveV, faceH, Head, LiveCard, TrailCard, useWidth, type Pt } from './parts'
import { liveCardTrail, type LiveCardData, type RawOutside, type RawTopic } from './live'
import PlanList from './List'
import Added from './Added'
import './today.css'

/* ── the trail down the page: a winding path of cards, the facts drawn on them, a word or two beside each ── */
const IDS = ['arrays', 'git', 'recursion', 'bst', 'graphs', 'sched'] as const
const HERE_I = 2
const FAR_I = 5
/** behind you small, where you are large, ahead stepping down */
const W = [124, 124, 224, 172, 148, 124]
/** air between one card and the next */
const GAP = [28, 40, 48, 44, 40]
/** the path swings across the column: each card's centre as a share of the trail's width */
const SWING = [0.4, 0.62, 0.38, 0.64, 0.42, 0.6]
const MIN_X = 12

function layout(w: number) {
  const pts: Pt[] = []
  let y = faceH(W[0]!) / 2 + 8
  IDS.forEach((_, i) => {
    if (i > 0) y += faceH(W[i - 1]!) / 2 + GAP[i - 1]! + faceH(W[i]!) / 2
    pts.push({ x: Math.max(MIN_X + W[i]! / 2, w * SWING[i]!), y })
  })
  return { pts, h: y + faceH(W[IDS.length - 1]!) / 2 + 16 }
}

/** evidence as a count you read, not a control: n dots of m, then the words */
export const Tally = ({ n, of, children }: { n: number; of: number; children?: ReactNode }) => (
  <span className="pl-tally" role="img" aria-label={typeof children === 'string' ? children : `${n} of ${of}`}>
    <span className="pl-tally-dots" aria-hidden="true">{Array.from({ length: of }, (_, i) => <i key={i} className={cx(i < n && 'on')} />)}</span>
    {children}
  </span>
)

/** the word beside a card: its proof, said the way the trail says it */
const WORD: Partial<Record<string, string>> = { you_said_so: 'You said so' }

type Note = { tip: string; line?: ReactNode; acts?: ReactNode }
function notes(): Record<(typeof IDS)[number], Note> {
  const added = plan.added.map((id) => SKIPS.find((s) => s.id === id)).filter((s) => !!s)
  return {
    arrays: { tip: 'Your head start, shown on day one',
      acts: <button type="button" disabled={sampleOnly()} title={sampleOnly() ? SAMPLE_WHY : undefined} className="pl-link" onClick={() => toast('Arrays is back on the trail', { description: 'A 5-minute review on Sunday' })}>Put it back</button> },
    git: { tip: 'No check exists for it yet, so it counts as told' },
    recursion: { tip: `Counts for ${SHARED.places[0]} and your ${SHARED.places[1]} goal`,
      line: <Tally n={2} of={4}>2 of 4 checks since August</Tally>,
      acts: <button type="button" disabled={sampleOnly()} title={sampleOnly() ? SAMPLE_WHY : undefined} className="pill small" onClick={() => toast('A 3-question check on Recursion', { description: '2 min' })}>Check it · 2 min</button> },
    bst: { tip: 'One walk-through left, then a 2-minute check',
      line: <Tally n={4} of={4}>In 4 of 4 past quizzes</Tally> },
    graphs: { tip: 'Starts once Search trees is proven', line: <span className="pl-tnote-k">Tue 8 Dec</span>,
      acts: added.length > 0 ? <span className="pl-added">{added.map((s) => <span key={s.id} className="pl-tag">{s.t} · Thu</span>)}</span> : undefined },
    sched: { tip: 'Further on, for CS 205', line: <span className="pl-tnote-k">CS 205</span> },
  }
}

/**
 * When you arrive, a pen (a dot the width of the line) inks the walked stretch from your first card to the one you're
 * on, easing in and out, and is gone when it lands. With reduced motion the line is simply there.
 */
function usePen(path: RefObject<SVGPathElement | null>, pen: RefObject<SVGCircleElement | null>) {
  /* inked once per mount: a kept place shown again (app/PlaceKeep.tsx) runs its effects again, and the line is
     already drawn */
  const inked = useRef(false)
  useEffect(() => {
    const p = path.current
    const c = pen.current
    if (!p || !c) return
    if (inked.current || matchMedia('(prefers-reduced-motion: reduce)').matches) { p.style.strokeDashoffset = '0'; return }
    inked.current = true
    const DELAY = 280
    const DUR = 900
    const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2)
    const len = p.getTotalLength()
    let raf = 0
    const t0 = performance.now()
    const tick = (now: number) => {
      const t = Math.min(1, Math.max(0, (now - t0 - DELAY) / DUR))
      const e = ease(t)
      const pt = p.getPointAtLength(e * len)
      c.setAttribute('cx', String(pt.x))
      c.setAttribute('cy', String(pt.y))
      c.style.opacity = t > 0 && t < 1 ? '1' : '0'
      p.style.strokeDashoffset = String(1 - e)
      if (t < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => { cancelAnimationFrame(raf); p.style.strokeDashoffset = '0'; c.style.opacity = '0' }
  }, [path, pen])
}

function Trail() {
  useTrack(plan)
  const [ref, w] = useWidth<HTMLDivElement>(700)
  const { pts, h } = layout(w)
  const ns = notes()
  const seg = (a: number, b: number) => curveV(pts.slice(a, b + 1))
  const bst = pts[3]!
  const walked = seg(0, HERE_I)
  const walkedRef = useRef<SVGPathElement>(null)
  const penRef = useRef<SVGCircleElement>(null)
  usePen(walkedRef, penRef)
  return (
    <div ref={ref} className="pl-canvas pl-today-trail" style={{ height: h }}>
      <svg width={w} height={h} aria-hidden="true">
        <g className="pl-line" fill="none" strokeLinecap="round">
          {/* ahead: dashes, one stretch per card, dimmer the further they go; the last is only dots */}
          {IDS.slice(HERE_I, FAR_I - 1).map((_, k) => <path key={k} d={seg(HERE_I + k, HERE_I + k + 1)} className="ahead" style={{ '--pl-k': HERE_I + k, '--pl-d': k } as CSSProperties} />)}
          <path d={seg(FAR_I - 1, FAR_I)} className="far" />
          {/* behind: one solid line, inked in by the pen when you arrive */}
          <path ref={walkedRef} d={walked} className="walked" pathLength={1} />
        </g>
        <circle ref={penRef} r="5" className="pl-pen" />
      </svg>
      {/* Monday's quiz, planted on the path where Search trees is */}
      <button type="button" className="pl-pin" style={{ left: bst.x - W[3]! / 2 - 14, top: bst.y - faceH(W[3]!) / 2 - 6 } as CSSProperties} onClick={() => act.open({ k: 'exams', paper: 'ds' })} aria-label="CS 201 quiz on Monday: what it asks">
        <Icon name="flag" size={14} /><span>Quiz · Mon</span>
      </button>
      {IDS.map((id, i) => {
        const p = pts[i]!
        const cw = W[i]!
        const s = stop(id)!
        const n = ns[id]
        const here = i === HERE_I
        const top = p.y - faceH(cw) / 2
        return (
          <div key={id} data-k={i} className={cx('pl-at', i < HERE_I && 'past', here && 'here', i > HERE_I && 'ahead', i === FAR_I && 'far')} style={{ '--pl-i': i } as CSSProperties}>
            <TrailCard id={id} w={cw} here={here} label={false} className="pl-node" style={{ left: p.x - cw / 2, top }} />
            {s.state === 'proven' && <span className="pl-mark ok" style={{ left: p.x + cw / 2 - 10, top: top - 8 }} aria-hidden="true"><Icon name="check" size={12} /></span>}
            {here && <span className="pl-mark fade" style={{ left: p.x + cw / 2 - 26, top: top - 10 }} data-tip="Fades in 2 days without a check"><Icon name="clock" size={12} />2d</span>}
            {/* the trail runs down the middle; a card right of centre says its note on its left, so the page sits balanced */}
            <div className={cx('pl-tnote', here && 'here', p.x > w / 2 && 'left')}
              style={p.x > w / 2 ? { right: w - (p.x - cw / 2 - (here ? 28 : 20)), top: p.y } : { left: p.x + cw / 2 + (here ? 28 : 20), top: p.y }}>
              <span className="pl-tnote-name" data-tip={n.tip}><b>{s.t}</b><span className={cx('pl-proof', s.state)}>{WORD[s.state] ?? PROOF_WORD[s.state]}</span></span>
              {n.line}
              {n.acts && <div className="pl-tnote-acts">{n.acts}</div>}
            </div>
          </div>
        )
      })}
    </div>
  )
}

/** The word beside a live card: its proof, and where a proven one's proof came from. */
function liveWord(c: LiveCardData) {
  return WORD[c.state] ?? PROOF_WORD[c.state]
}
/** The line under it, from the student's own record: what they said against what a check showed, the checks so far, or when it is planned. */
function liveLine(c: LiveCardData, here: boolean): ReactNode {
  if (c.state === 'you_said_so' && c.evidence) return <span className="pl-tnote-k">{/diagnostic/i.test(c.evidence) ? c.evidence : `${c.evidence}. No check yet.`}</span>
  if (c.state === 'proven' && c.evidence) return <span className="pl-tnote-k">{c.evidence}</span>
  const topic = c.topic && c.topic !== c.t ? <span className="pl-tnote-k pl-tnote-topic">{c.topic}</span> : null
  if (here && c.checks) return <>{topic}<Tally n={Math.min(c.checks[0], c.checks[1])} of={c.checks[1]}>{`${c.checks[0]} of ${c.checks[1]} checks`}</Tally></>
  const bits = [c.when, c.minutes ? `${c.minutes} min` : ''].filter(Boolean)
  return <>{topic}{bits.length ? <span className="pl-tnote-k">{bits.join(' · ')}</span> : null}</>
}

/** The student's own trail: this week's blocks in plan order, each card in its topic's proof state. Done ones sit behind you, the first open one is large. */
export function LiveTrail() {
  useTrack(plan)
  const [ref, w] = useWidth<HTMLDivElement>(700)
  const lv = plan.live!
  const { cards, here } = liveCardTrail(lv.week.blocks, lv.model.topics as RawTopic[] | undefined, lv.days, lv.today.step, lv.week.outside as RawOutside[])
  const n = cards.length
  const far = n - 1
  const widths = cards.map((_, i) => (i < here ? 124 : i === here ? 224 : Math.max(124, 192 - (i - here) * 24)))
  const pts: Pt[] = []
  let y = faceH(widths[0] ?? 124) / 2 + 8
  cards.forEach((_, i) => {
    if (i > 0) y += faceH(widths[i - 1]!) / 2 + 44 + faceH(widths[i]!) / 2
    pts.push({ x: Math.max(MIN_X + widths[i]! / 2, w * SWING[i % SWING.length]!), y })
  })
  const h = n ? y + faceH(widths[n - 1]!) / 2 + 16 : 0
  const seg = (a: number, b: number) => curveV(pts.slice(a, b + 1))
  const walkedRef = useRef<SVGPathElement>(null)
  const penRef = useRef<SVGCircleElement>(null)
  usePen(walkedRef, penRef)
  if (!n) return null
  return (
    <div ref={ref} className="pl-canvas pl-today-trail" style={{ height: h }}>
      <svg width={w} height={h} aria-hidden="true">
        <g className="pl-line" fill="none" strokeLinecap="round">
          {cards.slice(here, far - 1).map((_, k) => <path key={k} d={seg(here + k, here + k + 1)} className="ahead" style={{ '--pl-k': here + k, '--pl-d': k } as CSSProperties} />)}
          {far > here && <path d={seg(far - 1, far)} className="far" />}
          {here > 0 && <path ref={walkedRef} d={seg(0, here)} className="walked" pathLength={1} />}
        </g>
        <circle ref={penRef} r="5" className="pl-pen" />
      </svg>
      {cards.map((c, i) => {
        const p = pts[i]!
        const cw = widths[i]!
        const top = p.y - faceH(cw) / 2
        const isHere = i === here
        return (
          <div key={`${c.id}-${i}`} data-k={i} className={cx('pl-at', i < here && 'past', isHere && 'here', i > here && 'ahead', i === far && i > here && 'far')} style={{ '--pl-i': i } as CSSProperties}>
            <LiveCard c={c} w={cw} here={isHere} label={false} className="pl-node" style={{ left: p.x - cw / 2, top }} />
            {c.state === 'proven' && <span className="pl-mark ok" style={{ left: p.x + cw / 2 - 10, top: top - 8 }} aria-hidden="true"><Icon name="check" size={12} /></span>}
            {/* a card right of centre says its note on its left, so the page sits balanced */}
            <div className={cx('pl-tnote', isHere && 'here', p.x > w / 2 && 'left')}
              style={p.x > w / 2 ? { right: w - (p.x - cw / 2 - (isHere ? 28 : 20)), top: p.y } : { left: p.x + cw / 2 + (isHere ? 28 : 20), top: p.y }}>
              <span className="pl-tnote-name" data-tip={c.evidence}><b>{c.t}</b><span className={cx('pl-proof', c.state)}>{liveWord(c)}</span></span>
              {liveLine(c, isHere)}
              {isHere && c.topicId && <div className="pl-tnote-acts"><button type="button" className="pill small" onClick={() => board(c.topicId)}>{c.state === 'proven' ? 'Keep it fresh' : 'Check it'}{c.minutes ? ` · ${c.minutes} min` : ''}</button></div>}
            </div>
          </div>
        )
      })}
    </div>
  )
}

/* ── tonight: the step first, the evening as one short strip above it ── */
/** the strip runs 7 pm to 10 pm */
const FROM = 19 * 60
const TO = 22 * 60
const NOW_MIN = 19 * 60 + 40
const FREE = { at: 20 * 60 + 30, mins: NOW.freeMin }
const pct = (min: number) => `${((min - FROM) / (TO - FROM)) * 100}%`
const span = (mins: number) => `${(mins / (TO - FROM)) * 100}%`

function Evening({ mins }: { mins: number }) {
  const over = Math.max(0, mins - FREE.mins)
  const fit = mins - over
  return (
    <div className="pl-eve" role="img" aria-label={`Now 7:40 pm. Free from ${NOW.freeAt} for ${FREE.mins} minutes. The step takes ${mins}${over ? `, ${over} past it` : ''}.`}>
      <div className="pl-eve-track">
        <span className="pl-eve-past" style={{ width: pct(NOW_MIN) }} />
        <span className="pl-eve-free" style={{ left: pct(FREE.at), width: span(FREE.mins) }} />
        <span className="pl-eve-step" style={{ left: pct(FREE.at), width: span(fit) }} />
        <span className="pl-eve-spill" style={{ left: pct(FREE.at + FREE.mins), width: span(over) }} />
        <span className="pl-eve-now" style={{ left: pct(NOW_MIN) }}><b>Now</b></span>
      </div>
      <div className="pl-eve-ticks" aria-hidden="true">
        {[19, 20, 21, 22].map((h) => <span key={h} style={{ left: pct(h * 60) }}>{h - 12} pm</span>)}
      </div>
    </div>
  )
}

/**
 * Tonight, built like a gauge (the disk-scanner card in our refs): the one number first (minutes free), the evening as
 * one bar, then the step and its fit, then minutes and Start. Every row keeps its height whichever minutes you pick,
 * so nothing below it moves.
 */
function Tonight() {
  useTrack(plan)
  const lv = plan.live?.today.live ? plan.live.today : null
  if (lv) return <LiveTonight step={lv.step} />
  const st = STEP[plan.mins]
  const over = plan.mins - FREE.mins
  return (
    <aside className="pl-tonight" aria-label="Tonight">
      <header className="pl-tonight-h">
        <span className="pl-tonight-n"><b>{FREE.mins} min</b> free tonight</span>
        <span className="pl-tonight-at">from {NOW.freeAt}</span>
      </header>
      <Evening mins={plan.mins} />
      <div className="pl-step">
        <span className="pl-step-card" data-tip={st.source}><TrailCard key={st.card} id={st.card} w={44} label={false} /></span>
        <span className="pl-step-t">
          <h3 key={plan.mins} className="pl-swap">{st.t}</h3>
          <span className={cx('pl-fit', over > 0 && 'over')} aria-live="polite">{over > 0 ? <><Icon name="clock" size={13} />{over} min past your free time</> : <><Icon name="check" size={13} />Fits, {FREE.mins - plan.mins} min to spare</>}</span>
        </span>
      </div>
      <div className="pl-step-acts">
        <SegmentedControl className="ui-seg pl-mins" aria-label="Minutes" value={String(plan.mins)} onValueChange={(v) => v && (plan.mins = Number(v) as 5 | 10 | 30)}>
          <SegmentedControlIndicator className="ui-seg-ind" />
          {TIMES.map((m) => <SegmentedControlItem key={m} value={String(m)} className="ui-seg-item">{m} min</SegmentedControlItem>)}
        </SegmentedControl>
        <button type="button" className="pill matte accent pl-start" onClick={() => board(st.card)}>Start · {plan.mins} min</button>
      </div>
    </aside>
  )
}

/** "7 pm", "7:06 pm" → minutes after midnight; null when it isn't a time. */
export function clockMin(at?: string): number | null {
  const m = /^(\d{1,2})(?::(\d{2}))?\s*(am|pm)$/i.exec((at ?? '').trim())
  if (!m) return null
  const h = (Number(m[1]) % 12) + (m[3]!.toLowerCase() === 'pm' ? 12 : 0)
  return h * 60 + Number(m[2] ?? 0)
}
const clockWords = (min: number) => `${((Math.floor(min / 60) + 11) % 12) + 1}${min % 60 ? `:${String(min % 60).padStart(2, '0')}` : ''} ${min >= 720 ? 'pm' : 'am'}`

/** Tonight's planned window from /plan/days: when the first session starts, how long the evening's sessions run, and where the step sits. */
export function tonightOf(days: { now?: string; today?: string; days?: { on: string; sessions: { card?: string; m: number; at?: string }[]; free_windows?: { from: string; minutes: number }[] }[] } | undefined, topic?: string) {
  const day = days?.days?.find((d) => d.on === days.today)
  const now = clock24(days?.now)
  /* the student's free window tonight (/plan/days free_windows), else the span of tonight's planned sessions */
  const fw = day?.free_windows?.map((w) => ({ from: clock24(w.from), m: w.minutes })).find((w): w is { from: number; m: number } => w.from != null)
  const timed = (day?.sessions ?? []).map((x) => ({ ...x, start: clockMin(x.at) })).filter((x): x is typeof x & { start: number } => x.start != null)
  if (!fw && !timed.length) return null
  const from = fw ? fw.from : Math.min(...timed.map((x) => x.start))
  const to = fw ? fw.from + fw.m : Math.max(...timed.map((x) => x.start + x.m))
  const stepAt = fw ? from : timed.find((x) => x.card === topic)?.start ?? from
  return { from, to, mins: to - from, stepAt, at: clockWords(from), now, free: !!fw }
}
/** "19:40" → minutes after midnight */
export function clock24(t?: string): number | null {
  const m = /^(\d{1,2}):(\d{2})$/.exec((t ?? '').trim())
  return m ? Number(m[1]) * 60 + Number(m[2]) : null
}

/** The evening as one strip, from the plan: the planned window, and the step filling its slot. No "now": the plan has no clock time. */
function LiveEvening({ win, mins }: { win: NonNullable<ReturnType<typeof tonightOf>>; mins: number }) {
  const lo = Math.floor(Math.min(win.from, win.now ?? win.from) / 60) * 60
  const hi = Math.max(lo + 180, Math.ceil(win.to / 60) * 60)
  const at = (m: number) => `${((m - lo) / (hi - lo)) * 100}%`
  const wide = (m: number) => `${(m / (hi - lo)) * 100}%`
  const hours = Array.from({ length: (hi - lo) / 60 + 1 }, (_, i) => lo + i * 60)
  return (
    <div className="pl-eve" role="img" aria-label={`Planned tonight from ${win.at} for ${win.mins} minutes. The step takes ${mins}.`}>
      <div className="pl-eve-track">
        {win.now != null && <span className="pl-eve-past" style={{ width: at(win.now) }} />}
        <span className="pl-eve-free" style={{ left: at(win.from), width: wide(win.mins) }} />
        <span className="pl-eve-step" style={{ left: at(win.stepAt), width: wide(Math.min(mins, win.to - win.stepAt)) }} />
        <span className="pl-eve-spill" style={{ left: at(win.to), width: wide(Math.max(0, mins - (win.to - win.stepAt))) }} />
        {win.now != null && <span className="pl-eve-now" style={{ left: at(win.now) }}><b>Now</b></span>}
      </div>
      <div className="pl-eve-ticks" aria-hidden="true">
        {hours.map((h) => <span key={h} style={{ left: at(h) }}>{clockWords(h)}</span>)}
      </div>
    </div>
  )
}

/** Tonight from the planner: the step for the minutes picked (the plan's first open block that fits), or nothing when none is open. */
function LiveTonight({ step }: { step: { topic?: string; topic_name?: string; reason_words?: string; why?: string; minutes?: number } | null }) {
  const win = tonightOf(plan.live?.days, step?.topic)
  const card = step?.topic ? (plan.live?.model.topics as RawTopic[] | undefined)?.find((t) => t.topic === step.topic)?.card : undefined
  return (
    <aside className="pl-tonight" aria-label="Tonight">
      <header className="pl-tonight-h">
        <span className="pl-tonight-n">{win ? <><b>{win.mins} min</b> {win.free ? 'free' : 'planned'} tonight</> : step ? <><b>{step.minutes} min</b> for your next step</> : <b>Nothing open today</b>}</span>
        {win && <span className="pl-tonight-at">from {win.at}</span>}
      </header>
      {win && step && <LiveEvening win={win} mins={step.minutes ?? 0} />}
      <div className="pl-step pl-step-live">
        {card && step && <span className="pl-step-card"><LiveCard c={{ id: card, card, t: step.topic_name ?? card, state: 'not_started' }} w={44} label={false} /></span>}
        <span className="pl-step-t">
          <h3 key={step?.topic_name ?? 'none'} className="pl-swap">{step ? step.topic_name : 'Every check on this week’s plan is done, or today is a holiday.'}</h3>
          {win?.free && step?.minutes != null ? <span className={cx('pl-fit', step.minutes > win.mins && 'over')}>{step.minutes > win.mins ? <><Icon name="clock" size={13} />{step.minutes - win.mins} min past your free time</> : <><Icon name="check" size={13} />Fits, {win.mins - step.minutes} min to spare</>}</span>
            : step?.why && <span className="pl-fit">{step.why}</span>}
        </span>
      </div>
      <div className="pl-step-acts">
        <SegmentedControl className="ui-seg pl-mins" aria-label="Minutes" value={String(plan.mins)} onValueChange={(v) => { if (!v) return; plan.mins = Number(v) as 5 | 10 | 30; void reloadStep(Number(v)).catch(() => {}) }}>
          <SegmentedControlIndicator className="ui-seg-ind" />
          {TIMES.map((m) => <SegmentedControlItem key={m} value={String(m)} className="ui-seg-item">{m} min</SegmentedControlItem>)}
        </SegmentedControl>
        {step && <button type="button" className="pill matte accent pl-start" onClick={() => board(step.topic)}>Start · {step.minutes} min</button>}
      </div>
      {step?.topic_name && (step.why || step.reason_words) && <div className="pl-step-acts"><SaveToNotebook item={{ source: `plan-step-${step.topic_name}`, skill: step.topic_name, kind: 'text', author: 'verbatim', text: `${step.topic_name}: ${step.why || step.reason_words}`, from: `Plan · why ${step.topic_name} is next` }} /></div>}
    </aside>
  )
}

/** Trail or list: the student's pick, remembered on this browser; ?view=list|trail opens one directly. */
type View = 'trail' | 'list'
function useView() {
  const [view, setView] = useState<View>(() => {
    const q = typeof location === 'undefined' ? null : new URLSearchParams(location.search).get('view')
    if (q === 'list' || q === 'trail') return q
    try { return localStorage.getItem('funda.plan.today.view') === 'list' ? 'list' : 'trail' } catch { return 'trail' }
  })
  const pick = (v: View) => {
    setView(v)
    try { localStorage.setItem('funda.plan.today.view', v) } catch { /* private window: the pick lasts this visit */ }
  }
  return [view, pick] as const
}

export default function TodayDist() {
  useTrack(plan)
  const [view, setView] = useView()
  // live: where the plan is now is its next open step (the model's first topic is the most proven one, not this); offline the sample shows
  const liveTopic = plan.live?.today.live ? (plan.live.today.step?.topic_name ?? null) : null
  const live = !!plan.live?.live
  const trail = live ? liveCardTrail(plan.live!.week.blocks, plan.live!.model.topics as RawTopic[] | undefined, plan.live!.days, plan.live!.today.step, plan.live!.week.outside as RawOutside[]) : null
  const at = trail?.cards[trail.here]
  const next = trail?.cards[trail.here + 1]
  return (
    <>
      <Head title="Today on your trail" sub={live ? (at ? <>You’re at <b>{at.t}</b>{next ? <>, and {next.t}{next.when === 'Outside your courses' ? ', outside your courses,' : ''} comes next</> : null}.</> : liveTopic ? <>Your next step is <b>{liveTopic}</b>.</> : <>Nothing is open today.</>) : <>You’re at <b>Recursion</b>, and Search trees stands on it.</>} />
      <SegmentedControl className="ui-seg pl-view" aria-label="Show today as" value={view} onValueChange={(v) => v && setView(v as View)}>
        <SegmentedControlIndicator className="ui-seg-ind" />
        <SegmentedControlItem value="trail" className="ui-seg-item">Trail</SegmentedControlItem>
        <SegmentedControlItem value="list" className="ui-seg-item">List</SegmentedControlItem>
      </SegmentedControl>
      <div className="pl-today">
        {/* live: the student's own skill cards (/model `card`), behind you and through this week's plan; offline, the sample
            trail. List: today's sessions with Start (List.tsx). */}
        <div className="pl-today-main">
          {/* the to-dos accepted on Today come first: the week doesn't take them, so they show here (live only) */}
          {live && <Added />}
          {view === 'list' ? <PlanList /> : live ? <LiveTrail /> : <Trail />}
        </div>
        <Tonight />
      </div>
    </>
  )
}
