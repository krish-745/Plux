/* The wireframe kit: grey primitives on the app's type, spacing and easing (wires.css). */
import type { CSSProperties, ReactNode } from 'react'

export type FrameKind = 'pill' | 'rail' | 'tabs' | 'none'
export const TABS = ['Today', 'Plan', 'Board', 'Arena', 'Notebook', 'You'] as const

export interface Variant {
  name: string
  /** The axis this variant explores, in a phrase */
  axis: string
  /** Draw without the app frame (a full-screen moment) */
  bare?: boolean
  render: () => ReactNode
}
export interface Screen {
  id: string
  label: string
  /** Which nav tab is lit */
  tab: (typeof TABS)[number]
  variants: Variant[]
}

type P = { children?: ReactNode; className?: string; style?: CSSProperties }
const cx = (...c: (string | false | undefined)[]) => c.filter(Boolean).join(' ')

/** Rises in with the page's stagger; `i` is its place in the order */
export function In({ i = 0, children, className, style, as: As = 'div' }: P & { i?: number; as?: 'div' | 'section' | 'li' | 'span' }) {
  return <As className={cx('in', className)} style={{ ...style, ['--i' as string]: i }}>{children}</As>
}

export const Ico = ({ round }: { round?: boolean }) => <i className={cx('ico', round && 'round')} aria-hidden />

export function Ph({ label, h = 120, w, r, style }: { label?: string; h?: number | string; w?: number | string; r?: number; style?: CSSProperties }) {
  return (
    <div className="ph" style={{ height: h, width: w, borderRadius: r, ...style }}>
      <svg preserveAspectRatio="none" viewBox="0 0 100 100" aria-hidden><line x1="0" y1="0" x2="100" y2="100" vectorEffect="non-scaling-stroke" /><line x1="100" y1="0" x2="0" y2="100" vectorEffect="non-scaling-stroke" /></svg>
      {label && <span>{label}</span>}
    </div>
  )
}

export const Plux = ({ size = 40 }: { size?: number }) => <span className="plux" style={{ ['--sz' as string]: `${size}px` }} aria-label="Plux"><i /></span>

export const Dots = ({ n, of = 4 }: { n: number; of?: number }) => (
  <span className="dots" aria-label={`${n} of ${of}`}>{Array.from({ length: of }, (_, i) => <i key={i} data-on={i < n ? '' : undefined} />)}</span>
)

export const Bar = ({ v, w }: { v: number; w?: number | string }) => <div className="bar" style={{ width: w }}><i style={{ width: `${v}%` }} /></div>

export function Ring({ v, size = 64, stroke = 6, children }: { v: number; size?: number; stroke?: number; children?: ReactNode }) {
  const r = (size - stroke) / 2
  const c = 2 * Math.PI * r
  return (
    <span style={{ position: 'relative', width: size, height: size, display: 'inline-grid', placeItems: 'center', flex: 'none' }}>
      <svg width={size} height={size} style={{ position: 'absolute', inset: 0, transform: 'rotate(-90deg)' }} aria-hidden>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--w-3)" strokeWidth={stroke} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--w-text)" strokeWidth={stroke} strokeLinecap="round" strokeDasharray={`${(c * v) / 100} ${c}`} />
      </svg>
      <span className="num" style={{ position: 'relative', fontSize: size / 4, fontWeight: 700 }}>{children ?? `${v}%`}</span>
    </span>
  )
}

export type CardState = 'proven' | 'shaky' | 'fading' | 'progress' | 'new'
const STATE: Record<CardState, string> = { proven: 'Proven', shaky: 'Shaky', fading: 'Fading in 2 days', progress: 'In progress', new: 'Not started' }
export function Tile({ t, s = 'new', big, w, n, children }: { t: string; s?: CardState; big?: boolean; w?: number; n?: number; children?: ReactNode }) {
  return (
    <div className={cx('tile', big && 'big')} data-state={s} style={w ? { ['--tw' as string]: `${w}px` } : undefined}>
      <div className="art" />
      <div className="t">{t}</div>
      <div className="row" style={{ ['--g' as string]: '6px' }}>
        <span className="st grow">{STATE[s]}</span>
        {n !== undefined && <Dots n={n} />}
      </div>
      {children}
    </div>
  )
}

/** A designer's note pinned to the idea it explains (N toggles them) */
export const Pin = ({ n, children, style, float }: { n: number | string; children: ReactNode; style?: CSSProperties; float?: boolean }) => (
  <span className={cx('pin', float && 'float')} style={style}><b>{n}</b>{children}</span>
)

/** Real sample data, from the /mvp seed (one student aiming at Backend engineer) */
export const D = {
  aim: 'Backend engineer',
  aimLong: 'Backend at a product company, by August 2027',
  ready: 34,
  likely: '61–74%',
  streak: 6,
  points: 340,
  next: { card: 'Recursion', what: 'Keep your Recursion card', why: 'It fades in 2 days, and Search trees and Graphs both stand on it.', min: 10 },
  alts: [
    { what: 'Finish Search trees', why: 'Halfway there; one walk-through left', min: 10 },
    { what: 'Five timed array questions', why: 'Practice for Friday’s quiz', min: 5 },
  ],
  changes: [
    { state: 'applied' as const, what: 'Moved Graphs after Search trees', why: 'You missed two tree checks this week' },
    { state: 'proposed' as const, what: 'Add a timed-sets block on Thursdays?', why: 'Your quiz scores drop when the clock runs' },
    { state: 'applied' as const, what: 'CS 201 now counts toward Databases', why: 'The institute updated the course map' },
  ],
  coming: [
    { when: 'Tonight', what: '2 cards to review', meta: '8 min' },
    { when: 'Fri', what: 'CS 201 quiz: trees and heaps', meta: 'In 3 days' },
    { when: 'Sun', what: 'Arrays starts to fade', meta: 'Review in 5 days' },
    { when: 'Yesterday', what: 'Plux moved Graphs', meta: 'See why' },
  ],
  hand: [
    { t: 'Recursion', s: 'fading' as const, n: 2 },
    { t: 'Search trees', s: 'progress' as const, n: 1 },
    { t: 'Arrays', s: 'proven' as const, n: 4 },
    { t: 'Scheduling', s: 'progress' as const, n: 1 },
    { t: 'Code review', s: 'proven' as const, n: 3 },
  ],
  journeys: [
    { aim: 'Backend engineer', v: 34, trend: '+3 this week' },
    { aim: 'Product founder', v: 12, trend: 'No change' },
  ],
  warmup: { q: 'What stops a recursive function from calling itself forever?', opts: ['A base case', 'A global counter', 'The compiler'] },
}
