/**
 * Opening a card: it lifts out of wherever it sits (a grid, a pile, a pack), flies to the middle of the screen on a
 * spring, leaning with its speed like a card through air, and grows to full size over a warm backdrop. Once it lands
 * it turns over to its back, its foil eases in and it follows the pointer. Putting it back flies it home, quicker and
 * without the bounce. Ported from the team's own card-pack demo (NOTICE.md): the springs, the lean and the foil's
 * timing are its numbers.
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
  /** the card's front, as it looks where it sits, drawn large. It flies out showing this. */
  front: ReactNode
  /**
   * The card's back, turned to once it lands. Drawn into a 3:4 box (width `min(320px, 100vw - 56px, (100vh - 150px) * .75)`,
   * radius 22px, `container-type: inline-size`). Its root element fills the box and paints the card's fill with
   * `background`; HoloCard lifts that fill under the foil, so text stays solid ink. Links and buttons work; a tap
   * anywhere else turns the card back over. Leave it out for a card with one side.
   */
  back?: ReactNode
  /** what a screen reader hears for the open card */
  label: string
  foil?: Foil
  edge?: string
  /** the card's rotation where it sits, degrees, so it can straighten up on the way out */
  rot?: number
  /** where it goes when put back. Defaults to `from`; null fades it out instead (a card out of a pack has no slot yet). */
  home?: Element | null
  /** the upward kick it leaves with, px/s (negative is up) */
  kick?: number
  /** a screen y below which it is still inside something (a pack's mouth): the card is cut off there until it is out */
  mouth?: () => number
  /** no backdrop of its own: something under it already hides the page */
  bare?: boolean
  /** called once it has been put away */
  onClose?: () => void
  /**
   * The plain card (ASCII look): one calm move. It travels to the middle without a kick or a bounce and turns over on the
   * way, not after landing; it does not tilt or shine once there; the page behind dims and blurs in step (plaincard.css).
   */
  calm?: boolean
}
type Opened = OpenSpec & { from: Element; n: number }

export const opened = proxy({ card: null as Opened | null, closing: false, rush: false })
let count = 0

/** opens a card from the element it sits in. Does nothing while another card is open. */
export function openCard(from: Element, spec: OpenSpec) {
  if (opened.card) return
  opened.closing = false
  opened.rush = false
  opened.card = ref({ ...spec, from, n: ++count })
}
/** the card on its way out lands now: its flight is cut to about 150ms (a skipped pack) */
export function rushCard() {
  if (opened.card) opened.rush = true
}
/** puts the open card back */
export function closeCard() {
  if (opened.card) opened.closing = true
}

/** the springs of the flight: (response, bounce). Out is the demo's card spring; home is quicker and does not bounce. */
const OUT: [number, number] = [0.55, 0.22]
/** the calm move: about 380ms to settle, no bounce */
const CALM: [number, number] = [0.38, 0]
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
const TABBABLE = 'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"]), .hc-fly'
/** a tap on these is not a tap on the card */
const OWN = 'a, button, input, select, textarea, label, [role=button]'

export default function OpenCardLayer() {
  useTrack(opened)
  const card = opened.card
  return card ? <Flight key={card.n} card={card} closing={opened.closing} /> : null
}

