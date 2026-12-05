/**
 * BRD-21, R-140: the wider component library, for content that isn't maths: timeline, source quote, argument map,
 * case card, flowchart, chart and code runner. Each still computes its own answers where a rule exists, so the
 * model writes the data and code decides what is right. Same 640 × 380 frame, same part types as the first eight.
 */
import { fmt, isInt, isNum, isObj, isStr, numeric, vid } from './kit'
import { W, type Ask, type Component, type Part } from './types'

const at = (a: Ask, k = 0) => a.at?.[k]
const idx = (v: unknown, n: number) => isInt(v) && v >= 0 && v < n

/* ── timeline: what came just before (Code review: find the change that broke it) ── */

export interface TimelineData { events: { label: string; date: string }[] }
const ISO = /^\d{4}-\d{2}-\d{2}$/
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const dayOf = (iso: string) => Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10)) / 864e5
const dateWord = (iso: string) => `${+iso.slice(8, 10)} ${MON[+iso.slice(5, 7) - 1]} ${iso.slice(0, 4)}`
/** Event indexes in time order. */
const byTime = (d: TimelineData) => d.events.map((_, i) => i).sort((a, b) => dayOf(d.events[a]!.date) - dayOf(d.events[b]!.date))
const ORD = ['1st', '2nd', '3rd', '4th', '5th', '6th']
function justBefore(d: TimelineData, i: number) {
  const o = byTime(d)
  return o[o.indexOf(i) - 1]
}

export const timeline: Component<TimelineData> = {
  kind: 'timeline',
  name: 'Timeline',
  questions: ['before', 'gap'],
  check(d) {
    if (!isObj(d) || !Array.isArray(d.events) || d.events.length < 3 || d.events.length > 6) return ['A timeline needs 3 to 6 events']
    const t = d as unknown as TimelineData
    if (!t.events.every((e) => isObj(e) && isStr(e.label, 24) && typeof e.date === 'string' && ISO.test(e.date) && dateWord(e.date) && !Number.isNaN(dayOf(e.date)))) return ['Each event needs a short label and a YYYY-MM-DD date']
    if (new Set(t.events.map((e) => e.date)).size !== t.events.length) return ['Two events share a date, so the order is unclear']
    if (byTime(t).every((v, i) => v === i)) return ['The events are already in date order, so there is nothing to work out']
    return []
  },
  askErrors(d, a) {
    const n = d.events.length
    if (a.q === 'before') {
      if (!idx(at(a), n)) return ['Say which event to ask about']
      if (byTime(d)[0] === at(a)) return ['Nothing comes before the first event']
    }
    if (a.q === 'gap' && (!idx(at(a), n) || !idx(at(a, 1), n) || at(a) === at(a, 1))) return ['Say which two events to measure between']
    return []
  },
  parts(d) {
    const rh = Math.min(58, 330 / d.events.length)
    const parts: Part[] = []
    d.events.forEach((e, i) => {
      const y = 24 + i * rh
      parts.push({ id: `e${i}`, t: 'cell', x: 40, y, w: 300, h: rh - 10, label: e.label })
      parts.push({ id: `d${i}`, t: 'text', x: 364, y: y + rh / 2, label: dateWord(e.date), size: 17, anchor: 'start' })
      parts.push({ id: `o${i}`, t: 'text', x: 590, y: y + rh / 2, label: ORD[byTime(d).indexOf(i)]!, size: 17, secret: true })
    })
    return parts
  },
  options(d, a) {
    if (a.q === 'gap') {
      const g = Math.abs(dayOf(d.events[at(a)!]!.date) - dayOf(d.events[at(a, 1)!]!.date))
      return numeric(g, [g + 1, g - 1])
    }
    return d.events.map((e, i) => ({ id: `e${i}`, label: e.label })).filter((_, i) => i !== at(a))
  },
  points: (d, a) => (a.q === 'before' ? Object.fromEntries(d.events.map((_, i) => [`e${i}`, [`e${i}`, `d${i}`]]).filter(([id]) => id !== `e${at(a)}`)) : null),
  answer: (d, a) => (a.q === 'gap' ? vid(Math.abs(dayOf(d.events[at(a)!]!.date) - dayOf(d.events[at(a, 1)!]!.date))) : `e${justBefore(d, at(a)!)}`),
  why(d, a, pick) {
    if (a.q === 'gap') {
      const v = Number(pick.slice(2))
      const g = Math.abs(dayOf(d.events[at(a)!]!.date) - dayOf(d.events[at(a, 1)!]!.date))
      return v === g + 1 ? 'That counts both end days. A gap counts the days between, so count one end only.' : 'Count the days from one date to the other, month by month.'
    }
    const p = d.events[+pick.slice(1)]!
    const target = d.events[at(a)!]!
    if (dayOf(p.date) > dayOf(target.date)) return `${p.label} was on ${dateWord(p.date)}, after ${target.label}. Read the dates, not the list order.`
    return `${p.label} came before, but not just before: ${d.events[justBefore(d, at(a)!)!]!.label} sits between them.`
  },
  walk(d, a) {
    const o = byTime(d)
    const lines = [`Put them in date order: ${o.map((i) => d.events[i]!.label).join(', then ')}.`]
    if (a.q === 'gap') {
      const [x, y] = [d.events[at(a)!]!, d.events[at(a, 1)!]!]
      lines.push(`${x.label} is ${dateWord(x.date)}; ${y.label} is ${dateWord(y.date)}.`, `Count the days between: ${fmt(Math.abs(dayOf(x.date) - dayOf(y.date)))}.`)
    } else {
      const b = justBefore(d, at(a)!)!
      lines.push(`Find ${d.events[at(a)!]!.label} in that order.`, `The one right before it is ${d.events[b]!.label}, on ${dateWord(d.events[b]!.date)}.`)
    }
    return lines
  },
  shows: (d) => d.events.map((_, i) => `o${i}`)
}

