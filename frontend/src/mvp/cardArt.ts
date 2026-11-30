/**
 * A skill card's art: its picture from the Plux icon set (src/base/icons), run through devault's Drift by hand
 * (tools/ascii-assets, recipes card-art-*) as a short loop on black, so the card is alive. The black drops out and the
 * light is recoloured in the card's own ink by an SVG filter (Drift.tsx), so one loop sits on every tint. Pure: no clock, no Math.random.
 */
import type { Proof, Skill } from '@/base/journey'

export type Tint = 'pis' | 'blue' | 'lav' | 'paper'
export const TINTS: Tint[] = ['pis', 'blue', 'lav', 'paper']

/** the art names skills use (journey.ts `art`), each with a devault still built from it */
export const ART = ['bolt', 'bell', 'book', 'bus', 'pencil', 'schedule', 'stack', 'sprout', 'loop', 'globe', 'exam', 'chart', 'cards', 'tree', 'shield', 'query', 'lamp', 'code', 'chai'] as const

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
