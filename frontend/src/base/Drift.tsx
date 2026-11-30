/**
 * A devault drift asset (tools/ascii-assets, public/assets/ascii/): a short MP4 loop on black, or its still.
 * A loop's black drops out through one SVG filter (`#drift-alpha`: alpha from brightness), not a blend mode: a blend
 * only reaches as far as the nearest stacking context, and the top bar and the tilting cards each make one, so
 * `screen` there left a black box. The filter works inside any of them. Stills are already transparent WebP.
 *
 * A loop plays only while it can be seen: on screen, in a visible tab, and `on`. Otherwise it holds its frame, so an
 * always-on loop (the top-left mark) costs nothing while you look elsewhere. Reduced motion never mounts a video: the
 * poster stands in, a frame of the same loop.
 */
import { useEffect, useRef, useState, type CSSProperties, type SyntheticEvent } from 'react'
import { cx } from './cx'
import { look } from './look'
import { useTrack } from './store'

const BASE = '/assets/ascii/'
/** Alpha from brightness, a little over 1 so mid-grey trail pixels stay visible, minus a floor so codec noise in the
 *  black never shows as haze. Colour is kept as it is. Added to the page once, on first use. */
function ensureFilter() {
  if (typeof document === 'undefined' || document.getElementById('drift-alpha')) return
  const box = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  box.setAttribute('aria-hidden', 'true')
  box.setAttribute('style', 'position:absolute;width:0;height:0;overflow:hidden')
  box.innerHTML = '<filter id="drift-alpha" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="1.12 0 0 0 0  0 1.12 0 0 0  0 0 1.12 0 0  0.9 0.9 0.9 0 -0.06"/></filter>'
  document.body.appendChild(box)
}

const still = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches

/** Marks a drift as drawn (`data-ready`), so CSS can hide what it replaces (the vector mark) only once it is really there.
 *  A data attribute, not a class: React rewrites className when `on` flips, and would drop it. */
const ready = (e: SyntheticEvent<HTMLElement>) => {
  e.currentTarget.dataset.ready = ''
}

export default function Drift({ id, loop = true, on = true, anyLook, className, style }: {
  /** the recipe id in tools/ascii-assets/recipes.json */
  id: string
  /** false for a still recipe (1x and 2x WebP); true for a loop (MP4 and its poster) */
  loop?: boolean
  /** a loop that is mounted but should hold still (a card that is not hovered, a logo variant without the mascot) */
  on?: boolean
  /** the Studio shows every asset whatever the look; everywhere else a drift exists only in the ASCII look, so the
   *  other looks never fetch it */
  anyLook?: boolean
  className?: string
  style?: CSSProperties
}) {
  useTrack(look)
  const [reduce] = useState(still)
  useState(ensureFilter)
  if (!anyLook && look.look !== 'ascii') return null
  if (!loop) return <img className={cx('drift', className)} style={style} src={`${BASE}${id}.webp`} srcSet={`${BASE}${id}.webp 1x, ${BASE}${id}@2x.webp 2x`} alt="" aria-hidden="true" decoding="async" draggable={false} onLoad={ready} />
  if (reduce) return <img className={cx('drift', 'drift-black', className)} style={style} src={`${BASE}${id}-poster.webp`} alt="" aria-hidden="true" decoding="async" draggable={false} onLoad={ready} />
  return <Loop id={id} on={on} className={className} style={style} />
}

function Loop({ id, on, className, style }: { id: string; on: boolean; className?: string; style?: CSSProperties }) {
  const v = useRef<HTMLVideoElement>(null)
  const want = useRef(on)
  want.current = on
  const seen = useRef(true)

  const sync = () => {
    const el = v.current
    if (!el) return
    const play = want.current && seen.current && document.visibilityState !== 'hidden'
    if (play && el.paused) el.play()?.catch(() => {})
    else if (!play && !el.paused) el.pause()
  }

  useEffect(() => {
    const el = v.current
    if (!el) return
    const io = typeof IntersectionObserver !== 'undefined'
      ? new IntersectionObserver(([e]) => { seen.current = !!e?.isIntersecting; sync() })
      : null
    io?.observe(el)
    document.addEventListener('visibilitychange', sync)
    sync()
    return () => {
      io?.disconnect()
      document.removeEventListener('visibilitychange', sync)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(sync, [on])

  return (
    <video
      ref={v}
      className={cx('drift', 'drift-black', className)}
      style={style}
      src={`${BASE}${id}.mp4`}
      poster={`${BASE}${id}-poster.webp`}
      muted
      loop
      playsInline
      preload="metadata"
      disablePictureInPicture
      aria-hidden="true"
      tabIndex={-1}
      onLoadedData={ready}
    />
  )
}

/**
 * A card back: the loop's own poster at rest, the loop while the card it sits in is hovered or focused (same frame, so
 * the swap never shifts). The video mounts on the first hover only, so a grid of card backs loads one small image each;
 * only the card under the pointer plays. Reduced motion keeps the poster.
 */
export function BackDrift({ loop = 'card-back-drift-loop', anyLook, className }: { loop?: string; anyLook?: boolean; className?: string }) {
  useTrack(look)
  const box = useRef<HTMLSpanElement>(null)
  const [hot, setHot] = useState(false)
  const [woke, setWoke] = useState(false)
  useState(ensureFilter)
  const shown = anyLook || look.look === 'ascii'
  useEffect(() => {
    /* the card it belongs to: the nearest [data-drift-host], else its parent */
    const host = box.current?.closest('[data-drift-host]') ?? box.current?.parentElement
    if (!host) return
    const on = () => {
      setWoke(true)
      setHot(true)
    }
    const off = () => setHot(false)
    host.addEventListener('pointerenter', on)
    host.addEventListener('pointerleave', off)
    host.addEventListener('focusin', on)
    host.addEventListener('focusout', off)
    return () => {
      host.removeEventListener('pointerenter', on)
      host.removeEventListener('pointerleave', off)
      host.removeEventListener('focusin', on)
      host.removeEventListener('focusout', off)
    }
  }, [shown])
  if (!shown) return null
  return (
    <span ref={box} className={cx('back-drift', className)} data-hot={hot || undefined} aria-hidden="true">
      <img className="drift drift-black bd-still" src={`${BASE}${loop}-poster.webp`} alt="" loading="lazy" decoding="async" draggable={false} />
      {woke && !still() && <Drift id={loop} on={hot} anyLook className="bd-loop" />}
    </span>
  )
}