/* ── quote: which line is the real problem (Framing a problem) ── */

export type QuoteKind = 'pain' | 'wish' | 'opinion' | 'fact'
export interface QuoteData { who: string; lines: { text: string; kind: QuoteKind }[] }
const KIND_WORD: Record<QuoteKind, string> = { pain: 'something that happened, and what it cost', wish: 'a wish about the future', opinion: 'an opinion', fact: 'a fact with no cost attached' }
const QUOTE_WHY: Record<Exclude<QuoteKind, 'pain'>, string> = {
  wish: 'That’s a wish. People are poor at predicting what they’ll use, so it isn’t evidence of a problem.',
  opinion: 'That’s an opinion. It costs them nothing to hold, so it doesn’t tell you what hurts.',
  fact: 'That’s true, but nothing in it costs them anything. A problem has a cost: time, money or a missed thing.'
}

export const quote: Component<QuoteData> = {
  kind: 'quote',
  name: 'Source quote',
  questions: ['problem'],
  check(d) {
    if (!isObj(d) || !isStr(d.who, 40) || !Array.isArray(d.lines) || d.lines.length < 3 || d.lines.length > 5) return ['A quote needs who said it and 3 to 5 lines']
    const q = d as unknown as QuoteData
    if (!q.lines.every((l) => isObj(l) && isStr(l.text, 48) && l.kind in KIND_WORD)) return ['Each line needs short text (48 characters) and a kind: pain, wish, opinion or fact']
    if (q.lines.filter((l) => l.kind === 'pain').length !== 1) return ['Exactly one line should be the real problem (pain), or two answers are right']
    return []
  },
  askErrors: () => [],
  parts(d) {
    const rh = Math.min(64, 320 / d.lines.length)
    const parts: Part[] = [{ id: 'who', t: 'text', x: 40, y: 30, label: d.who, size: 16, anchor: 'start' }]
    d.lines.forEach((l, i) => {
      const y = 46 + i * rh
      parts.push({ id: `q${i}`, t: 'cell', x: 30, y, w: 580, h: rh - 10, label: '' })
      parts.push({ id: `t${i}`, t: 'text', x: 52, y: y + (rh - 10) / 2 + 6, label: `“${l.text}”`, size: 17, anchor: 'start' })
    })
    return parts
  },
  options: (d) => d.lines.map((l, i) => ({ id: `q${i}`, label: l.text })),
  points: (d) => Object.fromEntries(d.lines.map((_, i) => [`q${i}`, [`q${i}`, `t${i}`]])),
  answer: (d) => `q${d.lines.findIndex((l) => l.kind === 'pain')}`,
  why(d, _a, pick) {
    const k = d.lines[+pick.slice(1)]!.kind
    return k === 'pain' ? 'Right.' : QUOTE_WHY[k]
  },
  walk: (d) => [...d.lines.map((l) => `“${l.text}” is ${KIND_WORD[l.kind]}.`), 'Only one line is past behaviour with a cost. That’s the problem to frame.'],
  shows: (d) => [`q${d.lines.findIndex((l) => l.kind === 'pain')}`]
}

