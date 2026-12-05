/**
 * Arena riff v1 sample data, behind the shapes the kit reads (src/base/arena/types.ts). Rooms and offers are the wires'
 * round-3 fixtures (MOD-10/11/12, 03g §3), with each room's push written on the goal's own axes so the tape can lay
 * the student's level beside it. Levels are sample graded rounds. Nothing here is validated.
 */
import type { CardFace } from '@/base/pass/badge'
import type { Axis, Opponent } from '@/base/arena'
import type { PlayedMatch } from '@/base/arena'

export type GoalId = 'backend' | 'quant' | 'founder'
export const GOALS: { id: GoalId; word: string }[] = [
  { id: 'backend', word: 'Backend engineer' },
  { id: 'quant', word: 'Quant' },
  { id: 'founder', word: 'Founder' },
]

/** the student's level per axis, from their last graded rounds; the axes are the goal's rubric */
export const LEVELS: Record<GoalId, Record<string, number>> = {
  backend: { 'Problem solving': 3, 'Trade-offs': 2, Clarity: 3, 'Edge cases': 1, Speed: 2 },
  quant: { Probability: 2, 'Mental maths': 3, Speed: 2, Explaining: 1 },
  founder: { Asking: 2, Numbers: 1, Pitching: 2, Listening: 3 },
}

