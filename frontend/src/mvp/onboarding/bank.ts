/**
 * Onboarding's first proof, in code (LOOP-20, LOOP-21, LOOP-23, R-020, R-021, R-197). Sample questions only: the real
 * ones come from the question bank. No model decides anything here; every rule is a pure function with a test.
 */
import type { PersonaId } from '@/base/journey'

export const DONT = 'Don’t know'
export interface Q { skill: string; ask: string; code?: string; options: string[]; right: string }
export interface Answer { q: Q; pick: string }
export const isRight = (a: Answer) => a.pick === a.q.right

/* ── Teach a junior (LOOP-23, R-021): the student names a topic, then three questions on it ── */
export interface Topic { id: string; t: string; art: string; /** the plan card a pass lands on, if the goal has one */ card?: string; qs: [Q, Q, Q] }
export const TOPICS: Topic[] = [
  {
    id: 'arrays', t: 'Arrays', art: 'stack', card: 'arrays',
    qs: [
      { skill: 'arrays', ask: 'a = [4, 9, 1, 7]. What is a[2]?', options: ['4', '9', '1', DONT], right: '1' },
      { skill: 'arrays', ask: 'You reverse [1, 2, 3, 4] in place by swapping the ends inwards. How many swaps?', options: ['1', '2', '3', DONT], right: '2' },
      { skill: 'arrays', ask: 'Finding a number in an unsorted array of n items takes how long, worst case?', options: ['1 step', 'log n steps', 'n steps', DONT], right: 'n steps' }
    ]
  },
  {
    id: 'recursion', t: 'Recursion', art: 'loop', card: 'recursion',
    qs: [
      { skill: 'recursion', ask: 'f(n) returns n + f(n − 1), and f(0) is 0. What is f(4)?', options: ['4', '10', '24', DONT], right: '10' },
      { skill: 'recursion', ask: 'What stops a recursive function from running forever?', options: ['A loop', 'A base case', 'A return type', DONT], right: 'A base case' },
      { skill: 'recursion', ask: 'fib(0) is 0, fib(1) is 1, and fib(n) is fib(n − 1) + fib(n − 2). What is fib(5)?', options: ['3', '5', '8', DONT], right: '5' }
    ]
  },
  {
    id: 'sql', t: 'SQL basics', art: 'pillar', card: 'sql',
    qs: [
      { skill: 'sql', ask: 'Which keyword filters rows?', options: ['SELECT', 'WHERE', 'ORDER BY', DONT], right: 'WHERE' },
      { skill: 'sql', ask: 'A table has 12 rows. WHERE age > 20 matches 5 of them. What does COUNT(*) with that filter return?', options: ['5', '7', '12', DONT], right: '5' },
      { skill: 'sql', ask: 'Which join keeps every row of the left table?', options: ['INNER JOIN', 'LEFT JOIN', 'CROSS JOIN', DONT], right: 'LEFT JOIN' }
    ]
  },
  {
    id: 'prob', t: 'Probability', art: 'cards',
    qs: [
      { skill: 'prob', ask: 'A fair coin, two tosses. What is the chance of two heads?', options: ['1/2', '1/3', '1/4', DONT], right: '1/4' },
      { skill: 'prob', ask: 'One fair die. What is the chance of rolling more than 4?', options: ['1/6', '1/3', '1/2', DONT], right: '1/3' },
      { skill: 'prob', ask: 'Two fair dice. What is the chance the sum is 7?', options: ['1/12', '1/9', '1/6', DONT], right: '1/6' }
    ]
  },
  {
    id: 'linalg', t: 'Linear algebra', art: 'globe',
    qs: [
      { skill: 'linalg', ask: 'What is the dot product of [1, 2] and [3, 4]?', options: ['7', '10', '11', DONT], right: '11' },
      { skill: 'linalg', ask: 'A 2 × 3 matrix times a 3 × 4 matrix gives what size?', options: ['3 × 3', '2 × 4', '4 × 2', DONT], right: '2 × 4' },
      { skill: 'linalg', ask: 'What is the determinant of [[2, 1], [4, 2]]?', options: ['0', '2', '8', DONT], right: '0' }
    ]
  },
  {
    id: 'metrics', t: 'Product metrics', art: 'chart', card: 'metrics',
    qs: [
      { skill: 'metrics', ask: '200 people joined in March. 50 of them used the app in April. What is the one-month retention?', options: ['20%', '25%', '50%', DONT], right: '25%' },
      { skill: 'metrics', ask: 'Which one is a vanity metric for a study app?', options: ['Total downloads', 'Day-7 retention', 'Cards proven per user', DONT], right: 'Total downloads' },
      { skill: 'metrics', ask: '1,000 daily users and 4,000 monthly users. What is the stickiness, daily over monthly?', options: ['4%', '25%', '40%', DONT], right: '25%' }
    ]
  }
]
export const topicOf = (id: string) => TOPICS.find((t) => t.id === id)

/** "Nothing yet" is an answer too: one idea in under a minute, then one question on it (the claim-nothing path). */
export const MICRO = {
  topic: 'arrays',
  t: 'Arrays',
  idea: 'An array keeps items in a row, numbered from 0.',
  rule: 'So a[0] is the first item and a[2] is the third.',
  cells: ['5', '8', '3'],
  q: { skill: 'arrays', ask: 'a = [5, 8, 3]. What is a[1]?', options: ['5', '8', '3', DONT], right: '8' } as Q
}