/* ── argument: which reason holds the claim up least (Pitching) ── */

export type Backing = 'none' | 'anecdote' | 'survey' | 'data'
export interface ArgumentData { claim: string; reasons: { text: string; backing: string; kind: Backing }[] }
const RANK: Record<Backing, number> = { none: 0, anecdote: 1, survey: 2, data: 3 }
const BACK_WORD: Record<Backing, string> = { none: 'nothing behind it', anecdote: 'one story', survey: 'what people said', data: 'what people did, measured' }
const pickBy = (d: ArgumentData, q: string) => {
  const rs = d.reasons.map((r) => RANK[r.kind])
  const target = q === 'strongest' ? Math.max(...rs) : Math.min(...rs)
  return { i: rs.indexOf(target), ties: rs.filter((x) => x === target).length }
}

export const argument: Component<ArgumentData> = {
  kind: 'argument',
  name: 'Argument map',
  questions: ['weakest', 'strongest'],
  check(d) {
    if (!isObj(d) || !isStr(d.claim, 40) || !Array.isArray(d.reasons) || d.reasons.length < 2 || d.reasons.length > 4) return ['An argument needs a short claim and 2 to 4 reasons']
    if (!(d.reasons as unknown[]).every((r) => isObj(r) && isStr(r.text, 26) && isStr(r.backing, 24) && (r.kind as string) in RANK)) return ['Each reason needs short text, what backs it, and a kind: none, anecdote, survey or data']
    return []
  },
  askErrors: (d, a) => (pickBy(d, a.q).ties > 1 ? [`Two reasons tie for ${a.q}`] : []),
  parts(d) {
    /* Edges are drawn trimmed by a node's radius (28) at each end, so the ends here sit 28 past where the line shows. */
    const parts: Part[] = [{ id: 'claim', t: 'cell', x: 40, y: 18, w: 400, h: 52, label: d.claim }]
    const rh = Math.min(76, 290 / d.reasons.length)
    const mid = (i: number) => 96 + i * rh + (rh - 14) / 2
    parts.push({ id: 'sp', t: 'edge', x1: 62, y1: 70 - 28, x2: 62, y2: mid(d.reasons.length - 1) + 28 })
    d.reasons.forEach((r, i) => {
      const y = 96 + i * rh
      parts.push({ id: `l${i}`, t: 'edge', x1: 62 - 28, y1: mid(i), x2: 88 + 28, y2: mid(i) })
      parts.push({ id: `r${i}`, t: 'cell', x: 88, y, w: 300, h: rh - 14, label: r.text })
      parts.push({ id: `b${i}`, t: 'text', x: 408, y: mid(i) + 6, label: r.backing, size: 16, anchor: 'start' })
    })
    return parts
  },
  options: (d) => d.reasons.map((r, i) => ({ id: `r${i}`, label: r.text })),
  points: (d) => Object.fromEntries(d.reasons.map((_, i) => [`r${i}`, [`r${i}`, `b${i}`]])),
  answer: (d, a) => `r${pickBy(d, a.q).i}`,
  why(d, a, pick) {
    const r = d.reasons[+pick.slice(1)]!
    const best = d.reasons[pickBy(d, a.q).i]!
    return `“${r.text}” rests on ${BACK_WORD[r.kind]}. “${best.text}” rests on ${BACK_WORD[best.kind]}, which is ${a.q === 'weakest' ? 'less' : 'more'}.`
  },
  walk: (d, a) => [
    'Ignore how convincing each reason sounds. Look at what backs it.',
    ...d.reasons.map((r) => `“${r.text}”: ${r.backing}, so ${BACK_WORD[r.kind]}.`),
    `Measured behaviour beats what people say, which beats one story, which beats nothing. So the ${a.q} is “${d.reasons[pickBy(d, a.q).i]!.text}”.`
  ],
  shows: (d, a) => [`r${pickBy(d, a.q).i}`, `b${pickBy(d, a.q).i}`]
}

