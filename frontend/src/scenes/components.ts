/**
 * The Board's component library (SCP-12): eight components, each with its answers computed in code (BRD-12).
 * Layout is code too, in a 640 × 380 frame, so a scene never carries coordinates and nothing overlaps.
 */
import { H, W, type Ask, type Component, type Kind, type Option, type Part } from './types'

/* ── shared helpers ─────────────────────────────────────── */

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v)
const isInt = (v: unknown): v is number => typeof v === 'number' && Number.isInteger(v)
const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v)
const isStr = (v: unknown, max = 60): v is string => typeof v === 'string' && v.trim().length > 0 && v.length <= max

/** Numbers as the student reads them: at most two decimals, no trailing zeros. */
export function fmt(n: number) {
  const r = Math.round(n * 100) / 100
  return Object.is(r, -0) ? '0' : String(r)
}
const vid = (n: number) => `v:${fmt(n)}`
/** Number choices: the answer plus the values a known mistake gives, topped up to four with near misses. */
function numeric(answer: number, traps: number[], step = 1): Option[] {
  const seen = new Set<string>([fmt(answer)])
  const vals = [answer]
  for (const t of traps) if (Number.isFinite(t) && !seen.has(fmt(t))) seen.add(fmt(t)), vals.push(t)
  for (let k = 1; vals.length < 4 && k < 20; k++)
    for (const t of [answer + k * step, answer - k * step])
      if (vals.length < 4 && t >= 0 && !seen.has(fmt(t))) seen.add(fmt(t)), vals.push(t)
  return vals.sort((a, b) => a - b).map((v) => ({ id: vid(v), label: fmt(v) }))
}
const pct = (x: number) => `${Math.round(x * 100)}%`

/* ── tree: a binary search tree (Search trees) ─────────── */

export interface TreeData { keys: number[]; insert: number }
interface TNode { key: number; depth: number; pos: number; left?: TNode; right?: TNode }

function buildTree(keys: number[]) {
  let root: TNode | undefined
  for (const key of keys) {
    if (!root) { root = { key, depth: 0, pos: 0 }; continue }
    let n = root
    for (;;) {
      const side = key < n.key ? 'left' : 'right'
      const next = n[side]
      if (!next) { n[side] = { key, depth: n.depth + 1, pos: n.pos * 2 + (side === 'right' ? 1 : 0) }; break }
      n = next
    }
  }
  return root!
}
const all = (n: TNode | undefined): TNode[] => (n ? [n, ...all(n.left), ...all(n.right)] : [])
const tx = (depth: number, pos: number) => ((pos + 0.5) / 2 ** depth) * W
const ty = (depth: number) => 44 + depth * 94
/** Where a key falls, following a list of turns where `flipAt` forces the opposite turn at that node. */
function descend(root: TNode, key: number, flipAt?: number) {
  const path: { node: TNode; dir: 'L' | 'R' }[] = []
  let n = root
  for (;;) {
    let dir: 'L' | 'R' = key < n.key ? 'L' : 'R'
    if (n.key === flipAt) dir = dir === 'L' ? 'R' : 'L'
    path.push({ node: n, dir })
    const next = dir === 'L' ? n.left : n.right
    if (!next) return { path, slot: `s${n.key}${dir}` }
    n = next
  }
}
const sideWord = (d: string) => (d.endsWith('L') ? 'Left' : 'Right')
const slotLabel = (slot: string) => `${sideWord(slot)} of ${slot.slice(1, -1)}`

