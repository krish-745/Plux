'use client'
/*
 * EmptyState: what a place looks like before it has anything in it. One small drawn object that says what will
 * arrive here, one title, one line on how it fills, and at most one action. The object is ink line geometry with a
 * single warm accent (the thing that is missing, or the light it will sit in).
 *
 * Motion: the scene puts itself together once as it appears (under 600 ms, staggered by part, then the words),
 * and holds still. Hover (pointer devices only) gives it one small gesture that hints at what fills it: the tray's
 * card lifts, the deck fans, the trail's dots light up toward the slot, the list ticks its first row, the plug reaches for its socket. Entrance and
 * hover live on nested groups (`.es-in` outside, `.es-hv` inside), so they never fight over one property.
 * Reduced motion: the scene is simply there, still.
 */
import { useId, type CSSProperties, type ReactNode } from 'react'
import './empty-state.css'

export type Scene = 'tray' | 'deck' | 'trail' | 'list' | 'search' | 'lock' | 'results' | 'clear' | 'offline'

// Stops along the trail, from its start dot toward the empty slot. Each one is its own circle so it can land in turn.
const TRAIL: [number, number][] = [
  [31, 62],
  [42, 57],
  [53, 51],
  [64, 46],
  [75, 41],
  [85, 35],
  [93, 29]
]
const at = (i: number) => ({ '--i': i }) as CSSProperties

