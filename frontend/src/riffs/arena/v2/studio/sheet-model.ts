/**
 * Studio Sheet (M16 numbers case, 03g §2–3), the riff's own logic: a small spreadsheet where code recomputes every
 * cell (STU-02). Cells hold what the student typed (a number, a formula starting with =, or words); `evaluate` works
 * every cell out from that, formulas included, so a changed assumption flows through everything that reads it.
 * The checks compare each worked-out cell with the truth from the student's own assumptions (sheetTruth, /mvp's
 * studio), so a student who changes the price is marked against their price, not ours.
 */
import { close, sheetTruth, type SheetOut } from '@/mvp/studio'
import type { StudioCheck } from '@/base/arena'
import type { GoalId } from '../data'

export const COLS = ['A', 'B', 'C', 'D'] as const
export const ROWS = 15

export type Unit = '₹' | '%' | 'months' | '×' | ''
export type Value = number | string | { err: '#DIV/0!' | '#REF!' | '#VALUE!' | '#ERROR!' | '#CYCLE!' }
export const isErr = (v: Value): v is { err: '#DIV/0!' | '#REF!' | '#VALUE!' | '#ERROR!' | '#CYCLE!' } => typeof v === 'object'

/** the four assumptions, rows 2–5; the five worked-out cells, rows 8–12; the verdict, row 14 */
export const IN_ROWS = { price: 2, cost: 3, cac: 4, churn: 5 } as const
export const OUT_ROWS: Record<SheetOut, number> = { margin: 8, life: 9, ltv: 10, payback: 11, ratio: 12 }
export const VERDICT = 'B14'

export interface Case {
  /** the one-line brief */
  brief: string
  /** the sheet's tab name */
  tab: string
  /** who one customer is, in this case */
  who: string
  values: { price: number; cost: number; cac: number; churn: number }
  /** Plux's comment, on a cell, about this student */
  note: { at: string; text: string }
}

/** The case comes from the student's goal, and Plux's comment from their own record (data.ts: LEVELS, PLAYED). */
export const CASES: Record<GoalId, Case> = {
  founder: {
    brief: 'A study app at ₹199 a month. Is one customer worth what it costs to get them?',
    tab: 'Study app',
    who: 'student',
    values: { price: 199, cost: 59, cac: 900, churn: 8 },
    note: { at: 'B5', text: 'Numbers is your lowest, 1 of 4. Every cell here counts toward it. Churn is the one people guess; say where yours comes from.' },
  },
  backend: {
    brief: 'Your rate limiter, sold as an API at ₹1,499 a team a month. Is one team worth what it costs to win them?',
    tab: 'Rate limiter API',
    who: 'team',
    values: { price: 1499, cost: 420, cac: 6000, churn: 4 },
    note: { at: 'B3', text: 'You built the token bucket in Tuesday’s round. This is what it would earn. Cost to serve is your Redis bill per team.' },
  },
  quant: {
    brief: 'A mock-test series for the Quant test at ₹299 a month. Is one subscriber worth what it costs to get them?',
    tab: 'Mock series',
    who: 'subscriber',
    values: { price: 299, cost: 40, cac: 1800, churn: 18 },
    note: { at: 'B5', text: 'Your sprint was 61 yesterday. No clock here, so get each cell exact. Test prep loses people fast after the exam.' },
  },
}

/** The fixed cells: labels, headers and the How column. Everything else is the student's. */
export const FIXED: Record<string, string> = {
  A1: 'Assumption', B1: 'Value', C1: 'Why you believe it',
  A2: 'Price a month', A3: 'Cost to serve a month', A4: 'Cost to get one customer', A5: 'Customers lost a month',
  A7: 'Worked out', B7: 'Your answer', C7: 'How',
  A8: 'Margin a month', C8: 'price − cost',
  A9: 'Months a customer stays', C9: '100 ÷ customers lost %',
  A10: 'Lifetime value', C10: 'margin × months',
  A11: 'Months to earn back the cost', C11: 'cost to get one ÷ margin',
  A12: 'Lifetime value ÷ cost to get one', C12: 'lifetime value ÷ cost to get one',
  A14: 'Worth getting a customer?',
}
export const HEAD_ROWS = new Set([1, 7])
export const UNITS: Record<string, Unit> = { B2: '₹', B3: '₹', B4: '₹', B5: '%', B8: '₹', B9: 'months', B10: '₹', B11: 'months', B12: '×' }
export const PLACEHOLDER: Record<string, string> = { C2: 'Where the number comes from', C3: 'Where the number comes from', C4: 'Where the number comes from', C5: 'Where the number comes from', B14: 'Yes or No' }

