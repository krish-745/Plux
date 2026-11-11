/**
 * Step player, from Bencho (MIT, bencho.dev/licence), ported from React to Vue and back.
 * Left alone it fills on a clock, as Bencho's does. Given `at` and `fill` the lesson drives it instead,
 * because a lesson waits on the student and a clock would run ahead of them.
 */
import { useEffect, useRef, useState, type ReactNode } from 'react'
import Icon from './Icon'
import PlayMark from './PlayMark'
import { cx } from './cx'

/* ══ Step player ══════════════════════════════════════════
   A row of dots and a play button. The dot for the current
   step is stretched into a bar that fills while the step runs;
   when it is full the bar eases over to the next dot, and a
   small wave runs through the dots it crossed.

   ── EVERY DOT IS A PILL WITH TWO EDGES ──────────────────
   There is no separate "active bar" travelling over the dots.
   Each dot is a pill with a left and a right edge, and the
   current step is simply the dot whose slot is wide. Changing
   step changes two slot widths and every edge eases to where
   its slot now is — which is what moves the bar, shrinks the
   old one and slides the dots in between.

   ── THE WAKE ────────────────────────────────────────────
   Chosen on the canvas from six ways of changing step, and
   then from seven kinds of ripple. The dots the bar passed
   over stand up and settle one after another, in the order it
   crossed them, and the bar it landed on answers last — a
   boat's wake rather than a stone dropped in a pond.

   Wake is also the knob, and its two ends were two of the
   seven: at 100 the whole wake, at 0 only the dot beside the
   landing moves, and the landing bar gives a small squash
   instead of a lift. Between them the wake reaches back over
   fewer dots and the landing's lift turns over into the
   squash. */

/* ── inlined from lab/spring ──────────────────────── */
/* ── one spring, for everything that settles ───────────────
   The maths was already on this bench twice, copied by hand:
   Humidity's wheel and Brightness's column both accumulate
   velocity toward a target, damp it, and snap when both the
   delta and the velocity fall under 0.02. Two copies is a
   coincidence; five would be a policy, so it comes out here
   before the elastic blocks are written against it.

   The two shipped copies are deliberately NOT refactored onto
   this. They work, they are tuned, and rewriting the innards
   of two live components to prove a point about duplication
   is how a good afternoon becomes a bad one. This is the one
   new code uses.

   Frames, not milliseconds. `dt` is expressed in sixtieths of
   a second and the damping is RAISED to it rather than
   multiplied by it, so a dropped frame decays the same amount
   of energy as the two frames it replaced. Multiplying is the
   version that makes a spring behave differently on a busy
   page, which is the hardest kind of bug to see.

   The loop parks itself the moment the value has settled.
   CLAUDE.md is not complimentary about the one permanent
   requestAnimationFrame already on this bench and there is no
   case for five more. */

/* Read once, the way the wheel and the pill nav do. A
   preference, not a live input. */
const stillness = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v))
const mix = (a: number, b: number, t: number) => a + (b - a) * t
/* ── OUT, NOT IN-OUT ─────────────────────────────────────
   The fill arrives at a steady speed, and an ease-in-out
   leaves from a standstill — so for the first hundred-odd ms
   after a bar was full it barely moved, and the row read as
   freezing at the one moment it should be handing over. An
   ease-out leaves at speed and does its slowing on arrival. */
const easeOut = (u: number) => 1 - Math.pow(1 - u, 3)

/* a dot, the bar it becomes, and the air between them.
   Small on purpose. It was 14 / 64 / 12 and read as a toy
   rather than a control — and the wall draws a block up to
   1.25x, so what is written here is the SMALL end of what
   anybody sees. */
const DOT = 8
const BAR = 36
const GAP = 8
/* the slab's inset round the row. Its height is the dot plus
   twice this, and the button beside it is that same height,
   so the two pills are one height by construction.
   (20 rather than Bencho's 14, so both pills are the 48 of the board's other capsules.) */
const PAD = 20
const H = DOT + PAD * 2

/* the slide from one step to the next, ms — a touch longer
   than it was, because an ease-out spends its time landing */
const MOVE = 520
/* the wave: when it starts after the move does, and how long
   one dot takes to stand up and settle. Earlier than it was,
   to follow an ease-out that covers most of its ground early. */
const LEAD = 60
const RISE = 300

const MIN_STEPS = 3
const MAX_STEPS = 8

