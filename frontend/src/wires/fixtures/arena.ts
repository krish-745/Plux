/*
 * Arena fixtures for /wires round 3. Copied from /mvp (src/mvp/arena.ts, studio.ts) where /mvp has them, and written
 * here where it doesn't yet (Quant, market-making, the hidden-fact customer). Every number a flow shows is computed by
 * code from these. Nothing here is validated: results say "fixture" wherever they appear.
 */

export type GoalId = 'backend' | 'quant' | 'founder'
export const GOALS: { id: GoalId; t: string; depth: string }[] = [
  { id: 'backend', t: 'Backend engineer', depth: 'Your goal' },
  { id: 'quant', t: 'Quant', depth: 'Deep goal, data pending' },
  { id: 'founder', t: 'Founder', depth: 'Deep goal, data pending' },
]

/* ── Rooms (MOD-10/11/12, 03g §3). `flow` is what opens. ───────────────────── */
export type Flow = 'interview' | 'mock' | 'practice' | 'sprint' | 'market' | 'customer' | 'sheet' | 'canvas' | 'pad' | 'quant'
export interface Room { id: string; flow: Flow; g: string; title: string; who: string; brief: string; mins: number; chips: string[]; style: [string, number][]; code: string }
export const ROOMS: Record<string, Room> = {
  oa: { id: 'oa', flow: 'mock', g: 'OA', title: 'Online assessment mock', who: 'Marked by code', brief: '5 questions, 20 minutes. Your notebook stays closed until you submit.', mins: 20, chips: ['Notebook closed', 'Flag, save after', 'Counts as proof'], style: [['Clock pressure', 4], ['Hints', 0], ['Asks for numbers', 2]], code: 'M4' },
  osmid: { id: 'osmid', flow: 'mock', g: 'OS', title: 'OS mid-sem, past-paper format', who: 'Mock this paper', brief: '5 past-paper questions in 25 minutes, in that paper’s format.', mins: 25, chips: ['Past paper', 'Counts as proof'], style: [['Clock pressure', 3], ['Hints', 0], ['Asks for numbers', 3]], code: 'EXM-03' },
  tech: { id: 'tech', flow: 'interview', g: 'T', title: 'Technical round', who: 'Backend interviewer at a product company', brief: 'Design a rate limiter out loud. It pushes on trade-offs and on what breaks.', mins: 15, chips: ['15 min', 'Voice or text', 'Practice score, capped'], style: [['Pushes on trade-offs', 4], ['Interrupts', 2], ['Asks for numbers', 3]], code: 'M5' },
  trees: { id: 'trees', flow: 'practice', g: 'P', title: 'Practice: trees', who: 'From past papers, hints free', brief: 'Four questions on AVL trees and heaps. Take a nudge whenever you’re stuck.', mins: 8, chips: ['About 8 min', 'Hints on'], style: [['Pushes on trade-offs', 1], ['Interrupts', 0], ['Asks for numbers', 2]], code: 'M3' },
  viva: { id: 'viva', flow: 'interview', g: 'V', title: 'Project viva', who: 'Asks about the chat app you built', brief: 'Explain one design choice in your own project, then defend it.', mins: 10, chips: ['10 min', 'Voice or text'], style: [['Pushes on trade-offs', 3], ['Interrupts', 3], ['Asks for numbers', 1]], code: 'M8' },
  pitch: { id: 'pitch', flow: 'interview', g: '₹', title: 'Seed pitch', who: 'An angel who has heard 40 pitches this month', brief: 'Two minutes to pitch, then questions. It ends at 12 turns.', mins: 15, chips: ['12 turns', 'Practised only'], style: [['Pushes on trade-offs', 2], ['Interrupts', 4], ['Asks for numbers', 4]], code: 'M19' },
  prof: { id: 'prof', flow: 'interview', g: 'P', title: 'Meet a professor', who: 'Runs a systems lab; you want a summer project', brief: 'Ask for a project in five minutes without wasting theirs.', mins: 10, chips: ['12 turns', 'Voice or text'], style: [['Pushes on trade-offs', 1], ['Interrupts', 1], ['Asks for numbers', 1]], code: 'M6' },
  quantpath: { id: 'quantpath', flow: 'quant', g: 'Q', title: 'Quant path: dice and expectation', who: 'Learn, practise, then the Quant-format mock', brief: 'A worked Board scene, three practice items with hints, then the Quant online test.', mins: 30, chips: ['Learn → practise → mock', 'Items written by us'], style: [['Clock pressure', 3], ['Hints', 3], ['Asks for numbers', 4]], code: 'R-363' },
  sprint: { id: 'sprint', flow: 'sprint', g: '+', title: 'Mental maths sprint', who: 'Your ghost is your own best run', brief: '80 in 8 minutes, no going back. +1 right, −1 wrong.', mins: 8, chips: ['80 in 8', 'Ghost after, not during'], style: [['Clock pressure', 4], ['Hints', 0], ['Asks for numbers', 4]], code: 'M21' },
  market: { id: 'market', flow: 'market', g: '⇅', title: 'Market-making game', who: 'Simulated order flow, hidden fair value', brief: 'Quote a two-sided market on the sum of three dice. One die shows each round.', mins: 6, chips: ['4 rounds', 'Code checks P&L'], style: [['Clock pressure', 3], ['Hints', 0], ['Asks for numbers', 4]], code: 'M20' },
  customer: { id: 'customer', flow: 'customer', g: 'C', title: 'Customer interview', who: 'A canteen owner with 5 hidden facts', brief: 'Fix a script with planted bad questions, then interview the customer.', mins: 12, chips: ['2 parts', 'Code counts facts found'], style: [['Pushes on trade-offs', 2], ['Interrupts', 1], ['Asks for numbers', 2]], code: 'M17' },
  sheet: { id: 'sheet', flow: 'sheet', g: '▦', title: 'Numbers case: unit economics', who: 'Code recomputes every cell', brief: 'Is a customer worth it? Fill margin, lifetime, LTV and payback.', mins: 10, chips: ['Sheet', 'Code checks'], style: [['Clock pressure', 1], ['Hints', 1], ['Asks for numbers', 4]], code: 'M16' },
  canvas: { id: 'canvas', flow: 'canvas', g: '◧', title: 'Fix this screen', who: 'Four planted flaws', brief: 'A sign-up screen with four planted flaws. Code measures each fix.', mins: 10, chips: ['Canvas', 'Code checks'], style: [['Clock pressure', 1], ['Hints', 1], ['Asks for numbers', 1]], code: 'M12' },
  pad: { id: 'pad', flow: 'pad', g: '¶', title: 'Answer writing', who: '150 words, both sides, then decide', brief: 'Word limit, shape and coverage checked by code; content is Practised.', mins: 12, chips: ['Pad', 'Practised'], style: [['Clock pressure', 2], ['Hints', 0], ['Asks for numbers', 1]], code: 'M7' },
}

