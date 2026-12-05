/**
 * Plux under the wheel, overlapping its top card, which is cut back round it (cut.ts) (agentiquette.dev's agent, on our mascot: the
 * Guide in its cap, src/base/Guide.tsx). It bounces in once the wheel has fanned, then plays the agent's beats on its own
 * clock (stage.ts BURST): a smile, a wind-up, a four-turn spin with a lean and a hop that whips the wheel round, a
 * squeeze that pulls confetti in, a pop that throws it out, a dizzy wobble under a halo, and rest.
 *
 * Then it's yours, as on agentiquette's home: hold it and drag sideways to turn it (220 px a turn), and the wheel turns
 * with your hand. Let go fast and it flings four more turns; let go slowly and it settles to face you; a tap spins it.
 * Every turn adds to its dizziness, which drains at 0.6 turns a second: spin it enough and it wobbles under the halo,
 * longer and harder the more you spun. The face's moods are the engine's own (feel, react); this file moves the figure.
 */
import { useEffect, useRef, type CSSProperties, type KeyboardEvent as RKeyboardEvent, type PointerEvent as RPointerEvent } from 'react'
import Guide, { type GuideHandle } from '@/base/Guide'
import type { MoodId } from '@/base/moods'
import { makeCut, paintCut, type Cut } from './cut'
import { paintSphere, type Sphere } from './sphere'
import { AGENT_AT, BURST, clamp01, drive, easeInOut, easeOut, seg, spring, stage, stageNow } from './stage'

const SIZE = 150
const TAU = Math.PI * 2
const COLORS = ['var(--brand-amber)', 'var(--c-pis)', 'var(--c-lav)', 'var(--paper)']
/* agentiquette's grab constants (conf.js) */
export const GRAB = { turns: 4, dragPx: 220, fling: 0.012, tapPx: 4, tapMs: 250, settleMs: 380 }
/* one turn of Plux sweeps four cards past the top */
const TURN_PX = 4 * 72
/* dizziness, in turns: it drains at this rate, wobbles past DIZZY, and its size scales the wobble */
const DRAIN = 0.0006
const DIZZY = 2.5
const frac = (x: number) => x - Math.floor(x)
/* the spin's flourish, kept quiet: half the bits, half the throw, half the motion of the agent's original */
const CALM = 0.5
const BITS = Array.from({ length: 12 }, (_, i) => {
  const a = frac(0.618034 * i)
  const b = frac(0.381966 * i + 0.25)
  return { a: (i / 12) * Math.PI * 2 + (a - 0.5) * 0.3, speed: 0.75 + 0.55 * b, color: COLORS[i % COLORS.length]!, stagger: 160 * b, tilt: 90 * a }
})
const BEATS: [string, number][] = [['smile', BURST.smile], ['windup', BURST.windup], ['spin', BURST.spin], ['pop', BURST.pop], ['dizzy', BURST.spinEnd - 200], ['rest', BURST.dizzyEnd]]

/** bounce-in: 0.6 → 1.08 (55%) → 0.97 (80%) → 1, on cubic-bezier(.2, 0, 0, 1) over 600 ms, from its feet */
function bounce(x: number) {
  const k = easeOut(clamp01(x))
  if (k < 0.55) return { s: 0.6 + (1.08 - 0.6) * (k / 0.55), o: Math.min(1, k / 0.55) }
  if (k < 0.8) return { s: 1.08 + (0.97 - 1.08) * ((k - 0.55) / 0.25), o: 1 }
  return { s: 0.97 + 0.03 * ((k - 0.8) / 0.2), o: 1 }
}

/** How hard the wobble is for a given dizziness: about the intro's own at 4 turns, up to 1.7x. */
export const wobbleAmp = (turns: number) => Math.min(1.7, Math.max(0.6, 0.4 + turns / 6.5))

type Mode = 'intro' | 'idle' | 'held' | 'routine' | 'settling'
interface Grip { x0: number; at: number; lastX: number; lastAt: number; v: number; moved: boolean }