export const ROOMS: Record<string, Opponent> = {
  oa: { id: 'oa', title: 'Online assessment mock', who: 'Marked by code', art: 'exam', tint: 'paper', icon: 'checked-doc', mins: 20, counts: 'checks', timed: true,
    brief: '5 questions in 20 minutes. Your notebook stays closed until you submit.',
    rules: ['Notebook closed', 'Hints off', 'Flag, save after'],
    push: { 'Problem solving': 3, 'Trade-offs': 1, Clarity: 1, 'Edge cases': 4, Speed: 4, Probability: 1, 'Mental maths': 2 } },
  osmid: { id: 'osmid', title: 'OS mid-sem paper', who: 'A past paper, its format', art: 'schedule', tint: 'lav', icon: 'notes', mins: 25, counts: 'checks', timed: true,
    brief: '5 past-paper questions in 25 minutes, in that paper’s format.',
    rules: ['Past paper', 'Notebook closed', 'Marked by code'],
    push: { 'Problem solving': 3, 'Trade-offs': 1, Clarity: 2, 'Edge cases': 3, Speed: 3 } },
  tech: { id: 'tech', title: 'Technical round', who: 'A backend interviewer', art: 'servers', tint: 'blue', icon: 'servers', mins: 15, counts: 'capped',
    brief: 'Design a rate limiter out loud. It pushes on trade-offs and on what breaks.',
    rules: ['Talk or type', 'Scored by a fixed rubric'],
    push: { 'Problem solving': 3, 'Trade-offs': 4, Clarity: 3, 'Edge cases': 3, Speed: 1, Explaining: 3 } },
  trees: { id: 'trees', title: 'Practice: trees', who: 'From past papers', art: 'tree', tint: 'pis', icon: 'node-tree', mins: 8, counts: 'practice',
    brief: 'Four questions on AVL trees and heaps. Take a nudge whenever you’re stuck.',
    rules: ['Hints free', 'At your pace'],
    push: { 'Problem solving': 2, 'Trade-offs': 1, Clarity: 1, 'Edge cases': 2, Speed: 1 } },
  viva: { id: 'viva', title: 'Project viva', who: 'Asks about your chat app', art: 'code', tint: 'lav', icon: 'mic', mins: 10, counts: 'capped',
    brief: 'Explain one design choice in your own project, then defend it.',
    rules: ['Talk or type', 'About your own work'],
    push: { 'Problem solving': 2, 'Trade-offs': 3, Clarity: 4, 'Edge cases': 1, Speed: 1, Pitching: 2, Listening: 2 } },
  pitch: { id: 'pitch', title: 'Seed pitch', who: 'An angel, 40 pitches this month', art: 'megaphone', tint: 'paper', icon: 'rocket', mins: 15, counts: 'capped',
    brief: 'Three minutes to pitch, then the questions. It ends at 12 turns.',
    rules: ['12 turns', 'Talk or type'],
    push: { Clarity: 3, 'Trade-offs': 2, Pitching: 4, Numbers: 4, Asking: 1, Listening: 2 } },
  prof: { id: 'prof', title: 'Meet a professor', who: 'Runs a systems lab', art: 'book', tint: 'blue', icon: 'book', mins: 10, counts: 'capped',
    brief: 'Ask for a summer project in five minutes without wasting theirs.',
    rules: ['12 turns', 'Talk or type'],
    push: { Clarity: 2, 'Problem solving': 1, Asking: 3, Listening: 2, Pitching: 2 } },
  quantpath: { id: 'quantpath', title: 'Dice and expectation', who: 'Learn, practise, then the mock', art: 'calculator', tint: 'pis', icon: 'calculator', mins: 30, counts: 'checks',
    brief: 'A worked scene on the Board, three practice items with hints, then the Quant-format test.',
    rules: ['Learn, then mock', 'Items written by us'],
    push: { Probability: 3, 'Mental maths': 3, Speed: 3, Explaining: 2, 'Problem solving': 2 } },
  /* T264: live rooms on the backend (ArenaScreen: #arena/rapid, #arena/gate, #arena/quant) */
  rapid: { id: 'rapid', title: 'Rapid fire', who: 'Three to eight quick questions', art: 'bolt', tint: 'paper', icon: 'bolt', mins: 5, counts: 'checks',
    brief: 'Questions on your goal, one at a time. It runs once and sets where you start.',
    rules: ['No hints', 'Once', 'Marked by code'],
    push: { 'Problem solving': 2, Speed: 3, 'Mental maths': 2, Probability: 1 } },
  gate: { id: 'gate', title: 'GATE mock', who: 'A full paper, draft', art: 'exam', tint: 'lav', icon: 'checked-doc', mins: 180, counts: 'checks', timed: true,
    brief: 'A paper in the GATE format. Every answer saves as you go.',
    rules: ['180 minutes', 'Numeric answers', 'Marked by code'],
    push: { 'Problem solving': 4, 'Edge cases': 3, Speed: 3 } },
  quanttest: { id: 'quanttest', title: 'Quant online test', who: 'The reported format', art: 'calculator', tint: 'pis', icon: 'calculator', mins: 60, counts: 'checks', timed: true,
    brief: 'Timed sections, then a market-making game.',
    rules: ['Timed sections', 'No going back'],
    push: { Probability: 3, 'Mental maths': 4, Speed: 4, Numbers: 2 } },
  sprint: { id: 'sprint', title: 'Mental maths sprint', who: 'Your ghost: your own best', art: 'bolt', tint: 'paper', icon: 'bolt', mins: 8, counts: 'checks', timed: true,
    brief: '80 in 8 minutes, no going back. +1 right, −1 wrong.',
    rules: ['80 in 8', 'No going back', 'Ghost after, not during'],
    push: { 'Mental maths': 4, Speed: 4, Probability: 1, Numbers: 3 } },
  market: { id: 'market', title: 'Market-making', who: 'Order flow, a hidden value', art: 'chart', tint: 'lav', icon: 'scale', mins: 6, counts: 'fixture',
    brief: 'Quote a two-sided market on the sum of three dice. One die shows each round.',
    rules: ['4 rounds', 'Code checks the P&L'],
    push: { Probability: 4, 'Mental maths': 3, Speed: 3, Explaining: 1, Numbers: 3 } },
  customer: { id: 'customer', title: 'Customer interview', who: 'A canteen owner, 5 hidden facts', art: 'chai', tint: 'pis', icon: 'quotes', mins: 12, counts: 'capped',
    brief: 'Fix a script with planted bad questions, then find what the owner isn’t saying.',
    rules: ['2 parts', 'Code counts facts found'],
    push: { Asking: 4, Listening: 4, Numbers: 1, Pitching: 1, Clarity: 2 } },
}

