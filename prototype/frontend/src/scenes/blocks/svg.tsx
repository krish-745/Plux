/**
 * The Board's drawn blocks in SVG: a node (ring or box), a connector, a bar, an axis. The checked kinds (SceneView)
 * and the composed patterns (tree, axis) draw with these same pieces and the same `sb-` classes, so a model-composed
 * visual and a checked drawing look like one family.
 */
import { wobble } from '@/base/lesson'

export const R = 28

/** A node's outline: the original's hand-drawn ring, or a true circle drawn as one path (so the pencil writes it). */
export const ring = (x: number, y: number, seed: number, crisp: boolean, r = R) =>
  crisp ? `M${x - r} ${y}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0` : wobble(x, y, r, seed)

/** A rounded box drawn as one path, for a node whose label is a word, not a key. */
export const box = (x: number, y: number, w: number, h: number, r = 12) =>
  `M${x + r} ${y}H${x + w - r}a${r} ${r} 0 0 1 ${r} ${r}V${y + h - r}a${r} ${r} 0 0 1 ${-r} ${r}H${x + r}a${r} ${r} 0 0 1 ${-r} ${-r}V${y + r}a${r} ${r} 0 0 1 ${r} ${-r}Z`

/** A line between two node centres, stopped short of each outline (`ra`, `rb`), with the original's slight bow. */
export function connector(a: { x: number; y: number }, b: { x: number; y: number }, crisp = false, ra = R, rb = R) {
  const dx = b.x - a.x
  const dy = b.y - a.y
  const len = Math.hypot(dx, dy) || 1
  const [ux, uy] = [dx / len, dy / len]
  const bow = crisp ? 0 : Math.sin(a.x + b.y) * 4
  const [sx, sy, ex, ey] = [a.x + ux * ra, a.y + uy * ra, b.x - ux * rb, b.y - uy * rb]
  return `M${sx} ${sy}Q${(sx + ex) / 2 - uy * bow} ${(sy + ey) / 2 + ux * bow} ${ex} ${ey}`
}

/** Where a line from a box's centre toward `to` leaves the box. */
export function boxExit(c: { x: number; y: number }, w: number, h: number, to: { x: number; y: number }) {
  const dx = to.x - c.x
  const dy = to.y - c.y
  const t = Math.min(Math.abs((w / 2) / (dx || 1e-9)), Math.abs((h / 2) / (dy || 1e-9)))
  return Math.hypot(dx * t, dy * t)
}