/** MOD-11 offers per goal: first, also, and only on request (MOD-12 keeps every room askable). */
export const OFFERS: Record<GoalId, { next: string; first: string[]; also: string[]; ask: string[] }> = {
  backend: { next: 'oa', first: ['tech', 'trees'], also: ['viva', 'osmid'], ask: ['pitch', 'prof', 'customer', 'market', 'quantpath'] },
  quant: { next: 'quantpath', first: ['sprint', 'market', 'trees'], also: ['oa'], ask: ['tech', 'customer', 'pitch'] },
  founder: { next: 'customer', first: ['sheet', 'customer', 'viva'], also: ['pitch', 'prof'], ask: ['market', 'canvas', 'tech'] },
}
export const STUDIO = ['sprint', 'sheet', 'canvas', 'pad', 'pitch'] as const
export const STUDIO_KIND: Record<string, string> = { sprint: 'Game', sheet: 'Sheet', canvas: 'Canvas', pad: 'Pad', pitch: 'Talk', market: 'Game', customer: 'Talk' }
export const UPCOMING: Record<GoalId, { t: string; when: string; days: number }> = {
  backend: { t: 'Online assessment', when: '14 Dec', days: 12 },
  quant: { t: 'Quant online test (reported format)', when: '9 Jan', days: 38 },
  founder: { t: 'Incubation cell interview', when: 'Feb', days: 70 },
}

