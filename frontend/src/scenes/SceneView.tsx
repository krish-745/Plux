/** Draws a scene's parts on the board: chalk lines and nodes, bars, cells and swatches. While the student is asked,
 * the answers are on the drawing itself: a dashed spot, a bar, a row or a column they tap, as on the original Board. */
import { useState, type CSSProperties, type KeyboardEvent } from 'react'
import { wobble } from '@/base/lesson'
import { cx } from '@/base/cx'
import { H, W, type Option, type Part } from './types'

const R = 28
function edge(p: Extract<Part, { t: 'edge' | 'slot' }>, to: { x: number; y: number }) {
  const dx = to.x - p.x1
  const dy = to.y - p.y1
  const len = Math.hypot(dx, dy) || 1
  const [ux, uy] = [dx / len, dy / len]
  const bow = Math.sin(p.x1 + to.y) * 4
  const [sx, sy, ex, ey] = [p.x1 + ux * R, p.y1 + uy * R, to.x - ux * R, to.y - uy * R]
  return `M${sx} ${sy}Q${(sx + ex) / 2 - uy * bow} ${(sy + ey) / 2 + ux * bow} ${ex} ${ey}`
}

export interface Tap extends Option {
  /** The parts that stand for this answer on the drawing. */
  parts: string[]
}

export default function SceneView({ parts, shown, marked, lit, taps, onTap, labels, title }: {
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
  let order = 0
  const delay = (id: string) => ({ '--d': `${(shown.has(id) ? order++ : 0) * 60}ms` }) as CSSProperties
  return (
    <svg className="sb-board" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={title}>
      {parts.map((p) => {
        const on = shown.has(p.id)
        const t = tapOf.get(p.id)
        const cls = cx('sb-part', `sb-${p.t}`, { on, mark: marked.has(p.id), lit: lit.has(p.id), tap: !!t && p.t !== 'slot', hot: !!t && hot === t.id })
        const label = labels?.[p.id] ?? ('label' in p ? p.label : '')
        switch (p.t) {
          case 'edge':
            return on ? <path key={p.id} className={cx(cls, 'ink')} d={edge(p, { x: p.x2, y: p.y2 })} pathLength={1} style={delay(p.id)} /> : null
          case 'node':
            return on ? (
              <g key={p.id} className={cls} style={delay(p.id)}>
                <path className="ink" d={wobble(p.x, p.y, R, p.x / 7 + p.y)} pathLength={1} />
                <text x={p.x} y={p.y + 10}>{label}</text>
              </g>
            ) : null
          case 'slot': {
            const s = open.get(p.id)
            if (!s && !lit.has(p.id)) return null
            return (
              <g key={p.id} className={cx(cls, 'on')}>
                <path className="ghostline" d={edge(p, p)} />
                {s ? (
                  <g className="slot sb-tap" {...tapProps(p.id)}>
                    <circle cx={p.x} cy={p.y} r={24} />
                    <text x={p.x} y={p.y + 8}>?</text>
                  </g>
                ) : (
                  <g className="sb-landed">
                    <path className="ink" d={wobble(p.x, p.y, R, p.x / 7 + p.y)} pathLength={1} />
                    <text x={p.x} y={p.y + 10}>{labels?.[p.id] ?? ''}</text>
                  </g>
                )}
              </g>
            )
          }
          case 'bar':
            return on ? (
              <g key={p.id} className={cls} style={delay(p.id)} {...tapProps(p.id)}>
                <rect x={p.x} y={p.y} width={p.w} height={p.h} rx={10} />
                {/* A value that won't fit inside a narrow bar sits just after it. */}
                <text className="sb-in" x={p.w < 72 ? p.x + p.w + 8 : p.x + p.w / 2} y={p.y + p.h / 2 + 6} textAnchor={p.w < 72 ? 'start' : 'middle'}>{p.value}</text>
                <text className="sb-side" x={Math.min(p.x, 160) - 12} y={p.y + p.h / 2 + 6}>{label}</text>
              </g>
            ) : null
          case 'cell':
            return on ? (
              <g key={p.id} className={cx(cls, { head: p.head })} style={delay(p.id)} {...tapProps(p.id)}>
                <rect x={p.x + 2} y={p.y + 2} width={p.w - 4} height={p.h - 4} rx={8} />
                <text x={p.x + p.w / 2} y={p.y + p.h / 2 + 6}>{label}</text>
              </g>
            ) : null
          case 'swatch':
            return on ? (
              <g key={p.id} className={cls} style={delay(p.id)}>
                <rect x={p.x} y={p.y} width={p.w} height={p.h} rx={18} fill={p.bg} />
                <text x={p.x + p.w / 2} y={p.y + p.h / 2 + p.size / 3} style={{ fill: p.fg, fontSize: p.size, fontFamily: 'var(--ui)', fontWeight: p.size > 24 ? 700 : 400 }}>{label}</text>
              </g>
            ) : null
          case 'text':
            return on ? (
              <text key={p.id} className={cls} x={p.x} y={p.y} textAnchor={p.anchor ?? 'middle'} style={{ ...delay(p.id), fontSize: p.size ?? 20 }}>
                {label}
              </text>
            ) : null
        }
      })}
    </svg>
  )
}