function Flight({ card, closing }: { card: Opened; closing: boolean }) {
  const layer = useRef<HTMLDivElement>(null)
  const fly = useRef<HTMLDivElement>(null)
  const holo = useRef<HoloHandle>(null)
  const [size] = useState(sizeOf)
  const [reduce] = useState(still)
  const [state, setState] = useState<'opening' | 'open' | 'closing'>('opening')
  const [landed, setLanded] = useState(false)
  /* reduced motion opens straight onto the back */
  const [flipped, setFlipped] = useState(() => !!card.back && still())
  const down = useRef(false)
  const springs = useRef<ReturnType<typeof makeSprings> | null>(null)
  const home = card.home === undefined ? card.from : card.home
  const fade = !home || !home.isConnected

  function makeSprings() {
    const a = startOf(card.from, size.w)
    const p = pose({ x: a.x, y: a.y, s: a.s, rz: card.rot ?? 0 }, ...(card.calm ? CALM : OUT))
    p.x.to = p.y.to = p.rz.to = 0
    p.s.to = 1
    p.y.v = card.kick ?? (card.calm ? 0 : KICK)
    return p
  }

  /* the card leaves its slot the moment its copy appears, and the slot fills again when the copy is put away */
  useLayoutEffect(() => {
    const src = card.from as HTMLElement
    src.setAttribute('data-hc-away', '')
    if (!reduce) {
      springs.current = makeSprings()
      draw()
    }
    const raf = requestAnimationFrame(() => {
      setState('open')
      /* the calm card turns over on its way to the middle, so the trip is one move */
      if (card.calm && card.back) setFlipped(true)
    })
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
    if (holo.current && !card.calm) holo.current.lean = lean(p.x.v, p.y.v)
    /* still inside a pack: cut off below its mouth, in the card's own pixels */
    if (card.mouth) {
      const bottom = innerHeight * 0.46 + p.y.x + (size.h / 2) * p.s.x
      const cut = (bottom - card.mouth()) / Math.max(0.05, p.s.x)
      el.style.clipPath = cut > 0 ? `inset(-40px -40px ${Math.min(size.h, cut).toFixed(1)}px -40px)` : ''
    }
  }

  function finish() {
    const back = home && home.isConnected ? focusable(home) : null
    opened.card = null
    opened.closing = false
    back?.focus?.({ preventScroll: true })
    card.onClose?.()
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
    let done = false
    if (closing) {
      setState('closing')
      setLanded(false)
      setFlipped(false)
      for (const s of Object.values(p)) s.set(...HOME)
      if (fade) {
        p.s.to = 0.92
        p.y.to = 24
      } else {
        const a = startOf(home!, size.w)
        p.x.to = a.x
        p.y.to = a.y
        p.s.to = a.s
        p.rz.to = card.rot ?? 0
      }
    }
    let rushed = false
    const off = onTick((dt) => {
      t += dt
      if (!closing && !rushed && opened.rush) {
        rushed = true
        for (const s of Object.values(p)) s.set(0.15, 0)
      }
      stepAll(Object.values(p), dt)
      draw()
      const settled = p.x.still(1) && p.y.still(1) && p.s.still(0.004)
      if (!closing && !done && (settled || t > 1.1)) {
        done = true
        setLanded(true)
      }
      if (closing && (settled || t > (fade ? 0.24 : 0.6))) {
        off()
        finish()
      }
    })
    return off
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [closing])

  /* once it is down it turns over */
  useEffect(() => {
    if (landed && card.back && !reduce) setFlipped(true)
  }, [landed, card.back, reduce])

  /* turned to its back, focus goes to the back's heading, so a screen reader starts at the card's name */
  useEffect(() => {
    if (!flipped || !landed) return
    const f = requestAnimationFrame(() => {
      const head = fly.current?.querySelector<HTMLElement>('.hc-back :is(h1, h2, h3, header)')
      if (!head) return
      if (!head.hasAttribute('tabindex')) head.tabIndex = -1
      head.focus({ preventScroll: true })
    })
    return () => cancelAnimationFrame(f)
  }, [flipped, landed])

  /* Escape puts it back; Tab stays inside; a new screen takes it away at once */
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key === 'Escape') return closeCard()
      if (e.key !== 'Tab' || !layer.current) return
      const all = [...layer.current.querySelectorAll<HTMLElement>(TABBABLE)].filter((el) => !el.closest('[inert]'))
      if (!all.length) return
      const i = all.indexOf(document.activeElement as HTMLElement)
      const next = e.shiftKey ? (i <= 0 ? all.length - 1 : i - 1) : i === all.length - 1 ? 0 : i + 1
      e.preventDefault()
      all[next]!.focus({ preventScroll: true })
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

  const turn = () => card.back && landed && setFlipped((f) => !f)

  return (
    <div ref={layer} className="hc-layer" data-calm={card.calm ? '' : undefined} data-state={state} data-still={reduce ? '' : undefined} data-bare={card.bare ? '' : undefined} data-fade={fade ? '' : undefined}>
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
      <div
        ref={fly}
        className="hc-fly"
        role="dialog"
        aria-modal="true"
        aria-label={card.label}
        tabIndex={-1}
        style={{ '--w': `${size.w}px`, '--h': `${size.h}px` } as CSSProperties}
        onClick={(e) => {
          const t = e.target as Element
          if (t.closest(OWN) || (e.currentTarget.querySelector('.hc') as HTMLElement | null)?.dataset.held !== undefined) return
          turn()
        }}
        onKeyDown={(e) => {
          if (e.target === e.currentTarget && (e.key === 'Enter' || e.key === ' ')) {
            e.preventDefault()
            turn()
          }
        }}
      >
        <HoloCard ref={holo} back={card.back} flipped={flipped} foil={card.foil} edge={card.edge} active={landed && !card.calm}>
          {card.front}
        </HoloCard>
      </div>
      {/* quiet and right under the card: the card is the moment, the buttons only answer it */}
      <div className="hc-acts" style={{ '--h': `${size.h}px` } as CSSProperties}>
        {card.back && (
          <button className="pill small ghosted" onClick={turn} disabled={!landed}>
            {flipped ? 'See front' : 'Turn over'}
          </button>
        )}
        <button className="pill small ghosted" onClick={closeCard}>
          Put it back
        </button>
      </div>
    </div>
  )
}
