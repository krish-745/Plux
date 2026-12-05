/** Draws a scene's parts on the board: chalk lines and nodes, bars, cells and swatches. While the student is asked,
 * the answers are on the drawing itself: a dashed spot, a bar, a row or a column they tap, as on the original Board. */
import { useState, type CSSProperties, type KeyboardEvent } from 'react'
import { wobble } from '@/base/lesson'
import { cx } from '@/base/cx'
import { H, W, type Option, type Part } from './types'

const R = 28
function edge(p: Extract<Part, { t: 'edge' | 'slot' }>, to: { x: number; y: number }, crisp = false) {
  const dx = to.x - p.x1
  const dy = to.y - p.y1
  const len = Math.hypot(dx, dy) || 1
  const [ux, uy] = [dx / len, dy / len]
  const bow = crisp ? 0 : Math.sin(p.x1 + to.y) * 4
  const [sx, sy, ex, ey] = [p.x1 + ux * R, p.y1 + uy * R, to.x - ux * R, to.y - uy * R]
  return `M${sx} ${sy}Q${(sx + ex) / 2 - uy * bow} ${(sy + ey) / 2 + ux * bow} ${ex} ${ey}`
}

/** The drawing's own bounds, so the board shows the drawing, not the empty corners of the 640 × 380 frame. */
export function frameOf(parts: Part[], pad = 34) {
  let [x0, y0, x1, y1] = [Infinity, Infinity, -Infinity, -Infinity]
  const box = (a: number, b: number, c: number, d: number) => ((x0 = Math.min(x0, a)), (y0 = Math.min(y0, b)), (x1 = Math.max(x1, c)), (y1 = Math.max(y1, d)))
  for (const p of parts) {
    if (p.t === 'node' || p.t === 'slot') box(p.x - R, p.y - R, p.x + R, p.y + R)
    else if (p.t === 'key') box(p.x - 40, p.y - R, p.x + 40, p.y + R + 34)
    else if (p.t === 'edge') box(Math.min(p.x1, p.x2), Math.min(p.y1, p.y2), Math.max(p.x1, p.x2), Math.max(p.y1, p.y2))
    else if (p.t === 'bar') box(Math.min(p.x, Math.min(p.x, 160) - 12 - p.label.length * 8.5), p.y, Math.max(p.x + p.w, p.w < 72 ? p.x + p.w + 8 + p.value.length * 9 : 0), p.y + p.h)
    else if (p.t === 'cell' || p.t === 'swatch') box(p.x, p.y, p.x + p.w, p.y + p.h)
    else if (p.t === 'text') {
      const w = p.label.length * (p.size ?? 20) * 0.55
      const a = p.anchor ?? 'middle'
      const left = a === 'start' ? p.x : a === 'end' ? p.x - w : p.x - w / 2
      box(left, p.y - (p.size ?? 20), left + w, p.y + 6)
    }
  }
  if (!Number.isFinite(x0)) return `0 0 ${W} ${H}`
  return `${Math.max(0, x0 - pad)} ${Math.max(0, y0 - pad)} ${Math.min(W, x1 + pad) - Math.max(0, x0 - pad)} ${Math.min(H, y1 + pad) - Math.max(0, y0 - pad)}`
}

/** A node's outline: the original's hand-drawn ring, or a true circle drawn as one path (so the pencil still writes it). */
const ring = (x: number, y: number, seed: number, crisp: boolean) =>
  crisp ? `M${x - R} ${y}a${R} ${R} 0 1 0 ${2 * R} 0a${R} ${R} 0 1 0 ${-2 * R} 0` : wobble(x, y, R, seed)

export interface Tap extends Option {
  /** The parts that stand for this answer on the drawing. */
  parts: string[]
}

/** Where the pencil goes to draw a part: its centre, or the end of a line, as on the original Board. */
export function anchorOf(p: Part) {
  if (p.t === 'edge') return { x: p.x2, y: p.y2 }
  if (p.t === 'bar' || p.t === 'cell' || p.t === 'swatch') return { x: p.x + p.w / 2, y: p.y + p.h / 2 }
  return { x: p.x, y: p.y }
}

