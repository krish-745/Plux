/**
 * Layout for composed visuals: code places every block; the spec never gives a coordinate. Pure, so the lints can run
 * it (L3: every text fits its box at the minimum font size, and no two boxes overlap) and tests can pin it.
 * The SVG patterns (tree, axis) lay out in the Board's 640 × 380 frame; the others are CSS grids whose tracks are
 * sized by the same text measure.
 */
import type { z } from 'zod'
import type { Axis, TreeP } from '@/live/schema/blocks'

export const FRAME = { w: 640, h: 380 }
/** Type sizes the blocks use, from the type scale (ui.css): body 15, small 14, caption 12.5 is the floor. */
export const FONT = { body: 15, min: 12.5 }
/** A UI-face character is about 0.56 em wide; digits a little less. Generous on purpose so real text never overflows. */
export const textWidth = (s: string, size = FONT.body) => s.length * size * 0.56

export interface Box { id: string; x: number; y: number; w: number; h: number }
export const overlaps = (a: Box, b: Box, gap = 0) => a.x < b.x + b.w + gap && b.x < a.x + a.w + gap && a.y < b.y + b.h + gap && b.y < a.y + a.h + gap
/** L3's "no overlaps", on laid-out boxes. */
export function anyOverlap(boxes: Box[]): [string, string] | null {
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) if (overlaps(boxes[i]!, boxes[j]!)) return [boxes[i]!.id, boxes[j]!.id]
  return null
}

/* ── tree: leaves share the width, each parent sits over its children ── */
type TreeSpec = z.infer<typeof TreeP>
export interface TreeLayout { nodes: (Box & { label: string; round: boolean; size: number; depth: number; cx: number; cy: number; parent?: string; tone?: string })[]; fits: boolean }
export function layoutTree(spec: TreeSpec): TreeLayout {
  const kids = (id?: string) => spec.nodes.filter((n) => n.parent === id)
  const root = spec.nodes.find((n) => !n.parent)!
  const order: { id: string; depth: number }[] = []
  const leaves: string[] = []
  const walk = (id: string, depth: number) => {
    order.push({ id, depth })
    const c = kids(id)
    if (!c.length) leaves.push(id)
    c.forEach((k) => walk(k.id, depth + 1))
  }
  walk(root.id, 0)
  const depthMax = Math.max(...order.map((o) => o.depth))
  const col = FRAME.w / leaves.length
  const rowGap = Math.min(110, (FRAME.h - 80) / Math.max(1, depthMax))
  const x = new Map<string, number>()
  const place = (id: string): number => {
    const c = kids(id)
    const v = c.length ? c.map((k) => place(k.id)).reduce((a, b) => a + b, 0) / c.length : (leaves.indexOf(id) + 0.5) * col
    x.set(id, v)
    return v
  }
  place(root.id)
  let fits = true
  const nodes = order.map(({ id, depth }) => {
    const n = spec.nodes.find((m) => m.id === id)!
    const round = n.shape ? n.shape === 'round' : n.label.length <= 3
    let size = FONT.body
    let w = round ? 56 : Math.max(64, textWidth(n.label, size) + 28)
    if (!round && w > col - 8) {
      size = Math.max(FONT.min, ((col - 36) / (n.label.length * 0.56)))
      w = Math.max(64, textWidth(n.label, size) + 28)
      if (w > col - 4) fits = false
    }
    const h = round ? 56 : 40
    const cx = x.get(id)!
    const cy = 44 + depth * rowGap
    return { id, label: n.label, round, size, depth, cx, cy, x: cx - w / 2, y: cy - h / 2, w, h, parent: n.parent, tone: n.tone }
  })
  if (anyOverlap(nodes)) fits = false
  return { nodes, fits }
}

