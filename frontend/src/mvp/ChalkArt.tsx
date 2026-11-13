/**
 * Card art (review K1, K2, K6): each skill card's picture is a small piece of how the Board draws that idea, in the
 * Board's own line: one stroke weight, round caps, the card's ink, nothing filled. One component draws it everywhere
 * a card appears, and the proof state changes the drawing itself, not only its colour:
 *
 *   new         dashed and faint, like the Board's "?" spots: the card you will earn, as a silhouette
 *   claimed     solid pencil grey, no highlight: you said so, nothing proved yet
 *   practising  the first half drawn solid, the rest still dashed
 *   proven      solid, with the one piece the Board would pick out filled in
 *   fading      solid but faded; the state word beside it says why
 *
 * Drawn on a 48 grid. The stroke is 1.5 at 48px and scales with the art, so a large card's drawing is the same
 * drawing, not a thinner one.
 */
import type { CSSProperties } from 'react'
import type { Proof } from '@/base/journey'
import { cx } from '@/base/cx'

type Stroke = { d: string; hi?: boolean }

/* ── a few shapes, as paths so every stroke dashes the same way ── */
const ring = (x: number, y: number, r: number) => `M${x - r} ${y}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0`
const box = (x: number, y: number, w: number, h: number, r = 2.5) =>
  `M${x + r} ${y}H${x + w - r}a${r} ${r} 0 0 1 ${r} ${r}V${y + h - r}a${r} ${r} 0 0 1 ${-r} ${r}H${x + r}a${r} ${r} 0 0 1 ${-r} ${-r}V${y + r}a${r} ${r} 0 0 1 ${r} ${-r}`
/** A line between two nodes, stopping short of each ring as the Board's edges do. */
function link(a: [number, number], b: [number, number], ra: number, rb = ra) {
  const [dx, dy] = [b[0] - a[0], b[1] - a[1]]
  const len = Math.hypot(dx, dy)
  const [ux, uy] = [dx / len, dy / len]
  const f = (n: number) => +n.toFixed(2)
  return `M${f(a[0] + ux * (ra + 1.5))} ${f(a[1] + uy * (ra + 1.5))}L${f(b[0] - ux * (rb + 1.5))} ${f(b[1] - uy * (rb + 1.5))}`
}
const s = (d: string, hi = false): Stroke => ({ d, hi })

const N = { a: [24, 11] as [number, number], l: [13, 35] as [number, number], r: [35, 35] as [number, number] }
const G = [[10, 12], [38, 13], [11, 37], [37, 36]] as [number, number][]
const D = [[24, 10], [10, 36], [38, 36]] as [number, number][]

