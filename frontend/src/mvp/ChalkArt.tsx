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

type Stroke = { d: string; hi?: boolean; glyph?: boolean }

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
/** A letter or a question mark: always drawn solid, since a dashed letter stops reading as one. */
const g = (d: string): Stroke => ({ d, glyph: true })

type P = [number, number]
const N: Record<'a' | 'l' | 'r', P> = { a: [24, 9], l: [11, 37], r: [37, 37] }
const G: P[] = [[8, 9], [40, 10], [9, 39], [39, 38]]
const D: P[] = [[24, 8], [8, 38], [40, 38]]
const W: P[] = [[34, 14], [29, 26], [39, 26]]
/** The little question mark the Board writes in a spot still to answer, centred on (x, y). */
const ask = (x: number, y: number) => `M${x - 2.4} ${y - 2.6}a2.4 2.4 0 1 1 3.4 2.2c-.7.4-1 .9-1 1.7M${x} ${y + 3.6}v.1`

/** Each drawing lists its strokes in the order the Board would draw them; `hi` is the piece it picks out. Every one
 * spans the grid (about 4 to 44), so the art fills the same share of every card. */
export const ART: Record<string, Stroke[]> = {
  // Search trees: the lesson's tree, with the new key landing on the right.
  tree: [s(ring(...N.a, 5.5)), s(link(N.a, N.l, 5.5)), s(ring(...N.l, 5.5)), s(link(N.a, N.r, 5.5)), s(ring(...N.r, 5.5), true)],
  // Arrays: a row of four cells, one picked out.
  cells: [s(box(4, 15, 10, 18, 2)), s(box(14, 15, 10, 18, 2)), s(box(24, 15, 10, 18, 2), true), s(box(34, 15, 10, 18, 2))],
  // Recursion: frames inside frames, down to the base case.
  frames: [s(box(4, 6, 40, 36, 4)), s(box(11, 13, 26, 22, 3)), s(box(18, 20, 12, 8, 2.5), true)],
  // Graphs: four nodes, two of the edges crossing.
  graph: [s(ring(...G[0]!, 4.5)), s(ring(...G[1]!, 4.5)), s(link(G[0]!, G[1]!, 4.5)), s(ring(...G[2]!, 4.5)), s(link(G[0]!, G[3]!, 4.5)), s(link(G[1]!, G[2]!, 4.5)), s(ring(...G[3]!, 4.5), true), s(link(G[2]!, G[3]!, 4.5))],
  // Balancing: a leaning chain of three, and the turn that fixes it.
  rotate: [s(ring(12, 9, 5)), s(link([12, 9], [24, 24], 5)), s(ring(24, 24, 5)), s(link([24, 24], [36, 39], 5)), s(ring(36, 39, 5)), s('M30 5.5a15 15 0 0 1 12 13m0 0-4.4-2m4.4 2 1.8-4.3', true)],
  // Scheduling: jobs on a timeline, the running one picked out.
  gantt: [s('M4 43H44'), s(box(4, 5, 22, 8, 4)), s(box(16, 18, 24, 8, 4), true), s(box(4, 31, 13, 8, 4)), s(box(23, 31, 21, 8, 4))],
  // Databases: a three by three table, one cell picked out.
  table: [s(box(4, 6, 40, 36, 3)), s('M4 18H44M4 30H44'), s('M17.3 6V42M30.7 6V42'), s(box(19.3, 20, 9.4, 8, 1.2), true)],
  // Networks: two machines and a packet between them.
  packet: [s(box(4, 12, 12, 24, 3)), s('M7.5 30h5'), s(box(32, 12, 12, 24, 3)), s('M35.5 30h5'), s('M16 24h4.5M27.5 24H32'), s(box(20.5, 20.5, 7, 7, 1.5), true)],
  // Distributed basics: three machines that must agree.
  ring3: [s(ring(...D[0]!, 5)), s(link(D[0]!, D[1]!, 5)), s(ring(...D[1]!, 5)), s(link(D[1]!, D[2]!, 5)), s(ring(...D[2]!, 5)), s(link(D[2]!, D[0]!, 5)), s(ring(24, 28, 3), true)],
  // Code review: one line out, one line in, and the tick.
  diff: [s('M4 9h5M13 9H40'), s('M4 21h5M6.5 18.5v5M13 21H36'), s('M13 33H24'), s('M28 35l4.5 4.5L44 28', true)],
  // A deployed project: code, the pipeline, the servers it lands on.
  pipeline: [s(box(4, 12, 16, 24, 3)), s('M10 20l-3 4 3 4M14 20l3 4-3 4'), s('M22.5 24h6m-3-3 3 3-3 3', true), s(box(31, 8, 13, 9, 2)), s(box(31, 19.5, 13, 9, 2)), s(box(31, 31, 13, 9, 2)), s('M35 12.5h1M35 24h1M35 35.5h1')],
  // A first version: a finished screen, its one button picked out.
  firstver: [s(box(8, 4, 32, 40, 4)), s('M8 12H40'), s('M13 18H35M13 23.5H30'), s(box(13, 32, 22, 7, 3.5), true)],
  // Prototyping: the same screen as a quick sketch, lines overshooting, a box crossed out.
  wire: [s('M6.5 7.2C17 5.8 30 6.6 41.5 5.9'), s('M40.4 4.6C41.2 17 40.1 30 40.9 43.6'), s('M42.2 42.4C30 43.5 18 42.6 6 43.3'), s('M7.8 44.6C7 31 8.3 18 7.4 4.8'), s('M7.5 13.4C18 12.6 30 13.7 40.6 12.9'), s('M13 19.2l21 9M34 19.2l-21 9'), s('M13.5 35.5c3.5-1.2 7.5 1 11-.4', true)],
  // System design: three services and the links between them.
  services: [s(box(4, 6, 15, 11, 2.5)), s('M19 11.5H29'), s(box(29, 6, 15, 11, 2.5)), s('M11.5 17l7.5 15M36.5 17L29 32'), s(box(16.5, 32, 15, 11, 2.5), true)],
  // Timed sets: one time bar split across three questions; the one you're on picked out.
  timebar: [s(box(4, 6, 40, 7, 3.5)), s('M17.3 6v7M30.7 6v7'), s(box(4, 20, 11, 20, 2.5)), s(box(18.5, 20, 11, 20, 2.5), true), s(box(33, 20, 11, 20, 2.5)), g(ask(9.5, 29.5)), g(ask(38.5, 29.5))],
  // Mock rounds: a question card facing a small whiteboard with a tree sketched on it.
  board: [s(box(4, 12, 15, 21, 2.5)), g(ask(11.5, 21.5)), s(box(24, 7, 20, 27, 2.5)), s('M30 34l-3 8M38 34l3 8'), s(ring(...W[0]!, 2.4)), s(link(W[0]!, W[1]!, 2.4)), s(ring(...W[1]!, 2.4)), s(link(W[0]!, W[2]!, 2.4)), s(ring(...W[2]!, 2.4), true)],
  // One extra mock: the same round, with a second whiteboard behind the first.
  board2: [s(box(4, 12, 15, 21, 2.5)), g(ask(11.5, 21.5)), s('M28 7V4.5a1.5 1.5 0 0 1 1.5-1.5h13A1.5 1.5 0 0 1 44 4.5V27'), s(box(24, 8, 17, 26, 2.5)), s('M29 34l-3 8M36 34l3 8'), s(ring(32.5, 15, 2.2)), s(link([32.5, 15], [28.5, 26], 2.2)), s(ring(28.5, 26, 2.2)), s(link([32.5, 15], [36.5, 26], 2.2)), s(ring(36.5, 26, 2.2), true)],
  // Framing a problem: a tangle of worry funnelled into one clean box.
  frame: [s('M6.5 15c5-7 13 1 8 6.5S5 26 9.5 31.5s11 1 7.5 7'), s('M21 9l10 11.5M21 39l10-11.5'), s(box(32, 18, 12, 12, 2.5), true)],
  // Customer interviews: three quotes feeding a column of notes, one quote picked out.
  quotes: [s(box(4, 6, 18, 8, 4)), s(box(4, 20, 18, 8, 4), true), s(box(4, 34, 18, 8, 4)), s('M22 10l6 5M22 24h6M22 38l6-5'), s(box(28, 5, 16, 38, 2.5)), s('M32 13h8M32 19h8M32 25h5')],
  // Picking a segment: a pie, one slice taken.
  pie: [s(ring(24, 24, 19)), s('M24 24V5M24 24l16.45 9.5'), s('M24 24V10A14 14 0 0 1 36.12 31Z', true)],
  // Jobs to be done: why someone switches from one thing to another.
  swap: [s(box(4, 12, 14, 24, 3)), s(box(30, 12, 14, 24, 3)), s('M21 24h6m-3.5-3.5 3.5 3.5-3.5 3.5', true)],
  // Metrics: the funnel from the lesson, the leak picked out.
  funnel: [s(box(4, 6, 40, 9, 4.5)), s(box(10, 19.5, 28, 9, 4.5)), s(box(16.5, 33, 15, 9, 4.5), true)],
  // Prioritising: effort against value, the idea that goes first picked out.
  matrix: [s('M6 4V42H44'), s(ring(16, 32, 3.5)), s(ring(32, 31, 3.5)), s(ring(17, 15, 3.5)), s(ring(35, 13, 4), true)],
  // Pricing tests: A against B, two price columns, the winner picked out.
  ab: [s('M4 43H44'), s(box(9, 22, 12, 18, 2)), s(box(27, 12, 12, 28, 2), true), g('M12.5 17 15 11l2.5 6M13.5 15h3'), g('M31 1.8v6h2.6a1.5 1.5 0 0 0 0-3H31h2.2a1.5 1.5 0 0 0 0-3Z')],
  // Unit economics: what each customer adds up to.
  bars: [s('M4 43H44'), s(box(7, 27, 9, 13, 2)), s(box(19.5, 17, 9, 23, 2)), s(box(32, 7, 9, 33, 2), true)],
  // Getting users: an acquisition loop, each user bringing the next.
  loop: [s(ring(24, 6, 4)), s('M29.4 6.8A18 18 0 0 1 41.2 18.6m0 0 1-4.4m-1 4.4-3.3-3', true), s(ring(42, 24, 4)), s('M41.2 29.4A18 18 0 0 1 29.4 41.2'), s(ring(24, 42, 4)), s('M18.6 41.2A18 18 0 0 1 6.8 29.4'), s(ring(6, 24, 4)), s('M6.8 18.6A18 18 0 0 1 18.6 6.8')],
  // Pitching: three slides, and the story arc over them.
  slides: [s(box(4, 27, 11, 9, 2)), s(box(18.5, 27, 11, 9, 2)), s(box(33, 27, 11, 9, 2)), s('M9.5 22C15 6 33 6 38.5 22m0 0-1.2-4.3m1.2 4.3 3.4-3', true)],
  // Mock investor round: your slides facing the question you'll be asked.
  slideq: [s(box(4, 6, 16, 10, 2)), s(box(4, 19, 16, 10, 2)), s(box(4, 32, 16, 10, 2)), s('M22.5 24H27'), s(ring(36, 24, 8.5), true), g(ask(36, 23))],
  // Term sheets: who owns what, as one split bar, the founders' share picked out.
  captable: [s(box(4, 17, 40, 14, 3)), s('M23 17v14M35 17v14'), s(box(6.5, 19.5, 14, 9, 1.5), true), s('M4 38h10M23 38h6M35 38h4')]
}

