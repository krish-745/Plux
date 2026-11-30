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

  const live = useRef<{
    engine: BotEngine
    clock: number
    block: number
    nextAt: number
    blocks: ReturnType<typeof blocks>
    pointer: { x: number; y: number } | null
    glance: { x: number; y: number; until: number } | null
    aiming: boolean
    turnSince: number
  } | null>(null)
  if (!live.current) {
    const shape = SHAPE_BY_ID.get('funda-head')!.radii
    live.current = {
      engine: new BotEngine(RAYON, state, shape, EXPRESSION_BY_ID.get(expression) ?? null),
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
    /** Upstream's follow, facing the viewer: no quarter turn towards its settings panel, no spin. */
    const aim = () => {
      if (!STATE_BY_ID.get(L.engine.state)?.baseFace) {
        release()
        return
      }
      const box = canvas.current?.getBoundingClientRect()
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
      if (!shown || document.hidden) {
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
    else raf = requestAnimationFrame(tick)
    return () => {
      cancelAnimationFrame(raf)
      io?.disconnect()
      window.removeEventListener('pointermove', onMove)
      document.removeEventListener('pointerleave', onLeave)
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