/** Each drawing lists its strokes in the order the Board would draw them; `hi` is the piece it picks out. */
export const ART: Record<string, Stroke[]> = {
  // Search trees: the lesson's tree, with the new key landing on the right.
  tree: [s(ring(...N.a, 5)), s(link(N.a, N.l, 5)), s(ring(...N.l, 5)), s(link(N.a, N.r, 5)), s(ring(...N.r, 5), true)],
  // Arrays: a row of four cells, one picked out.
  cells: [s(box(4, 16, 10, 16, 2)), s(box(14, 16, 10, 16, 2)), s(box(24, 16, 10, 16, 2), true), s(box(34, 16, 10, 16, 2))],
  // Recursion: frames inside frames, down to the base case.
  frames: [s(box(5, 7, 38, 34, 4)), s(box(11, 13, 26, 22, 3)), s(box(17, 19, 14, 10, 2.5), true)],
  // Graphs: four nodes, two of the edges crossing.
  graph: [s(ring(...G[0]!, 4)), s(ring(...G[1]!, 4)), s(link(G[0]!, G[1]!, 4)), s(ring(...G[2]!, 4)), s(link(G[0]!, G[3]!, 4)), s(link(G[1]!, G[2]!, 4)), s(ring(...G[3]!, 4), true), s(link(G[2]!, G[3]!, 4))],
  // Balancing: a leaning chain of three, and the turn that fixes it.
  rotate: [s(ring(14, 11, 4.5)), s(link([14, 11], [24, 24], 4.5)), s(ring(24, 24, 4.5)), s(link([24, 24], [34, 37], 4.5)), s(ring(34, 37, 4.5)), s('M31 8.5a13 13 0 0 1 9.5 11.5m0 0-4.4-1.6m4.4 1.6 1.4-4.4', true)],
  // Scheduling: jobs on a timeline, the running one picked out.
  gantt: [s('M5 42H43'), s(box(5, 8, 20, 7, 3.5)), s(box(16, 19, 22, 7, 3.5), true), s(box(5, 30, 12, 7, 3.5)), s(box(23, 30, 18, 7, 3.5))],
  // Databases: a three by three table, one cell picked out.
  table: [s(box(5, 9, 38, 30, 3)), s('M5 19H43M5 29H43'), s('M17.7 9V39M30.3 9V39'), s(box(20.2, 21.5, 7.6, 5, 1.2), true)],
  // Networks: two machines and a packet between them.
  packet: [s(box(4, 15, 12, 18, 3)), s('M7.5 28h5'), s(box(32, 15, 12, 18, 3)), s('M35.5 28h5'), s('M16 24h4.5M27.5 24H32'), s(box(20.5, 20.5, 7, 7, 1.5), true)],
  // Distributed basics: three machines that must agree.
  ring3: [s(ring(...D[0]!, 4.5)), s(link(D[0]!, D[1]!, 4.5)), s(ring(...D[1]!, 4.5)), s(link(D[1]!, D[2]!, 4.5)), s(ring(...D[2]!, 4.5)), s(link(D[2]!, D[0]!, 4.5)), s(ring(24, 27, 2.5), true)],
  // Code review: one line out, one line in, and the tick.
  diff: [s('M6 13h4M14 13H36'), s('M6 23h4M8 21v4M14 23H32'), s('M14 33H22'), s('M28 34l4 4 8-9', true)],
  // A deployed project: a box, and what goes up out of it.
  ship: [s(box(9, 24, 30, 18, 3)), s('M9 31H39'), s('M24 27V6'), s('M17 13l7-7 7 7', true)],
  // System design: three services and the links between them.
  services: [s(box(4, 8, 14, 10, 2.5)), s('M18 13H30'), s(box(30, 8, 14, 10, 2.5)), s('M11 18l7.5 14M37 18l-7.5 14'), s(box(17, 32, 14, 10, 2.5), true)],
  // Timed sets: a stopwatch.
  watch: [s('M20.5 6h7M24 6v5'), s(ring(24, 27, 15)), s('M35 14l2.5-2.5'), s('M24 27V18.5', true)],
  // Mock rounds: a marked sheet.
  sheet: [s(box(10, 5, 28, 38, 3)), s('M16 14H32M16 21H32'), s('M16 28H23'), s('M26 31l3.5 3.5 6.5-7.5', true)],
  // One extra attempt: round again.
  again: [s('M37 17a14 14 0 1 0 2 11'), s('M38 8v9h-9', true)],
  // Framing a problem: the question, ringed.
  question: [s(ring(24, 24, 17)), s('M18.5 19.5a5.5 5.5 0 1 1 8 4.9c-1.6.8-2.5 1.9-2.5 3.6v1'), s('M24 34.5v.5', true)],
  // Customer interviews: you ask, they answer.
  talk: [s(box(4, 6, 25, 15, 4)), s('M10 21l-2 6 7-6'), s(box(19, 25, 25, 15, 4), true), s('M38 40l2 5-7-5')],
  // Picking a segment: a pie, one slice taken.
  pie: [s(ring(24, 24, 17)), s('M24 24V7M24 24l14.7 8.5'), s('M24 24V11.5A12.5 12.5 0 0 1 34.8 30.3Z', true)],
  // Jobs to be done: why someone switches from one thing to another.
  swap: [s(box(4, 13, 13, 22, 3)), s(box(31, 13, 13, 22, 3)), s('M20 24h8m-3-3.5 3.5 3.5-3.5 3.5', true)],
  // Metrics: the funnel from the lesson, the leak picked out.
  funnel: [s(box(5, 7, 38, 8, 4)), s(box(10, 20, 28, 8, 4)), s(box(16, 33, 16, 8, 4), true)],
  // Prioritising: effort against value, the idea that goes first picked out.
  matrix: [s('M8 5V41H44'), s(ring(17, 31, 3)), s(ring(31, 30, 3)), s(ring(18, 16, 3)), s(ring(33, 14, 3.5), true)],
  // Prototyping: a screen sketched in boxes.
  wire: [s(box(8, 5, 32, 38, 4)), s('M8 13H40'), s(box(13, 18, 22, 10, 2)), s('M13 34H27', true)],
  // Pricing tests: a price tag.
  tag: [s('M7 9.5V21a3 3 0 0 0 .9 2.1l17 17a3 3 0 0 0 4.2 0l10.8-10.8a3 3 0 0 0 0-4.2l-17-17A3 3 0 0 0 20.8 7H9.5A2.5 2.5 0 0 0 7 9.5Z'), s(ring(15, 15, 2.5), true)],
  // Unit economics: what each customer adds up to.
  bars: [s('M4 42H44'), s(box(8, 27, 8, 15, 2)), s(box(20, 19, 8, 23, 2)), s(box(32, 9, 8, 33, 2), true)],
  // Getting users: one thing reaching out to many.
  reach: [s(ring(12, 24, 6)), s(link([12, 24], [36, 11], 6, 3)), s(link([12, 24], [38, 24], 6, 3)), s(link([12, 24], [36, 37], 6, 3)), s(ring(36, 11, 3)), s(ring(38, 24, 3), true), s(ring(36, 37, 3))],
  // Pitching: a slide on a stand, rising.
  slide: [s(box(5, 6, 38, 28, 3)), s('M24 34v7M17 42h14'), s('M14 27v-4M22 27v-8'), s('M30 27V15', true)],
  // Term sheets: a page, signed.
  terms: [s(box(10, 5, 28, 38, 3)), s('M16 13H32M16 19H32M16 25H26'), s('M15.5 35c2.5-4 4.5 3.5 7.5 0s4.5-2.5 7.5 0', true)]
}

