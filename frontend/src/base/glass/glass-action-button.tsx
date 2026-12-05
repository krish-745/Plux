'use client'
// From Liquid Glass UI (MIT, © 2026 Bilal Abdullah Gürşen, github.com/bilalgursen/liquid-glass; see frontend/LICENSE). Adapted for Funda.

// GlassActionButton — a button for one async action, whose arrow is a separate glass droplet.
// Press it and the droplet melts into the body (the kit's one gooey effect) and stays merged
// while the action runs and after it succeeds:
//
//   idle      [ Deploy ]  ( → )      the arrow floats apart as a droplet
//   pending   [ Deploying     ◌ ]    merged; a spinner turns where the arrow was
//   success   [ Deployed      ✓ ]    still merged; a check draws itself in, and the glass
//                                    swells, stretching the label with it. It
//                                    stays swollen until the label is in, waits, then lets go
//
//   <GlassActionButton
//     material="tinted"
//     className="bg-neutral-900 text-white"
//     pendingLabel="Deploying"
//     successLabel="Deployed"
//     onAction={deploy}            // return the promise: pending lasts until it settles
//   >
//     Deploy
//   </GlassActionButton>
//
// If the action throws, the droplet splits off again and `onActionError` is called.
// `resetAfter` (ms) splits it off again after a success; by default it stays merged.
// Change `resetKey` to split it off yourself ("Start over"): the button stays mounted, so
// the droplet springs out and the label morphs back instead of snapping.
// A label that is plain text changes letter by letter, each coming out of a blur and the dark;
// any other label rises in as one piece.
//
// `sweep` is for the one action that turns the whole page (Publish, Pay, Sign in): the page leans
// in towards where the band will come from (the top of the screen, unless `from` says otherwise)
// while the action runs, and when it succeeds a band of colour crosses the screen with the next
// page behind it. It is `sweepPage` of glass-sweep.ts, called from the button, which is left as
// it is, live, while the page leans in:
//
//   <GlassActionButton
//     pendingLabel="Publishing"
//     successLabel="Published"
//     onAction={publish}                                   // what the page waits on
//     sweep={{ change: () => router.push('/published') }}  // what turns it; `from` and `colors` too
//   >
//     Publish
//   </GlassActionButton>
//
// After glimm's "Publish" demo (glimm.dev, MIT, Noman Ijaz), the one captioned "Click Publish":
// its button calls the page effect with the button's middle (`at`; here it is where the band
// comes from, as `sweepFrom` gives it), the request (`work`) and the route change (`change`), and shows "Publishing" and a spinner meanwhile. That effect is the one
// glass-sweep.ts is ported from, so nothing of it is written again here: this file hands the
// sweep its own action as the work, and lands its success inside the change.
// Without WebGL2 it is a plain button with a divider. COPY VERBATIM. MIT.

import { useEffect, useRef, useState, type ButtonHTMLAttributes, type CSSProperties, type ReactNode } from 'react'
import { flushSync } from 'react-dom'
import Icon from '../Icon'

import { GlassLayer, type GlassMaterial } from './glass-layer'
import { sweepFrom, sweepPage, type SweepFrom, type SweepLook } from './glass-sweep'

export type GlassActionState = 'idle' | 'pending' | 'success'

/** The page's turn on a success: `sweepPage`'s own options, with the action as its work. */
export type GlassActionSweep = {
  /**
   * Turns the page as the band leaves: a navigation, or a state update (flushed for you). It runs
   * inside a view transition, so the new page has to be there when it returns or resolves.
   * Left out, the band crosses the page as it is, and the button's success is what has changed.
   */
  change?: () => unknown
  /** Where the band comes from: a side of the screen, or `center`, a ring out of the button. Default: `SWEEP.from`. */
  from?: SweepFrom
  /** Four colours of your own (hex), from the back of the band's wake to its front; `null` is the kit's palette. Default: `SWEEP.colors`. */
  colors?: readonly string[] | null
  /** What crosses the screen: `wave`, or `band`, the band of colour that came before it. Default: `SWEEP.look`. */
  look?: SweepLook
}