/* ── The timed mock (M4) and the past-paper mock, from /mvp ─────────────────── */
export interface Q { id: string; skill: string; q: string; options: string[]; right: number; why: string; source: string; hints?: [string, string] }
export const MOCK: Q[] = [
  { id: 'm1', skill: 'Heaps', q: 'Building a binary heap from n unsorted keys, bottom-up, costs', options: ['O(n)', 'O(n log n)', 'O(log n)', 'O(n²)'], right: 0, why: 'Most nodes sit near the leaves and barely move, so the sum is linear.', source: 'Past paper, 2024', hints: ['Count how far each level’s nodes can sink.', 'Half the nodes are leaves and sink 0. Add the levels up: about 2n.'] },
  { id: 'm2', skill: 'AVL rotations', q: 'Insert 1 into the AVL tree 3 → 2 (2 is the left child). Which fixes it?', options: ['Left rotation at 3', 'Right rotation at 3', 'Left-right at 2', 'Nothing, it’s balanced'], right: 1, why: 'Left-left case: one right rotation at the first unbalanced node, 3.', source: 'Past paper, 2023', hints: ['Which side is heavy? That names the case.', 'Left-left: the fix is one rotation, the opposite way, at 3.'] },
  { id: 'm3', skill: 'Hashing', q: 'With chaining, a lookup’s expected cost grows with', options: ['The key length only', 'The load factor', 'The table’s age', 'Nothing, always O(1)'], right: 1, why: 'Chains get longer as the table fills, so cost follows n / m.', source: 'Class notes, Lecture 16' },
  { id: 'm4', skill: 'BST delete', q: 'Deleting a BST node with two children, you swap it with', options: ['Its parent', 'The root', 'Its in-order successor', 'Any leaf'], right: 2, why: 'The successor keeps the order and has at most one child.', source: 'Past paper, 2024', hints: ['You need a node that keeps the order and is easy to remove.', 'The smallest key in the right subtree has no left child.'] },
  { id: 'm5', skill: 'Traversals', q: 'Which traversal of a BST prints the keys in sorted order?', options: ['Pre-order', 'In-order', 'Post-order', 'Level order'], right: 1, why: 'Left, node, right visits smaller keys first.', source: 'Past paper, 2022', hints: ['Think of where smaller keys live.', 'Visit left, then the node, then right.'] },
]
export const PAPER: Q[] = [
  { id: 'o1', skill: 'CPU scheduling', q: 'Three jobs arrive at time 0 with bursts of 6, 2 and 4 ms. The average waiting time under SJF is', options: ['2.67 ms', '4.67 ms', '4 ms', '6 ms'], right: 0, why: 'SJF runs 2, 4, 6: waits of 0, 2 and 6, so 8 / 3.', source: 'Past paper, 2024' },
  { id: 'o2', skill: 'CPU scheduling', q: 'Round robin with a very large time quantum behaves like', options: ['SJF', 'FCFS', 'Priority scheduling', 'Shortest remaining time'], right: 1, why: 'Every job finishes inside one quantum, so they simply run in arrival order.', source: 'Past paper, 2022' },
  { id: 'o3', skill: 'Deadlocks', q: 'Taking every lock in one global order prevents deadlock by breaking', options: ['Mutual exclusion', 'Hold and wait', 'No preemption', 'Circular wait'], right: 3, why: 'With one order, no cycle of waiting threads can form.', source: 'Past paper, 2025' },
  { id: 'o4', skill: 'Paging', q: 'With 4 KB pages, how many bits of an address are the page offset?', options: ['10', '12', '20', '32'], right: 1, why: '4 KB is 2¹² bytes, so 12 bits pick the byte inside the page.', source: 'Past paper, 2023' },
  { id: 'o5', skill: 'Semaphores', q: 'A semaphore set to 1 and wrapped around a critical section gives', options: ['Mutual exclusion', 'Deadlock freedom', 'Fair ordering', 'Nothing on its own'], right: 0, why: 'Only one thread can take the single permit, so only one is inside at a time.', source: 'Past paper, 2025' },
]
/** Quant item families, written by us (03g §4: no items from copyrighted books). Answers are exact; the family's
 *  enumeration check lives with the bank pipeline, not here. */
