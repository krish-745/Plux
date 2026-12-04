'use client'
/*
 * EmptyState: what a place looks like before it has anything in it. One small drawn object that says what will
 * arrive here, one title, one line on how it fills, and at most one action. The object is ink line geometry with a
 * single warm accent (the thing that is missing, or the light it will sit in).
 *
 * Motion: the scene puts itself together once as it appears (under 500 ms, staggered by part), then holds still.
 * Hover (pointer devices only) gives it one small gesture that hints at what fills it: the tray's card lifts, the
 * deck fans, the trail's dashes walk to the slot, the list ticks its first row. Reduced motion: the scene is simply
 * there, still.
 */
import { useId, type ReactNode } from 'react'
import './empty-state.css'

export type Scene = 'tray' | 'deck' | 'trail' | 'list' | 'search' | 'lock' | 'results' | 'clear'

function Art({ scene }: { scene: Scene }) {
  // One id per drawing for its glow, so two trays on a page never share a gradient.
  const id = `es-g${useId().replace(/:/g, '')}`
  switch (scene) {
    case 'tray':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <defs>
            <radialGradient id={id} cx="50%" cy="100%" r="70%">
              <stop offset="0" stopColor="var(--warm)" stopOpacity="0.55" />
              <stop offset="1" stopColor="var(--warm)" stopOpacity="0" />
            </radialGradient>
            <clipPath id={`${id}c`}>
              <rect x="0" y="-40" width="120" height="98" />
            </clipPath>
          </defs>
          <ellipse className="es-glow" cx="60" cy="56" rx="40" ry="18" style={{ fill: `url(#${id})` }} />
          <path className="es-line" d="M26 56h68" />
          <g clipPath={`url(#${id}c)`}>
            <g className="es-card">
              <rect x="43" y="14" width="34" height="48" rx="4" />
              <path d="M50 25h20M50 32h14M50 39h17" />
            </g>
          </g>
          <path className="es-front" d="M20 56h80l-7 18a4 4 0 0 1-3.7 2.5H30.7A4 4 0 0 1 27 74z" />
        </svg>
      )
    case 'deck':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <rect className="es-c es-c1" x="44" y="16" width="32" height="46" rx="4" />
          <rect className="es-c es-c2" x="44" y="16" width="32" height="46" rx="4" />
          <g className="es-c es-c3">
            <rect x="44" y="16" width="32" height="46" rx="4" />
            <circle className="es-accent" cx="68" cy="24" r="2.5" />
            <path d="M51 40h18M51 46h12" />
          </g>
          <path className="es-line" d="M30 74h60" />
        </svg>
      )
    case 'trail':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <path className="es-path" d="M18 64C36 64 38 34 60 38s30 14 40-12" />
          <circle className="es-from" cx="18" cy="64" r="3.5" />
          <circle className="es-slot" cx="100" cy="24" r="9" />
          <circle className="es-accent es-pulse" cx="18" cy="64" r="3.5" />
        </svg>
      )
    case 'list':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          {[18, 38, 58].map((y, i) => (
            <g key={y} className={`es-row es-r${i + 1}`}>
              <rect x="26" y={y} width="10" height="10" rx="2.5" />
              <path d={`M44 ${y + 5}h${[50, 38, 44][i]}`} />
            </g>
          ))}
          <path className="es-tick" pathLength={1} d="M28.5 23.5l2.4 2.4 4.6-5" />
        </svg>
      )
    case 'search':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <path className="es-line es-faint" d="M22 26h50M22 38h36M22 50h44M22 62h28" />
          <g className="es-lens">
            <circle cx="74" cy="40" r="14" />
            <path d="M84 50l10 10" />
            <circle className="es-accent es-glint" cx="69" cy="35" r="2" />
          </g>
        </svg>
      )
    case 'lock':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <path className="es-shackle" d="M48 38v-8a12 12 0 0 1 24 0v8" />
          <rect className="es-body" x="40" y="38" width="40" height="32" rx="6" />
          <path className="es-accent-line" d="M60 50v8" />
          <circle className="es-accent" cx="60" cy="50" r="3" />
        </svg>
      )
    case 'results':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <path className="es-line" d="M22 70h76" />
          {[
            [30, 30],
            [52, 44],
            [74, 22]
          ].map(([x, h], i) => (
            <rect key={x} className={`es-bar es-b${i + 1}`} x={x} y={70 - h!} width="16" height={h} rx="3" />
          ))}
          <rect className="es-fill" x="52" y="26" width="16" height="44" rx="3" />
        </svg>
      )
    case 'clear':
      return (
        <svg viewBox="0 0 120 84" aria-hidden="true">
          <circle className="es-ring es-echo" cx="60" cy="42" r="22" />
          <circle className="es-ring" cx="60" cy="42" r="22" />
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
