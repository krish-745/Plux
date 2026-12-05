/**
 * A composed visual: designed blocks in a fixed template (src/live/schema/blocks.ts). The server lays them out and
 * sends the boxes in slot pixels with the text already wrapped at 14 px; this draws each block in its box, in the
 * design system's look, and never re-lays anything out. Edges, bars, the axis line and brackets are drawn in one SVG
 * over the boxes with the Board's own connector (svg.tsx), so a composed visual and a checked drawing are one family.
 *
 * The frame scales with its slot through container units: one layout pixel is `--u`, so the text the server measured
 * at 14 px stays 14 px at full width and never changes its wrap.
 */
import type { CSSProperties } from 'react'
import { cx } from '@/base/cx'
import type { BlockT, ComposeLayoutT, ComposeT, LayoutBoxT } from '@/live/schema/blocks'
import { boxExit, connector } from './svg'
import './blocks.css'

const pct = (v: number, of: number) => `${((v / of) * 100).toFixed(3)}%`

/** What a block adds to its box's class list: its variant, state, tone or role, all from closed enums. */
function look(b: BlockT | undefined): string[] {
  if (!b) return []
  switch (b.type) {
    case 'node':
    case 'label':
    case 'cell':
      return [`v-${b.variant}`]
    case 'step':
    case 'code_line':
      return [`s-${b.state}`]
    case 'badge':
    case 'bar':
    case 'tick':
    case 'callout':
      return [`tone-${b.tone}`]
    case 'term':
      return [`r-${b.role}`]
    default:
      return []
  }
}

function Body({ box, b }: { box: LayoutBoxT; b: BlockT | undefined }) {
  const lines = box.lines.map((l, i) => <span key={i}>{l}</span>)
  if (b?.type === 'tick') return (<><b>{box.when ?? b.when}</b>{lines}</>)
  if (b?.type === 'term' && b.sub) return (<>{lines}<sub>{b.sub}</sub></>)
  if (b?.type === 'code_line') return <code>{box.lines[0]}</code>
  return <>{lines}</>
}

export default function Composed({ id, data, layout, marked }: { id: string; data: ComposeT; layout: ComposeLayoutT; marked: ReadonlySet<string> }) {
  const { w: W, h: H } = layout
  const by = new Map(data.blocks.map((b) => [b.id, b]))
  const at = new Map(layout.boxes.map((x) => [x.id, x]))
  const lit = new Map(layout.links.flatMap((l) => ('highlight' in l ? [[l.highlight, l.tone] as const] : [])))
  const centre = (x: LayoutBoxT) => ({ x: x.x + x.w / 2, y: x.y + x.h / 2 })
  const axis = layout.boxes.find((x) => x.type === 'axis')
  const base = axis ? axis.y - 4 : null
  const head = `bk-head-${id}`
  return (
    <div className={cx('bk-compose', `bk-${layout.template}`)} data-compose={id}>
      <div className="bk-frame" style={{ '--w': W, aspectRatio: `${W} / ${H}` } as CSSProperties}>
        <svg className="bk-lines" viewBox={`0 0 ${W} ${H}`} aria-hidden="true">
          <defs>
            <marker id={head} viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
              <path d="M1 1L9 5L1 9" />
            </marker>
          </defs>
          {base !== null && <path className="bk-base" d={`M0 ${base}H${W}`} />}
          {layout.links.map((l) => {
            if (!('from' in l)) return null
            const s = at.get(l.from)
            const t = at.get(l.to)
            if (!s || !t) return null
            const [a, z] = [centre(s), centre(t)]
            const d = connector(a, z, true, boxExit(a, s.w, s.h, z) + 3, boxExit(z, t.w, t.h, a) + 5)
            return <path key={l.id} className={cx('bk-edge', `v-${l.variant}`, { mark: marked.has(`${id}.${l.id}`) })} d={d} markerEnd={l.variant === 'arrow' ? `url(#${head})` : undefined} />
          })}
          {layout.boxes.map((x) => {
            if (x.bar) {
              const b = by.get(x.id)
              return (
                <g key={x.id} className={cx('bk-bar', ...look(b), { mark: marked.has(`${id}.${x.id}`) })}>
                  <rect x={x.bar.x} y={x.bar.base - x.bar.h} width={x.bar.w} height={Math.max(2, x.bar.h)} rx={6} />
                  <text x={x.bar.x + x.bar.w / 2} y={x.bar.base - x.bar.h - 8}>{x.bar.value.toLocaleString('en-IN')}</text>
                </g>
              )
            }
            if (x.type === 'tick' && base !== null) {
              const mid = x.x + x.w / 2
              return (
                <g key={x.id} className={cx('bk-pin', ...look(by.get(x.id)))}>
                  <path d={`M${mid} ${x.y + x.h}V${base}`} />
                  <circle cx={mid} cy={base} r={6} />
                </g>
              )
            }
            if (x.type === 'bracket') return <path key={x.id} className="bk-brace" d={`M${x.x + 2} ${x.y - 10}v6H${x.x + x.w - 2}v-6`} />
            return null
          })}
        </svg>
        {layout.boxes.map((x) => {
          const b = by.get(x.id)
          const tone = lit.get(x.id)
          return (
            <div
              key={x.id}
              className={cx('bk', `bk-${x.type}`, ...look(b), tone && `hl-${tone}`, { mark: marked.has(`${id}.${x.id}`) })}
              data-block={`${id}.${x.id}`}
              style={{ left: pct(x.x, W), top: pct(x.y, H), width: pct(x.w, W), height: pct(x.h, H) }}
            >
              <Body box={x} b={b} />
            </div>
          )
        })}
      </div>
    </div>
  )
}