export const QUANT: Q[] = [
  { id: 'q1', skill: 'Dice', q: 'Two fair dice. What is the chance the sum is 7?', options: ['1/6', '1/12', '7/36', '1/9'], right: 0, why: '6 of the 36 equally likely pairs sum to 7.', source: 'Item family: dice, written by us', hints: ['List the pairs that make 7.', '(1,6) (2,5) (3,4) and the reverses: 6 of 36.'] },
  { id: 'q2', skill: 'Expectation', q: 'Flip a fair coin until the first head. Expected number of flips?', options: ['1.5', '2', '3', '4'], right: 1, why: 'Geometric with p = 1/2 has mean 1/p = 2.', source: 'Item family: coins, written by us', hints: ['Write E in terms of itself after one flip.', 'E = 1 + ½·0 + ½·E, so E = 2.'] },
  { id: 'q3', skill: 'Coins', q: 'Three fair flips. Chance of at least one head?', options: ['1/2', '3/4', '7/8', '5/8'], right: 2, why: 'Only TTT has no head: 1 − 1/8.', source: 'Item family: coins, written by us', hints: ['Count the one way to fail.', 'Only TTT fails: 1 − 1/8.'] },
  { id: 'q4', skill: 'Cards', q: 'Draw two cards without replacement. Chance both are aces?', options: ['1/169', '1/221', '1/26', '4/221'], right: 1, why: '(4/52)·(3/51) = 12/2652 = 1/221.', source: 'Item family: cards, written by us' },
  { id: 'q5', skill: 'Sequences', q: 'Next in 2, 6, 12, 20, 30, …?', options: ['40', '42', '44', '36'], right: 1, why: 'n(n+1): 6·7 = 42.', source: 'Item family: sequences, written by us' },
]

/* ── Mental maths sprint (M21) from /mvp studio.ts: seeded, +1 / −1, no going back ─ */
export function rng(seed: number) {
  let s = seed >>> 0
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32)
}
export interface SItem { a: number; b: number; op: '+' | '−' | '×'; options: number[]; right: number }
export function sprintItems(seed: number, n: number): SItem[] {
  const r = rng(seed)
  return Array.from({ length: n }, () => {
    const op = (['+', '−', '×'] as const)[Math.floor(r() * 3)]!
    const a = op === '×' ? 3 + Math.floor(r() * 17) : 12 + Math.floor(r() * 88)
    const b = op === '×' ? 3 + Math.floor(r() * 9) : 5 + Math.floor(r() * 60)
    const ans = op === '+' ? a + b : op === '−' ? a - b : a * b
    const opts = [ans, ans + 10, ans - 1, ans + 2].sort(() => r() - 0.5)
    return { a, b, op, options: opts, right: opts.indexOf(ans) }
  })
}
export const sprintScore = (items: SItem[], picks: (number | null)[]) => {
  let right = 0, wrong = 0
  picks.forEach((p, i) => { if (p == null) return; if (p === items[i]!.right) right++; else wrong++ })
  return { right, wrong, reached: right + wrong, score: right - wrong }
}
export const ghostLine = (score: number, best: number | null) =>
  best == null ? 'Your first run. It’s the ghost you race next time.' : score > best ? `New best, ${score - best} past your ghost.` : score === best ? 'Level with your ghost.' : `${best - score} behind your best of ${best}.`
/** R-151: a result line with no question or answer in it, one block per ten items. */
export const resultLine = (items: SItem[], picks: (number | null)[]) =>
  'Funda sprint ' + Array.from({ length: Math.ceil(items.length / 10) }, (_, k) => {
    const part = picks.slice(k * 10, k * 10 + 10)
    const ok = part.filter((p, j) => p != null && p === items[k * 10 + j]!.right).length
    return part.every((p) => p == null) ? '▫' : ok >= 8 ? '■' : ok >= 5 ? '▣' : '□'
  }).join('')