/** MOD-11 offers per goal: up next, first, also, and only on request (MOD-12 keeps every room askable) */
export const OFFERS: Record<GoalId, { next: string; first: string[]; also: string[]; ask: string[] }> = {
  backend: { next: 'oa', first: ['tech', 'trees'], also: ['viva', 'osmid', 'rapid'], ask: ['gate', 'pitch', 'prof', 'customer', 'market', 'quantpath'] },
  quant: { next: 'quantpath', first: ['sprint', 'market'], also: ['trees', 'oa', 'rapid'], ask: ['quanttest', 'tech', 'customer', 'pitch'] },
  founder: { next: 'customer', first: ['pitch', 'viva'], also: ['prof', 'rapid'], ask: ['market', 'tech', 'oa'] },
}

/** MOCK-01: the plan places a mock before the real date */
export const UPCOMING: Record<GoalId, { t: string; when: string; days: number }> = {
  backend: { t: 'your OA', when: '14 Dec', days: 12 },
  quant: { t: 'the Quant test', when: '9 Jan', days: 38 },
  founder: { t: 'the incubation interview', when: 'Feb', days: 70 },
}

/** where each level comes from: the round that graded it, in a few words (evidence one hover away) */
export const WHY: Record<string, string> = {
  'Problem solving': 'Tuesday’s technical round: picked a real design',
  'Trade-offs': 'Tuesday: named the option, not what it costs',
  Clarity: 'Tuesday: asked before designing',
  'Edge cases': 'OA mock, 9 days ago: missed the empty input',
  Speed: 'Last sprint: 61 in 8 minutes',
  Probability: 'Dice practice: 2 of 4 first try',
  'Mental maths': 'Sprint ghost: 61',
  Explaining: 'Not graded yet',
  Asking: 'Canteen interview: 3 of 5 facts found',
  Numbers: 'Unit economics sheet: LTV off by 4x',
  Pitching: 'Seed pitch: ran past 2 minutes',
  Listening: 'Canteen interview: let her finish',
}

export function axesFor(goal: GoalId, o: Opponent): Axis[] {
  return Object.entries(LEVELS[goal]).map(([k, you]) => ({ k, you, push: o.push[k] ?? 0, why: WHY[k] }))
}

/** the counts on the back of the student's pass */
export const PASS_FACTS = ['Solved alone 10 of 19', 'Sprint ghost 61']

/** what Plux says about the match, in one line: the axis it leans on hardest, or that it doesn't */
export function scout(axes: Axis[], hard: Axis | null): { lead: string; mark?: string; tail: string } {
  if (!hard) return { lead: 'Nothing here runs past you. ', tail: 'A clean run is yours to take.' }
  const others = axes.filter((a) => a.push > a.you && a !== hard).length
  return { lead: 'It leans on ', mark: hard.k.toLowerCase(), tail: `, where you’re at ${hard.you} of 4${others ? `. ${others === 1 ? 'One more gap' : `${others} more gaps`} in amber.` : '.'}` }
}

export const FACE: CardFace = {
  name: 'Riya',
  line: 'B.Tech CSE · year 3',
  intro: 'Learns by breaking things',
  tags: ['systems', 'chai', 'hackathons'],
  heading: 'Backend engineer',
  term: '2026–27 · odd sem',
  days: { kept: 3, target: 4 },
}