/** Which drawing each card gets, by card id. A card not listed falls back to its art name. */
const BY_ID: Record<string, string> = {
  arrays: 'cells', recursion: 'frames', bst: 'tree', graphs: 'graph', balancing: 'rotate',
  sched: 'gantt', sql: 'table', net: 'packet', dist: 'ring3',
  git: 'diff', project: 'ship', design: 'services',
  timed: 'watch', mock: 'sheet', retake: 'again', retakep: 'again',
  problem: 'question', interviews: 'talk', segments: 'pie', jtbd: 'swap',
  metrics: 'funnel', priority: 'matrix', proto: 'wire', pricing: 'tag',
  unit: 'bars', gtm: 'reach', pitch: 'slide', terms: 'terms', mvp: 'ship', mockpitch: 'slide'
}
const BY_ART: Record<string, string> = { tree: 'tree', stack: 'cells', loop: 'frames', globe: 'graph', schedule: 'gantt', chart: 'bars', bus: 'packet', code: 'diff', sprout: 'ship', lamp: 'services', exam: 'sheet', bell: 'watch', query: 'question', chai: 'talk', pencil: 'wire', bolt: 'again', book: 'terms', cards: 'ring3', shield: 'rotate' }
export const artFor = (id: string, art?: string) => BY_ID[id] ?? BY_ART[art ?? ''] ?? 'cells'

export default function ChalkArt({ id, art, proof, size = 48, draw, className }: {
  /** The card's id; picks the drawing. */
  id: string
  art?: string
  proof: Proof
  size?: number
  /** Draw it in with the pencil, once: only for a change the student is watching (a card turning Proven). */
  draw?: boolean
  className?: string
}) {
  const strokes = ART[artFor(id, art)]!
  const half = Math.ceil(strokes.length / 2)
  const dashed = (i: number) => proof === 'new' || (proof === 'practising' && i >= half)
  return (
    <svg className={cx('ca', proof, className, { draw })} width={size} height={size} viewBox="0 0 48 48" fill="none" stroke="currentColor" strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {strokes.map((st, i) => (
        <path
          key={i}
          d={st.d}
          className={cx({ dash: dashed(i), hi: st.hi && proof === 'proven' })}
          {...(draw ? { pathLength: 1, style: { '--i': i } as CSSProperties } : {})}
        />
      ))}
    </svg>
  )
}
