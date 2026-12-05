/**
 * What a live lesson puts on the board around the drawing: the layout template, the writes (text, math, code, list,
 * callout, quote), zoom and cites. The drawing itself is the Board's own SceneView, passed in as `drawing`; this only
 * places it in its slot. The rule write is left out: the Board already shows the rule in chalk under the drawing.
 */
import type { CSSProperties, ReactNode } from 'react'
import { cx } from '@/base/cx'
import Composed from '@/scenes/blocks/Composed'
import { SLOTS, type BoardWrite, type LiveBoardState } from './adapter'
import type { Slot } from './types'
import './live.css'

function Write({ w, marked }: { w: BoardWrite; marked: boolean }) {
  const cls = cx('lv-w', `lv-${w.kind}`, 'write-in', { muted: w.style === 'muted', mark: marked })
  switch (w.kind) {
    case 'code':
      return (
        <pre className={cls} data-write={w.id}>
          <code>{w.content}</code>
        </pre>
      )
    case 'list':
      return (
        <ul className={cls} data-write={w.id}>
          {w.content.split(/\n|;\s+/).map((x) => x.trim()).filter(Boolean).map((x, i) => (
            <li key={i}>{x}</li>
          ))}
        </ul>
      )
    case 'quote':
      return (
        <blockquote className={cls} data-write={w.id}>
          <p>“{w.content.replace(/^["“]|["”]$/g, '')}”</p>
        </blockquote>
      )
    default:
      return (
        <p className={cls} data-write={w.id}>
          {w.content}
        </p>
      )
  }
}

/** The slots that hold anything. A template with a single used slot reads as the one-column stage, so a lone drawing
 *  sits centred at the stock lesson's size instead of in the first column of an empty split. */
export function usedSlots(board: LiveBoardState, hasDrawing: boolean, writes = board.writes.filter((w) => w.style !== 'rule')): Slot[] {
  return SLOTS[board.template].filter((s) => (hasDrawing && s === board.drawSlot) || writes.some((w) => w.slot === s) || board.figures.some((f) => f.slot === s))
}

/** `drawing` is null for an explain lesson (no checked drawing); `marks` are the focus marks the Board's loop holds,
 *  which join the board's own marks on writes and figure blocks (`fig.block`). */
export default function LiveStage({ board, drawing, marks = [], zoomOrigin }: { board: LiveBoardState; drawing: ReactNode; marks?: string[]; zoomOrigin?: string }) {
  const slots = SLOTS[board.template]
  const z = board.zoom
  const writes = board.writes.filter((w) => w.style !== 'rule')
  const used = usedSlots(board, !!drawing, writes)
  const collapsed = board.template !== 'single' && used.length === 1
  const marked = new Set([...board.marked, ...marks])
  const zoomed = (s: Slot) => !!z && (z.slot === s || (!!z.target && s === board.drawSlot))
  return (
    <div className={cx('lv-stage', `lv-${collapsed ? 'single' : board.template}`)} data-template={board.template}>
      {slots.map((s) => {
        const here = writes.filter((w) => w.slot === s)
        const figs = board.figures.filter((f) => f.slot === s)
        const hasDrawing = s === board.drawSlot && !!drawing
        if (!hasDrawing && !here.length && !figs.length && (board.template === 'single' || collapsed)) return null
        const style = zoomed(s) ? ({ '--lv-zoom': z!.scale, '--lv-zoom-ms': `${z!.ms}ms`, '--lv-origin': z!.target ? (zoomOrigin ?? '50% 50%') : '50% 50%' } as CSSProperties) : undefined
        return (
          <section key={s} className={cx('lv-slot', { zoomed: zoomed(s), drawing: hasDrawing })} data-slot={s} style={style}>
            {hasDrawing && <div className="lv-draw">{drawing}</div>}
            {figs.map((f) => (
              <div key={f.id} className="lv-fig">
                <Composed id={f.id} data={f.data} layout={f.layout} marked={marked} />
              </div>
            ))}
            {here.length > 0 && (
              <div className="lv-writes">
                {here.map((w) => (
                  <Write key={w.id} w={w} marked={marked.has(w.id)} />
                ))}
              </div>
            )}
          </section>
        )
      })}
      {board.cites.length > 0 && (
        <p className="lv-cites write-in">
          {board.cites.map((c) => (
            <span key={c} className="lv-cite" title={c}>
              From {c.replace(/^notes:/, 'your notes: ').replace(/[-_]/g, ' ')}
            </span>
          ))}
        </p>
      )}
    </div>
  )
}