export const tree: Component<TreeData> = {
  kind: 'tree',
  name: 'Search tree',
  questions: ['place'],
  check(d) {
    if (!isObj(d) || !Array.isArray(d.keys) || !d.keys.every(isInt) || !isInt(d.insert)) return ['A tree needs whole-number keys and a key to insert']
    const keys = d.keys as number[]
    const errs: string[] = []
    if (keys.length < 3 || keys.length > 10) errs.push('A tree needs 3 to 10 keys')
    if (new Set(keys).size !== keys.length) errs.push('Keys must be unique')
    if (keys.includes(d.insert as number)) errs.push('The new key is already in the tree')
    if (!errs.length) {
      const root = buildTree(keys)
      if (all(root).some((n) => n.depth > 2) || descend(root, d.insert as number).path.length > 3) errs.push('The tree is too deep for the board (3 levels plus the new key)')
    }
    return errs
  },
  askErrors: () => [],
  parts(d) {
    const root = buildTree(d.keys)
    const parts: Part[] = []
    for (const n of all(root)) {
      for (const [child, side] of [[n.left, 'L'], [n.right, 'R']] as const) {
        if (child) parts.push({ id: `e${child.key}`, t: 'edge', x1: tx(n.depth, n.pos), y1: ty(n.depth), x2: tx(child.depth, child.pos), y2: ty(child.depth) })
        else if (n.depth < 3) {
          const pos = n.pos * 2 + (side === 'R' ? 1 : 0)
          parts.push({ id: `s${n.key}${side}`, t: 'slot', x: tx(n.depth + 1, pos), y: ty(n.depth + 1), label: slotLabel(`s${n.key}${side}`), x1: tx(n.depth, n.pos), y1: ty(n.depth) })
        }
      }
      parts.push({ id: `n${n.key}`, t: 'node', x: tx(n.depth, n.pos), y: ty(n.depth), label: String(n.key) })
    }
    parts.push({ id: 'new', t: 'text', x: W - 40, y: 40, label: `New key: ${d.insert}`, anchor: 'end', size: 18 })
    return parts
  },
  options(d) {
    const root = buildTree(d.keys)
    const right = descend(root, d.insert)
    const slots = new Set([right.slot, ...right.path.map((p) => descend(root, d.insert, p.node.key).slot)])
    const x = (s: string) => this.parts(d).find((p) => p.id === s)
    return [...slots].sort((a, b) => ((x(a) as { x: number })?.x ?? 0) - ((x(b) as { x: number })?.x ?? 0)).map((s) => ({ id: s, label: slotLabel(s) }))
  },
  points(d, a) {
    return Object.fromEntries(this.options(d, a).map((o) => [o.id, [o.id]]))
  },
  answer: (d) => descend(buildTree(d.keys), d.insert).slot,
  why(d, _a, pick) {
    const root = buildTree(d.keys)
    const right = descend(root, d.insert).path
    for (const p of right) {
      const flipped = descend(root, d.insert, p.node.key)
      if (flipped.slot === pick) {
        const k = d.insert
        const n = p.node.key
        return p.dir === 'R' ? `At ${n} you turned left, but ${k} is bigger than ${n}.` : `At ${n} you turned right, but ${k} is smaller than ${n}.`
      }
    }
    return `Compare ${d.insert} with each key on the way down, starting at the top.`
  },
  walk(d) {
    const { path, slot } = descend(buildTree(d.keys), d.insert)
    const k = d.insert
    return [
      ...path.map((p) => `${k} against ${p.node.key}: ${p.dir === 'L' ? 'smaller, so go left' : 'bigger, so go right'}.`),
      `${slotLabel(slot)} is empty, so ${k} goes there.`
    ]
  },
  shows(d) {
    const { path, slot } = descend(buildTree(d.keys), d.insert)
    return [...path.flatMap((p, i) => (i ? [`n${p.node.key}`, `e${p.node.key}`] : [`n${p.node.key}`])), slot]
  }
}

/* ── funnel: where people drop off (Metrics) ────────────── */

export interface FunnelData { stages: { label: string; n: number }[] }
const keeps = (d: FunnelData) => d.stages.slice(1).map((s, i) => s.n / d.stages[i]!.n)
const worst = (d: FunnelData) => {
  const k = keeps(d)
  return k.indexOf(Math.min(...k))
}
const stepName = (d: FunnelData, i: number) => `${d.stages[i]!.label} → ${d.stages[i + 1]!.label}`

export const funnel: Component<FunnelData> = {
  kind: 'funnel',
  name: 'Funnel',
  questions: ['leak'],
  check(d) {
    if (!isObj(d) || !Array.isArray(d.stages)) return ['A funnel needs stages']
    const st = d.stages as unknown[]
    if (st.length < 3 || st.length > 6) return ['A funnel needs 3 to 6 stages']
    if (!st.every((s) => isObj(s) && isStr(s.label, 24) && isInt(s.n) && (s.n as number) > 0)) return ['Each stage needs a short label and a positive count']
    const f = d as unknown as FunnelData
    if (f.stages.some((s, i) => i > 0 && s.n > f.stages[i - 1]!.n)) return ['A funnel can only narrow']
    return []
  },
  askErrors(d) {
    const k = keeps(d).map((x) => Math.round(x * 100))
    const min = Math.min(...k)
    return k.filter((x) => x === min).length > 1 ? ['Two steps lose the same share, so the question has two answers'] : []
  },
  parts(d) {
    const max = d.stages[0]!.n
    const top = 34
    const row = Math.min(64, (H - top - 20) / d.stages.length)
    const parts: Part[] = []
    d.stages.forEach((s, i) => {
      const w = Math.max(28, (s.n / max) * 400)
      parts.push({ id: `b${i}`, t: 'bar', x: 170 + (400 - w) / 2, y: top + i * row, w, h: row - 22, label: s.label, value: s.n.toLocaleString('en-IN') })
      if (i > 0) parts.push({ id: `k${i - 1}`, t: 'text', x: 600, y: top + i * row - 6, label: `keeps ${pct(keeps(d)[i - 1]!)}`, anchor: 'end', size: 14, secret: true })
    })
    return parts
  },
  options: (d) => d.stages.slice(1).map((_, i) => ({ id: `t${i}`, label: stepName(d, i) })),
  /* A step is the drop into the stage below it, so its bar is where the student points. */
  points: (d) => Object.fromEntries(d.stages.slice(1).map((_, i) => [`t${i}`, [`b${i + 1}`]])),
  answer: (d) => `t${worst(d)}`,
  why(d, _a, pick) {
    const i = Number(pick.slice(1))
    const w = worst(d)
    return `${stepName(d, i)} keeps ${pct(keeps(d)[i]!)}. ${stepName(d, w)} keeps only ${pct(keeps(d)[w]!)}. Compare shares, not raw numbers.`
  },
  walk: (d) => [...keeps(d).map((k, i) => `${stepName(d, i)}: ${d.stages[i + 1]!.n} of ${d.stages[i]!.n} stay, ${pct(k)}.`), `The smallest share is ${stepName(d, worst(d))}. That's the leak to fix first.`],
  shows: (d) => [`k${worst(d)}`, `b${worst(d)}`, `b${worst(d) + 1}`]
}