/* ── Market-making (M20): hidden fair value = sum of three dice, one revealed per round ─ */
export const DICE = [5, 2, 6] as const // the seed's hidden dice; total 13
export const MARKET_TRADERS = [
  // per round: each trader's view of the final sum (informed = truth, noise = fixed)
  [{ v: 13, informed: true }, { v: 9, informed: false }, { v: 12, informed: false }],
  [{ v: 13, informed: true }, { v: 14, informed: false }, { v: 10, informed: false }],
  [{ v: 13, informed: true }, { v: 11, informed: false }, { v: 8, informed: false }],
  [{ v: 13, informed: true }, { v: 12, informed: false }, { v: 14, informed: false }],
]
export const fairAfter = (round: number) => DICE.slice(0, round).reduce((a, b) => a + b, 0) + (3 - Math.min(round, 3)) * 3.5
export interface Quote { bid: number; ask: number }
export interface Fill { round: number; side: 'you sold' | 'you bought'; px: number; informed: boolean }
export function fills(quotes: Quote[]): Fill[] {
  const out: Fill[] = []
  quotes.forEach((q, r) => MARKET_TRADERS[r]!.forEach((t) => {
    if (t.v > q.ask) out.push({ round: r, side: 'you sold', px: q.ask, informed: t.informed })
    else if (t.v < q.bid) out.push({ round: r, side: 'you bought', px: q.bid, informed: t.informed })
  }))
  return out
}
export function marketReport(quotes: Quote[]) {
  const f = fills(quotes)
  const final = DICE.reduce((a, b) => a + b, 0)
  const pnl = f.reduce((s, x) => s + (x.side === 'you sold' ? x.px - final : final - x.px), 0)
  const inv = f.reduce((s, x) => s + (x.side === 'you bought' ? 1 : -1), 0)
  const widths = quotes.map((q) => q.ask - q.bid)
  const moved = quotes.slice(1).map((q, i) => {
    const mid = (q.bid + q.ask) / 2, prev = (quotes[i]!.bid + quotes[i]!.ask) / 2
    return Math.sign(mid - prev) === Math.sign(fairAfter(i + 1) - fairAfter(i)) || fairAfter(i + 1) === fairAfter(i)
  })
  // A fair-value quoter for comparison: ±1 around the fair value it can see (03g §6 ordering check)
  const ref = Array.from({ length: 4 }, (_, r) => ({ bid: fairAfter(r) - 1, ask: fairAfter(r) + 1 }))
  const rf = fills(ref)
  const refPnl = rf.reduce((s, x) => s + (x.side === 'you sold' ? x.px - final : final - x.px), 0)
  return {
    fills: f, final, pnl, inv, refPnl,
    checks: [
      { id: 'pnl', label: 'Made money at settlement', pass: pnl > 0, where: 'P&L', note: `${pnl >= 0 ? '+' : ''}${pnl.toFixed(1)}` },
      { id: 'spread', label: 'Spread 4 or tighter every round', pass: widths.every((w) => w <= 4 && w > 0), where: 'Quotes', note: widths.map((w) => w.toFixed(1)).join(', ') },
      { id: 'inv', label: 'Inventory within ±3 at the end', pass: Math.abs(inv) <= 3, where: 'Position', note: `${inv > 0 ? '+' : ''}${inv}` },
      { id: 'update', label: 'Moved the quote the way each die pointed', pass: moved.every(Boolean), where: 'Rounds 2–4', note: `${moved.filter(Boolean).length} of ${moved.length}` },
    ],
  }
}

