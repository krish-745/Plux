/**
 * Studio in Arena (`03g` §2, R-355, R-356): where students make things, graded known-answer first (STU-01) and by code
 * for every number (STU-02). Rubric-only parts show as Practised until their grader passes its gate (STU-03).
 * Everything here is pure and offline; the UI is `StudioRooms.tsx`.
 *
 *   Game    M21 mental maths sprint: 80 four-option items in 8 minutes, +1 right, −1 wrong, no going back. With the
 *           ghost run (R-159: your best, then the comparison) and a spoiler-free result line to copy (R-151).
 *   Sheet   M16 numbers case: unit economics with stated assumptions. Code recomputes every cell.
 *   Canvas  M12 fix this screen: a sign-up screen with four planted flaws. Code measures each fix.
 *   Pad     M7/M23 answer writing: word limit, structure and coverage by code; the content rubric is Practised.
 */
import { proxy } from 'valtio/vanilla'
import { ratio } from '@/scenes/components'

/** A small seeded generator (mulberry32), so a set replays exactly and two students on one day get the same set. */
export function rng(seed: number) {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6d2b79f5) >>> 0
    let t = a
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

/* ── Game: M21 mental maths sprint ─────────────────────── */

export const SPRINT = { items: 80, secs: 480 } as const
export type Op = '+' | '−' | '×' | '÷'
export interface SprintItem { a: number; b: number; op: Op; options: number[]; right: number }

function solve(a: number, b: number, op: Op) {
  return op === '+' ? a + b : op === '−' ? a - b : op === '×' ? a * b : a / b
}
/** One item: the answer plus the three slips people make under time (off by one, off by ten, a swapped digit). */
function item(r: () => number): SprintItem {
  const op = (['+', '−', '×', '÷'] as Op[])[Math.floor(r() * 4)]!
  const n = (lo: number, hi: number) => lo + Math.floor(r() * (hi - lo + 1))
  let a = n(12, 99)
  let b = n(11, 89)
  if (op === '×') b = n(3, 19)
  if (op === '÷') {
    b = n(3, 12)
    a = b * n(4, 19)
  }
  if (op === '−' && b > a) [a, b] = [b, a]
  const right = solve(a, b, op)
  const swap = Number(String(right).split('').reverse().join(''))
  const traps = [right + 1, right - 1, right + 10, right - 10, swap].filter((x) => x !== right && x >= 0)
  const options = [right]
  for (const t of traps) if (options.length < 4 && !options.includes(t)) options.push(t)
  for (let k = 2; options.length < 4; k++) if (!options.includes(right + k)) options.push(right + k)
  /* shuffle with the same generator */
  for (let i = options.length - 1; i > 0; i--) {
    const j = Math.floor(r() * (i + 1))
    ;[options[i], options[j]] = [options[j]!, options[i]!]
  }
  return { a, b, op, options, right }
}
export function sprintItems(seed: number, n: number = SPRINT.items) {
  const r = rng(seed)
  return Array.from({ length: n }, () => item(r))
}
/** +1 right, −1 wrong, nothing for an item not reached. */
export function sprintScore(items: SprintItem[], picks: (number | null)[]) {
  let right = 0
  let wrong = 0
  picks.forEach((p, i) => {
    if (p == null) return
    if (p === items[i]!.right) right++
    else wrong++
  })
  return { right, wrong, reached: right + wrong, score: right - wrong }
}

/** R-159: the ghost is your own best run. The comparison shows after, never during, so it can't rush you. */
export const ghost = proxy({ best: null as null | { score: number; reached: number; day: number } })
export function compareGhost(now: { score: number }, best: typeof ghost.best) {
  if (!best) return 'Your first run. It’s the ghost you race next time.'
  if (now.score > best.score) return `New best, ${now.score - best.score} past your ghost.`
  if (now.score === best.score) return 'Level with your ghost.'
  return `${best.score - now.score} behind your best of ${best.score}.`
}
export function keepBest(now: { score: number; reached: number }, day: number) {
  if (!ghost.best || now.score > ghost.best.score) ghost.best = { ...now, day }
}
/**
 * R-151: a result line to copy, with no question or answer in it (spoiler-free), and no network call: one block per
 * ten items, filled by how many of them were right.
 */
export function resultLine(day: number, items: SprintItem[], picks: (number | null)[], secs: number = SPRINT.secs) {
  const s = sprintScore(items, picks)
  const blocks = Array.from({ length: Math.ceil(items.length / 10) }, (_, k) => {
    const part = picks.slice(k * 10, k * 10 + 10)
    const ok = part.filter((p, i) => p != null && p === items[k * 10 + i]!.right).length
    return ok >= 8 ? '■' : ok >= 5 ? '▣' : part.some((p) => p != null) ? '□' : '·'
  }).join('')
  return `Plux sprint, day ${day}: ${s.score} (${s.right} right, ${s.wrong} wrong) in ${Math.round(secs / 60)} min ${blocks}`
}

/* ── Sheet: M16 unit economics ─────────────────────────── */