/* ── stack: a recursive call, frame by frame (Recursion) ── */

export interface StackData { fn: 'factorial' | 'sum' | 'power'; args: number[] }
const LIMITS = { factorial: [1, 7], sum: [1, 8], power: [1, 5] } as const
function frames(d: StackData) {
  const [a, b] = d.args as [number, number]
  if (d.fn === 'power') return Array.from({ length: b + 1 }, (_, i) => ({ call: `power(${a}, ${b - i})`, base: b - i === 0, val: a ** (b - i), op: `${a} × power(${a}, ${b - i - 1})` }))
  const fact = (n: number): number => (n <= 1 ? 1 : n * fact(n - 1))
  const sum = (n: number): number => (n <= 0 ? 0 : n + sum(n - 1))
  if (d.fn === 'factorial') return Array.from({ length: a }, (_, i) => ({ call: `factorial(${a - i})`, base: a - i <= 1, val: fact(a - i), op: `${a - i} × factorial(${a - i - 1})` }))
  return Array.from({ length: a + 1 }, (_, i) => ({ call: `sum(${a - i})`, base: a - i <= 0, val: sum(a - i), op: `${a - i} + sum(${a - i - 1})` }))
}
const BASE = { factorial: 'factorial(1) returns 1', sum: 'sum(0) returns 0', power: 'power(b, 0) returns 1' }

export const stack: Component<StackData> = {
  kind: 'stack',
  name: 'Call stack',
  questions: ['value', 'depth'],
  check(d) {
    if (!isObj(d) || !['factorial', 'sum', 'power'].includes(d.fn as string) || !Array.isArray(d.args) || !d.args.every(isInt)) return ['A stack needs a known function and whole-number arguments']
    const s = d as unknown as StackData
    const [lo, hi] = LIMITS[s.fn]
    const n = s.fn === 'power' ? s.args[1] : s.args[0]
    if (s.args.length !== (s.fn === 'power' ? 2 : 1)) return ['Wrong number of arguments']
    if (n === undefined || n < lo || n > hi) return [`${s.fn} takes ${lo} to ${hi} here, so the stack fits the board`]
    if (s.fn === 'power' && (s.args[0]! < 2 || s.args[0]! > 5)) return ['power takes a base from 2 to 5 here']
    return []
  },
  askErrors: () => [],
  parts(d) {
    const fs = frames(d)
    const h = Math.min(52, (H - 40) / fs.length)
    return fs.flatMap((f, i): Part[] => [
      { id: `f${i}`, t: 'cell', x: 90 + i * 22, y: 20 + i * h, w: 300, h: h - 8, label: f.base ? `${f.call}: base case` : `${f.call} = ${f.op}` },
      { id: `r${i}`, t: 'text', x: 420 + i * 22, y: 20 + i * h + (h - 8) / 2 + 5, label: `returns ${f.val}`, anchor: 'start', size: 15, secret: true }
    ])
  },
  options(d, a) {
    const fs = frames(d)
    if (a.q === 'depth') return numeric(fs.length, [fs.length - 1, fs.length + 1])
    const top = fs[0]!.val
    const wrongBase = d.fn === 'factorial' ? 0 : d.fn === 'sum' ? top + 1 : top * d.args[0]!
    return numeric(top, [fs[1]?.val ?? top - 1, wrongBase])
  },
  answer: (d, a) => vid(a.q === 'depth' ? frames(d).length : frames(d)[0]!.val),
  why(d, a, pick) {
    const fs = frames(d)
    const v = Number(pick.slice(2))
    if (a.q === 'depth') return `Count every call, including the base case: ${fs.map((f) => f.call).join(', ')}. That's ${fs.length}.`
    if (fs[1] && v === fs[1].val) return `That's what ${fs[1].call} returns. ${fs[0]!.call} still has one more step: ${fs[0]!.op}.`
    return `Check the base case: ${BASE[d.fn]}. Then work back up, one frame at a time.`
  },
  walk(d) {
    const fs = frames(d)
    return [`${fs[0]!.call} can't answer yet, so it calls ${fs[1]?.call ?? 'nothing'}.`, `The calls stack up until the base case: ${BASE[d.fn]}.`, ...fs.slice(0, -1).reverse().map((f) => `${f.call} = ${f.op.replace(/(factorial|sum|power)\([^)]*\)/, String(fs[fs.indexOf(f) + 1]!.val))} = ${f.val}.`)]
  },
  shows: (d) => frames(d).map((_, i) => `r${i}`)
}

/* ── table: a query over rows (Databases, Prioritising) ── */