/* ── Customer interview (M17): part 1 planted script, part 2 hidden facts ───── */
export const SCRIPT_LINES = [
  { t: 'Tell me about the last time the lunch rush went wrong.', bad: null },
  { t: 'Wouldn’t an app that takes orders ahead be great for you?', bad: 'Leading' },
  { t: 'How do you handle orders today, step by step?', bad: null },
  { t: 'If we built pre-ordering, would you pay ₹500 a month?', bad: 'Hypothetical' },
  { t: 'Our app uses AI to predict demand, so you never run out.', bad: 'Pitching' },
  { t: 'What have you already tried to fix the rush?', bad: null },
]
export const FACTS = [
  { id: 'f1', t: 'The rush is 12:50 to 1:20, after the 12:45 class ends', by: 'q-last' },
  { id: 'f2', t: 'She loses about 40 orders a day to the queue', by: 'q-cost' },
  { id: 'f3', t: 'She tried a token system last year and dropped it', by: 'q-tried' },
  { id: 'f4', t: 'Her nephew handles anything on a phone', by: 'q-who' },
  { id: 'f5', t: 'Cash is 70% of sales; UPI fees worry her', by: 'q-pay' },
]
export const ASKS = [
  { id: 'q-last', t: 'Walk me through yesterday’s lunch rush.', kind: 'good', reply: 'Class ends 12:45, and from 12:50 to 1:20 the line is out the door.' },
  { id: 'q-cost', t: 'What happens to people who give up on the line?', kind: 'good', reply: 'They go to the juice shop. I counted once: about forty a day.' },
  { id: 'q-pitch', t: 'Our app would fix that. Want to try it?', kind: 'pitch', reply: 'Maybe. Everyone says that.' },
  { id: 'q-tried', t: 'Have you tried anything for the line before?', kind: 'good', reply: 'Tokens, last year. People lost them, so I stopped.' },
  { id: 'q-hypo', t: 'Would you pay for something that fixed it?', kind: 'hypo', reply: 'If it works, sure, I suppose.' },
  { id: 'q-who', t: 'Who looks after the phone and the accounts?', kind: 'good', reply: 'My nephew. I don’t touch the phone much.' },
  { id: 'q-pay', t: 'How do most people pay you?', kind: 'good', reply: 'Mostly cash. UPI is maybe a third, and I don’t like the charges.' },
]

/* ── Interview script (M5) and its graded rubric, from /mvp ─────────────────── */
export const TURNS = [
  { them: 'Design a rate limiter for our public API. Where do you start?', you: 'First, is the limit per user or per API key? And what happens to a request over the limit?' },
  { them: 'Per key, and over the limit we return 429. Keys can be shared by a whole team.', you: 'Then a token bucket per key in Redis, refilled every second, so short bursts are fine.' },
  { them: 'Why a bucket and not a sliding window?', you: 'Sliding window is more exact, I think. The bucket is cheaper and allows bursts.' },
  { them: 'Redis goes down for a minute. What happens?', you: 'Hmm. We could just let requests through? Or keep a small local count on each server.' },
  { them: 'Good. That’s the round. Thanks.', you: '' },
]
export const REFLEX = ['Okay.', 'Achha, okay.', 'Right.', 'Mm, go on.']
export const CRITERIA = [
  { name: 'Problem solving', grades: [3, 3, 4], quote: 'Then a token bucket per key in Redis, refilled every second.', why: 'Picked a real design and placed it.', at: 1 },
  { name: 'Trade-offs', grades: [2, 2, 2], quote: 'Sliding window is more exact, I think.', why: 'Named the option, not what it costs.', at: 2 },
  { name: 'Clarity', grades: [3, 3, 3], quote: 'First, is the limit per user or per API key?', why: 'Asked before designing.', at: 0 },
  { name: 'Edge cases', grades: [1, 3, 4], quote: 'We could just let requests through?', why: 'The three gradings disagree here, so it doesn’t count.', at: 3 },
]
export const agreed = (g: number[]) => Math.max(...g) - Math.min(...g) <= 1
export const GRADING = ['Reading your answers', 'Grading, 1 of 3', 'Grading, 2 of 3', 'Grading, 3 of 3', 'Checking they agree']
export const BETTER: Record<number, string> = {
  2: 'A bucket allows bursts up to its size and costs one counter; a sliding window is exact but keeps a log per key. For shared team keys I’d pick the bucket and size it to the team.',
  3: 'Fail open for a minute with a local per-server count, so one Redis blip can’t take the API down, and alert on it.',
}