export default function SceneView({ parts, shown, marked, lit, taps, onTap, labels, title, pencil, onAsk, crisp = false }: {
  parts: Part[]
  /** Parts drawn so far. Anything not listed stays off the board. */
  shown: Set<string>
  marked: Set<string>
  lit: Set<string>
  /** The answers the student can tap right now, each with its place on the drawing. */
  taps: Tap[]
  onTap?: (id: string) => void
  labels?: Record<string, string>
  title: string
  /** The original Board's pencil, where it is drawing now. */
  pencil?: { x: number; y: number } | null
  /** 04b §A.5: when set, every drawn part is a button that asks Plux about itself ("what is this?"). Off while the
   *  student is answering, so a question never gives the answer away. */
  onAsk?: (id: string) => void
  /** /mvp: clean geometry (true circles, straight lines) instead of the original's hand-drawn wobble. */
  crisp?: boolean
}) {
  const [hot, setHot] = useState('')
  const open = new Map(taps.map((t) => [t.id, t]))
  const tapOf = new Map(taps.flatMap((t) => t.parts.map((id) => [id, t] as const)))
  /* Each answer is one button: its first part takes focus and names it; the rest of its parts take the pointer. */
  const tapProps = (id: string) => {
    const t = tapOf.get(id)
    if (!t) return {}
    const first = t.parts[0] === id
    return {
      onClick: () => onTap?.(t.id),
      onPointerEnter: () => setHot(t.id),
      onPointerLeave: () => setHot(''),
      ...(first
        ? { role: 'button', tabIndex: 0, 'aria-label': t.label, onFocus: () => setHot(t.id), onBlur: () => setHot(''), onKeyDown: (e: KeyboardEvent) => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), onTap?.(t.id)) }
        : { 'aria-hidden': true })
    }
  }
  /* A box is drawn in by the pencil; once it is an answer to tap, it keeps its own length so its dashes show. */
  const ink = (id: string) => (tapOf.has(id) ? {} : { className: 'ink', pathLength: 1 })
  let order = 0
  const delay = (id: string) => ({ '--d': `${(shown.has(id) ? order++ : 0) * 60}ms` }) as CSSProperties
  return (
    <svg className={cx('sb-board', { crisp })} viewBox={frameOf(parts)} role="img" aria-label={title}>
      {parts.map((p) => {
        const on = shown.has(p.id)
        const t = tapOf.get(p.id)
        const cls = cx('sb-part', `sb-${p.t}`, { on, mark: marked.has(p.id), lit: lit.has(p.id), tap: !!t && p.t !== 'slot', hot: !!t && hot === t.id })
        const label = labels?.[p.id] ?? ('label' in p ? p.label : '')
        /* Ask about a drawn part: a real button for the keyboard too, named for what it asks. */
        const ask = onAsk && !t && p.t !== 'slot' && p.t !== 'edge' && label
          ? { role: 'button', tabIndex: 0, 'aria-label': `Ask about ${label}`, 'data-ask': '', onClick: () => onAsk(p.id), onKeyDown: (e: { key: string; preventDefault: () => void }) => (e.key === 'Enter' || e.key === ' ') && (e.preventDefault(), onAsk(p.id)) }
          : {}
        switch (p.t) {
          case 'edge':
            return on ? <path key={p.id} className={cx(cls, 'ink')} d={edge(p, { x: p.x2, y: p.y2 }, crisp)} pathLength={1} style={delay(p.id)} /> : null
          case 'node':
            return on ? (
              <g key={p.id} className={cls} style={delay(p.id)} {...ask}>
                <path className="ink" d={ring(p.x, p.y, p.x / 7 + p.y, crisp)} pathLength={1} />
                <text className="write-in" x={p.x} y={p.y + 10}>{label}</text>
              </g>
            ) : null
          case 'slot': {
            const s = open.get(p.id)
            if (!s && !lit.has(p.id)) return null
            return (
              <g key={p.id} className={cx(cls, 'on')}>
                <path className="ghostline" d={edge(p, p, crisp)} />
                {s ? (
                  <g className="slot sb-tap" {...tapProps(p.id)}>
                    {/* A wider, invisible hit area, so the spot is a full-size target on a phone. */}
                    <circle className="hit" cx={p.x} cy={p.y} r={38} />
                    <circle cx={p.x} cy={p.y} r={24} />
                    <text x={p.x} y={p.y + 8}>?</text>
                  </g>
                ) : (
                  <g className="sb-landed">
                    <path className="ink" d={ring(p.x, p.y, p.x / 7 + p.y, crisp)} pathLength={1} />
                    <text x={p.x} y={p.y + 10}>{labels?.[p.id] ?? ''}</text>
                  </g>
                )}
              </g>
            )
          }
          case 'bar':
            return on ? (
              <g key={p.id} className={cls} style={delay(p.id)} {...tapProps(p.id)} {...ask}>
                {/* As an answer, the bar's whole row is the target, so a narrow bar is still easy to hit. */}
                {tapOf.has(p.id) && <rect className="hit" x={0} y={p.y - 8} width={W} height={p.h + 16} />}
                <rect {...ink(p.id)} x={p.x} y={p.y} width={p.w} height={p.h} rx={10} />
                {/* A value that won't fit inside a narrow bar sits just after it. */}
                <text className="sb-in write-in" x={p.w < 72 ? p.x + p.w + 8 : p.x + p.w / 2} y={p.y + p.h / 2 + 6} style={{ textAnchor: p.w < 72 ? 'start' : 'middle' }}>{p.value}</text>
                <text className="sb-side write-in" x={Math.min(p.x, 160) - 12} y={p.y + p.h / 2 + 6}>{label}</text>
              </g>
            ) : null
          case 'cell':
            return on ? (
              <g key={p.id} className={cx(cls, { head: p.head })} style={delay(p.id)} {...tapProps(p.id)} {...ask}>
                <rect {...ink(p.id)} x={p.x + 2} y={p.y + 2} width={p.w - 4} height={p.h - 4} rx={8} />
                <text className="write-in" x={p.x + p.w / 2} y={p.y + p.h / 2 + 6}>{label}</text>
              </g>
            ) : null
          case 'swatch':
            return on ? (
              <g key={p.id} className={cls} style={delay(p.id)}>
                <rect x={p.x} y={p.y} width={p.w} height={p.h} rx={18} fill={p.bg} />
                <text x={p.x + p.w / 2} y={p.y + p.h / 2 + p.size / 3} style={{ fill: p.fg, fontSize: p.size, fontFamily: 'var(--ui)', fontWeight: p.size > 24 ? 700 : 400 }}>{label}</text>
              </g>
            ) : null
          case 'key':
            return on ? (
              <g key={p.id} className={cx(cls, 'write-in')} style={delay(p.id)} {...ask}>
                <path className="ghostline" d={ring(p.x, p.y, 11, crisp)} />
                <text x={p.x} y={p.y + 10}>{label}</text>
                <text className="sb-note" x={p.x} y={p.y + R + 26}>{p.note}</text>
              </g>
            ) : null
          case 'text':
            return on ? (
              <text key={p.id} className={cx(cls, 'write-in', { mono: p.mono })} x={p.x} y={p.y} style={{ ...delay(p.id), fontSize: p.size ?? 20, textAnchor: p.anchor ?? 'middle' }}>
                {label}
              </text>
            ) : null
        }
      })}
      {pencil && (
        <g className="pencil" aria-hidden="true" style={{ transform: `translate(${pencil.x + 20}px, ${pencil.y - 42}px)` }}>
          <path d="M0 40L6 22 26 2l12 12-20 20z" fill="var(--text)" />
          <path className="tip" d="M0 40l6-18 12 12z" fill="var(--accent)" />
        </g>
      )}
    </svg>
  )
}