type Cell = string | number
export interface TableData {
  name: string
  cols: string[]
  rows: Cell[][]
  where?: { col: string; op: '>' | '<' | '>=' | '<=' | '='; value: Cell }
  score?: { mul: string[]; div?: string }
}
const ci = (d: TableData, col: string) => d.cols.indexOf(col)
function test(v: Cell, op: string, w: Cell) {
  if (op === '=') return v === w
  const a = Number(v)
  const b = Number(w)
  return op === '>' ? a > b : op === '<' ? a < b : op === '>=' ? a >= b : a <= b
}
const matching = (d: TableData, op: string = d.where!.op) => d.rows.map((r, i) => (test(r[ci(d, d.where!.col)]!, op, d.where!.value) ? i : -1)).filter((i) => i >= 0)
const flipEdge = (op: string) => ({ '>': '>=', '>=': '>', '<': '<=', '<=': '<' })[op] ?? op
function score(d: TableData, r: Cell[]) {
  const m = d.score!.mul.reduce((p, c) => p * Number(r[ci(d, c)]), 1)
  return d.score!.div ? m / Number(r[ci(d, d.score!.div)]) : m
}
const scores = (d: TableData) => d.rows.map((r) => score(d, r))
const best = (d: TableData) => {
  const s = scores(d)
  return s.indexOf(Math.max(...s))
}
const sql = (d: TableData) => (d.where ? `SELECT * FROM ${d.name} WHERE ${d.where.col} ${d.where.op} ${typeof d.where.value === 'string' ? `'${d.where.value}'` : d.where.value}` : `score = ${d.score!.mul.join(' × ')}${d.score!.div ? ` ÷ ${d.score!.div}` : ''}`)

export const table: Component<TableData> = {
  kind: 'table',
  name: 'Table',
  questions: ['count', 'top'],
  check(d) {
    if (!isObj(d) || !isStr(d.name, 24) || !Array.isArray(d.cols) || !Array.isArray(d.rows)) return ['A table needs a name, columns and rows']
    const t = d as unknown as TableData
    const errs: string[] = []
    if (t.cols.length < 2 || t.cols.length > 5 || !t.cols.every((c) => isStr(c, 14))) errs.push('A table needs 2 to 5 short column names')
    if (t.rows.length < 3 || t.rows.length > 7) errs.push('A table needs 3 to 7 rows')
    if (!t.rows.every((r) => Array.isArray(r) && r.length === t.cols.length && r.every((c) => isNum(c) || isStr(c, 18)))) errs.push('Every row needs one short value per column')
    if (t.where && (ci(t, t.where.col) < 0 || !['>', '<', '>=', '<=', '='].includes(t.where.op))) errs.push('The query names a column or operator that doesn’t exist')
    if (t.score && ![...t.score.mul, ...(t.score.div ? [t.score.div] : [])].every((c) => ci(t, c) >= 0 && t.rows.every((r) => isNum(r[ci(t, c)])))) errs.push('The score uses a column that isn’t numeric')
    return errs
  },
  askErrors(d, a) {
    if (a.q === 'count') return d.where ? [] : ['A count needs a WHERE']
    if (!d.score) return ['A ranking needs a score']
    const s = scores(d)
    return s.filter((x) => x === Math.max(...s)).length > 1 ? ['Two rows tie for first'] : []
  },
  parts(d) {
    const cw = Math.min(150, 560 / (d.cols.length + (d.score ? 1 : 0)))
    const rh = Math.min(44, (H - 80) / (d.rows.length + 1))
    const x0 = (W - cw * (d.cols.length + (d.score ? 1 : 0))) / 2
    const parts: Part[] = [{ id: 'q', t: 'text', x: W / 2, y: 26, label: sql(d), size: 16 }]
    d.cols.forEach((c, j) => parts.push({ id: `h${j}`, t: 'cell', x: x0 + j * cw, y: 46, w: cw, h: rh, label: c, head: true }))
    if (d.score) parts.push({ id: 'hs', t: 'cell', x: x0 + d.cols.length * cw, y: 46, w: cw, h: rh, label: 'score', head: true })
    d.rows.forEach((r, i) => {
      r.forEach((v, j) => parts.push({ id: `c${i}_${j}`, t: 'cell', x: x0 + j * cw, y: 46 + (i + 1) * rh, w: cw, h: rh, label: String(v) }))
      if (d.score) parts.push({ id: `s${i}`, t: 'cell', x: x0 + d.cols.length * cw, y: 46 + (i + 1) * rh, w: cw, h: rh, label: fmt(score(d, r)), secret: true })
    })
    return parts
  },
  options(d, a) {
    if (a.q === 'count') return numeric(matching(d).length, [matching(d, flipEdge(d.where!.op)).length, d.rows.length - matching(d).length])
    return d.rows.map((r, i) => ({ id: `r${i}`, label: String(r[0]) }))
  },
  points: (d, a) => (a.q === 'top' ? Object.fromEntries(d.rows.map((r, i) => [`r${i}`, r.map((_, j) => `c${i}_${j}`)])) : null),
  answer: (d, a) => (a.q === 'count' ? vid(matching(d).length) : `r${best(d)}`),
  why(d, a, pick) {
    if (a.q === 'top') {
      const i = Number(pick.slice(1))
      return `${d.rows[i]![0]} scores ${fmt(scores(d)[i]!)}. ${d.rows[best(d)]![0]} scores ${fmt(scores(d)[best(d)]!)}.`
    }
    const v = Number(pick.slice(2))
    const w = d.where!
    if (v === matching(d, flipEdge(w.op)).length && v !== matching(d).length) return `Check the edge: a row where ${w.col} is exactly ${w.value} ${w.op.includes('=') ? 'does' : 'doesn’t'} count with ${w.op}.`
    return `Go row by row and test ${w.col} ${w.op} ${w.value}. ${matching(d).map((i) => d.rows[i]![0]).join(', ')} pass.`
  },
  walk(d, a) {
    if (a.q === 'top') return [...d.rows.map((r) => `${r[0]}: ${d.score!.mul.map((c) => r[ci(d, c)]).join(' × ')}${d.score!.div ? ` ÷ ${r[ci(d, d.score!.div)]}` : ''} = ${fmt(score(d, r))}.`), `Highest is ${d.rows[best(d)]![0]}.`]
    const w = d.where!
    return [...d.rows.map((r) => `${r[0]}: ${r[ci(d, w.col)]} ${w.op} ${w.value}? ${test(r[ci(d, w.col)]!, w.op, w.value) ? 'Yes' : 'No'}.`), `${matching(d).length} rows come back.`]
  },
  shows(d, a) {
    const rows = a.q === 'top' ? [best(d)] : matching(d)
    return rows.flatMap((i) => [...d.cols.map((_, j) => `c${i}_${j}`), ...(d.score ? [`s${i}`] : [])])
  }
}

