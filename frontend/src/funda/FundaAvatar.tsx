import { useEffect, useImperativeHandle, useRef, useState, type Ref } from 'react'
import { defaultCycle } from '@/bot/cycles'
import { BotEngine } from '@/bot/engine'
import { EXPRESSION_BY_ID } from '@/bot/expressions'
import { RAYON } from '@/bot/repere'
import { logo } from '@/base/logoStore'
import { SHAPE_BY_ID } from '@/bot/skins'
import { clamp, easings } from '@/bot/math'
import { STATE_BY_ID, type StateId } from '@/bot/states'
import { lookTarget, TURN_TIME, YAW_MAX } from '@/ui/gaze'
import { TONES, paint } from './ink'
import { CUT } from './register'

export interface FundaAvatarHandle {
  /** Look at a point on the page for a moment, through the same path as following the cursor. */
  lookAt(x: number, y: number, seconds?: number): void
}

export interface FundaAvatarProps {
  state: StateId
  size?: number
  expression?: string
  tone?: string
  frozenAt?: number
  playing?: boolean
  follow?: boolean
  onStateChange?: (s: StateId) => void
  className?: string
  ref?: Ref<FundaAvatarHandle | null>
}

const blocks = () => defaultCycle().blocks.filter((b) => !CUT.has(b.state))

/* One Plux across the app (lead, 5 Dec: "the avatar should not change or reset when I go to the next page").
   A live avatar that unmounts hands its engine and clock on; the next live one to mount takes them and morphs to its
   own state from where Plux actually was, instead of starting over. Across a full page load, the last pose is kept in
   sessionStorage and the new engine starts from it. Frozen avatars (lab thumbnails) neither give nor take. */
type Live = {
  engine: BotEngine
  clock: number
  block: number
  nextAt: number
  blocks: ReturnType<typeof blocks>
  pointer: { x: number; y: number } | null
  glance: { x: number; y: number; until: number } | null
  aiming: boolean
  turnSince: number
}
let carried: Live | null = null
const POSE = 'plux-pose'
function lastPose(): { state: StateId; expression: string | null } | null {
  try {
    const raw = sessionStorage.getItem(POSE)
    const v = raw ? JSON.parse(raw) : null
    return v && STATE_BY_ID.has(v.state) ? v : null
  } catch {
    return null
  }
}
function keepPose(state: StateId, expression: string | null) {
  try {
    sessionStorage.setItem(POSE, JSON.stringify({ state, expression }))
  } catch {
    /* private window: the in-memory hand-off still works */
  }
}