export type Word = 'Proven' | 'In progress' | 'Not started'
export type Level = 'Intermediate' | 'Beginner' | null
export interface Outcome { word: Word; level: Level; right: number; total: number; ev: string }

/**
 * MOD-01 on a three-question test-out, all done alone with no hints: three of three is two strong passes on different
 * items, one of them the unseen third, so it proves the card at Intermediate. One or two right is Beginner evidence,
 * In progress. None right leaves it Not started, and nothing is lost. A micro-lesson's single question tops out at
 * Beginner, since one item can never prove a card.
 */
export function outcomeOf(answers: Answer[]): Outcome {
  const total = answers.length
  const right = answers.filter(isRight).length
  if (total >= 3 && right === total) return { word: 'Proven', level: 'Intermediate', right, total, ev: `${right} of ${total} without hints. Strong evidence.` }
  if (right > 0) return { word: 'In progress', level: 'Beginner', right, total, ev: `${right} of ${total} right, no hints.` }
  return { word: 'Not started', level: null, right, total, ev: total ? `${right} of ${total} right. Nothing lost.` : 'Not tested yet.' }
}

/** "1 min 12 s", "48 s": the clock code measured, never a rounded promise (LOOP-21). */
export function took(ms: number) {
  const s = Math.max(1, Math.round(ms / 1000))
  return s < 60 ? `${s} s` : `${Math.floor(s / 60)} min ${s % 60} s`
}

/* ── Rapid fire (LOOP-20, R-020): the goal's highest-weight skills, 3 to 8 questions ── */
const RAPID: Record<PersonaId, Q[]> = {
  sde: [
    { skill: 'arrays', ask: 'Which is faster on an array of a million items?', options: ['Reading a[500]', 'Finding the number 500', 'Both the same', DONT], right: 'Reading a[500]' },
    { skill: 'recursion', ask: 'What does this print?', code: 'def f(n):\n    if n == 0: return 0\n    return n + f(n - 1)\n\nprint(f(3))', options: ['3', '5', '6', DONT], right: '6' },
    { skill: 'bst', ask: 'A search tree has 8 at the top, 3 to its left, and 6 right of 3. Where does 7 go?', options: ['Left of 6', 'Right of 6', 'Left of 8', DONT], right: 'Right of 6' },
    { skill: 'graphs', ask: 'Shortest path in a graph with no weights. Which search?', options: ['Breadth-first', 'Depth-first', 'Binary search', DONT], right: 'Breadth-first' },
    { skill: 'sched', ask: 'Round robin gives each job what?', options: ['A fixed time slice', 'Its own CPU', 'A turn by size', DONT], right: 'A fixed time slice' },
    { skill: 'sql', ask: 'GROUP BY dept, then COUNT(*). You get one row per what?', options: ['Employee', 'Department', 'Table', DONT], right: 'Department' },
    { skill: 'net', ask: 'Which protocol resends lost packets?', options: ['TCP', 'UDP', 'IP', DONT], right: 'TCP' }
  ],
  pm: [
    { skill: 'problem', ask: 'Which of these is a problem, not a solution?', options: ['We need an app', 'Students miss deadlines', 'Add a calendar', DONT], right: 'Students miss deadlines' },
    { skill: 'interviews', ask: 'Which question gets you the most honest answer?', options: ['Would you pay for this?', 'How did you solve this last time?', 'Do you like the idea?', DONT], right: 'How did you solve this last time?' },
    { skill: 'metrics', ask: 'Signups are up 40%, but weekly users are flat. What do you check first?', options: ['Ad spend', 'Whether new signups come back', 'App store rating', DONT], right: 'Whether new signups come back' },
    { skill: 'proto', ask: 'What should a first prototype test?', options: ['Every feature', 'The riskiest guess', 'The logo', DONT], right: 'The riskiest guess' },
    { skill: 'unit', ask: 'A user costs ₹200 to get and pays ₹50 a month. How many months to pay that back?', options: ['2', '4', '6', DONT], right: '4' },
    { skill: 'priority', ask: 'Same impact. One takes 2 days, one takes 2 weeks. Which goes first?', options: ['The 2-day one', 'The 2-week one', 'Whichever is newer', DONT], right: 'The 2-day one' },
    { skill: 'segments', ask: 'Your first segment should be who?', options: ['Everyone', 'People with the problem worst', 'The biggest market', DONT], right: 'People with the problem worst' },
    { skill: 'gtm', ask: 'Where do the first ten users usually come from?', options: ['Ads', 'Doing things by hand', 'App store search', DONT], right: 'Doing things by hand' }
  ]
}
export const RAPID_MIN = 3
export const RAPID_MAX = 8

/** The questions for this goal, highest weight first, skipping a topic the opener already tested. */
export function rapidFor(goal: PersonaId, tested?: string): Q[] {
  return RAPID[goal].filter((q) => q.skill !== tested).slice(0, RAPID_MAX)
}

/**
 * Early stop: week one starts on the highest-weight gap. The questions come highest weight first, so once a gap is
 * found nothing after it can change where week one starts. Stop then, but never before three answers, and always by
 * the end of the list. A "Don't know" is a gap.
 */
export function rapidDone(answers: Answer[], total: number) {
  if (answers.length >= Math.min(total, RAPID_MAX)) return true
  return answers.length >= RAPID_MIN && answers.some((a) => !isRight(a))
}
/** The gap week one starts on: the first miss, which is the highest-weight one. */
export const gapOf = (answers: Answer[]) => answers.find((a) => !isRight(a))?.q.skill ?? null