export type GlassActionButtonProps = {
  /** The idle label; also the button's accessible name. */
  children: ReactNode
  /** Runs on press. Return a promise to stay pending until it settles. */
  onAction: () => unknown
  /** Called when `onAction` throws or rejects; the button returns to idle. */
  onActionError?: (error: unknown) => void
  /** Label while `onAction` runs. Default: the idle label. */
  pendingLabel?: ReactNode
  /** Label after `onAction` succeeds. Default: the idle label. */
  successLabel?: ReactNode
  /** Milliseconds after a success before the droplet splits off again. 0 (default) stays merged. */
  resetAfter?: number
  /** Change it to return to idle: the droplet splits off again, and a running action's result is dropped. */
  resetKey?: unknown
  /** The droplet's idle icon. Default: an arrow. */
  icon?: ReactNode
  /**
   * Turn the page on a success: the page leans in towards the button while the action runs (a
   * second and a half at the least, `SWEEP.gather`), then a band of colour crosses the screen and
   * the success lands behind it, with whatever `change` did to the page. `true` is the band alone.
   * Where no sweep can play (reduced motion, no WebGL, no view transitions) the button behaves as
   * it does without it, and `change` is still called. One per app, not one per button.
   */
  sweep?: boolean | GlassActionSweep
  material?: GlassMaterial
  size?: 'sm' | 'md' | 'lg'
  /** Clear glass: how much tint covers the backdrop (0–1). */
  tint?: number
  className?: string
} & Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'children' | 'className' | 'onClick'>

// The droplet is as tall as the button. Apart, the body keeps 1.625 × that free at its end
// (droplet + gap); merged, just the icon's slot (below). The difference is a spacer that springs
// closed (a child, so the glass re-reading the host's colours never cuts its transition).
const sizes = {
  sm: { host: 'tw:h-8 tw:pl-4 tw:text-[13px]', drop: 'tw:size-8 tw:[&_svg]:size-3.5', apart: 52, merged: 30, cap: 32 },
  md: { host: 'tw:h-10 tw:pl-5 tw:text-sm', drop: 'tw:size-10 tw:[&_svg]:size-4', apart: 65, merged: 36, cap: 40 },
  lg: { host: 'tw:h-12 tw:pl-6 tw:text-[15px]', drop: 'tw:size-12 tw:[&_svg]:size-[18px]', apart: 78, merged: 42, cap: 48 },
}
// Merged, the icon is no longer a droplet of its own: it sits by the label as an icon in a
// button does. What is drawn of it ends 5/6 of the left padding from the edge (16 → 13,
// 20 → 17, 24 → 20: a round end needs less room beside an icon than beside text) and starts a
// third of the left padding after the label. `merged` is that slot, measured on the icon's box
// (what is drawn sits an eighth of it inside); the icon moves this far in from the droplet's centre.
const MERGED_SHIFT = 3

const fallback: Record<GlassMaterial, string> = {
  // Text follows the glass's own tone once it draws, so it reads on any backdrop.
  clear:
    'tw:border tw:border-black/10 tw:bg-white/60 tw:text-neutral-900 tw:shadow-sm tw:[backdrop-filter:var(--glass-blur)] tw:dark:border-white/15 tw:dark:bg-white/10 tw:dark:text-white tw:data-[glass-tone=dark]:text-white tw:data-[glass-tone=light]:text-neutral-900',
  tinted: '',
}

// Letter by letter: each letter takes 0.4s and starts 0.01s after the one before it.
const LETTER = { duration: 0.4, gap: 0.01 }
// A label in one piece takes 0.38s (glass-in); the check has drawn itself 0.54s in (glass-draw).
const RISE = 0.38
const CHECK = 0.54
// On a success the glass stays swollen until the label and the check are in, and this much longer (seconds).
const SUCCESS_WAIT = 0.6
const LETTERS_CSS = `
@keyframes glass-letter{from{opacity:0;filter:blur(10px) brightness(0)}}
[data-glass-letter]{animation:glass-letter .4s ease-out both;animation-delay:calc(var(--glass-c,0) * .01s)}
@media (prefers-reduced-motion:reduce){[data-glass-letter]{animation:none}}
`