/* ── Studio: Sheet (M16) and Canvas (M12) truths, from /mvp studio.ts ───────── */
export const SHEET_IN = { price: 400, cost: 160, cac: 1200, churn: 0.1 }
export const sheetTruth = () => {
  const margin = SHEET_IN.price - SHEET_IN.cost
  const life = 1 / SHEET_IN.churn
  return { margin, life, ltv: margin * life, payback: SHEET_IN.cac / margin }
}
export const INKS = ['#a3a3a3', '#767676', '#595959', '#2b2b2b']

/* ── Results the student already has (sample, extended per room type) ──────── */
export interface Check { id: string; label: string; pass: boolean; where: string; note?: string }
export type Status = 'Counts as proof' | 'Practised' | 'Practice score, capped' | 'Split, not counted' | 'Fixture'
export interface Result {
  id: string; room: string; flow: Flow; title: string; when: string; status: Status; headline: string
  checks: Check[]; next: string; changed: string[]
  rubric?: typeof CRITERIA
  /** For replay: moments on a 0..1 line, each with a label and whether it went well */
  moments: { at: number; label: string; ok: boolean; detail?: string }[]
  saveable?: { id: string; t: string; fix: string }[]
  extra?: Record<string, string | number>
}
export const SEED_RESULTS: Result[] = [
  { id: 's-tech', room: 'tech', flow: 'interview', title: 'Technical round: rate limiter', when: 'Last Tuesday', status: 'Practice score, capped', headline: 'Solid on 2 of 4. Trade-offs is the one to fix.', rubric: CRITERIA,
    checks: CRITERIA.map((c, i) => ({ id: `c${i}`, label: c.name, pass: agreed(c.grades) && Math.round(c.grades.reduce((a, b) => a + b) / 3) >= 3, where: `Turn ${c.at + 1}`, note: agreed(c.grades) ? `${Math.round(c.grades.reduce((a, b) => a + b) / 3)}/4, graders agree` : 'Graders split' })),
    next: 'Redo turn 3: say what each option costs.', changed: ['Interview counts as practice until graders agree with people', 'Trade-offs added to Thursday’s plan (fixture)'],
    moments: [{ at: 0.08, label: 'Asked before designing', ok: true }, { at: 0.32, label: 'Placed a real design', ok: true }, { at: 0.55, label: 'Named the option, not the cost', ok: false, detail: TURNS[2]!.you }, { at: 0.78, label: 'Unsure when Redis fails', ok: false, detail: TURNS[3]!.you }] },
  { id: 's-oa', room: 'oa', flow: 'mock', title: 'OA mock: trees and hashing', when: '9 days ago', status: 'Counts as proof', headline: '3 of 5. Two to keep.',
    checks: MOCK.map((q, i) => ({ id: q.id, label: q.skill, pass: i !== 1 && i !== 3, where: `Q${i + 1}`, note: q.source })),
    next: 'A 4-day sprint on AVL rotations was offered; it’s in your plan.', changed: ['Heaps and Hashing: proof added', 'AVL rotations: Shaky', 'Sprint on AVL rotations added to Plan (4 days)'],
    moments: MOCK.map((q, i) => ({ at: (i + 0.5) / 5, label: `Q${i + 1} ${q.skill}`, ok: i !== 1 && i !== 3, detail: q.why })), saveable: [MOCK[1]!, MOCK[3]!].map((q) => ({ id: q.id, t: q.q, fix: `${q.options[q.right]}. ${q.why}` })) },
  { id: 's-sprint', room: 'sprint', flow: 'sprint', title: 'Mental maths sprint', when: 'Yesterday', status: 'Counts as proof', headline: '61 reached, score 52. 3 behind your ghost.', extra: { score: 52, best: 55, line: 'Funda sprint ■■■▣■■▣□' },
    checks: [{ id: 'acc', label: 'Right on 9 in 10 you answered', pass: false, where: 'Score', note: '93% on reached, but blocks 7–8 dropped' }, { id: 'pace', label: 'Reached half the set (40)', pass: true, where: 'Score', note: '61 reached' }],
    next: 'Multiplication by 7 and 8 slowed you. A 2-minute drill is on Today.', changed: ['Arithmetic speed: proof added', 'Ghost stays at 55'],
    moments: Array.from({ length: 8 }, (_, k) => ({ at: (k + 0.5) / 8, label: `Items ${k * 10 + 1}–${k * 10 + 10}`, ok: k !== 6 && k !== 7 })) },
  { id: 's-market', room: 'market', flow: 'market', title: 'Market-making: three dice', when: '3 days ago', status: 'Fixture', headline: 'P&L −2.5. Spread was fine; you didn’t move after die 2.', extra: { pnl: -2.5, ref: 3 },
    checks: [{ id: 'pnl', label: 'Made money at settlement', pass: false, where: 'P&L', note: '−2.5' }, { id: 'spread', label: 'Spread 4 or tighter every round', pass: true, where: 'Quotes', note: '3, 3, 2, 2' }, { id: 'inv', label: 'Inventory within ±3', pass: true, where: 'Position', note: '−2' }, { id: 'update', label: 'Moved the quote the way each die pointed', pass: false, where: 'Round 3', note: '2 of 3' }],
    next: 'Replay round 3: the second die was a 2 and your mid stayed at 12.', changed: ['Market making card: Practised (fixture, game not validated)'],
    moments: [{ at: 0.12, label: 'Round 1: 9–12, two fills', ok: true }, { at: 0.37, label: 'Die 1 = 5, moved up', ok: true }, { at: 0.62, label: 'Die 2 = 2, didn’t move', ok: false, detail: 'Fair value fell to 10.5; your mid stayed 12.' }, { at: 0.87, label: 'Die 3 = 6, informed buyer lifted you', ok: false }] },
  { id: 's-cust', room: 'customer', flow: 'customer', title: 'Customer interview: canteen', when: 'Last week', status: 'Counts as proof', headline: '3 of 5 hidden facts. One pitching turn.', extra: { facts: 3 },
    checks: [{ id: 'p1', label: 'Found the 3 planted questions in the script', pass: true, where: 'Part 1', note: '3 of 3' }, ...FACTS.map((f, i) => ({ id: f.id, label: f.t, pass: i < 3, where: 'Part 2' })), { id: 'pitch', label: 'No pitching turns', pass: false, where: 'Turn 3', note: '1 pitching turn' }],
    next: 'Ask how they pay and who runs the phone: two facts still hidden.', changed: ['Customer interviews: proof added (code counted facts)', 'Founder plan: talk to 5 real customers (outside step)'],
    moments: [{ at: 0.15, label: 'Rush timing found', ok: true }, { at: 0.35, label: 'Lost orders found', ok: true }, { at: 0.5, label: 'Pitched the app', ok: false, detail: 'Our app would fix that. Want to try it?' }, { at: 0.75, label: 'Token system found', ok: true }] },
  { id: 's-viva', room: 'viva', flow: 'interview', title: 'Project viva', when: '2 weeks ago', status: 'Split, not counted', headline: 'Split: the three gradings disagreed on Numbers.', checks: [{ id: 'v1', label: 'Owns the choice', pass: true, where: 'Turn 1' }, { id: 'v2', label: 'Knows the cost', pass: true, where: 'Turn 2' }, { id: 'v3', label: 'Numbers', pass: false, where: 'Turn 3', note: 'Graders split' }], next: 'Measure one number in your app before the next viva.', changed: ['Nothing moved: split results never count'], moments: [{ at: 0.2, label: 'Owned WebSockets', ok: true }, { at: 0.5, label: 'Named the cost', ok: true }, { at: 0.8, label: 'No measurement', ok: false }] },
]
/** R-127: solved alone over attempted, from the practice log */
export const TRIES = Array.from({ length: 19 }, (_, i) => ({ ok: i % 4 !== 3, hints: i % 5 === 1 || i % 7 === 2 ? 1 : 0 }))