/** The engine draws on a canvas every frame; React only hands it props. Nothing here re-renders per frame. */
export default function FundaAvatar({ state, size = 320, expression = 'neutre', tone = 'Ink', frozenAt, playing = false, follow = false, onStateChange, className, ref }: FundaAvatarProps) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const dpr = typeof window === 'undefined' ? 1 : Math.min(window.devicePixelRatio || 1, 2)
  /* A parent may scale the avatar with a CSS transform (Today grows the guide 1.6x), which the canvas can't see.
     Measure what it really occupies and draw at that size, in quarter steps so it settles instead of chasing. */
  const [zoom, setZoom] = useState(1)
  const px = Math.round(size * dpr * zoom)
  useEffect(() => {
    const id = setInterval(() => {
      const el = canvas.current
      if (!el) return
      const w = el.getBoundingClientRect().width
      if (w === 0) return
      const want = Math.min(3, Math.max(1, Math.ceil((w / size) * 4) / 4))
      setZoom((z) => (z === want ? z : want))
    }, 300)
    return () => clearInterval(id)
  }, [size])

  /* The logo drops its mascot while an avatar is on screen (brand rule, Logo.tsx), so count the visible ones. */
  useEffect(() => {
    const el = canvas.current
    if (!el || typeof IntersectionObserver === 'undefined') return
    let seen = false
    const io = new IntersectionObserver(([e]) => {
      const now = !!e?.isIntersecting
      if (now !== seen) logo.avatars += now ? 1 : -1
      seen = now
    })
    io.observe(el)
    return () => {
      io.disconnect()
      if (seen) logo.avatars -= 1
    }
  }, [])

  // Everything the frame loop reads, kept current without re-subscribing.
  const props = useRef({ state, tone, frozenAt, playing, follow, px, onStateChange })
  props.current = { state, tone, frozenAt, playing, follow, px, onStateChange }

  const live = useRef<Live | null>(null)
  if (!live.current) {
    const shape = SHAPE_BY_ID.get('funda-head')!.radii
    /* After a full load, start where Plux was and morph to this page's state, rather than appearing fresh. */
    const was = frozenAt === undefined ? lastPose() : null
    const startState = was?.state ?? state
    const startExpr = was ? was.expression : expression
    live.current = {
      engine: new BotEngine(RAYON, startState, shape, EXPRESSION_BY_ID.get(startExpr ?? '') ?? null),
      clock: 0,
      block: 0,
      nextAt: Infinity,
      blocks: blocks(),
      pointer: null,
      glance: null,
      aiming: false,
      turnSince: 0
    }
  }
  const L = live.current

  const draw = (t: number) => {
    const ctx = canvas.current?.getContext('2d')
    if (!ctx) return
    paint(ctx, L.engine.sample(t), props.current.px, TONES[props.current.tone]!)
  }

  useImperativeHandle(ref, () => ({
    lookAt(x: number, y: number, seconds = 1.1) {
      L.glance = { x, y, until: L.clock + seconds }
    }
  }))

  // The frame loop, pointer tracking and gaze.
  useEffect(() => {
    let raf = 0
    let last = 0
    const release = () => {
      if (!L.aiming) return
      L.engine.setLook(null, L.clock, TURN_TIME)
      L.aiming = false
    }
    let box: DOMRect | null = null
    let boxAt = 0
    const rebox = () => void (boxAt = 0)
    addEventListener('scroll', rebox, { passive: true, capture: true })
    addEventListener('resize', rebox)
    /** Upstream's follow, facing the viewer: no quarter turn towards its settings panel, no spin. */
    const aim = () => {
      if (!STATE_BY_ID.get(L.engine.state)?.baseFace) {
        release()
        return
      }
      /* Where the face sits, read a few times a second, not every frame: a per-frame read forced a whole layout
         whenever anything else on the page was animating (a page lean, a studio's entrance). */
      const now = performance.now()
      if (!boxAt || now - boxAt > 200) {
        box = canvas.current?.getBoundingClientRect() ?? null
        boxAt = now
      }
      if (!box || box.width === 0 || box.height === 0) return
      if (!L.aiming) L.turnSince = L.clock
      if (L.glance && L.clock > L.glance.until) L.glance = null
      const at = L.glance ?? L.pointer
      const nx = at ? clamp((at.x - (box.left + box.width / 2)) / Math.max(1, innerWidth / 2), -1, 1) : 0
      const ny = at ? clamp((at.y - (box.top + box.height / 2)) / Math.max(1, innerHeight / 2), -1, 1) : 0
      const look = lookTarget({ nx, ny, tour: easings.easeOutQuint(clamp((L.clock - L.turnSince) / TURN_TIME)), pointer: at !== null })
      L.engine.setLook({ ...look, yaw: nx * YAW_MAX, spin: 0 }, L.clock)
      L.aiming = true
    }
    /* Offscreen or in a background tab nothing is seen, so the loop idles instead of drawing. */
    let shown = true
    const io = typeof IntersectionObserver !== 'undefined' && canvas.current ? new IntersectionObserver(([e]) => (shown = !!e?.isIntersecting)) : null
    if (io && canvas.current) io.observe(canvas.current)
    const tick = (ms: number) => {
      raf = requestAnimationFrame(tick)
      if (!shown || document.hidden || document.documentElement.hasAttribute('data-entering')) {
        last = 0
        return
      }
      L.clock += last ? Math.min((ms - last) / 1000, 0.064) : 0
      last = ms
      const p = props.current
      if (p.playing && L.clock >= L.nextAt) {
        L.block = (L.block + 1) % L.blocks.length
        const b = L.blocks[L.block]!
        L.engine.setState(b.state, L.clock)
        p.onStateChange?.(b.state)
        L.nextAt = L.clock + b.duration
      }
      if (p.follow) aim()
      else release()
      draw(L.clock)
    }
    const onMove = (e: PointerEvent) => {
      if (e.pointerType !== 'touch') L.pointer = { x: e.clientX, y: e.clientY }
    }
    const onLeave = () => {
      L.pointer = null
    }
    window.addEventListener('pointermove', onMove)
    document.addEventListener('pointerleave', onLeave)
    if (props.current.frozenAt !== undefined) draw(props.current.frozenAt)
    else {
      /* The last page's Plux unmounted just before this one mounted (React runs every cleanup first): take its engine
         and clock, so Plux carries on rather than starting over. */
      if (carried && carried !== L) {
        Object.assign(L, carried, { pointer: null, glance: null, nextAt: Infinity, aiming: false })
        carried = null
      }
      /* From where Plux was (carried, or the last pose after a full load), morph to this page's state and face. */
      if (L.engine.state !== props.current.state) L.engine.setState(props.current.state, L.clock)
      L.engine.setExpression(EXPRESSION_BY_ID.get(seen.current.expression) ?? null, L.clock)
      raf = requestAnimationFrame(tick)
    }
    return () => {
      removeEventListener('scroll', rebox, { capture: true })
      removeEventListener('resize', rebox)
      cancelAnimationFrame(raf)
      io?.disconnect()
      window.removeEventListener('pointermove', onMove)
      document.removeEventListener('pointerleave', onLeave)
      if (props.current.frozenAt === undefined) {
        keepPose(L.engine.state, seen.current.expression)
        carried = L
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Prop changes, as the Vue watchers did.
  const seen = useRef({ state, playing, expression, first: true })
  useEffect(() => {
    const s = seen.current
    if (s.first) {
      s.first = false
      return
    }
    if (state !== s.state) {
      s.state = state
      if (L.engine.state !== state) {
        L.engine.setState(state, L.clock)
        if (frozenAt !== undefined) draw(frozenAt)
      }
    }
    if (playing !== s.playing) {
      s.playing = playing
      if (!playing) L.nextAt = Infinity
      else {
        L.block = 0
        const b = L.blocks[0]!
        L.engine.setState(b.state, L.clock)
        onStateChange?.(b.state)
        L.nextAt = L.clock + b.duration
      }
    }
    if (expression !== s.expression) {
      s.expression = expression
      L.engine.setExpression(EXPRESSION_BY_ID.get(expression) ?? null, L.clock)
      if (frozenAt !== undefined) draw(frozenAt)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state, playing, expression])

  useEffect(() => {
    if (frozenAt !== undefined) draw(frozenAt)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tone, px])

  return <canvas ref={canvas} className={className} width={px} height={px} style={{ width: `${size}px`, height: `${size}px` }} role="img" aria-label="Plux" />
}