/* ── cases: the best option that meets the must-have (Picking a segment) ── */

export interface CasesData {
  cols: { name: string; unit?: string }[]
  cases: { name: string; v: number[] }[]
  must: { col: number; op: '>=' | '<='; value: number }
  best: { col: number; by: 'max' | 'min' }
}
const meets = (d: CasesData, c: CasesData['cases'][number]) => (d.must.op === '>=' ? c.v[d.must.col]! >= d.must.value : c.v[d.must.col]! <= d.must.value)
function bestOf(d: CasesData, ignoreMust = false) {
  const ok = d.cases.map((c, i) => ({ c, i })).filter(({ c }) => ignoreMust || meets(d, c))
  if (!ok.length) return { i: -1, ties: 0 }
  const vals = ok.map(({ c }) => c.v[d.best.col]!)
  const target = d.best.by === 'max' ? Math.max(...vals) : Math.min(...vals)
  return { i: ok[vals.indexOf(target)]!.i, ties: vals.filter((v) => v === target).length }
}
const valWord = (d: CasesData, col: number, v: number) => `${d.cols[col]!.unit === '₹' ? '₹' : ''}${v.toLocaleString('en-IN')}${d.cols[col]!.unit && d.cols[col]!.unit !== '₹' ? ` ${d.cols[col]!.unit}` : ''}`
const mustWord = (d: CasesData) => `${d.cols[d.must.col]!.name} ${d.must.op === '>=' ? 'at least' : 'at most'} ${valWord(d, d.must.col, d.must.value)}`