/* ── axis: nice ticks, bars or points scaled into the plot area ── */
type AxisSpec = z.infer<typeof Axis>
export function niceStep(range: number, target = 4) {
  const raw = Math.max(range, 1e-9) / target
  const mag = 10 ** Math.floor(Math.log10(raw))
  return [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? 10 * mag
}
export function ticks(lo: number, hi: number) {
  const step = niceStep(hi - lo)
  const start = Math.floor(lo / step) * step
  const end = Math.ceil(hi / step) * step
  const out: number[] = []
  for (let v = start; v <= end + step / 2; v += step) out.push(Math.round(v * 1e6) / 1e6)
  return out
}
export const PLOT = { left: 72, right: 24, top: 24, bottom: 56 }
export interface AxisLayout {
  x0: number; x1: number; y0: number; y1: number
  yTicks: { v: number; y: number }[]
  xTicks: { v: number | string; x: number }[]
  bars: { id: string; label: string; value: number; tone?: string; x: number; y: number; w: number; h: number }[]
  points: { id: string; label?: string; tone?: string; x: number; y: number }[]
  band: { id: string; label: string; tone?: string; x: number; y: number; w: number; h: number } | null
  fits: boolean
}
export function layoutAxis(spec: AxisSpec): AxisLayout {
  const x0 = PLOT.left
  const x1 = FRAME.w - PLOT.right
  const y0 = FRAME.h - PLOT.bottom
  const y1 = PLOT.top
  let fits = true
  if (spec.bars) {
    const vals = spec.bars.map((b) => b.value)
    const yt = ticks(Math.min(0, ...vals), Math.max(0, ...vals))
    const [lo, hi] = [yt[0]!, yt.at(-1)!]
    const sy = (v: number) => y0 - ((v - lo) / (hi - lo || 1)) * (y0 - y1)
    const slot = (x1 - x0) / spec.bars.length
    const w = Math.min(64, slot * 0.62)
    const bars = spec.bars.map((b, i) => {
      const cx = x0 + slot * (i + 0.5)
      const top = sy(Math.max(0, b.value))
      const bottom = sy(Math.min(0, b.value))
      if (textWidth(b.label, FONT.min) > slot - 4) fits = false
      return { id: b.id, label: b.label, value: b.value, tone: b.tone, x: cx - w / 2, y: top, w, h: Math.max(2, bottom - top) }
    })
    const band = spec.band ? { id: spec.band.id, label: spec.band.label, tone: spec.band.tone, x: x0, y: sy(spec.band.to), w: x1 - x0, h: sy(spec.band.from) - sy(spec.band.to) } : null
    return { x0, x1, y0, y1, yTicks: yt.map((v) => ({ v, y: sy(v) })), xTicks: bars.map((b) => ({ v: b.label, x: b.x + b.w / 2 })), bars, points: [], band, fits }
  }
  const pts = spec.points ?? []
  const xt = ticks(Math.min(...pts.map((p) => p.x)), Math.max(...pts.map((p) => p.x)))
  const yt = ticks(Math.min(...pts.map((p) => p.y)), Math.max(...pts.map((p) => p.y)))
  const sx = (v: number) => x0 + ((v - xt[0]!) / (xt.at(-1)! - xt[0]! || 1)) * (x1 - x0)
  const sy = (v: number) => y0 - ((v - yt[0]!) / (yt.at(-1)! - yt[0]! || 1)) * (y0 - y1)
  const band = spec.band ? { id: spec.band.id, label: spec.band.label, tone: spec.band.tone, x: sx(spec.band.from), y: y1, w: sx(spec.band.to) - sx(spec.band.from), h: y0 - y1 } : null
  const points = [...pts].sort((a, b) => a.x - b.x).map((p) => ({ id: p.id, label: p.label, tone: p.tone, x: sx(p.x), y: sy(p.y) }))
  /* Point labels sit above their dot; two labels closer than their width can't both fit. */
  const labelled = points.filter((p) => p.label).map((p) => ({ id: p.id, x: p.x - textWidth(p.label!, FONT.min) / 2, y: p.y - 26, w: textWidth(p.label!, FONT.min), h: 16 }))
  if (anyOverlap(labelled)) fits = false
  return { x0, x1, y0, y1, yTicks: yt.map((v) => ({ v, y: sy(v) })), xTicks: xt.map((v) => ({ v, x: sx(v) })), bars: [], points, band, fits }
}