/** Cells the student can type in. */
export const editable = (a: string) => !(a in FIXED) && (/^B(2|3|4|5|8|9|10|11|12|14)$/.test(a) || /^C[2-5]$/.test(a))

export function startCells(c: Case): Record<string, string> {
  return { B2: String(c.values.price), B3: String(c.values.cost), B4: String(c.values.cac), B5: String(c.values.churn) }
}

export const addr = (col: number, row: number) => `${COLS[col]}${row}`
export const parseAddr = (a: string) => ({ col: COLS.indexOf(a[0] as (typeof COLS)[number]), row: Number(a.slice(1)) })

/* ── formulas ─────────────────────────────────── */

type Tok = { t: 'num'; v: number } | { t: 'ref'; v: string } | { t: 'op'; v: string }

function lex(src: string): Tok[] | null {
  const s = src.replace(/[×x]/g, '*').replace(/÷/g, '/').replace(/−/g, '-').replace(/,/g, '').replace(/₹/g, '').toUpperCase()
  const out: Tok[] = []
  let i = 0
  while (i < s.length) {
    const ch = s[i]!
    if (ch === ' ') { i++; continue }
    const num = /^\d+(\.\d+)?%?/.exec(s.slice(i))
    if (num) { out.push({ t: 'num', v: num[0].endsWith('%') ? parseFloat(num[0]) / 100 : parseFloat(num[0]) }); i += num[0].length; continue }
    const ref = /^[A-Z]+\d+/.exec(s.slice(i))
    if (ref) { out.push({ t: 'ref', v: ref[0] }); i += ref[0].length; continue }
    if ('+-*/()'.includes(ch)) { out.push({ t: 'op', v: ch }); i++; continue }
    return null
  }
  return out
}

/** The cells a formula reads. */
export function refsOf(raw: string | undefined): string[] {
  if (!raw?.startsWith('=')) return []
  return (lex(raw.slice(1)) ?? []).filter((t): t is { t: 'ref'; v: string } => t.t === 'ref').map((t) => t.v)
}

/** Every cell's value, from what was typed. Formulas are parsed and worked out here, never trusted from the screen. */
export function evaluate(cells: Record<string, string>): Record<string, Value> {
  const out: Record<string, Value> = {}
  const busy = new Set<string>()
  const get = (a: string): Value => {
    if (a in out) return out[a]!
    if (a in FIXED) return FIXED[a]!
    const { col, row } = parseAddr(a)
    if (col < 0 || row < 1 || row > ROWS) return { err: '#REF!' }
    if (busy.has(a)) return { err: '#CYCLE!' }
    busy.add(a)
    const v = one(cells[a])
    busy.delete(a)
    out[a] = v
    return v
  }
  const one = (raw: string | undefined): Value => {
    const s = (raw ?? '').trim()
    if (!s) return ''
    if (!s.startsWith('=')) {
      const n = Number(s.replace(/[₹,%\s]/g, '').replace(/−/g, '-'))
      return s.replace(/[₹,%\s]/g, '') !== '' && Number.isFinite(n) ? n : s
    }
    const toks = lex(s.slice(1))
    if (!toks || !toks.length) return { err: '#ERROR!' }
    let i = 0
    const st: { bad: Value | null } = { bad: null }
    const atom = (): number => {
      const t = toks[i++]
      if (!t) throw 0
      if (t.t === 'num') return t.v
      if (t.t === 'ref') {
        const v = get(t.v)
        if (isErr(v)) { st.bad = v; throw 0 }
        if (v === '') return 0
        if (typeof v !== 'number') { st.bad = { err: '#VALUE!' }; throw 0 }
        return v
      }
      if (t.v === '-') return -atom()
      if (t.v === '+') return atom()
      if (t.v === '(') { const v = sum(); if (toks[i++]?.v !== ')') throw 0; return v }
      throw 0
    }
    const prod = (): number => {
      let v = atom()
      while (toks[i]?.t === 'op' && (toks[i]!.v === '*' || toks[i]!.v === '/')) {
        const op = toks[i++]!.v
        const r = atom()
        if (op === '/' && r === 0) { st.bad = { err: '#DIV/0!' }; throw 0 }
        v = op === '*' ? v * r : v / r
      }
      return v
    }
    const sum = (): number => {
      let v = prod()
      while (toks[i]?.t === 'op' && (toks[i]!.v === '+' || toks[i]!.v === '-')) v = toks[i++]!.v === '+' ? v + prod() : v - prod()
      return v
    }
    try {
      const v = sum()
      if (i !== toks.length) return { err: '#ERROR!' }
      return v
    } catch {
      return st.bad && isErr(st.bad) ? st.bad : { err: '#ERROR!' }
    }
  }
  for (let r = 1; r <= ROWS; r++) for (let c = 0; c < COLS.length; c++) get(addr(c, r))
  return out
}