export const cases: Component<CasesData> = {
  kind: 'cases',
  name: 'Case cards',
  questions: ['pick'],
  check(d) {
    if (!isObj(d) || !Array.isArray(d.cols) || !Array.isArray(d.cases) || !isObj(d.must) || !isObj(d.best)) return ['Case cards need columns, cases, a must-have and what counts as best']
    const c = d as unknown as CasesData
    if (c.cols.length < 2 || c.cols.length > 3 || !c.cols.every((x) => isStr(x.name, 12) && (x.unit === undefined || isStr(x.unit, 6)))) return ['2 or 3 columns, each with a short name']
    if (c.cases.length !== 3 || !c.cases.every((x) => isStr(x.name, 12) && Array.isArray(x.v) && x.v.length === c.cols.length && x.v.every(isNum))) return ['Exactly 3 cases, each with a short name and one number per column']
    if (!idx(c.must.col, c.cols.length) || !['>=', '<='].includes(c.must.op) || !isNum(c.must.value)) return ['The must-have names a column, >= or <=, and a value']
    if (!idx(c.best.col, c.cols.length) || !['max', 'min'].includes(c.best.by) || c.best.col === c.must.col) return ['Best is judged on a different column from the must-have']
    if (bestOf(c).i < 0) return ['No case meets the must-have']
    if (bestOf(c).i === bestOf(c, true).i) return ['The must-have doesn’t change the answer, so it tests nothing']
    return []
  },
  askErrors: (d) => (bestOf(d).ties > 1 ? ['Two cases tie for best'] : []),
  parts(d) {
    const parts: Part[] = [{ id: 'must', t: 'text', x: W / 2, y: 30, label: `Must have: ${mustWord(d)}. Then the ${d.best.by === 'max' ? 'most' : 'least'} ${d.cols[d.best.col]!.name.toLowerCase()}.`, size: 17 }]
    d.cols.forEach((c, r) => parts.push({ id: `k${r}`, t: 'cell', x: 5, y: 110 + r * 56, w: 100, h: 50, label: c.name, head: true }))
    // The three case columns sit centred on the board; the row names hang to their left.
    d.cases.forEach((c, i) => {
      const x = (W - 410) / 2 + i * 140
      parts.push({ id: `h${i}`, t: 'cell', x, y: 56, w: 130, h: 50, label: c.name, head: true })
      c.v.forEach((v, r) => parts.push({ id: `c${i}_${r}`, t: 'cell', x, y: 110 + r * 56, w: 130, h: 50, label: valWord(d, r, v) }))
    })
    return parts
  },
  options: (d) => d.cases.map((c, i) => ({ id: `h${i}`, label: c.name })),
  points: (d) => Object.fromEntries(d.cases.map((c, i) => [`h${i}`, [`h${i}`, ...c.v.map((_, r) => `c${i}_${r}`)]])),
  answer: (d) => `h${bestOf(d).i}`,
  why(d, _a, pick) {
    const c = d.cases[+pick.slice(1)]!
    if (!meets(d, c)) return `${c.name} has the ${d.best.by === 'max' ? 'most' : 'least'} ${d.cols[d.best.col]!.name.toLowerCase()}, but it fails the must-have: ${d.cols[d.must.col]!.name.toLowerCase()} is ${valWord(d, d.must.col, c.v[d.must.col]!)}. Cut first, then compare.`
    return `${c.name} meets the must-have, but ${d.cases[bestOf(d).i]!.name} does better on ${d.cols[d.best.col]!.name.toLowerCase()}.`
  },
  walk(d) {
    const ok = d.cases.filter((c) => meets(d, c))
    const out = d.cases.filter((c) => !meets(d, c))
    const b = d.cases[bestOf(d).i]!
    return [
      `First the must-have: ${mustWord(d)}.`,
      out.length ? `${out.map((c) => c.name).join(' and ')} ${out.length > 1 ? 'are' : 'is'} out, whatever else ${out.length > 1 ? 'they' : 'it'} has.` : 'Every case meets it.',
      `Of ${ok.map((c) => c.name).join(' and ')}, ${b.name} has the ${d.best.by === 'max' ? 'most' : 'least'} ${d.cols[d.best.col]!.name.toLowerCase()}: ${valWord(d, d.best.col, b.v[d.best.col]!)}.`
    ]
  },
  shows: (d) => [`h${bestOf(d).i}`, ...d.cols.map((_, r) => `c${bestOf(d).i}_${r}`)]
}

/* ── flow: follow the flowchart to its end (A first version: build, fake or wait) ── */

export type Cmp = '>' | '>=' | '<' | '<='
export interface FlowData { input: { label: string; value: number }; checks: { op: Cmp; value: number; then: string }[]; otherwise: string }
const CMP_WORD: Record<Cmp, string> = { '>': 'More than', '>=': 'At least', '<': 'Under', '<=': 'At most' }
const holds = (v: number, op: Cmp, x: number) => (op === '>' ? v > x : op === '>=' ? v >= x : op === '<' ? v < x : v <= x)
const endOf = (d: FlowData) => {
  const i = d.checks.findIndex((c) => holds(d.input.value, c.op, c.value))
  return i < 0 ? d.checks.length : i
}
const outLabel = (d: FlowData, i: number) => (i < d.checks.length ? d.checks[i]!.then : d.otherwise)