// The label's box fades out at its edges instead of cutting what is in it (a letter's blur).
const fade = (to: string) => `linear-gradient(${to},transparent,#000 8px,#000 calc(100% - 8px),transparent)`
const LABEL_MASK: CSSProperties = {
  maskImage: `${fade('to right')},${fade('to bottom')}`,
  maskComposite: 'intersect',
  WebkitMaskImage: `${fade('to right')},${fade('to bottom')}`,
  WebkitMaskComposite: 'source-in',
}

// When the action succeeds the glass swells once (GlassLayer's `pulse`): the label and the icon stretch with it.
const BEND: CSSProperties = { scale: 'var(--glass-bend, 1)' }

const ease = 'tw:duration-300 tw:ease-[cubic-bezier(.2,.8,.2,1)] tw:motion-reduce:transition-none'

// Funda: the arrow, the spinner and the check are the Plux set, through <Icon>.
const Arrow = () => <Icon name="arrow" size={18} />
const Spinner = () => (
  <span data-glass-spin="" style={{ display: 'inline-flex' }}>
    <Icon name="cycle" size={18} />
  </span>
)
const Check = () => (
  <span data-glass-in="" style={{ display: 'inline-flex' }}>
    <Icon name="check" size={18} />
  </span>
)

export function GlassActionButton({
  children,
  onAction,
  onActionError,
  pendingLabel,
  successLabel,
  resetAfter = 0,
  resetKey,
  icon,
  sweep = false,
  material = 'clear',
  size = 'md',
  tint,
  disabled = false,
  className = '',
  type = 'button',
  ...rest
}: GlassActionButtonProps) {
  const s = sizes[size]
  const [state, setState] = useState<GlassActionState>('idle')
  // Swaps animate only after the first press, never on page load.
  const [touched, setTouched] = useState(false)
  const [labelWidth, setLabelWidth] = useState<number>()
  // Counts the successes: each one makes the glass swell once (GlassLayer's `pulse`).
  const [landed, setLanded] = useState(0)
  const sizer = useRef<HTMLSpanElement>(null)
  const alive = useRef(true)

  const label = state === 'pending' ? (pendingLabel ?? children) : state === 'success' ? (successLabel ?? children) : children

  // The label's width springs to fit the new text (the sizer holds it, unclipped).
  useEffect(() => {
    const el = sizer.current
    if (!el) return
    const ro = new ResizeObserver(() => setLabelWidth(el.offsetWidth))
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  useEffect(() => {
    alive.current = true
    return () => {
      alive.current = false
    }
  }, [])

  useEffect(() => {
    if (state !== 'success' || !resetAfter) return
    const id = setTimeout(() => setState('idle'), resetAfter)
    return () => clearTimeout(id)
  }, [state, resetAfter])

  // A new `resetKey` returns to idle from wherever the button is. The action that was
  // running is not cancelled, but its result no longer reaches the button.
  const runId = useRef(0)
  const lastKey = useRef(resetKey)
  useEffect(() => {
    if (Object.is(lastKey.current, resetKey)) return
    lastKey.current = resetKey
    runId.current++
    setState('idle')
  }, [resetKey])

  const run = (host: HTMLButtonElement) => {
    if (state !== 'idle' || disabled) return
    const id = ++runId.current
    const current = () => alive.current && id === runId.current
    setTouched(true)
    setState('pending')
    // (An action that throws at once fails as one whose promise rejects does.)
    const work = new Promise<unknown>((done) => done(onAction()))
    const land = () => {
      if (!current()) return
      setState('success')
      setLanded((n) => n + 1)
    }
    const fail = (error: unknown) => {
      if (current()) setState('idle')
      onActionError?.(error)
    }
    const turn = sweep === true ? {} : sweep || null
    if (!turn) return void work.then(land, fail)
    // The page turns on the success: it lands inside the sweep's change, with the caller's own,
    // so that it is behind the band and not ahead of it. The updates are flushed there and then:
    // the new page has to be there when the change returns.
    const change = () => {
      let turned: unknown
      flushSync(() => {
        land()
        turned = turn.change?.()
      })
      return turned
    }
    // A failed action lets the page go by itself (`sweepPage` does that); the button is told here.
    if (sweepPage({ ...sweepFrom(host, turn.from), colors: turn.colors, look: turn.look, work, change })) work.catch(fail)
    else work.then(change, fail)
  }

  const swap = touched ? { 'data-glass-in': '' } : {}
  // Plain text changes letter by letter: each letter is its own element, in a queue.
  const spelled = typeof label === 'string'
  // How long the success swell holds: the label's own entrance (the check's, if longer), then the wait.
  const entrance = !touched ? 0 : spelled ? LETTER.duration + LETTER.gap * Math.max(0, Array.from(label).length - 1) : RISE
  const swollen = Math.max(entrance, touched ? CHECK : 0) + SUCCESS_WAIT
  return (
    <button
      type={type}
      data-glass-host=""
      data-state={state}
      aria-busy={state === 'pending'}
      aria-disabled={state !== 'idle' || undefined}
      disabled={disabled}
      onClick={(event) => run(event.currentTarget)}
      style={{ paddingRight: s.merged }}
      className={`tw:inline-flex tw:shrink-0 tw:cursor-pointer tw:items-center tw:rounded-full tw:font-semibold tw:whitespace-nowrap tw:outline-none tw:select-none tw:focus-visible:ring-2 tw:focus-visible:ring-(--accent) tw:focus-visible:ring-offset-2 tw:disabled:cursor-not-allowed tw:disabled:opacity-40 tw:aria-disabled:cursor-default ${s.host} ${fallback[material]} ${className}`}
      {...rest}
    >
      <GlassLayer material={material} tint={tint} droplet={state === 'idle' ? 'apart' : 'merged'} pulse={landed} pulseHold={swollen} />
      <style href="liquid-glass-letters" precedence="default">
        {LETTERS_CSS}
      </style>
      {/* The label's box is 16px larger than the text on every side and fades out over its outer
          8px: a letter's blur has room, and is never cut off at a hard edge. */}
      <span aria-hidden className={`tw:relative tw:-m-4 tw:box-content tw:inline-flex tw:overflow-hidden tw:p-4 tw:transition-[width] ${ease}`} style={{ width: labelWidth, ...LABEL_MASK, ...BEND }}>
        <span ref={sizer} className="tw:invisible tw:absolute">
          {label}
        </span>
        {spelled ? (
          <span key={state}>
            {Array.from(label, (char, i) => (
              <span key={i} {...(touched ? { 'data-glass-letter': '' } : {})} style={{ '--glass-c': i } as CSSProperties}>
                {char}
              </span>
            ))}
          </span>
        ) : (
          <span key={state} {...swap}>
            {label}
          </span>
        )}
      </span>
      <span aria-hidden className={`tw:shrink-0 tw:transition-[width] ${ease}`} style={{ width: state === 'idle' ? s.apart - s.merged : 0 }} />
      {/* Divider for the plain CSS look; hidden once the glass draws the droplet itself. */}
      {state === 'idle' && (
        <span aria-hidden data-glass-fallback="" className="tw:pointer-events-none tw:absolute tw:inset-y-2 tw:w-px tw:bg-current tw:opacity-20" style={{ right: s.cap }} />
      )}
      <span aria-hidden data-glass-drop="" className={`tw:pointer-events-none tw:absolute tw:top-0 tw:right-0 tw:flex tw:items-center tw:justify-center tw:transition-[translate] tw:[&_svg]:shrink-0 ${ease} ${s.drop}`} style={{ ...BEND, translate: state === 'idle' ? undefined : `${-MERGED_SHIFT}px` }}>
        <span key={state} className="tw:flex" {...swap}>
          {state === 'pending' ? <Spinner /> : state === 'success' ? <Check /> : (icon ?? <Arrow />)}
        </span>
      </span>
      <span className="tw:sr-only">{children}</span>
      <span role="status" className="tw:sr-only">
        {state === 'pending' ? (pendingLabel ?? '') : state === 'success' ? (successLabel ?? '') : ''}
      </span>
    </button>
  )
}

export default GlassActionButton