/** the last four weeks, oldest first: one cell each on the record */
export const PLAYED: PlayedMatch[] = [
  { id: 'p1', o: ROOMS.trees!, when: '4 weeks ago', state: 'practice', headline: '2 of 4 alone. Heaps took a nudge.' },
  { id: 'p2', o: ROOMS.sprint!, when: '26 days ago', state: 'counted', headline: '44, your first ghost.' },
  { id: 'p3', o: ROOMS.viva!, when: '3 weeks ago', state: 'practice', headline: 'Clear on why, thin on what it cost.' },
  { id: 'p4', o: { ...ROOMS.oa!, title: 'OA mock: strings' }, when: '18 days ago', state: 'counted', headline: '3 of 5 right. Ran out of time on the last.' },
  { id: 'p5', o: ROOMS.viva!, when: '2 weeks ago', state: 'split', headline: 'The three gradings disagreed, so it didn’t count.' },
  { id: 'p6', o: ROOMS.trees!, when: '12 days ago', state: 'practice', headline: '3 of 4 alone.' },
  { id: 'p7', o: ROOMS.sprint!, when: '10 days ago', state: 'counted', headline: '52, eight past your ghost.' },
  { id: 'p8', o: { ...ROOMS.oa!, title: 'OA mock: arrays' }, when: '9 days ago', state: 'counted', headline: '4 of 5 right. Hashing went wrong.' },
  { id: 'p9', o: ROOMS.tech!, when: 'Tuesday', state: 'practice', headline: 'Solid on 2 of 4. Trade-offs is the one to fix.' },
  { id: 'p10', o: ROOMS.sprint!, when: 'Yesterday', state: 'counted', headline: '61, nine past your ghost.' },
  { id: 'p11', o: ROOMS.tech!, when: 'Today', state: 'grading', headline: 'Three gradings are still reading it.' },
]

export const STUDIO: { id: string; word: string; what: string; icon: string; art: string; tint: Opponent['tint'] }[] = [
  { id: 'game', word: 'Game', what: 'Mental maths sprint', icon: 'bolt', art: 'bolt', tint: 'paper' },
  { id: 'sheet', word: 'Sheet', what: 'Is a customer worth it?', icon: 'cells', art: 'pie', tint: 'blue' },
  { id: 'canvas', word: 'Canvas', what: 'Fix a sign-up screen', icon: 'pen', art: 'pencil', tint: 'lav' },
  { id: 'pad', word: 'Pad', what: '150 words, both sides', icon: 'notes', art: 'book', tint: 'pis' },
  { id: 'talk', word: 'Talk', what: 'Pitch an angel', icon: 'mic', art: 'megaphone', tint: 'paper' },
]

/* ---------- The sprint (M21): 80 items in 8 minutes, four options, forward only; +1 right, −1 wrong, 0 blank ---------- */

export interface SprintItem { q: string; options: number[]; right: number }

/** a small seeded generator, so the set (and the ghost's run on it) is the same every time */
function rng(seed: number) {
  let s = seed >>> 0
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32)
}

export function sprintItems(seed = 7, n = 80): SprintItem[] {
  const r = rng(seed)
  const int = (a: number, b: number) => a + Math.floor(r() * (b - a + 1))
  return Array.from({ length: n }, (_, i) => {
    const kind = i % 5
    let q: string, a: number
    if (kind === 0) { const x = int(24, 96), y = int(17, 89); q = `${x} + ${y}`; a = x + y }
    else if (kind === 1) { const x = int(120, 480), y = int(36, 119); q = `${x} − ${y}`; a = x - y }
    else if (kind === 2) { const x = int(12, 39), y = int(3, 9); q = `${x} × ${y}`; a = x * y }
    else if (kind === 3) { const y = int(3, 9), a0 = int(11, 48); q = `${a0 * y} ÷ ${y}`; a = a0 }
    else { const p = [10, 20, 25, 50, 75][int(0, 4)]!, x = int(2, 18) * 20; q = `${p}% of ${x}`; a = (p * x) / 100 }
    const near = [a + 10, a - 10, a + 1, a - 1, a + 2, a - 9].filter((v) => v > 0 && v !== a)
    const wrong: number[] = []
    while (wrong.length < 3) { const v = near[int(0, near.length - 1)]!; if (!wrong.includes(v)) wrong.push(v) }
    const right = int(0, 3)
    const options = [...wrong]
    options.splice(right, 0, a)
    return { q, options, right }
  })
}

/** the student's own best run on this set: reached 52, 45 right, 6 wrong, 1 skipped (score 39) */
export const GHOST: ('right' | 'wrong' | 'skip' | 'blank')[] = Array.from({ length: 80 }, (_, i) =>
  i >= 68 ? 'blank' : i === 31 ? 'skip' : [15, 40, 59].includes(i) ? 'wrong' : 'right',
)
/** yesterday's run (PLAYED: 61, nine past the ghost before it): 64 right, 3 wrong, 1 skipped, 68 reached */
export const GHOST_SCORE = 61
