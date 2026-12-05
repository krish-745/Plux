/**
 * What clicking a card does, and what it costs (review K3): the verb and the price a student weighs before they click.
 * A pure rule on the card's state, so the hover chip, the phone chip and the open card can't disagree.
 */
import type { Proof, Skill } from '@/base/journey'

/** Where a card in practice is up to: its step out of five. Sample data until lessons report their own place. */
const STEP: Record<string, number> = { bst: 3, sched: 4, interviews: 2, priority: 3 }
const START_MIN = { core: 6, support: 5, stretch: 8 } as const

export interface CardAction {
  verb: string
  cost: string
  /** Due now: the strongest tone, and on a phone the chip shows without a hover. */
  due: boolean
  /** In progress or due: on a phone the chip shows without a hover (K4). */
  needs: boolean
}

export function cardAction(skill: Pick<Skill, 'id' | 'weight' | 'price'>, proof: Proof): CardAction {
  if (skill.price && proof === 'new') return { verb: 'Open', cost: `⚡${skill.price}`, due: false, needs: false }
  switch (proof) {
    case 'fading':
      return { verb: 'Review', cost: '2 min', due: true, needs: true }
    case 'practising':
      return { verb: 'Continue', cost: `${STEP[skill.id] ?? 2} of 5`, due: false, needs: true }
    case 'proven':
      return { verb: 'Keep fresh', cost: '1 min', due: false, needs: false }
    case 'claimed':
      return { verb: 'Test out', cost: '3 questions', due: false, needs: false }
    default:
      return { verb: 'Start', cost: `${START_MIN[skill.weight]} min`, due: false, needs: false }
  }
}

/** The open card's one button: the chip's verb with its object, so it reads as an action (R3). */
export function actionLabel(skill: Pick<Skill, 'id' | 'weight' | 'price'>, proof: Proof) {
  if (skill.price && proof === 'new') return 'Unlock it'
  return { fading: 'Review it', practising: 'Practise it', proven: 'Keep it fresh', claimed: 'Test it out', new: 'Start it' }[proof]
}

/**
 * What each card asks you to do on your own to count as proven (U2): the card's own task, in student words. The
 * evidence rule behind every one is the same (two strong passes, one unseen and alone: evidence.ts), so the page says
 * that once and each card says only its task. Sample data until the curriculum writes these.
 */
const BAR_OF: Record<string, string> = {
  arrays: 'Pick the right array move for 3 new problems, no hints',
  recursion: 'Trace a fresh recursive call to its base case and back',
  bst: 'Place a new value in an unseen tree and say why it goes there',
  graphs: 'Choose BFS or DFS for a new problem and walk it by hand',
  balancing: 'Rotate an unbalanced tree back into shape',
  sched: 'Order a fresh set of jobs and justify the policy',
  sql: 'Write a query that joins two tables and returns the right rows',
  net: 'Follow one request hop by hop and name each layer',
  dist: 'Explain how three nodes agree when one goes quiet',
  git: 'Review a pull request and catch the real bug in it',
  project: 'Ship one thing to a live URL that someone else can open',
  design: 'Sketch a service that keeps working when traffic doubles',
  timed: '70% on a timed medium set',
  mock: 'Clear two mock rounds on the rubric',
  retake: 'Clear one more mock round on the rubric',
  retakep: 'Pitch once more and answer every follow-up',
  problem: 'Turn a messy complaint into one problem you can test',
  interviews: 'Run an interview that never leads the witness',
  segments: 'Pick one segment and show why it comes first',
  jtbd: 'Name the job a customer hires a product for, from their words',
  metrics: 'Find where a funnel leaks and the number that proves it',
  priority: 'Rank five ideas by impact and effort and defend the top one',
  proto: 'Make a rough prototype someone can click through',
  pricing: 'Run an A/B price test and read the result correctly',
  unit: 'Work out what one customer earns you after costs',
  gtm: 'Draw a loop that brings in your next ten users',
  pitch: 'Tell the story in three slides and land the ask',
  terms: 'Read a term sheet and say who owns what after the round',
  mvp: 'Build the smallest version that tests your one big guess',
  mockpitch: 'Pitch to a mock investor and handle the hard question'
}
export const barFor = (s: Pick<Skill, 'id' | 'ev'>) => BAR_OF[s.id] ?? 'Do it once on your own, then again on a fresh one'

/** When the card next asks for a check, in plain words. */
export function nextCheck(skill: Pick<Skill, 'id' | 'weight' | 'price'>, proof: Proof) {
  const { cost } = cardAction(skill, proof)
  if (skill.price && proof === 'new') return 'Unlock it to see its first check'
  return {
    fading: `Today: a ${cost} review`,
    practising: `Next: step ${cost}`,
    proven: `In about a week: a ${cost} recall`,
    claimed: `Any time: a ${cost} check`,
    new: `When you start: a ${cost} first look`
  }[proof]
}
