/**
 * Opening a card: it lifts out of wherever it sits (a grid, a pile), flies to the middle of the screen on a spring,
 * leaning with its speed like a card through air, and grows to full size over a warm backdrop. Once it lands its foil
 * eases in and it follows the pointer. Putting it back flies it home, quicker and without the bounce.
 * Ported from the team's own card-pack demo (NOTICE.md): the springs, the lean and the foil's timing are its numbers.
 *
 * `openCard(from, spec)` from anywhere on /mvp; `<OpenCardLayer />` is mounted once by App.
 */
import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { proxy, ref } from 'valtio'
import { useTrack } from '@/base/store'
import HoloCard, { type HoloHandle } from './HoloCard'
import { lean, type Foil } from './foil'
import { onTick, pose, stepAll } from './spring'

export interface OpenSpec {
  /** the card's face, drawn large */
  face: ReactNode
  /** what a screen reader hears for the open card */
  label: string
  foil?: Foil
  edge?: string
  /** the card's rotation where it sits, degrees, so it can straighten up on the way out */
  rot?: number
}
type Opened = OpenSpec & { from: Element; n: number }

export const opened = proxy({ card: null as Opened | null, closing: false })
let count = 0

/** opens a card from the element it sits in. Does nothing while another card is open. */
export function openCard(from: Element, spec: OpenSpec) {
  if (opened.card) return
  opened.closing = false
  opened.card = ref({ ...spec, from, n: ++count })
}
/** flies the open card home */
export function closeCard() {
  if (opened.card) opened.closing = true
}

/** the springs of the flight: (response, bounce). Out is the demo's card spring; home is quicker and does not bounce. */
const OUT: [number, number] = [0.55, 0.22]
const HOME: [number, number] = [0.32, 0]
/** the card is kicked up as it leaves, as the demo's cards are fired out of the pack, so it arcs rather than slides */
const KICK = -620
const still = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches

function sizeOf() {
  const w = Math.round(Math.min(320, innerWidth - 56, (innerHeight - 150) * 0.75))
  return { w, h: Math.round((w * 4) / 3) }
}
/** where an element sits, as an offset from the open card's centre and a scale of the open card */
function startOf(el: Element, w: number) {
  const r = el.getBoundingClientRect()
  /* a rotated box is wider than its card; the narrower of its two readings is close to the card's own width */
  const sw = Math.min(r.width, r.height * 0.75) || w * 0.3
  return { x: r.left + r.width / 2 - innerWidth / 2, y: r.top + r.height / 2 - innerHeight * 0.46, s: sw / w }
}
const focusable = (el: Element) => (el.closest('button, a, [role=button], [tabindex]') ?? el) as HTMLElement

export default function OpenCardLayer() {
  useTrack(opened)
  const card = opened.card
  return card ? <Flight key={card.n} card={card} closing={opened.closing} /> : null
}

function Flight({ card, closing }: { card: Opened; closing: boolean }) {
  const fly = useRef<HTMLDivElement>(null)
  const holo = useRef<HoloHandle>(null)
  const [size] = useState(sizeOf)
  const [reduce] = useState(still)
  const [state, setState] = useState<'opening' | 'open' | 'closing'>('opening')
  const [landed, setLanded] = useState(false)
  const down = useRef(false)
  const springs = useRef<ReturnType<typeof makeSprings> | null>(null)

  function makeSprings() {
    const a = startOf(card.from, size.w)
    const p = pose({ x: a.x, y: a.y, s: a.s, rz: card.rot ?? 0 }, ...OUT)
    p.x.to = p.y.to = p.rz.to = 0
    p.s.to = 1
    p.y.v = KICK
    return p
  }

  /* the card leaves its slot the moment its copy appears, and comes back when the copy lands home */
  useLayoutEffect(() => {
    /* the slot it left stays as an empty outline of the same shape until the card comes home */
    const src = card.from as HTMLElement
    src.setAttribute('data-hc-away', '')
    if (!reduce) {
      springs.current = makeSprings()
      draw()
    }
    const raf = requestAnimationFrame(() => setState('open'))
    fly.current?.focus({ preventScroll: true })
    return () => {
      cancelAnimationFrame(raf)
      src.removeAttribute('data-hc-away')
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function draw() {
    const p = springs.current
    const el = fly.current
    if (!p || !el) return
    el.style.transform = `translate3d(${p.x.x.toFixed(2)}px, ${p.y.x.toFixed(2)}px, 0) rotate(${p.rz.x.toFixed(2)}deg) scale(${p.s.x.toFixed(4)})`
    if (holo.current) holo.current.lean = lean(p.x.v, p.y.v)
  }

  function finish() {
    const back = focusable(card.from)
    opened.card = null
    opened.closing = false
    back.focus?.({ preventScroll: true })
  }

  /* the flight, out and home */
  useEffect(() => {
    if (reduce) {
      if (!closing) {
        const t = setTimeout(() => setLanded(true), 250)
        return () => clearTimeout(t)
      }
      setState('closing')
      setLanded(false)
      const t = setTimeout(finish, 200)
      return () => clearTimeout(t)
    }
    const p = springs.current
    if (!p) return
    let t = 0
    let home = false
    if (closing) {
      setState('closing')
      setLanded(false)
      const a = startOf(card.from, size.w)
      for (const s of Object.values(p)) s.set(...HOME)
      p.x.to = a.x
      p.y.to = a.y
      p.s.to = a.s
      p.rz.to = card.rot ?? 0
    }
    const off = onTick((dt) => {
      t += dt
      stepAll(Object.values(p), dt)
      draw()
      const settled = p.x.still(1) && p.y.still(1) && p.s.still(0.004)
      if (!closing && !home && (settled || t > 1.1)) {
        home = true
        setLanded(true)
      }
      if (closing && (settled || t > 0.6)) {
        off()
        finish()
      }
    })
    return off
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [closing])

  /* Escape puts it back; a new screen takes it away at once */
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape') closeCard()
    }
    const gone = () => finish()
    addEventListener('keydown', key)
    addEventListener('hashchange', gone)
    return () => {
      removeEventListener('keydown', key)
      removeEventListener('hashchange', gone)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <div className="hc-layer" data-state={state} data-still={reduce ? '' : undefined}>
      {/* only a press that starts on the backdrop closes: the press that opened the card may end over it */}
      <div
        className="hc-backdrop"
        aria-hidden="true"
        onPointerDown={() => (down.current = true)}
        onClick={() => {
          if (down.current) closeCard()
          down.current = false
        }}
      />
      <div ref={fly} className="hc-fly" role="dialog" aria-modal="true" aria-label={card.label} tabIndex={-1} style={{ '--w': `${size.w}px`, '--h': `${size.h}px` } as CSSProperties}>
        <HoloCard ref={holo} foil={card.foil} edge={card.edge} active={landed}>
          {card.face}
        </HoloCard>
      </div>
      <button className="pill hc-done" onClick={closeCard}>
        Put it back
      </button>
    </div>
  )
}