export const flow: Component<FlowData> = {
  kind: 'flow',
  name: 'Flowchart',
  questions: ['end'],
  check(d) {
    if (!isObj(d) || !isObj(d.input) || !isStr(d.input.label, 26) || !isNum(d.input.value) || !Array.isArray(d.checks) || !isStr(d.otherwise, 14)) return ['A flowchart needs an input with a value, checks, and where it goes otherwise']
    const f = d as unknown as FlowData
    if (f.checks.length < 1 || f.checks.length > 3 || !f.checks.every((c) => (c.op as string) in CMP_WORD && isNum(c.value) && isStr(c.then, 14))) return ['1 to 3 checks, each a comparison and a short end']
    const outs = [...f.checks.map((c) => c.then), f.otherwise]
    if (new Set(outs).size !== outs.length) return ['Every end needs its own name']
    return []
  },
  askErrors: () => [],
  parts(d) {
    const parts: Part[] = [{ id: 'in', t: 'text', x: 250, y: 36, label: `${d.input.label}: ${fmt(d.input.value)}`, size: 20 }]
    const n = d.checks.length
    const gap = Math.min(80, 300 / (n + 1))
    d.checks.forEach((c, i) => {
      const y = 56 + i * gap
      parts.push({ id: `k${i}`, t: 'cell', x: 120, y, w: 260, h: 48, label: `${CMP_WORD[c.op]} ${fmt(c.value)}?` })
      parts.push({ id: `y${i}`, t: 'edge', x1: 380 - 24, y1: y + 24, x2: 440 + 24, y2: y + 24 })
      parts.push({ id: `yt${i}`, t: 'text', x: 410, y: y + 14, label: 'yes', size: 13 })
      parts.push({ id: `o${i}`, t: 'cell', x: 440, y, w: 180, h: 48, label: c.then })
      parts.push({ id: `n${i}`, t: 'edge', x1: 250, y1: y + 48 - 24, x2: 250, y2: y + gap + 24 })
      parts.push({ id: `nt${i}`, t: 'text', x: 274, y: y + 48 + (gap - 48) / 2 + 5, label: 'no', size: 13 })
    })
    parts.push({ id: `o${n}`, t: 'cell', x: 160, y: 56 + n * gap, w: 180, h: 48, label: d.otherwise })
    return parts
  },
  options: (d) => [...d.checks.map((c, i) => ({ id: `o${i}`, label: c.then })), { id: `o${d.checks.length}`, label: d.otherwise }],
  points: (d) => Object.fromEntries(Array.from({ length: d.checks.length + 1 }, (_, i) => [`o${i}`, [`o${i}`]])),
  answer: (d) => `o${endOf(d)}`,
  why(d, _a, pick) {
    const p = +pick.slice(1)
    const e = endOf(d)
    if (p > e) return `Check ${e + 1} already says yes for ${fmt(d.input.value)}, and a flowchart stops at the first yes.`
    if (p < d.checks.length) return `${fmt(d.input.value)} is not ${CMP_WORD[d.checks[p]!.op].toLowerCase()} ${fmt(d.checks[p]!.value)}, so that check says no.`
    return 'One of the checks says yes before you reach the end.'
  },
  walk(d) {
    const v = d.input.value
    const e = endOf(d)
    const lines = d.checks.slice(0, Math.min(e + 1, d.checks.length)).map((c) => `${CMP_WORD[c.op]} ${fmt(c.value)}? ${fmt(v)}: ${holds(v, c.op, c.value) ? 'yes' : 'no'}.`)
    return [`Start with ${d.input.label.toLowerCase()}: ${fmt(v)}.`, ...lines, `It ends at ${outLabel(d, e)}.`]
  },
  shows: (d) => [`o${endOf(d)}`]
}

/* ── chart: read a column chart (Getting users) ── */

export interface ChartData { title: string; points: { label: string; v: number }[] }
function rises(d: ChartData) {
  return d.points.slice(1).map((p, i) => p.v - d.points[i]!.v)
}
const mean = (d: ChartData) => d.points.reduce((s, p) => s + p.v, 0) / d.points.length
const median = (d: ChartData) => {
  const s = d.points.map((p) => p.v).sort((a, b) => a - b)
  return s.length % 2 ? s[(s.length - 1) / 2]! : (s[s.length / 2 - 1]! + s[s.length / 2]!) / 2
}

