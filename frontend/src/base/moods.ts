/**
 * Every face the professor pulls, and the moment that earns it.
 * Screens name a moment; only this table knows which state or expression it looks like.
 * Expressions need the idle state: every other state draws its own face or shape.
 */
import type { StateId } from '@/bot/states'

export type Beat = 'hop' | 'nod' | 'shake' | 'tilt' | 'perk'

export interface Mood {
  state: StateId
  expression?: string
  beat?: Beat
  /** How long a passing reaction lasts, in ms. States with a minimum run at least that long. */
  hold?: number
  why: string
}

export const MOODS = {
  rest: { state: 'idle', why: 'Nothing needs the student right now.' },

  /* Teaching */
  listening: { state: 'idle', expression: 'attentif', why: 'The mic is open or the student is writing their answer.' },
  asking: { state: 'idle', expression: 'curieux', why: 'It has asked something and is waiting.' },
  notYet: { state: 'idle', expression: 'confus', beat: 'tilt', hold: 2200, why: 'A wrong answer: it is working out how the student got there.' },
  recheck: { state: 'idle', expression: 'mefiant', beat: 'shake', hold: 1800, why: 'Wrong again on the walk-through: are you sure about that?' },
  right: { state: 'idle', expression: 'heureux', beat: 'hop', hold: 1500, why: 'A correct answer after help.' },
  firstTry: { state: 'idle', expression: 'hilare', beat: 'hop', hold: 1900, why: 'Correct with no help at all, the rare one.' },
  almost: { state: 'idle', expression: 'excite', beat: 'hop', hold: 2200, why: 'One more clean try and this skill is proven.' },
  surprised: { state: 'idle', expression: 'surpris', beat: 'perk', hold: 1200, why: 'The student knew something before being taught it.' },
  bored: { state: 'idle', expression: 'blase', hold: 1500, why: 'The student skipped the warm-up question.' },
  saved: { state: 'wink', beat: 'nod', hold: 1500, why: 'Kept in notes, just between the two of you.' },
  looking: { state: 'wide', beat: 'perk', hold: 1800, why: 'The student is showing it something: a photo of a board.' },
  thinking: { state: 'thinking', why: 'A named step is running. It is the only loading state.' },
  flagged: { state: 'exclaim', hold: 2000, why: 'The student is flagging something on the board.' },
  sheepish: { state: 'idle', expression: 'timide', beat: 'nod', hold: 2200, why: 'It may have got something wrong, or it is asking for trust.' },
  paused: { state: 'sleep', why: 'The lesson is paused.' },

  /* Plan and proof */
  newBoard: { state: 'hexagon', why: 'An empty board: a blank cell, nothing in it yet (the egg is retired, lead, 5 Dec).' },
  notStarted: { state: 'hexagon', hold: 1800, why: 'A skill nobody has tested yet.' },
  proven: { state: 'idle', expression: 'fier', beat: 'hop', hold: 2000, why: 'A skill backed by real evidence.' },
  solid: { state: 'hexagon', hold: 1600, why: 'The Skills view: proven skills are the solid pieces.' },
  replan: { state: 'swirl', hold: 1300, why: 'The plan is being rearranged.' },
  note: { state: 'notify', beat: 'perk', hold: 2200, why: 'It has a new note for the student.' },
  deadline: { state: 'alert', hold: 2400, why: 'An exam is getting close.' },

  /* Rhythm of the day */
  tonight: { state: 'idle', expression: 'somnolent', hold: 2000, why: 'The late, short set before bed.' },
  dozing: { state: 'sleep', why: 'No one has touched the page for a while.' },

  /* What it knows about the student */
  forgetting: { state: 'idle', expression: 'effraye', hold: 1400, why: 'The pointer is on Forget.' },
  forgot: { state: 'idle', expression: 'triste', beat: 'nod', hold: 1800, why: 'The student deleted a memory. Sad about the fact, never about the student.' },
  strict: { state: 'idle', expression: 'colere', beat: 'nod', hold: 1800, why: 'The student picked the strict voice, and this is what it looks like.' }
} satisfies Record<string, Mood>

export type MoodId = keyof typeof MOODS
export const moodOf = (id: MoodId): Mood => MOODS[id]