/* where each dot's two edges belong, for a given current step */
const layout = (n: number, at: number) => {
  const out: [number, number][] = []
  let x = 0
  for (let i = 0; i < n; i++) {
    const w = i === at ? BAR : DOT
    out.push([x, x + w])
    x += w + GAP
  }
  return out
}

/* ── the wake, from the knob ─────────────────────────────
   `amp` is how far a dot stands up (a scale on its height),
   `reach` how many crossed dots back from the landing still
   answer, `self` the landing bar's share — positive lifts,
   negative squashes. */
const wakeOf = (w: number) => ({
  amp: mix(0.26, 0.34, w),
  reach: 1 + Math.round(w * 7),
  self: mix(-0.7, 0.3, w),
  stagger: mix(70, 55, w)
})

/* a spring for the rare edge with no timed move to follow —
   a knob changing the layout while nothing is animating */
const tune = (k: number, zeta: number) => ({ k, d: 1 - 2 * zeta * Math.sqrt(k) })
const SETTLE = tune(0.16, 1)

type Tween = { from: number; to: number; t0: number }
type Edge = { x: number; v: number; tw?: Tween }
type Dot = { l: Edge; r: Edge; ink: number }

type StepPlayerProps = {
    /* how many steps, MIN_STEPS..MAX_STEPS */
    steps?: number
    /* seconds a step takes to fill */
    pace?: number
    /* how far back the ripple runs, 0..100 */
    wake?: number
    /* Funda's addition: the step and how full it is, when something else knows */
    at?: number
    fill?: number
    playing?: boolean
    names?: string[]
    /* Funda: lets the student move between steps; arrows come out on hover */
    jumps?: boolean
    /* Funda: the furthest step they may jump to */
    limit?: number
    /* Funda: the round button opens the chapters instead of pausing. True while they are open. */
    chapters?: boolean
  } & { onToggle?: () => void; onJump?: (i: number) => void; onChapters?: () => void; children?: ReactNode }