/* ── equation: a formula with numbers (Evaluating a model, Unit economics) ── */

export interface EquationData { name: string; expr: string; vars: Record<string, number>; traps: { expr: string; why: string }[] }

/** A tiny arithmetic parser: numbers, names, + − × ÷ and brackets. No eval, so a scene can't run code. */
export function evaluate(expr: string, vars: Record<string, number>): number {
  const toks = expr.match(/\d+(?:\.\d+)?|[A-Za-z_][A-Za-z0-9_]*|[-+*/()]/g) ?? []
  if (toks.join('') !== expr.replace(/\s+/g, '')) throw new Error(`Unexpected character in ${expr}`)
  let i = 0
  const peek = () => toks[i]
  const next = () => toks[i++]
  function atom(): number {
    const t = next()
    if (t === undefined) throw new Error('Expression ends early')
    if (t === '(') {
      const v = sum()
      if (next() !== ')') throw new Error('Missing )')
      return v
    }
    if (t === '-') return -atom()
    if (/^\d/.test(t)) return Number(t)
    if (!(t in vars)) throw new Error(`Unknown name ${t}`)
    return vars[t]!
  }
  function product(): number {
    let v = atom()
    while (peek() === '*' || peek() === '/') v = next() === '*' ? v * atom() : v / atom()
    return v
  }
  function sum(): number {
    let v = product()
    while (peek() === '+' || peek() === '-') v = next() === '+' ? v + product() : v - product()
    return v
  }
  const v = sum()
  if (i !== toks.length) throw new Error('Extra input after the expression')
  return v
}
const pretty = (e: string) => e.replace(/\*/g, ' × ').replace(/\//g, ' ÷ ').replace(/\s+/g, ' ').replace(/\( /g, '(').replace(/ \)/g, ')').trim()
const subst = (e: string, vars: Record<string, number>) => pretty(e.replace(/[A-Za-z_][A-Za-z0-9_]*/g, (n) => (n in vars ? fmt(vars[n]!) : n)))
const trapVals = (d: EquationData) => d.traps.map((t) => evaluate(t.expr, d.vars))
const stepOf = (v: number) => (Math.abs(v) < 2 ? 0.05 : Math.abs(v) < 20 ? 1 : Math.pow(10, Math.floor(Math.log10(Math.abs(v))) - 1))

export const equation: Component<EquationData> = {
  kind: 'equation',
  name: 'Equation',
  questions: ['value'],
  check(d) {
    if (!isObj(d) || !isStr(d.name, 30) || typeof d.expr !== 'string' || !isObj(d.vars) || !Array.isArray(d.traps)) return ['An equation needs a name, an expression, numbers and traps']
    const e = d as unknown as EquationData
    if (!Object.entries(e.vars).every(([k, v]) => /^[A-Za-z_]\w*$/.test(k) && isNum(v))) return ['Every variable needs a number']
    try {
      if (!Number.isFinite(evaluate(e.expr, e.vars))) return ['The expression doesn’t give a number']
      for (const t of e.traps) if (!isStr(t.why, 160) || !Number.isFinite(evaluate(t.expr, e.vars))) return ['Every trap needs an expression and a reason']
    } catch (err) {
      return [(err as Error).message]
    }
    return []
  },
  askErrors(d) {
    const ans = fmt(evaluate(d.expr, d.vars))
    return trapVals(d).some((v) => fmt(v) === ans) ? ['A trap gives the right answer, so it isn’t a trap'] : []
  },
  parts(d) {
    const names = Object.keys(d.vars)
    return [
      { id: 'f', t: 'text', x: W / 2, y: 70, label: `${d.name} = ${pretty(d.expr)}`, size: 26 },
      ...names.map((n, i): Part => ({ id: `v${i}`, t: 'cell', x: W / 2 - (names.length * 120) / 2 + i * 120 + 6, y: 130, w: 108, h: 54, label: `${n} = ${fmt(d.vars[n]!)}` })),
      { id: 'sub', t: 'text', x: W / 2, y: 250, label: `= ${subst(d.expr, d.vars)}`, size: 22, secret: true },
      { id: 'res', t: 'text', x: W / 2, y: 310, label: `= ${fmt(evaluate(d.expr, d.vars))}`, size: 30, secret: true }
    ]
  },
  options(d) {
    const ans = evaluate(d.expr, d.vars)
    return numeric(ans, trapVals(d), stepOf(ans))
  },
  answer: (d) => vid(evaluate(d.expr, d.vars)),
  why(d, _a, pick) {
    const i = trapVals(d).findIndex((v) => vid(v) === pick)
    return i >= 0 ? d.traps[i]!.why : `Put each number in its place, then work out the brackets first: ${subst(d.expr, d.vars)}.`
  },
  walk: (d) => [`Start from the formula: ${d.name} = ${pretty(d.expr)}.`, `Put the numbers in: ${subst(d.expr, d.vars)}.`, `Brackets first, then × and ÷, then + and −. That gives ${fmt(evaluate(d.expr, d.vars))}.`],
  shows: () => ['sub', 'res']
}

/* ── contrast: does this text pass? (Colour and contrast) ── */

export interface ContrastData { fg: string; bg: string; size: 'body' | 'large'; sample: string }
const HEX = /^#[0-9a-f]{6}$/i
function lum(hex: string) {
  const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
  return 0.2126 * c[0]! + 0.7152 * c[1]! + 0.0722 * c[2]!
}
export function ratio(fg: string, bg: string) {
  const [a, b] = [lum(fg), lum(bg)].sort((x, y) => y - x) as [number, number]
  return (a + 0.05) / (b + 0.05)
}
const need = (d: ContrastData) => (d.size === 'large' ? 3 : 4.5)
const passes = (d: ContrastData) => ratio(d.fg, d.bg) >= need(d)

export const contrast: Component<ContrastData> = {
  kind: 'contrast',
  name: 'Contrast',
  questions: ['pass'],
  check(d) {
    if (!isObj(d) || !HEX.test(String(d.fg)) || !HEX.test(String(d.bg)) || !['body', 'large'].includes(d.size as string) || !isStr(d.sample, 40)) return ['Contrast needs two #rrggbb colours, a size and a short sample']
    return []
  },
  askErrors: (d) => (Math.abs(ratio(d.fg, d.bg) - need(d)) < 0.1 ? ['Too close to the line to ask fairly'] : []),
  parts: (d) => [
    { id: 'sw', t: 'swatch', x: 120, y: 60, w: 400, h: 170, fg: d.fg, bg: d.bg, label: d.sample, size: d.size === 'large' ? 30 : 17 },
    { id: 'meta', t: 'text', x: W / 2, y: 268, label: `${d.fg.toUpperCase()} on ${d.bg.toUpperCase()} · ${d.size === 'large' ? 'large text' : 'body text'}`, size: 15 },
    { id: 'ratio', t: 'text', x: W / 2, y: 318, label: `${fmt(ratio(d.fg, d.bg))} : 1, needs ${need(d)} : 1`, size: 24, secret: true }
  ],
  options: () => [{ id: 'pass', label: 'Passes AA' }, { id: 'fail', label: 'Fails AA' }],
  answer: (d) => (passes(d) ? 'pass' : 'fail'),
  why: (d) => `It measures ${fmt(ratio(d.fg, d.bg))} : 1, and ${d.size === 'large' ? 'large' : 'body'} text needs ${need(d)} : 1. Trust the number, not your eye on this screen.`,
  walk: (d) => [`Work out how light each colour is: ${fmt(lum(d.fg))} for the text, ${fmt(lum(d.bg))} for the background.`, `Ratio = (lighter + 0.05) ÷ (darker + 0.05) = ${fmt(ratio(d.fg, d.bg))} : 1.`, `${d.size === 'large' ? 'Large' : 'Body'} text needs ${need(d)} : 1, so it ${passes(d) ? 'passes' : 'fails'}.`],
  shows: () => ['ratio']
}

/* ── schedule: who runs when (Scheduling) ───────────────── */

export interface ScheduleData { procs: { id: string; arrive: number; burst: number }[]; policy: 'fcfs' | 'sjf' }
function simulate(d: ScheduleData, policy = d.policy) {
  const left = [...d.procs]
  const runs: { id: string; start: number; end: number }[] = []
  let t = 0
  while (left.length) {
    const ready = left.filter((p) => p.arrive <= t)
    if (!ready.length) { t = Math.min(...left.map((p) => p.arrive)); continue }
    const pick = policy === 'sjf' ? ready.reduce((a, b) => (b.burst < a.burst || (b.burst === a.burst && b.arrive < a.arrive) ? b : a)) : ready.reduce((a, b) => (b.arrive < a.arrive ? b : a))
    runs.push({ id: pick.id, start: t, end: t + pick.burst })
    t += pick.burst
    left.splice(left.indexOf(pick), 1)
  }
  return runs
}
function avgWait(d: ScheduleData, policy = d.policy, turnaround = false) {
  const runs = simulate(d, policy)
  return d.procs.reduce((s, p) => s + runs.find((r) => r.id === p.id)!.end - p.arrive - (turnaround ? 0 : p.burst), 0) / d.procs.length
}
const POLICY = { fcfs: 'First come, first served', sjf: 'Shortest job first' }

export const schedule: Component<ScheduleData> = {
  kind: 'schedule',
  name: 'Schedule',
  questions: ['wait', 'first'],
  check(d) {
    if (!isObj(d) || !['fcfs', 'sjf'].includes(d.policy as string) || !Array.isArray(d.procs)) return ['A schedule needs a policy and processes']
    const s = d as unknown as ScheduleData
    if (s.procs.length < 3 || s.procs.length > 5) return ['A schedule needs 3 to 5 processes']
    if (!s.procs.every((p) => isStr(p.id, 4) && isInt(p.arrive) && p.arrive >= 0 && isInt(p.burst) && p.burst > 0)) return ['Each process needs a short name, an arrival and a burst']
    if (simulate(s).at(-1)!.end > 30) return ['The schedule runs past 30 units, too long for the board']
    return []
  },
  askErrors(d, a) {
    if (a.q === 'first' && d.procs.filter((p) => p.burst === Math.min(...d.procs.map((x) => x.burst))).length > 1 && d.policy === 'sjf') return ['Two processes tie for shortest']
    return []
  },
  parts(d) {
    const runs = simulate(d)
    const end = runs.at(-1)!.end
    const unit = 520 / end
    const parts: Part[] = [{ id: 'pol', t: 'text', x: W / 2, y: 30, label: POLICY[d.policy], size: 18 }]
    /* The processes as a small table: one column each, rows for name, arrival and run time. */
    const cw = Math.min(96, 440 / d.procs.length)
    ;['Process', 'Arrives', 'Runs'].forEach((h, r) => parts.push({ id: `ph${r}`, t: 'cell', x: 60, y: 46 + r * 34, w: 100, h: 34, label: h, head: true }))
    d.procs.forEach((p, i) => [p.id, p.arrive, p.burst].forEach((v, r) => parts.push({ id: r ? `p${i}_${r}` : `p${i}`, t: 'cell', x: 160 + i * cw, y: 46 + r * 34, w: cw, h: 34, label: String(v) })))
    /* The timeline: one bar per run, with the clock under each boundary. */
    runs.forEach((r, i) => {
      parts.push({ id: `g${i}`, t: 'bar', x: 60 + r.start * unit, y: 190, w: (r.end - r.start) * unit, h: 48, label: '', value: r.id, secret: true })
      parts.push({ id: `gt${i}`, t: 'text', x: 60 + r.end * unit, y: 258, label: String(r.end), size: 13, secret: true })
    })
    parts.push({ id: 't0', t: 'text', x: 60, y: 258, label: '0', size: 13 })
    parts.push({ id: 'avg', t: 'text', x: W / 2, y: 320, label: `Average wait ${fmt(avgWait(d))}`, size: 22, secret: true })
    return parts
  },
  options(d, a) {
    if (a.q === 'first') return d.procs.map((p) => ({ id: p.id, label: p.id }))
    const ans = avgWait(d)
    return numeric(ans, [avgWait(d, d.policy === 'sjf' ? 'fcfs' : 'sjf'), avgWait(d, d.policy, true)], 0.5)
  },
  points: (d, a) => (a.q === 'first' ? Object.fromEntries(d.procs.map((p, i) => [p.id, [`p${i}`, `p${i}_1`, `p${i}_2`]])) : null),
  answer: (d, a) => (a.q === 'first' ? simulate(d)[0]!.id : vid(avgWait(d))),
  why(d, a, pick) {
    if (a.q === 'first') return `${POLICY[d.policy]}: ${d.policy === 'sjf' ? 'of what has arrived, the shortest runs' : 'whoever arrived first runs'}. That's ${simulate(d)[0]!.id}.`
    const v = Number(pick.slice(2))
    if (fmt(v) === fmt(avgWait(d, d.policy, true))) return 'That’s turnaround: it counts the running time too. Waiting is finish − arrival − burst.'
    if (fmt(v) === fmt(avgWait(d, d.policy === 'sjf' ? 'fcfs' : 'sjf'))) return `That’s the other policy’s order. ${POLICY[d.policy]} picks differently when two are ready.`
    return 'For each process: finish − arrival − burst. Then average them.'
  },
  walk(d) {
    const runs = simulate(d)
    return [...d.procs.map((p) => { const r = runs.find((x) => x.id === p.id)!; return `${p.id}: finishes at ${r.end}, waited ${r.end} − ${p.arrive} − ${p.burst} = ${r.end - p.arrive - p.burst}.` }), `Average: ${fmt(avgWait(d))}.`]
  },
  shows: (d, a) => (a.q === 'first' ? ['g0'] : [...simulate(d).flatMap((_, i) => [`g${i}`, `gt${i}`]), 'avg'])
}

/* ── matrix: one cell of a product (Linear algebra) ─────── */

export interface MatrixData { a: number[][]; b: number[][] }
const dot = (d: MatrixData, r: number, c: number) => d.a[r]!.reduce((s, v, k) => s + v * d.b[k]![c]!, 0)
const okGrid = (m: unknown): m is number[][] => Array.isArray(m) && m.length >= 1 && m.length <= 3 && m.every((r) => Array.isArray(r) && r.length >= 1 && r.length <= 3 && r.length === (m[0] as unknown[]).length && r.every((v) => isInt(v) && v >= -9 && v <= 9))

export const matrix: Component<MatrixData> = {
  kind: 'matrix',
  name: 'Matrix',
  questions: ['cell'],
  check(d) {
    if (!isObj(d) || !okGrid(d.a) || !okGrid(d.b)) return ['Matrices need 1 to 3 rows of whole numbers from −9 to 9']
    return (d.a as number[][])[0]!.length === (d.b as number[][]).length ? [] : ['A’s columns must match B’s rows']
  },
  askErrors(d, a) {
    const [r, c] = a.at ?? []
    if (!isInt(r) || !isInt(c) || r < 0 || c < 0 || r >= d.a.length || c >= d.b[0]!.length) return ['The question needs a cell inside the product']
    return []
  },
  parts(d) {
    const s = 46
    const parts: Part[] = []
    const grid = (m: number[][], key: string, x0: number, label: (r: number, c: number) => string) =>
      m.forEach((row, r) => row.forEach((_, c) => parts.push({ id: `${key}${r}_${c}`, t: 'cell', x: x0 + c * s, y: 120 + r * s, w: s, h: s, label: label(r, c) })))
    const wa = d.a[0]!.length * s
    const wb = d.b[0]!.length * s
    const x0 = (W - (wa + wb + d.b[0]!.length * s + 120)) / 2
    grid(d.a, 'a', x0, (r, c) => String(d.a[r]![c]))
    parts.push({ id: 'x', t: 'text', x: x0 + wa + 20, y: 120 + (d.a.length * s) / 2 + 6, label: '×', size: 22 })
    grid(d.b, 'b', x0 + wa + 40, (r, c) => String(d.b[r]![c]))
    parts.push({ id: 'eq', t: 'text', x: x0 + wa + wb + 60, y: 120 + (d.a.length * s) / 2 + 6, label: '=', size: 22 })
    grid(d.a.map((_, r) => d.b[0]!.map((_, c) => dot(d, r, c))), 'p', x0 + wa + wb + 80, () => '?')
    parts.push({ id: 'A', t: 'text', x: x0 + wa / 2, y: 100, label: 'A', size: 16 }, { id: 'B', t: 'text', x: x0 + wa + 40 + wb / 2, y: 100, label: 'B', size: 16 })
    return parts
  },
  options(d, a) {
    const [r, c] = a.at as [number, number]
    const ans = dot(d, r, c)
    const traps = [d.a[r]![c] !== undefined && d.b[r]?.[c] !== undefined ? d.a[r]![c]! * d.b[r]![c]! : NaN, d.b[c] && d.a[r]!.length === d.b[c]!.length ? d.a[r]!.reduce((s, v, k) => s + v * d.b[c]![k]!, 0) : NaN]
    return numeric(ans, traps)
  },
  answer: (d, a) => vid(dot(d, a.at![0]!, a.at![1]!)),
  why(d, a, pick) {
    const [r, c] = a.at as [number, number]
    const v = Number(pick.slice(2))
    if (d.b[r]?.[c] !== undefined && v === d.a[r]![c]! * d.b[r]![c]!) return `That multiplies the two matching cells. A product takes row ${r + 1} of A across column ${c + 1} of B, and adds.`
    return `Row ${r + 1} of A goes across, column ${c + 1} of B goes down. Multiply pairs and add.`
  },
  walk(d, a) {
    const [r, c] = a.at as [number, number]
    const terms = d.a[r]!.map((v, k) => `${v} × ${d.b[k]![c]}`)
    return [`Take row ${r + 1} of A: ${d.a[r]!.join(', ')}.`, `Take column ${c + 1} of B: ${d.b.map((row) => row[c]).join(', ')}.`, `${terms.join(' + ')} = ${dot(d, r, c)}.`]
  },
  shows(d, a) {
    const [r, c] = a.at as [number, number]
    return [...d.a[r]!.map((_, k) => `a${r}_${k}`), ...d.b.map((_, k) => `b${k}_${c}`), `p${r}_${c}`]
  }
}

export const COMPONENTS: Record<Kind, Component<never>> = { tree, funnel, stack, table, equation, contrast, schedule, matrix } as unknown as Record<Kind, Component<never>>
export const componentOf = <D>(k: Kind) => COMPONENTS[k] as unknown as Component<D>
/** Labels that depend on the question: the matrix shows "?" only in the asked cell, and its value once answered;
 *  the tree writes the new key into its spot once answered. */
export const reveal = (k: Kind, data: unknown, ask: Ask, answered: boolean): Record<string, string> => {
  if (k === 'tree') { const d = data as TreeData; return answered ? { [descend(buildTree(d.keys), d.insert).slot]: String(d.insert) } : {} }
  if (k !== 'matrix' || !ask.at) return {}
  const d = data as MatrixData
  const out: Record<string, string> = {}
  d.a.forEach((_, r) => d.b[0]!.forEach((_, c) => (out[`p${r}_${c}`] = '')))
  out[`p${ask.at[0]}_${ask.at[1]}`] = answered ? String(dot(d, ask.at[0]!, ask.at[1]!)) : '?'
  return out
}
