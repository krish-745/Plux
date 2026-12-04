/**
 * Arena kit v2: the shapes every part reads. A room is an opponent you choose to face; it carries the same axes as the
 * student's own record for the goal, so the two can be laid side by side (the Tape).
 */
export type Tint = 'pis' | 'blue' | 'lav' | 'paper'

/** What a finished run can count as (D017/D018: a mock adds checks toward proof; it never proves a skill on its own). */
export type Counts = 'checks' | 'practice' | 'capped' | 'fixture'

export interface Opponent {
  id: string
  title: string
  /** who plays it, in a few words */
  who: string
  /** a card-art loop (src/mvp/cardArt.ts ART) */
  art: string
  tint: Tint
  /** a Plux icon for small places (rows, results) */
  icon: string
  mins: number
  counts: Counts
  /** the house rules, as short facts: "Notebook closed", "Hints free" */
  rules: string[]
  /** how hard it pushes on each axis of the goal, 0 to 4; a missing axis is 0 */
  push: Record<string, number>
  /** what the room is, in one line */
  brief: string
  /** the room asks for a clock: a slide starts it, not a tap */
  timed?: boolean
}

export interface Axis {
  /** the axis's name, as the student's record names it */
  k: string
  /** the student's level from graded rounds, 0 to 4 */
  you: number
  /** how hard this opponent pushes there, 0 to 4 */
  push: number
  /** where the student's level comes from, for its hover tip: evidence one hover away */
  why?: string
}

export const COUNTS_WORD: Record<Counts, string> = {
  checks: 'Counts toward proof',
  practice: 'Practice',
  capped: 'Practice, capped',
  fixture: 'Not graded yet',
}