/** For the recompute ripple: every cell that reads `from`, near or far, with how many steps away it is. */
export function dependents(cells: Record<string, string>, from: string): Record<string, number> {
  const readers: Record<string, string[]> = {}
  for (const [a, raw] of Object.entries(cells)) for (const r of refsOf(raw)) (readers[r] ??= []).push(a)
  const depth: Record<string, number> = {}
  let wave = [from]
  for (let d = 1; wave.length && d < 12; d++) {
    const next: string[] = []
    for (const a of wave) for (const b of readers[a] ?? []) if (!(b in depth) && b !== from) { depth[b] = d; next.push(b) }
    wave = next
  }
  return depth
}

/* ── the checks ───────────────────────────────── */

const num = (v: Value | undefined) => (typeof v === 'number' ? v : NaN)
const fmtN = (n: number) => (Number.isFinite(n) ? (Math.round(n * 10) / 10).toLocaleString('en-IN') : 'never')

export function truthOf(vals: Record<string, Value>) {
  return sheetTruth({ price: num(vals.B2), cost: num(vals.B3), cac: num(vals.B4), churn: num(vals.B5) })
}
/** Worth it when a customer pays back three times what they cost and earns it back within a year. */
export function worth(t: ReturnType<typeof truthOf>) { return t.ratio >= 3 && t.payback <= 12 }
export function verdictOf(raw: string | undefined): boolean | null {
  const s = (raw ?? '').trim().toLowerCase()
  if (/^(yes|y|worth it|true)\b/.test(s)) return true
  if (/^(no|n|not|false)\b/.test(s)) return false
  return null
}

export interface SheetCheck extends StudioCheck { at: string }

export const OUT_LABEL: Record<SheetOut, string> = { margin: 'Margin a month', life: 'Months a customer stays', ltv: 'Lifetime value', payback: 'Months to earn it back', ratio: 'Lifetime value ÷ cost' }

export function checks(cells: Record<string, string>, vals: Record<string, Value>): SheetCheck[] {
  const t = truthOf(vals)
  const outs = (Object.keys(OUT_ROWS) as SheetOut[]).map((k) => {
    const at = `B${OUT_ROWS[k]}`
    const got = vals[at]
    const tried = (cells[at] ?? '').trim() !== ''
    const pass = typeof got === 'number' && close(got, t[k])
    return { id: k, at, label: OUT_LABEL[k], pass, tried, note: pass ? (cells[at]?.startsWith('=') ? 'A formula, so it follows your inputs' : undefined) : !tried ? 'Empty' : isErr(got!) ? got.err : `Works out to ${fmtN(t[k])}` }
  })
  const why = [2, 3, 4, 5].filter((r) => (cells[`C${r}`] ?? '').trim().split(/\s+/).filter(Boolean).length >= 3).length
  const v = verdictOf(cells[VERDICT])
  const want = worth(t)
  return [
    ...outs,
    { id: 'why', at: 'C2', label: 'Every assumption has a reason', pass: why === 4, tried: why > 0, note: why === 4 ? undefined : `${4 - why} without a reason (3 words or more)` },
    { id: 'verdict', at: VERDICT, label: 'The verdict follows the numbers', pass: v === want, tried: v !== null, note: v === null ? 'Yes or No' : v === want ? undefined : `At ${fmtN(t.ratio)}× and ${fmtN(t.payback)} months, it’s a ${want ? 'yes' : 'no'}` },
  ]
}

/** Format a value the way its row reads. */
export function show(v: Value | undefined, unit: Unit | undefined): string {
  if (v === undefined || v === '') return ''
  if (isErr(v)) return v.err
  if (typeof v === 'string') return v
  if (!Number.isFinite(v)) return 'never'
  const r = Math.round(v * 10) / 10
  const s = Math.abs(r).toLocaleString('en-IN', { maximumFractionDigits: 1 })
  const neg = r < 0 ? '−' : ''
  return unit === '₹' ? `${neg}₹${s}` : unit === '%' ? `${neg}${s}%` : unit === '×' ? `${neg}${s}×` : `${neg}${s}`
}