/** Which drawing each card gets, by card id. A card not listed falls back to its art name. */
const BY_ID: Record<string, string> = {
  arrays: 'cells', recursion: 'frames', bst: 'tree', graphs: 'graph', balancing: 'rotate',
  sched: 'gantt', sql: 'table', net: 'packet', dist: 'ring3',
  git: 'diff', project: 'pipeline', design: 'services',
  timed: 'timebar', mock: 'board', retake: 'board2', retakep: 'board2',
  problem: 'frame', interviews: 'quotes', segments: 'pie', jtbd: 'swap',
  metrics: 'funnel', priority: 'matrix', proto: 'wire', pricing: 'ab',
  unit: 'bars', gtm: 'loop', pitch: 'slides', terms: 'captable', mvp: 'firstver', mockpitch: 'slideq'
}
const BY_ART: Record<string, string> = { tree: 'tree', stack: 'cells', loop: 'frames', globe: 'graph', schedule: 'gantt', chart: 'bars', bus: 'packet', code: 'diff', sprout: 'pipeline', lamp: 'services', exam: 'board', bell: 'timebar', query: 'frame', chai: 'quotes', pencil: 'wire', bolt: 'board2', book: 'captable', cards: 'ring3', shield: 'rotate' }

export const artFor = (id: string, art?: string) => BY_ID[id] ?? BY_ART[art ?? ''] ?? 'cells'

export default function ChalkArt({ id, art, proof, locked, size = 48, draw, layer, className }: {
  /** The card's id; picks the drawing. */
  id: string
  art?: string
  proof: Proof
  /** A deeper card bought with points: its art is a solid, quiet silhouette of what you'd earn (dashed always means
   * "not started"). */
  locked?: boolean
  size?: number
  /** Draw it in with the pencil, once: only for a change the student is watching (a card turning Proven). */
  draw?: boolean
  /** Only the base of the drawing ('back') or only the piece it picks out ('front'), for the holo card's 3D lift
   * (src/mvp/holo/HoloDepth.tsx). Each keeps its place in the stroke order, so dashes and the draw-in still line up. */
  layer?: 'back' | 'front'
  className?: string
}) {
  const strokes = ART[artFor(id, art)]!
  const half = Math.ceil(strokes.length / 2)
  const dashed = (i: number) => !strokes[i]!.glyph && ((proof === 'new' && !locked) || (proof === 'practising' && i >= half))
  return (
    <svg className={cx('ca', locked ? 'locked' : proof, className, { draw })} width={size} height={size} viewBox="0 0 48 48" fill="none" stroke="currentColor" strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {strokes.map((st, i) => layer && !st.hi === (layer === 'front') ? null : (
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
