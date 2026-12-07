import { proxy } from 'valtio/vanilla'

/** How uneven the drawn lines are. DialKit tunes this live. */
export const lesson = proxy({ lineWobble: 1 })

/** The lesson's chapters. The plan decides these; here they are written out for the sample lesson. */
export const CHAPTERS: { t: string; d: string; mins: number }[] = [
  { t: 'Why this matters', d: 'Where search trees turn up, and the one question for today.', mins: 1 },
  { t: 'Drawing the tree', d: 'Five keys go on the board, one node at a time.', mins: 2 },
  { t: 'The rule', d: 'Smaller goes left, bigger goes right. That is the whole test.', mins: 1 },
  { t: 'Your turn', d: 'A new key arrives. You choose where it lands.', mins: 2 },
  { t: 'Walking it down', d: 'Compare the key at each node on the way down.', mins: 3 },
  { t: 'Placing the 7', d: 'The key drops into its spot and its path lights up.', mins: 1 },
  { t: 'Say it back', d: 'One line, in your own words, so it stays.', mins: 2 }
]

/** The sample lesson: the demo script's binary-tree beat, "where does 7 go?". */
export interface Node {
  id: string
  label: string
  x: number
  y: number
}

export interface Slot {
  id: string
  label: string
  parent: string
  x: number
  y: number
  right: boolean
  /** The node where the student's walk went wrong. */
  blame: string
  /** One line naming the likely mistake. */
  miss: string
  match: RegExp
}

export const NODES: Node[] = [
  { id: 'n8', label: '8', x: 320, y: 44 },
  { id: 'n3', label: '3', x: 176, y: 138 },
  { id: 'n10', label: '10', x: 464, y: 138 },
  { id: 'n1', label: '1', x: 92, y: 232 },
  { id: 'n6', label: '6', x: 260, y: 232 }
]

export const NEW_NODE: Node = { id: 'n7', label: '7', x: 312, y: 326 }

export const EDGES = [
  { key: 'e3', from: 'n8', to: 'n3' },
  { key: 'e10', from: 'n8', to: 'n10' },
  { key: 'e1', from: 'n3', to: 'n1' },
  { key: 'e6', from: 'n3', to: 'n6' }
]
export const NEW_EDGE = { key: 'e7', from: 'n6', to: 'n7' }
export const PATH_TO_NEW = ['n8', 'e3', 'n3', 'e6', 'n6']

export const SLOTS: Slot[] = [
  {
    id: 's1',
    label: 'Right of 1',
    parent: 'n1',
    x: 140,
    y: 326,
    right: false,
    blame: 'n3',
    miss: 'At 3 you turned left, but 7 is bigger than 3.',
    match: /(right|after).*\b1\b|\b1\b.*right/
  },
  {
    id: 's2',
    label: 'Left of 6',
    parent: 'n6',
    x: 208,
    y: 326,
    right: false,
    blame: 'n6',
    miss: 'You stopped comparing at 6. 7 is bigger than 6.',
    match: /left.*\b6\b|\b6\b.*left/
  },
  {
    id: 's3',
    label: 'Right of 6',
    parent: 'n6',
    x: 312,
    y: 326,
    right: true,
    blame: 'n6',
    miss: '',
    match: /right.*\b6\b|\b6\b.*right/
  },
  {
    id: 's4',
    label: 'Left of 10',
    parent: 'n10',
    x: 412,
    y: 232,
    right: false,
    blame: 'n8',
    miss: 'You went right at the top, but 7 is smaller than 8.',
    match: /\b10\b/
  }
]

export const LADDER: { against: number; answer: 'left' | 'right' }[] = [
  { against: 8, answer: 'left' },
  { against: 3, answer: 'right' },
  { against: 6, answer: 'right' }
]

const R = 30

/** A line between two nodes, stopping at their rims and bowed slightly, like a hand drew it. */
export function edgePath(from: string, to: string, slot?: { x: number; y: number }) {
  const all = [...NODES, NEW_NODE]
  const a = all.find((n) => n.id === from)!
  const b = slot ?? all.find((n) => n.id === to)!
  const dx = b.x - a.x
  const dy = b.y - a.y
  const len = Math.hypot(dx, dy)
  const ux = dx / len
  const uy = dy / len
  const sx = a.x + ux * R
  const sy = a.y + uy * R
  const ex = b.x - ux * R
  const ey = b.y - uy * R
  const bow = Math.sin(a.x + b.y) * 5 * lesson.lineWobble
  return `M${sx} ${sy}Q${(sx + ex) / 2 - uy * bow} ${(sy + ey) / 2 + ux * bow} ${ex} ${ey}`
}

/** A closed, slightly uneven circle. The same seed always gives the same shape. */
export function wobble(cx: number, cy: number, r: number, seed: number) {
  const n = 12
  const pts = Array.from({ length: n }, (_, i) => {
    const a = (i / n) * Math.PI * 2 - Math.PI / 2
    const rr = r + Math.sin(seed * 1.7 + i * 2.3) * 1.5 * lesson.lineWobble
    return [cx + Math.cos(a) * rr, cy + Math.sin(a) * rr] as const
  })
  const mid = (p: readonly [number, number], q: readonly [number, number]) => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]
  const start = mid(pts[n - 1]!, pts[0]!)
  let d = `M${start[0]} ${start[1]}`
  pts.forEach((p, i) => {
    const m = mid(p, pts[(i + 1) % n]!)
    d += `Q${p[0]} ${p[1]} ${m[0]} ${m[1]}`
  })
  return `${d}Z`
}
