/**
 * A skill card's art: its picture from the Plux icon set (src/base/icons), run through devault's Drift by hand
 * (tools/ascii-assets, recipes card-art-*) as a short loop on black, so the card is alive. The black drops out and the
 * light is recoloured in the card's own ink by an SVG filter (Drift.tsx), so one loop sits on every tint. Pure: no clock, no Math.random.
 */
import type { Proof, Skill } from '@/base/journey'

export type Tint = 'pis' | 'blue' | 'lav' | 'paper'
export const TINTS: Tint[] = ['pis', 'blue', 'lav', 'paper']

/** every card picture there is, each a devault loop built from one icon in the Plux set (src/base/icons) */
export const ART = ['bell', 'bolt', 'book', 'briefcase', 'bus', 'calculator', 'cards', 'chai', 'chart', 'code', 'database', 'exam', 'flag', 'globe', 'graph', 'lamp', 'loop', 'megaphone', 'pencil', 'pie', 'query', 'rocket', 'schedule', 'servers', 'shield', 'sprout', 'stack', 'tag', 'ticket', 'tree'] as const

/** FNV-1a, enough to spread short ids */
function hash(s: string) {
  let h = 0x811c9dc5
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i)
    h = Math.imul(h, 0x01000193)
  }
  return h >>> 0
}

/** the card's field colour, from its id, so neighbours differ and a card keeps its colour */
export const tintOf = (id: string): Tint => TINTS[hash(`tint:${id}`) % TINTS.length]!

/** the recipe id for an art name; an art without a loop falls back to the bolt */
export const artId = (art: string) => `card-art-${(ART as readonly string[]).includes(art) ? art : 'bolt'}`
/** its loop and the poster frame shown before it plays (and under reduced motion) */
export function artUrl(art: string) {
  const id = artId(art)
  return { mp4: `/assets/ascii/${id}.mp4`, poster: `/assets/ascii/${id}-poster.webp` }
}

/**
 * Which picture each skill's card shows: one per skill, so no two cards in a deck look alike, and each fits what it
 * stands for. journey.ts keeps its own `art` names for the older faces and the frozen prototype; a skill missing
 * here (a new one) falls back to that name.
 */
export const CARD_ART: Record<string, (typeof ART)[number]> = {
  arrays: 'stack', recursion: 'loop', bst: 'tree', graphs: 'graph', balancing: 'shield',
  sched: 'schedule', sql: 'database', net: 'bus', dist: 'servers',
  git: 'code', project: 'rocket', design: 'lamp',
  timed: 'bell', mock: 'exam', retake: 'bolt',
  problem: 'query', interviews: 'chai', segments: 'pie', jtbd: 'cards',
  metrics: 'chart', priority: 'flag', proto: 'pencil', pricing: 'tag',
  unit: 'calculator', gtm: 'globe', pitch: 'megaphone', terms: 'book',
  mvp: 'sprout', mockpitch: 'briefcase', retakep: 'ticket'
}
export const cardArtOf = (skill: Pick<Skill, 'id' | 'art'>): string => CARD_ART[skill.id] ?? skill.art

/**
 * Where each loop's icon sits off the frame's centre, measured on its poster (the solid body only, not the drift
 * streak that trails in from the left), in % of the frame. The card moves the frame by these, so every icon lands on
 * the card's middle. Re-measure when a loop is re-exported.
 */
export const ART_SHIFT: Record<(typeof ART)[number], [number, number]> = {
  bell: [-13.2, -1.7],
  bolt: [-13.7, -2.4],
  book: [-13.3, -2.6],
  briefcase: [-13.0, -2.4],
  bus: [-12.7, -2.4],
  calculator: [-12.8, -1.7],
  cards: [-12.2, -3.0],
  chai: [-13.2, -1.9],
  chart: [-12.8, -4.1],
  code: [-13.3, -2.2],
  database: [-12.8, -2.2],
  exam: [-12.8, -1.9],
  flag: [-10.5, -2.4],
  globe: [-12.8, -2.2],
  graph: [-13.0, -2.2],
  lamp: [-12.8, -0.4],
  loop: [-12.8, 1.3],
  megaphone: [-15.7, -4.7],
  pencil: [-10.2, -5.5],
  pie: [-13.0, -2.2],
  query: [-12.5, -1.7],
  rocket: [-12.7, 1.3],
  schedule: [-12.8, -2.2],
  servers: [-12.8, -1.9],
  shield: [-13.0, -1.9],
  sprout: [-12.8, -4.5],
  stack: [-13.3, -2.2],
  tag: [-13.8, -0.5],
  ticket: [-12.7, -1.9],
  tree: [-13.2, -1.7]
}
export const artShift = (art: string): [number, number] => ART_SHIFT[artId(art).slice(9) as (typeof ART)[number]]

/**
 * How a proof state draws the art, so a card you only claimed never looks earned. Fill and frame carry it, never
 * colour alone (the proof word is always in the label):
 *   proven     the art solid on its tint
 *   practising the lower half solid, the upper half faint
 *   fading     washed out
 *   new        faint on its tint
 *   claimed    no tint: a line frame, the art drawn faint in the tint's colour
 *   locked     no tint: a dashed frame, the art fainter still
 */
export type Stage = Proof | 'locked'
export const stageOf = (skill: Pick<Skill, 'price'>, proof: Proof): Stage => (skill.price && proof === 'new' ? 'locked' : proof)