function Art({ scene }: { scene: Scene }) {
  // One id per drawing for its glow and clip, so two trays on a page never share a gradient.
  const id = `es-g${useId().replace(/:/g, '')}`
  switch (scene) {
    case 'tray':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <defs>
            <radialGradient id={id} cx="50%" cy="100%" r="70%">
              <stop offset="0" stopColor="var(--warm)" stopOpacity="0.5" />
              <stop offset="1" stopColor="var(--warm)" stopOpacity="0" />
            </radialGradient>
            <clipPath id={`${id}c`}>
              <rect x="0" y="-40" width="120" height="96" />
            </clipPath>
          </defs>
          <g className="es-in es-in-glow">
            <ellipse className="es-glow" cx="60" cy="56" rx="40" ry="18" style={{ fill: `url(#${id})` }} />
          </g>
          <g clipPath={`url(#${id}c)`}>
            <g className="es-in es-in-card">
              <g className="es-hv es-hv-card">
                <rect className="es-card" x="43" y="14" width="34" height="48" rx="4" />
                <path className="es-dim" d="M50 25h20M50 32h14M50 39h17" />
              </g>
            </g>
          </g>
          <path className="es-front" d="M20 56h80l-7 18a4 4 0 0 1-3.7 2.5H30.7A4 4 0 0 1 27 74z" />
        </svg>
      )
    case 'deck':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <g className="es-in es-in-c1">
            <g className="es-hv es-hv-c1">
              <rect className="es-sheet" x="44" y="16" width="32" height="46" rx="4" />
            </g>
          </g>
          <g className="es-in es-in-c2">
            <g className="es-hv es-hv-c2">
              <rect className="es-sheet" x="44" y="16" width="32" height="46" rx="4" />
            </g>
          </g>
          <g className="es-in es-in-c3">
            <g className="es-hv es-hv-c3">
              <rect className="es-sheet es-top" x="44" y="16" width="32" height="46" rx="4" />
              <circle className="es-accent" cx="68" cy="24" r="2.5" />
              <path className="es-dim" d="M51 40h18M51 46h12" />
            </g>
          </g>
          <path className="es-line" d="M30 74h60" />
        </svg>
      )
    case 'trail':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <g className="es-in es-in-from">
            <circle className="es-from" cx="18" cy="64" r="4.5" />
            <circle className="es-accent" cx="18" cy="64" r="2" />
          </g>
          {TRAIL.map(([x, y], i) => (
            <g key={x} className="es-in es-in-dot" style={at(i)}>
              <circle className="es-dot" cx={x} cy={y} r="1.7" />
            </g>
          ))}
          <g className="es-in es-in-slot">
            <g className="es-hv es-hv-slot">
              <circle className="es-slot" cx="102" cy="22" r="9" />
            </g>
          </g>
        </svg>
      )
    case 'list':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          {[18, 38, 58].map((y, i) => (
            <g key={y} className="es-in es-in-row" style={at(i)}>
              <g className="es-hv es-hv-row">
                <rect className="es-box" x="26" y={y} width="10" height="10" rx="2.5" />
                <path className="es-bar-line" d={`M44 ${y + 5}h${[50, 38, 44][i]}`} />
              </g>
            </g>
          ))}
          <path className="es-tick" pathLength={1} d="M28.5 23.2l2.4 2.4 4.6-5" />
        </svg>
      )
    case 'search':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          {[26, 38, 50, 62].map((y, i) => (
            <g key={y} className="es-in es-in-ln" style={at(i)}>
              <path className="es-faint" d={`M22 ${y}h${[50, 36, 44, 28][i]}`} />
            </g>
          ))}
          <g className="es-in es-in-lens">
            <g className="es-hv es-hv-lens">
              <circle className="es-glass" cx="76" cy="40" r="14" />
              <path d="M86 50l10 10" />
              <path className="es-glint" d="M69 37a8 8 0 0 1 5-5" />
            </g>
          </g>
        </svg>
      )
    case 'lock':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <g className="es-hv es-hv-lock">
            <g className="es-in es-in-shackle">
              <path d="M48 38v-8a12 12 0 0 1 24 0v8" />
            </g>
            <g className="es-in es-in-body">
              <rect className="es-body" x="40" y="38" width="40" height="32" rx="6" />
              <circle className="es-accent" cx="60" cy="52" r="3" />
              <path className="es-accent-line" d="M60 55v6" />
            </g>
          </g>
        </svg>
      )
    case 'results':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <path className="es-line" d="M22 70h76" />
          <g className="es-hv es-hv-fill">
            <rect className="es-fill" x="52" y="26" width="16" height="44" rx="3" />
          </g>
          {[
            [30, 30],
            [52, 44],
            [74, 22]
          ].map(([x, h], i) => (
            <g key={x} className="es-in es-in-bar" style={at(i)}>
              <rect className="es-bar" x={x} y={70 - h!} width="16" height={h} rx="3" />
            </g>
          ))}
        </svg>
      )
    case 'offline':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <g className="es-in es-in-socket">
            <rect className="es-body" x="74" y="28" width="30" height="28" rx="6" />
            <path className="es-accent-line" d="M74 36h7M74 48h7" />
          </g>
          <g className="es-in es-in-plug">
            <g className="es-hv es-hv-plug">
              <path className="es-dim" d="M8 42h16" />
              <rect className="es-sheet" x="24" y="32" width="24" height="20" rx="5" />
              <path d="M48 36h10M48 48h10" />
            </g>
          </g>
        </svg>
      )
    case 'clear':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <g className="es-hv es-hv-echo">
            <circle className="es-echo" cx="60" cy="42" r="22" />
          </g>
          <g className="es-in es-in-ring">
            <circle className="es-ring" cx="60" cy="42" r="22" />
          </g>
          <path className="es-tick es-tick-on" pathLength={1} d="M50 42.5l7 7 13-14" />
        </svg>
      )
  }
}

export function EmptyState({
  scene,
  title,
  children,
  action,
  size = 'full',
  className,
  live
}: {
  scene: Scene
  title?: ReactNode
  /** The one line: how this place fills. */
  children?: ReactNode
  /** One action at most: a pill or link. */
  action?: ReactNode
  /** `inline` sits in a row beside its line, for a small slot inside a list or tile. */
  size?: 'full' | 'inline'
  className?: string
  /** Announce it (a list that just emptied). */
  live?: boolean
}) {
  return (
    <div className={`es es-${scene} es-${size}${className ? ` ${className}` : ''}`} role={live ? 'status' : undefined}>
      <div className="es-art">
        <Art scene={scene} />
      </div>
      <div className="es-words">
        {title && <b className="es-title">{title}</b>}
        {children && <p className="es-line-text">{children}</p>}
        {action && <div className="es-act">{action}</div>}
      </div>
    </div>
  )
}

export default EmptyState