export default function StepPlayer(props: StepPlayerProps) {
  const { steps = 5, pace = 3, wake = 100, at, fill, playing, names, jumps = false, limit, chapters, onToggle, onJump, onChapters, children } = props
  const driven = at !== undefined
  const n = clamp(Math.round(steps), MIN_STEPS, MAX_STEPS)
  const [still] = useState(stillness)
  const furthest = limit ?? n - 1
  const canReach = (i: number) => i >= 0 && i < n && i <= furthest
  const tipFor = (i: number, word: string) => {
    if (i < 0) return 'This is the first chapter'
    if (i >= n) return 'This is the last chapter'
    return canReach(i) ? `${word}: ${names?.[i] ?? `Step ${i + 1}`}` : 'Answer this one first'
  }
  const wk = wakeOf(clamp(wake, 0, 100) / 100)

  /* bumped each frame something moves, so the row redraws */
  const [, setFrame] = useState(0)
  const bump = () => setFrame((f) => f + 1)
  const m = useRef<{ step: number; own: boolean; prog: number; dots: Dot[]; raf: number; wave: { t0: number; origin: number; from: number } | null; n: number } | null>(null)
  // The loop reads the latest props through this.
  const live = useRef({ n, wk, driven, fill, pace, playing })
  live.current = { n, wk, driven, fill, pace, playing }

  /* the dots follow the count; new ones start where they belong */
  function seat() {
    const s = m.current!
    const N = live.current.n
    const slots = layout(N, Math.min(s.step, N - 1))
    s.dots = slots.map(([l, r], i) => ({ l: { x: l, v: 0 }, r: { x: r, v: 0 }, ink: i < s.step ? 1 : 0 }))
    if (s.step > N - 1) {
      /* a knob took the step we were on away */
      s.step = N - 1
      s.prog = 0
    }
  }
  if (!m.current) {
    m.current = { step: at ?? 0, own: false, prog: fill ?? 0, dots: [], raf: 0, wave: null, n }
    seat()
  }
  const M = m.current
  const running = playing ?? M.own

  /* ── the one loop ────────────────────────────────────────
     Runs while anything is moving or the step is filling, and
     stops itself when neither is true, so a paused player on
     the wall costs nothing. Everything below reads refs, so the
     loop is started once per wake rather than per render. */
  function run() {
    if (M.raf) return
    let prev = 0
    const tick = (t: number) => {
      const L = live.current
      const dt = prev ? clamp((t - prev) / 16.67, 0, 2.5) : 1
      prev = t
      const cur = M.step
      const slots = layout(L.n, cur)
      const w = L.wk
      let busy = false

      /* the fill, and what happens when it is full */
      if (L.driven) M.prog = clamp(L.fill ?? 0, 0, 1)
      else if (L.playing ?? M.own) {
        M.prog += (dt * 16.67) / (Math.max(0.5, L.pace) * 1000)
        busy = true
        if (M.prog >= 1) {
          if (cur < L.n - 1) {
            M.prog = 0
            go(cur + 1, false)
          } else {
            M.prog = 1
            M.own = false
          }
        }
      }

      M.dots.forEach((d, i) => {
        const [tl, tr] = slots[i] ?? [0, 0]
        for (const [e, target] of [[d.l, tl], [d.r, tr]] as const) {
          if (still) {
            e.x = target
            e.v = 0
            e.tw = undefined
            continue
          }
          if (e.tw) {
            const u = clamp((t - e.tw.t0) / MOVE, 0, 1)
            e.x = mix(e.tw.from, e.tw.to, easeOut(u))
            if (u >= 1) e.tw = undefined
            busy = true
            continue
          }
          e.v += (target - e.x) * SETTLE.k * dt
          e.v *= Math.pow(SETTLE.d, dt)
          e.x += e.v * dt
          if (Math.abs(target - e.x) < 0.02 && Math.abs(e.v) < 0.02) {
            e.x = target
            e.v = 0
          } else busy = true
        }
        /* visited is full ink, the current one is the fill, the rest are empty.
           Eased toward, so a restart drains the row instead of blinking it. */
        const want = i < M.step ? 1 : i === M.step ? M.prog : 0
        const next = still ? want : d.ink + (want - d.ink) * Math.min(1, 0.22 * dt)
        d.ink = Math.abs(want - next) < 0.002 ? want : next
        if (d.ink !== want) busy = true
      })

      if (M.wave && t - M.wave.t0 < LEAD + (w.reach + 1) * w.stagger + RISE) busy = true
      else M.wave = null

      bump()
      M.raf = busy ? requestAnimationFrame(tick) : 0
    }
    M.raf = requestAnimationFrame(tick)
  }

  /* ── changing step ───────────────────────────────────────
     Every edge gets one timed move to its new place, and the
     wave is started from where the bar left. */
  function go(to: number, fromHand: boolean) {
    const cur = M.step
    if (to === cur) return
    const will = layout(live.current.n, to)
    const now = performance.now()
    if (!still) {
      M.dots.forEach((d, i) => {
        d.l.tw = { from: d.l.x, to: will[i]![0], t0: now }
        d.r.tw = { from: d.r.x, to: will[i]![1], t0: now }
      })
      M.wave = { t0: now, origin: to, from: cur }
    }
    M.step = to
    if (fromHand) M.prog = 0
    bump()
    run()
  }

  /* the handle is cleared as well as cancelled: `run` reads a non-zero handle as "already running" */
  useEffect(
    () => () => {
      cancelAnimationFrame(M.raf)
      M.raf = 0
    },
    [M]
  )
  /* a knob moving is a reason to re-settle */
  useEffect(() => {
    if (M.n === n) return
    M.n = n
    seat()
    run()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [n])
  useEffect(() => {
    run()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pace, M.step, running, fill])
  const seenAt = useRef(at)
  useEffect(() => {
    if (at === seenAt.current) return
    seenAt.current = at
    if (at !== undefined) go(at, true)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [at])

  function toggle() {
    onToggle?.()
    if (playing !== undefined) return
    if (M.own) {
      M.own = false
      bump()
      return
    }
    /* from the end, a press starts over — and the bar crosses the whole row back to the first dot */
    if (M.step === n - 1 && M.prog >= 1) {
      M.prog = 0
      go(0, true)
    }
    M.own = true
    bump()
  }

  function pick(i: number) {
    if (i === M.step) return
    if (driven) {
      if (jumps && canReach(i)) onJump?.(i)
      return
    }
    go(i, true)
  }

  /* ── the wake, this frame ────────────────────────────────
     Only the dots the bar crossed, in the order it crossed
     them, and only as far back from the landing as the knob
     reaches; the landing bar answers last. The ink shares the
     transform, so the two never disagree about the shape. */
  function shape(d: Dot, i: number) {
    const now = performance.now()
    const k_ = wk
    let sy = 1
    const w = M.wave
    if (w) {
      const span = Math.abs(w.origin - w.from)
      const skip = Math.max(0, span - k_.reach)
      const lo = Math.min(w.from, w.origin)
      const hi = Math.max(w.from, w.origin)
      let delay = -1
      let share = 1
      if (i === w.origin) {
        delay = Math.min(span, k_.reach) * k_.stagger
        share = k_.self
      } else if (i >= lo && i <= hi) {
        /* its place in the crossing, and whether it is near enough the landing to be in the wake at all */
        const k = Math.abs(i - w.from)
        if (span - k <= k_.reach) delay = (k - skip) * k_.stagger
      }
      if (delay >= 0) {
        const u = (now - w.t0 - LEAD - delay) / RISE
        if (u > 0 && u < 1) sy = 1 + Math.sin(Math.PI * u) * k_.amp * share
      }
    }
    return `translateX(${d.l.x.toFixed(2)}px) scaleY(${sy.toFixed(3)})`
  }

  const width = layout(n, 0).at(-1)![1]
  const slot = (d: Dot) => Math.max(0, d.r.x - d.l.x)
  const step = M.step

  return (
    <div className="spl" data-playing={running} role="group" aria-label={`Step ${step + 1} of ${n}${names?.[step] ? `: ${names[step]}` : ''}`}>
      <div className={cx('spl-row', { 'can-jump': jumps })}>
        {jumps && (
          <button className="spl-arrow prev spl-slab glass tip-down" aria-label={tipFor(step - 1, 'Back')} data-tip={tipFor(step - 1, 'Back')} disabled={!canReach(step - 1)} onClick={() => onJump?.(step - 1)}>
            <Icon name="chev" size={20} />
          </button>
        )}
        <div className="spl-slab glass" style={{ padding: `0 ${PAD}px`, height: `${H}px`, borderRadius: `${H / 2}px` }}>
          {children != null && children !== false && <span className="spl-name">{children}</span>}
          <div className="spl-track" style={{ width: `${width}px`, height: `${DOT}px` }}>
            {M.dots.map((d, i) => (
              <button
                key={i}
                className="spl-dot"
                aria-label={names?.[i] ?? `Step ${i + 1}`}
                aria-current={i === step ? 'step' : undefined}
                disabled={driven && !(jumps && canReach(i))}
                title={names?.[i]}
                style={{ transform: shape(d, i), width: `${slot(d)}px` }}
                onClick={() => pick(i)}
              >
                {/* never narrower than a dot, so a fill starting is a dot of ink and not a sliver; and that dot
                    fades in over the first few per cent, or a step that has only just started looks done */}
                <i
                  className="spl-ink"
                  style={{
                    width: `${d.ink > 0.001 ? Math.max(Math.min(DOT, slot(d)), slot(d) * d.ink) : 0}px`,
                    opacity: i === step ? Math.min(1, d.ink * 14) : 1
                  }}
                />
              </button>
            ))}
          </div>
        </div>

        <div className="spl-slab spl-tool glass" style={{ width: `${H}px`, height: `${H}px`, borderRadius: `${H / 2}px` }}>
          {chapters !== undefined ? (
            <button className="spl-go spl-book tip-down" aria-pressed={chapters} aria-label={chapters ? 'Back to the lesson' : 'Chapters'} data-tip={chapters ? 'Back to the lesson' : 'Chapters'} onClick={() => onChapters?.()}>
              <span className={chapters ? 'off' : undefined}>
                <Icon name="book" size={20} />
              </span>
              <span className={!chapters ? 'off' : undefined}>
                <PlayMark playing={false} size={16} />
              </span>
            </button>
          ) : (
            <button className="spl-go" aria-label={running ? 'Pause' : 'Play'} onClick={toggle}>
              <PlayMark playing={running} size={16} />
            </button>
          )}
        </div>
        {jumps && (
          <button className="spl-arrow next spl-slab glass tip-down" aria-label={tipFor(step + 1, 'Next')} data-tip={tipFor(step + 1, 'Next')} disabled={!canReach(step + 1)} onClick={() => onJump?.(step + 1)}>
            <Icon name="chev" size={20} />
          </button>
        )}
      </div>
    </div>
  )
}