export interface SheetInput { id: 'price' | 'cost' | 'cac' | 'churn'; label: string; unit: string; value: number; why: string }
export const SHEET_INPUTS: SheetInput[] = [
  { id: 'price', label: 'Price a month', unit: '₹', value: 199, why: '' },
  { id: 'cost', label: 'Cost to serve a month', unit: '₹', value: 59, why: '' },
  { id: 'cac', label: 'Cost to get one customer', unit: '₹', value: 900, why: '' },
  { id: 'churn', label: 'Customers lost a month', unit: '%', value: 8, why: '' }
]
export type SheetOut = 'margin' | 'life' | 'ltv' | 'payback' | 'ratio'
export const SHEET_OUTS: { id: SheetOut; label: string; unit: string; formula: string }[] = [
  { id: 'margin', label: 'Margin a month', unit: '₹', formula: 'price − cost' },
  { id: 'life', label: 'Months a customer stays', unit: 'months', formula: '100 ÷ churn %' },
  { id: 'ltv', label: 'Lifetime value', unit: '₹', formula: 'margin × months' },
  { id: 'payback', label: 'Months to earn back the cost', unit: 'months', formula: 'cost to get one ÷ margin' },
  { id: 'ratio', label: 'Lifetime value ÷ cost to get one', unit: '×', formula: 'lifetime value ÷ cost to get one' }
]
/** Every derived cell, worked out by code from the inputs. */
export function sheetTruth(v: Record<SheetInput['id'], number>): Record<SheetOut, number> {
  const margin = v.price - v.cost
  const life = v.churn > 0 ? 100 / v.churn : Infinity
  const ltv = margin * life
  return { margin, life, ltv, payback: margin > 0 ? v.cac / margin : Infinity, ratio: ltv / v.cac }
}
/** A cell is right within 1% (or 0.05 for small numbers), so rounding to one decimal passes. */
export const close = (got: number, want: number) => Number.isFinite(want) && Math.abs(got - want) <= Math.max(0.05, Math.abs(want) * 0.01)
export interface Check { id: string; label: string; pass: boolean; where: string; note?: string }
export function sheetChecks(inputs: SheetInput[], typed: Partial<Record<SheetOut, number>>): Check[] {
  const v = Object.fromEntries(inputs.map((i) => [i.id, i.value])) as Record<SheetInput['id'], number>
  const truth = sheetTruth(v)
  const cells = SHEET_OUTS.map((o) => {
    const got = typed[o.id]
    const pass = got != null && close(got, truth[o.id])
    return { id: o.id, label: o.label, pass, where: o.id, note: pass ? undefined : got == null ? 'Empty' : `Works out to ${fmt1(truth[o.id])}` }
  })
  const stated = inputs.filter((i) => i.why.trim().split(/\s+/).length >= 3)
  return [...cells, { id: 'why', label: 'Every assumption has a reason', pass: stated.length === inputs.length, where: 'inputs', note: stated.length === inputs.length ? undefined : `${inputs.length - stated.length} without a reason` }]
}
export const fmt1 = (n: number) => (Number.isFinite(n) ? String(Math.round(n * 10) / 10) : 'never')

/* ── Canvas: M12 fix this screen ───────────────────────── */

/** The screen as a spec our components draw (never model-written HTML). Four planted flaws, each measurable. */
export interface Screen { bodyInk: string; bg: string; buttonH: number; gap: number; secondary: 'primary' | 'link' }
export const PLANTED: Screen = { bodyInk: '#a3a3a3', bg: '#ffffff', buttonH: 20, gap: 13, secondary: 'primary' }
export const INKS = ['#a3a3a3', '#767676', '#595959', '#2b2b2b']
export const GRID = 8
export function canvasChecks(s: Screen): Check[] {
  const r = ratio(s.bodyInk, s.bg)
  return [
    { id: 'contrast', label: 'Body text reads at 4.5:1 or more', pass: r >= 4.5, where: 'body', note: `${Math.round(r * 100) / 100} : 1` },
    { id: 'target', label: 'The button is at least 24 px tall', pass: s.buttonH >= 24, where: 'button', note: `${s.buttonH} px` },
    { id: 'grid', label: `Spacing sits on the ${GRID} px grid`, pass: s.gap % GRID === 0, where: 'gap', note: `${s.gap} px` },
    { id: 'primary', label: 'One primary action', pass: s.secondary === 'link', where: 'secondary', note: s.secondary === 'link' ? undefined : 'Two buttons look equally important' }
  ]
}

/* ── Pad: M7, M23 answer writing ───────────────────────── */

export const PAD_TASK = {
  q: 'Should every first-year course have a weekly quiz? Argue both sides, then decide.',
  min: 120,
  max: 150,
  /** What the question asks for, as words that show each part is covered. */
  covers: [
    { id: 'for', label: 'A case for', any: ['in favour', 'helps', 'benefit', 'advantage', 'good for'] },
    { id: 'against', label: 'A case against', any: ['against', 'but', 'however', 'cost', 'burden', 'stress'] },
    { id: 'decide', label: 'A decision', any: ['therefore', 'so ', 'overall', 'i would', 'decide', 'conclude', 'should'] }
  ]
}
export const words = (t: string) => t.trim().split(/\s+/).filter(Boolean).length
export const paragraphs = (t: string) => t.split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean)
export function padChecks(text: string): Check[] {
  const n = words(text)
  const ps = paragraphs(text)
  const low = ` ${text.toLowerCase()} `
  const last = ps.at(-1)?.toLowerCase() ?? ''
  return [
    { id: 'limit', label: `${PAD_TASK.min} to ${PAD_TASK.max} words`, pass: n >= PAD_TASK.min && n <= PAD_TASK.max, where: 'count', note: `${n} words` },
    { id: 'shape', label: 'An opening, a body and a close', pass: ps.length >= 3, where: 'text', note: `${ps.length} ${ps.length === 1 ? 'paragraph' : 'paragraphs'}` },
    ...PAD_TASK.covers.map((c) => ({
      id: c.id,
      label: c.label,
      pass: c.id === 'decide' ? c.any.some((w) => last.includes(w)) : c.any.some((w) => low.includes(` ${w}`)),
      where: 'text',
      note: c.id === 'decide' ? 'Looked for in the last paragraph' : undefined
    }))
  ]
}
