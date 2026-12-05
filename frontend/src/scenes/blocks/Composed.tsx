/**
 * A composed visual: designed blocks in a fixed template (src/live/schema/blocks.ts). The server lays them out and
 * sends the boxes in slot pixels with the text already wrapped at 14 px; this draws each block in its box, in the
 * design system's look, and never re-lays anything out. Edges, bars, the axis line and brackets are drawn in one SVG
 * over the boxes with the Board's own connector (svg.tsx), so a composed visual and a checked drawing are one family.
 *
 * The figure is fitted to the stage (fit.ts): one uniform scale `--u` (layout pixel to screen pixel) on the server's
 * boxes, cropped to what was laid out and centred. The scale never changes a wrap, so the 14 px text the server
 * measured is 14 x `--u` px here, and no block moves relative to another.
 */
import { useLayoutEffect, useRef, useState, type CSSProperties } from 'react'
import { cx } from '@/base/cx'
import type { BlockT, ComposeLayoutT, ComposeT, LayoutBoxT } from '@/live/schema/blocks'
import { useStageRoom } from '../StageFit'
import { contentView, fitScale, stageHeight, type View } from './fit'
import { boxExit, connector } from './svg'
import './blocks.css'

const pct = (v: number, of: number) => `${((v / of) * 100).toFixed(3)}%`
const place = (x: View, o: View): CSSProperties => ({ left: pct(x.x - o.x, o.w), top: pct(x.y - o.y, o.h), width: pct(x.w, o.w), height: pct(x.h, o.h) })

const ITEMS = new Set(['node', 'step', 'term'])

/** A chain implies an arrow from each item to the next; the model's own edges win, so only the gaps are filled. */
function implied(layout: ComposeLayoutT): ComposeLayoutT['links'] {
  if (layout.template !== 'chain') return layout.links
  const items = layout.boxes.filter((x) => ITEMS.has(x.type)).sort((a, b) => a.x - b.x || a.y - b.y)
  const joined = new Set(layout.links.flatMap((l) => ('from' in l ? [`${l.from}>${l.to}`, `${l.to}>${l.from}`] : [])))
  const gaps = items.slice(1).flatMap((t, i) => (joined.has(`${items[i]!.id}>${t.id}`) ? [] : [{ id: `to_${t.id}`, from: items[i]!.id, to: t.id, variant: 'arrow' as const }]))
  return [...layout.links, ...gaps]
}

/** The two columns of a compare are split by a hairline half way between them. */
function divider(layout: ComposeLayoutT): number | null {
  if (layout.template !== 'compare') return null
  const mid = layout.w / 2
  const left = layout.boxes.filter((x) => x.x + x.w / 2 < mid)
  const right = layout.boxes.filter((x) => x.x + x.w / 2 >= mid)
  if (!left.length || !right.length) return null
  return (Math.max(...left.map((x) => x.x + x.w)) + Math.min(...right.map((x) => x.x))) / 2
}

/** The sheet a grid's cells sit on: the box that just holds them. */
function sheetOf(cells: LayoutBoxT[]): View | null {
  if (!cells.length) return null
  const [x, y] = [Math.min(...cells.map((c) => c.x)), Math.min(...cells.map((c) => c.y))]
  return { x, y, w: Math.max(...cells.map((c) => c.x + c.w)) - x, h: Math.max(...cells.map((c) => c.y + c.h)) - y }
}

/** The stage a figure fits: its column's width, and the height under the title and above the dock. */
function useFit(view: View) {
  const room = useStageRoom()
  const ref = useRef<HTMLDivElement>(null)
  const roomH = useRef<number | null>(null)
  roomH.current = room ? Math.floor(room.h) : null
  const [stage, setStage] = useState({ w: 0, h: 0 })
  useLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    const measure = () =>
      setStage((p) => {
        const n = { w: Math.floor(el.getBoundingClientRect().width), h: roomH.current ?? stageHeight(window.innerHeight) }
        return n.w === p.w && n.h === p.h ? p : n
      })
    measure()
    window.addEventListener('resize', measure)
    const ro = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(measure)
    ro?.observe(el)
    return () => {
      window.removeEventListener('resize', measure)
      ro?.disconnect()
    }
  }, [room?.h])
  return { ref, stage, scale: fitScale(view, stage) }
}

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
  const view = contentView(layout)
  const { ref, stage, scale } = useFit(view)
  const by = new Map(data.blocks.map((b) => [b.id, b]))
  const at = new Map(layout.boxes.map((x) => [x.id, x]))
  const lit = new Map(layout.links.flatMap((l) => ('highlight' in l ? [[l.highlight, l.tone] as const] : [])))
  const centre = (x: LayoutBoxT) => ({ x: x.x + x.w / 2, y: x.y + x.h / 2 })
  const axis = layout.boxes.find((x) => x.type === 'axis')
  const base = axis ? axis.y - 4 : null
  const head = `bk-head-${id}`
  const split = divider(layout)
  const cells = layout.boxes.filter((x) => x.type === 'cell')
  const sheet = sheetOf(cells)
  const size = { w: view.w * scale, h: view.h * scale }
  /* Centre a short figure on the stage, a little above the middle where the eye rests. */
  const room = stage.h ? Math.max(0, (stage.h - size.h) / 3) : 0
  const draw = (x: LayoutBoxT, o: View) => {
    const b = by.get(x.id)
    const tone = lit.get(x.id)
    return (
      <div key={x.id} className={cx('bk', `bk-${x.type}`, ...look(b), tone && `hl-${tone}`, { mark: marked.has(`${id}.${x.id}`) })} data-block={`${id}.${x.id}`} style={place(x, o)}>
        <Body box={x} b={b} />
      </div>
    )
  }
  return (
    <div ref={ref} className={cx('bk-compose', `bk-${layout.template}`)} data-compose={id} data-scale={scale.toFixed(3)} style={{ paddingTop: room }}>
      <div className="bk-frame" style={{ '--u': `${scale}px`, width: size.w, height: size.h } as CSSProperties}>
        <svg className="bk-lines" viewBox={`${view.x} ${view.y} ${view.w} ${view.h}`} aria-hidden="true">
          <defs>
            <marker id={head} viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
              <path d="M1 1L9 5L1 9" />
            </marker>
          </defs>
          {base !== null && <path className="bk-base" d={`M${view.x} ${base}H${view.x + view.w}`} />}
          {split !== null && <path className="bk-split" d={`M${split} ${view.y + 4}V${view.y + view.h - 4}`} />}
          {implied(layout).map((l) => {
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
        {layout.boxes.filter((x) => x.type !== 'cell').map((x) => draw(x, view))}
        {sheet && (
          <div className="bk-sheet" style={place(sheet, view)}>
            {cells.map((x) => draw(x, sheet))}
          </div>
        )}
      </div>
    </div>
  )
}