export default function Plux({ rest, onSpin }: { rest: MoodId; onSpin: (k: number) => void }) {
  const guide = useRef<GuideHandle>(null)
  const fig = useRef<HTMLDivElement>(null)
  const turn = useRef<HTMLDivElement>(null)
  const halo = useRef<HTMLSpanElement>(null)
  /* its body: the Guide, and the canvas it's redrawn on while it turns as a ball (sphere.ts) */
  /* no ring: the cards are cut back round it instead (cut.ts) */
  const cut = useRef<Cut | null>(null)
  const vol = useRef<Sphere>({ face: null!, show: null! })
  const bits = useRef<(HTMLElement | null)[]>([])
  const fired = useRef(new Set<string>())
  /* theta: the figure's turn (rad). A routine replays the burst from t0 (real time), turning from → to. */
  const m = useRef({ mode: 'intro' as Mode, theta: 0, t0: 0, from: 0, to: -GRAB.turns * TAU, k: 1, amp: 1, dizzy: 0, sFrom: 0, sTo: 0, sAt: 0, grip: null as Grip | null })
  const restRef = useRef(rest)
  restRef.current = rest
  const onSpinRef = useRef(onSpin)
  onSpinRef.current = onSpin

  useEffect(() => {
    if (m.current.mode === 'idle') guide.current?.settle(rest)
  }, [rest])

  /** Replay the burst from bStart (skipping the beats before it), turning from → to. */
  const routine = (now: number, bStart: number, from: number, to: number, k: number) => {
    const M = m.current
    Object.assign(M, { mode: 'routine', t0: now - bStart, from, to, k, amp: wobbleAmp(M.dizzy) })
    fired.current.clear()
    BEATS.forEach(([name, t]) => t < bStart && fired.current.add(name))
  }

  useEffect(() => {
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
    const M = m.current
    Object.assign(M, { mode: 'intro', theta: 0, from: 0, to: -GRAB.turns * TAU, k: 1, amp: 1, dizzy: 0, grip: null })
    fired.current.clear()
    let raf = 0
    let last = performance.now()
    const last0 = last
    const beat = (k: string, f: () => void) => {
      if (fired.current.has(k)) return
      fired.current.add(k)
      f()
    }
    const toIdle = () => {
      M.mode = 'idle'
      M.theta = 0
      fired.current.clear()
      fig.current?.style.removeProperty('--amp')
      guide.current?.settle(restRef.current)
    }
    const frame = (now: number) => {
      const dt = Math.min(64, now - last)
      last = now
      const el = fig.current
      const tn = turn.current
      if (!el || !tn) return void (raf = requestAnimationFrame(frame))
      cut.current ??= makeCut(el, tn, vol.current.face, SIZE)
      if (reduce) {
        el.style.opacity = '1'
        paintCut(cut.current, now, true, null)
        /* still, but its canvas needs a moment to draw before the cut can follow it */
        if (now - last0 < 2000) raf = requestAnimationFrame(frame)
        return
      }
      M.dizzy = Math.max(0, M.dizzy - dt * DRAIN)
      const e = stageNow(now)
      /* arrive */
      const intro = M.mode === 'intro'
      const bi = intro && !stage.played ? bounce((e - AGENT_AT) / 600) : { s: 1, o: 1 }
      const live = !intro || stage.played || e >= AGENT_AT
      el.style.opacity = live ? bi.o.toFixed(3) : '0'
      el.style.pointerEvents = live ? '' : 'none'
      if (intro && (stage.played || e - BURST.delay > BURST.end)) toIdle()
      if (M.mode === 'routine' && now - M.t0 > BURST.end + (M.amp - 1) * 900) toIdle()
      const idleBob = -2.5 * Math.sin((now / 2400) * Math.PI * 2)
      let wobJ = 0
      let tf = ''

      if (M.mode === 'intro' || M.mode === 'routine') {
        const b = M.mode === 'intro' ? e - BURST.delay : now - M.t0
        /* the agent's beats, number for number */
        if (b >= BURST.smile) beat('smile', () => guide.current?.feel('right', BURST.smileEnd - BURST.smile))
        if (b >= BURST.windup) beat('windup', () => guide.current?.feel('thinking', BURST.spin - BURST.windup))
        if (b >= BURST.spin) beat('spin', () => onSpinRef.current(M.k))
        /* a quiet cheer: the happy face, its hop at half height (--amp) until the dizzy beat */
        if (b >= BURST.pop) beat('pop', () => {
          el.style.setProperty('--amp', String(CALM))
          guide.current?.react('cheer')
        })
        if (b >= BURST.spinEnd - 200) beat('dizzy', () => {
          el.style.removeProperty('--amp')
          guide.current?.feel('surprised', (BURST.dizzyEnd - BURST.spinEnd) * Math.max(1, M.amp))
        })
        if (b >= BURST.dizzyEnd + (M.amp - 1) * 900) beat('rest', () => guide.current?.settle(restRef.current))
        const o = seg(b, BURST.windup, BURST.spin, easeInOut) * (1 - seg(b, BURST.spin, BURST.spin + 220))
        const lean = CALM * 12 * seg(b, BURST.spin, BURST.spin + 260) * (1 - seg(b, BURST.spinEnd - 420, BURST.spinEnd, easeInOut)) + CALM * 9 * o
        const hop = CALM * -16 * Math.sin(Math.PI * clamp01((b - (BURST.spin - 40)) / 460))
        const spinT = seg(b, BURST.spin, BURST.spinEnd)
        M.theta = M.from + (M.to - M.from) * spinT
        const pull = seg(b, BURST.pull, BURST.pop, easeInOut)
        const back = b >= BURST.pop ? spring(clamp01((b - BURST.pop) / 480)) : 0
        const sq = b < BURST.pop ? 1 - CALM * 0.3 * pull : 1 - CALM * 0.3 + CALM * 0.3 * back
        const sink = CALM * 6 * (b < BURST.pop ? pull : 1 - back)
        /* the dizzy phase runs longer and harder the more it was spun (amp 1 is the intro's) */
        const dzEnd = BURST.dizzyEnd + (M.amp - 1) * 900
        wobJ = M.amp * seg(b, BURST.spinEnd - 520, BURST.spinEnd, easeInOut) * (1 - seg(b, dzEnd - 500, dzEnd, easeInOut))
        const L = b - (BURST.spinEnd - 520)
        const wob = CALM * 5 * wobJ * Math.sin(L / 140)
        const dx = CALM * 4 * wobJ * Math.cos(L / 110)
        tf = `translate(${dx.toFixed(2)}px, ${(idleBob + hop + sink).toFixed(2)}px) rotate(${(lean + wob).toFixed(2)}deg) scale(${sq.toFixed(4)})`
        /* confetti: drawn in during the squeeze, thrown out on the pop */
        BITS.forEach((p, i) => {
          const x = bits.current[i]
          if (!x) return
          let r = 0
          let op = 0
          if (b >= BURST.pull && b < BURST.pop) {
            const k = clamp01((b - BURST.pull - p.stagger * 0.5) / (BURST.pop - BURST.pull - 80))
            r = CALM * 190 * (1 - easeInOut(k))
            op = k > 0 && k < 1 ? 0.6 * Math.min(1, k * 4) : 0
          } else if (b >= BURST.pop) {
            const k = clamp01((b - BURST.pop - p.stagger * 0.3) / 900)
            r = CALM * 210 * p.speed * easeOut(k)
            op = k > 0 ? 0.6 * (1 - k) : 0
          }
          x.style.opacity = op.toFixed(3)
          x.style.transform = `translate(${(Math.cos(p.a) * r).toFixed(1)}px, ${(Math.sin(p.a) * r * 0.8).toFixed(1)}px) rotate(${(p.tilt + r).toFixed(0)}deg)`
        })
        el.style.transform = `scale(${bi.s.toFixed(3)})`
      } else {
        bits.current.forEach((x) => x && (x.style.opacity = '0'))
        el.style.transform = ''
        let lean = 0
        if (M.mode === 'held' && M.grip) {
          const g = M.grip
          /* a still hand lets the turn's speed bleed away */
          if (now - g.lastAt > 60) g.v *= 0.85
          drive.v = -((g.v * 1000) / TAU) * TURN_PX
          lean = Math.max(-14, Math.min(14, -g.v * 700))
          /* held and spun hard: the wobble starts while it's still in your hand */
          wobJ = 0.8 * clamp01((M.dizzy - DIZZY) / 2)
        }
        if (M.mode === 'settling') {
          const k = clamp01((now - M.sAt) / GRAB.settleMs)
          M.theta = M.sFrom + (M.sTo - M.sFrom) * easeOut(k)
          if (k >= 1) {
            M.theta = 0
            /* let go slowly after a long spin: it's still dizzy */
            if (M.dizzy > DIZZY) routine(now, BURST.spinEnd - 520, 0, 0, M.k)
            else M.mode = 'idle'
          }
        }
        const wob = CALM * 5 * wobJ * Math.sin(now / 140)
        const dx = CALM * 4 * wobJ * Math.cos(now / 110)
        tf = `translate(${dx.toFixed(2)}px, ${idleBob.toFixed(2)}px) rotate(${(lean + wob).toFixed(2)}deg)`
      }
      tn.style.transform = tf
      const seen = vol.current.face ? paintSphere(vol.current, M.theta) : null
      paintCut(cut.current, now, live && bi.o > 0.05, seen)
      if (halo.current) halo.current.style.opacity = Math.min(1, wobJ).toFixed(3)
      raf = requestAnimationFrame(frame)
    }
    raf = requestAnimationFrame(frame)
    return () => {
      cancelAnimationFrame(raf)
      drive.held = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stage.run])

  /* ── grab, drag, release: agentiquette's state machine ── */
  const down = (ev: RPointerEvent<HTMLButtonElement>) => {
    const M = m.current
    const now = performance.now()
    if (ev.button !== 0) return
    /* no grabbing while the spin itself is running; the dizzy tail can be caught */
    if (M.mode === 'intro' && !stage.played && stageNow(now) - BURST.delay < BURST.spinEnd) return
    if (M.mode === 'routine' && now - M.t0 < BURST.spinEnd) return
    ev.currentTarget.setPointerCapture(ev.pointerId)
    fired.current.clear()
    M.grip = { x0: ev.clientX, at: now, lastX: ev.clientX, lastAt: now, v: 0, moved: false }
    M.mode = 'held'
    fig.current?.style.removeProperty('--amp')
    drive.held = true
    drive.v = 0
    guide.current?.react('perk')
  }
  const move = (ev: RPointerEvent<HTMLButtonElement>) => {
    const M = m.current
    const g = M.grip
    if (!g) return
    const now = performance.now()
    const dth = -((ev.clientX - g.lastX) / GRAB.dragPx) * TAU
    const dt = Math.max(1, now - g.lastAt)
    if (Math.abs(ev.clientX - g.x0) > GRAB.tapPx) g.moved = true
    M.theta += dth
    M.dizzy += Math.abs(dth) / TAU
    g.v = 0.5 * g.v + 0.5 * (dth / dt)
    g.lastX = ev.clientX
    g.lastAt = now
    if (M.dizzy > DIZZY + 1 && dth !== 0) guide.current?.feel('surprised', 400)
  }
  const up = () => {
    const M = m.current
    const g = M.grip
    if (!g) return
    const now = performance.now()
    M.grip = null
    drive.held = false
    const v = now - g.lastAt > 80 ? 0 : g.v
    const tap = !g.moved && now - g.at < GRAB.tapMs
    if (tap || Math.abs(v) > GRAB.fling) {
      const dir = tap ? -1 : Math.sign(v)
      M.dizzy += GRAB.turns
      routine(now, BURST.spin - 40, M.theta, Math.round(M.theta / TAU) * TAU + dir * GRAB.turns * TAU, -dir)
    } else {
      Object.assign(M, { mode: 'settling', sFrom: M.theta, sTo: Math.round(M.theta / TAU) * TAU, sAt: now })
    }
  }
  const key = (ev: RKeyboardEvent) => {
    if (ev.key !== 'Enter' && ev.key !== ' ') return
    ev.preventDefault()
    const M = m.current
    if (M.mode !== 'idle') return
    M.dizzy += GRAB.turns
    routine(performance.now(), BURST.spin - 40, 0, -GRAB.turns * TAU, 1)
  }

  return (
    <div ref={fig} className="td-plux" style={{ '--plux': `${SIZE}px`, opacity: 0 } as CSSProperties}>
      <span className="td-bits" aria-hidden="true">
        {BITS.map((p, i) => <i key={i} ref={(el) => void (bits.current[i] = el)} style={{ background: p.color }} />)}
      </span>
      <button className="td-plux-btn" aria-label="Plux. Press to spin it, or hold and drag to turn it." onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onKeyDown={key}>
        <div ref={turn} className="td-plux-turn">
          <span ref={halo} className="td-halo" aria-hidden="true" />
          <span className="td-plux-shell" aria-hidden="true">
            <span className="td-plux-gd">
              <span className="td-plux-gd">
                <canvas ref={(el) => void (vol.current.show = el!)} className="td-plux-show" style={{ visibility: 'hidden' }} />
              </span>
            </span>
          </span>
          <div ref={(el) => void (vol.current.face = el!)} className="td-plux-face">
            <Guide ref={guide} size={SIZE} tone="Moon" mood={rest} />
          </div>
        </div>
      </button>
    </div>
  )
}