export const chart: Component<ChartData> = {
  kind: 'chart',
  name: 'Chart',
  questions: ['rise', 'avg'],
  check(d) {
    if (!isObj(d) || !isStr(d.title, 40) || !Array.isArray(d.points) || d.points.length < 4 || d.points.length > 7) return ['A chart needs a title and 4 to 7 points']
    if (!(d.points as unknown[]).every((p) => isObj(p) && isStr(p.label, 7) && isNum(p.v) && p.v >= 0 && p.v <= 1e6)) return ['Each point needs a short label and a value from 0 up']
    if (Math.max(...(d.points as ChartData['points']).map((p) => p.v)) === 0) return ['A chart of zeros shows nothing']
    return []
  },
  askErrors(d, a) {
    if (a.q !== 'rise') return []
    const r = rises(d)
    const top = Math.max(...r)
    if (top <= 0) return ['Nothing rises']
    if (r.filter((x) => x === top).length > 1) return ['Two rises tie for biggest']
    const peak = d.points.findIndex((p) => p.v === Math.max(...d.points.map((q) => q.v)))
    if (peak === r.indexOf(top) + 1) return ['The biggest rise ends at the highest point, so it doesn’t test reading rises']
    return []
  },
  parts(d) {
    const max = Math.max(...d.points.map((p) => p.v))
    const cw = 540 / d.points.length
    const parts: Part[] = [{ id: 'title', t: 'text', x: W / 2, y: 30, label: d.title, size: 18 }]
    d.points.forEach((p, i) => {
      const h = Math.max(8, (p.v / max) * 220)
      const x = 60 + i * cw
      parts.push({ id: `c${i}`, t: 'cell', x: x + 8, y: 320 - h, w: cw - 16, h, label: '' })
      parts.push({ id: `v${i}`, t: 'text', x: x + cw / 2, y: 312 - h, label: fmt(p.v), size: 15 })
      parts.push({ id: `x${i}`, t: 'text', x: x + cw / 2, y: 346, label: p.label, size: 14 })
    })
    parts.push({ id: 'avg', t: 'text', x: W / 2, y: 372, label: `Average ${fmt(mean(d))}`, size: 16, secret: true })
    return parts
  },
  options(d, a) {
    if (a.q === 'avg') return numeric(mean(d), [median(d), d.points.reduce((s, p) => s + p.v, 0) / (d.points.length - 1)])
    return d.points.slice(1).map((p, i) => ({ id: `r${i + 1}`, label: `${d.points[i]!.label} to ${p.label}` }))
  },
  points: (d, a) => (a.q === 'rise' ? Object.fromEntries(d.points.slice(1).map((_, i) => [`r${i + 1}`, [`c${i + 1}`, `v${i + 1}`, `x${i + 1}`]])) : null),
  answer: (d, a) => (a.q === 'avg' ? vid(mean(d)) : `r${rises(d).indexOf(Math.max(...rises(d))) + 1}`),
  why(d, a, pick) {
    if (a.q === 'avg') {
      const v = Number(pick.slice(2))
      if (fmt(v) === fmt(median(d))) return 'That’s the middle value. The average adds them all and divides by how many.'
      return `Add all ${d.points.length} values and divide by ${d.points.length}.`
    }
    const i = +pick.slice(1)
    const r = rises(d)[i - 1]!
    const peak = d.points[i]!.v === Math.max(...d.points.map((p) => p.v))
    return peak ? `That’s the highest point, not the biggest rise: it went up ${fmt(r)}. A rise is the change from the column before.` : `From ${d.points[i - 1]!.label} to ${d.points[i]!.label} it moved ${fmt(r)}. Another step moved more.`
  },
  walk(d, a) {
    if (a.q === 'avg') return [`Add them: ${d.points.map((p) => fmt(p.v)).join(' + ')} = ${fmt(d.points.reduce((s, p) => s + p.v, 0))}.`, `Divide by ${d.points.length}: ${fmt(mean(d))}.`]
    const r = rises(d)
    const k = r.indexOf(Math.max(...r))
    return ['A rise is each column minus the one before it.', r.map((x, i) => `${d.points[i + 1]!.label}: ${x >= 0 ? '+' : ''}${fmt(x)}`).join(', ') + '.', `The biggest is ${d.points[k]!.label} to ${d.points[k + 1]!.label}, +${fmt(r[k]!)}.`]
  },
  shows: (d, a) => (a.q === 'avg' ? ['avg'] : [`c${rises(d).indexOf(Math.max(...rises(d))) + 1}`])
}

/* ── code: run a short loop by hand (Arrays) ── */

export interface CodeData { acc: number; from: number; to: number; step: number; only?: 'even' | 'odd'; op: '+' | '*'; term: 'i' | 'i*i' | '2*i' }
const TERM = { i: (i: number) => i, 'i*i': (i: number) => i * i, '2*i': (i: number) => 2 * i }
const TERM_CODE = { i: 'i', 'i*i': 'i * i', '2*i': '2 * i' }
function run(d: CodeData, o: { inclusive?: boolean; noFilter?: boolean } = {}) {
  let acc = d.acc
  const trace: { i: number; skip: boolean; acc: number }[] = []
  for (let i = d.from; o.inclusive ? i <= d.to : i < d.to; i += d.step) {
    const skip = !o.noFilter && !!d.only && (i % 2 === 0) !== (d.only === 'even')
    if (!skip) acc = d.op === '+' ? acc + TERM[d.term](i) : acc * TERM[d.term](i)
    trace.push({ i, skip, acc })
  }
  return { acc, trace }
}
export function codeLines(d: CodeData) {
  const lines = [`total = ${d.acc}`, `for i in range(${d.from}, ${d.to}${d.step !== 1 ? `, ${d.step}` : ''}):`]
  if (d.only) lines.push(`    if i % 2 ${d.only === 'even' ? '==' : '!='} 0:`)
  lines.push(`${d.only ? '        ' : '    '}total ${d.op}= ${TERM_CODE[d.term]}`, 'print(total)')
  return lines
}

export const code: Component<CodeData> = {
  kind: 'code',
  name: 'Code runner',
  questions: ['output'],
  check(d) {
    if (!isObj(d) || !isInt(d.acc) || !isInt(d.from) || !isInt(d.to) || !isInt(d.step) || d.step < 1 || !['+', '*'].includes(d.op as string) || !((d.term as string) in TERM)) return ['A loop needs a start total, a range with a step of 1 or more, + or *, and a term']
    const c = d as unknown as CodeData
    if (c.only !== undefined && !['even', 'odd'].includes(c.only)) return ['The filter is even or odd']
    if (c.from < -20 || c.to > 40) return ['Keep the range small enough to run by hand']
    const n = run(c).trace.length
    if (n < 2 || n > 7) return ['The loop should run 2 to 7 times']
    if (c.op === '*' && c.acc === 0) return ['A product that starts at 0 stays 0']
    if (Math.abs(run(c).acc) > 100000) return ['The total gets too big to work out by hand']
    return []
  },
  askErrors: () => [],
  parts(d) {
    const lines = codeLines(d)
    const parts: Part[] = lines.map((l, k) => ({ id: `L${k}`, t: 'text', x: 90, y: 70 + k * 46, label: l, size: 22, anchor: 'start', mono: true }))
    parts.push({ id: 'out', t: 'text', x: 90, y: 70 + lines.length * 46 + 20, label: `→ ${fmt(run(d).acc)}`, size: 24, anchor: 'start', mono: true, secret: true })
    return parts
  },
  options: (d) => numeric(run(d).acc, [run(d, { inclusive: true }).acc, run(d, { noFilter: true }).acc]),
  answer: (d) => vid(run(d).acc),
  why(d, _a, pick) {
    const v = Number(pick.slice(2))
    if (fmt(v) === fmt(run(d, { inclusive: true }).acc)) return `range(${d.from}, ${d.to}) stops before ${d.to}. It never runs with i = ${d.to}.`
    if (d.only && fmt(v) === fmt(run(d, { noFilter: true }).acc)) return `That counts every i. The if skips the ${d.only === 'even' ? 'odd' : 'even'} ones.`
    return 'Trace it one i at a time, writing the total after each line.'
  },
  walk(d) {
    const { trace, acc } = run(d)
    return [
      `total starts at ${d.acc}. i runs ${trace.map((t) => t.i).join(', ')}; range stops before ${d.to}.`,
      ...trace.map((t) => (t.skip ? `i = ${t.i}: ${d.only === 'even' ? 'odd' : 'even'}, skipped.` : `i = ${t.i}: total becomes ${fmt(t.acc)}.`)),
      `It prints ${fmt(acc)}.`
    ]
  },
  shows: () => ['out']
}
