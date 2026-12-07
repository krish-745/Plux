/**
 * R-140 (04b §A.3): four more checked kinds. A graph traversal, a sort trace, a two-stage probability tree and a
 * confusion matrix. Same contract as the rest: the scene gives data, and code lays it out in the 640 × 380 frame and
 * works out every answer, every wrong-pick reason and every walk-through.
 */
import { fmt, isInt, isObj, isStr, numeric, vid } from './kit'
import { H, W, type Ask, type Component, type Option, type Part } from './types'

const ord = (n: number) => `${n}${n % 100 >= 11 && n % 100 <= 13 ? 'th' : n % 10 === 1 ? 'st' : n % 10 === 2 ? 'nd' : n % 10 === 3 ? 'rd' : 'th'}`
const at = (a: Ask, k = 0) => a.at?.[k]
const byName = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0)

/* ── graph: who a traversal visits next (BFS and DFS) ───── */

export interface GraphData { nodes: string[]; edges: [string, string][]; start: string; order: 'bfs' | 'dfs' }
type Order = GraphData['order']
const NAME = /^[A-Za-z0-9]{1,2}$/
const edgeId = (a: string, b: string) => `e${[a, b].sort(byName).join('_')}`
const nbrs = (d: GraphData, n: string) => d.edges.flatMap(([a, b]) => (a === n ? [b] : b === n ? [a] : [])).sort(byName)

/** Every visit in order. BFS notes what joined the queue and what waits; DFS notes the node it came from. */
function traverse(d: GraphData, how: Order = d.order) {
  const steps: { node: string; adds: string[]; waiting: string[]; from?: string }[] = []
  if (how === 'bfs') {
    const seen = new Set([d.start])
    const q = [d.start]
    while (q.length) {
      const node = q.shift()!
      const adds = nbrs(d, node).filter((x) => !seen.has(x))
      for (const x of adds) seen.add(x), q.push(x)
      steps.push({ node, adds, waiting: [...q] })
    }
  } else {
    const seen = new Set<string>()
    const go = (node: string, from?: string) => {
      seen.add(node)
      steps.push({ node, adds: [], waiting: [], from })
      for (const x of nbrs(d, node)) if (!seen.has(x)) go(x, node)
    }
    go(d.start)
  }
  return steps
}
const visits = (d: GraphData, how: Order = d.order) => traverse(d, how).map((s) => s.node)

/** Levels by distance from the start; each level spread across the width, ordered under its parents. */
function graphLayout(d: GraphData) {
  const depth = new Map([[d.start, 0]])
  const q = [d.start]
  while (q.length) {
    const n = q.shift()!
    for (const x of nbrs(d, n)) if (!depth.has(x)) depth.set(x, depth.get(n)! + 1), q.push(x)
  }
  const levels: string[][] = []
  for (const n of [...d.nodes].sort(byName)) if (depth.has(n)) (levels[depth.get(n)!] ??= []).push(n)
  const pos = new Map<string, { x: number; y: number; level: number; i: number }>()
  levels.forEach((level, k) => {
    if (k) {
      const bary = (n: string) => {
        const up = nbrs(d, n).filter((x) => depth.get(x) === k - 1).map((x) => pos.get(x)!.x)
        return up.reduce((s, x) => s + x, 0) / up.length
      }
      level.sort((a, b) => bary(a) - bary(b) || byName(a, b))
    }
    level.forEach((n, i) => pos.set(n, { x: ((i + 0.5) / level.length) * W, y: 40 + k * 92, level: k, i }))
  })
  return { depth, levels, pos }
}
/** Which visit the question is about, from 0. `kth` counts from 1; `next` gives how many are already visited. */
const visitIndex = (a: Ask) => (a.q === 'kth' ? at(a)! - 1 : at(a)!)
const seqWords = (d: GraphData) => `${d.order.toUpperCase()} from ${d.start}, neighbours in A to Z order`

export const graph: Component<GraphData> = {
  kind: 'graph',
  name: 'Graph traversal',
  questions: ['next', 'kth'],
  check(d) {
    if (!isObj(d) || !Array.isArray(d.nodes) || !Array.isArray(d.edges) || typeof d.start !== 'string' || !['bfs', 'dfs'].includes(d.order as string)) return ['A graph needs nodes, edges, a start and an order (bfs or dfs)']
    const g = d as unknown as GraphData
    if (g.nodes.length < 6 || g.nodes.length > 8) return ['A graph needs 6 to 8 nodes, to fit the board and still be worth tracing']
    if (!g.nodes.every((n) => typeof n === 'string' && NAME.test(n)) || new Set(g.nodes).size !== g.nodes.length) return ['Each node needs a unique name of one or two letters or digits']
    if (!g.nodes.includes(g.start)) return ['The start isn’t one of the nodes']
    if (g.edges.length < g.nodes.length - 1 || g.edges.length > 12) return ['A graph needs enough edges to connect it, and at most 12']
    if (!g.edges.every((e) => Array.isArray(e) && e.length === 2 && g.nodes.includes(e[0]) && g.nodes.includes(e[1]) && e[0] !== e[1])) return ['Each edge joins two different nodes']
    if (new Set(g.edges.map(([a, b]) => edgeId(a, b))).size !== g.edges.length) return ['An edge is listed twice']
    const { depth, levels, pos } = graphLayout(g)
    if (depth.size !== g.nodes.length) return ['Every node must be reachable from the start']
    if (levels.length > 4) return ['The graph is too deep for the board: every node within 3 steps of the start']
    if (levels.some((l) => l.length > 4)) return ['At most 4 nodes the same distance from the start, so they fit across the board']
    for (const [a, b] of g.edges) {
      const [p, r] = [pos.get(a)!, pos.get(b)!]
      if (p.level === r.level && Math.abs(p.i - r.i) > 1) return [`The edge ${a}–${b} would run through another node`]
    }
    return []
  },
  askErrors(d, a) {
    const k = at(a)
    const n = d.nodes.length
    if (a.q === 'kth' && (!isInt(k) || k < 2 || k > n - 1)) return [`Ask for a visit from the 2nd to the ${ord(n - 1)}`]
    if (a.q === 'next' && (!isInt(k) || k < 1 || k > n - 2)) return [`Say how many are already visited, from 1 to ${n - 2}`]
    return []
  },
  parts(d) {
    const { pos } = graphLayout(d)
    const order = visits(d)
    const parts: Part[] = d.edges.map(([a, b]) => {
      const [p, r] = [pos.get(a)!, pos.get(b)!]
      return { id: edgeId(a, b), t: 'edge', x1: p.x, y1: p.y, x2: r.x, y2: r.y }
    })
    for (const n of d.nodes) {
      const p = pos.get(n)!
      parts.push({ id: `n${n}`, t: 'node', x: p.x, y: p.y, label: n })
      parts.push({ id: `o${n}`, t: 'text', x: p.x + 36, y: p.y - 26, label: ord(order.indexOf(n) + 1), size: 15, anchor: 'start', secret: true })
    }
    parts.push({ id: 'seq', t: 'text', x: W / 2, y: H - 6, label: seqWords(d), size: 15 })
    return parts
  },
  options(d, a) {
    const done = new Set(visits(d).slice(0, visitIndex(a)))
    return d.nodes.filter((n) => !done.has(n)).sort(byName).map((n) => ({ id: `n${n}`, label: n }))
  },
  points(d, a) {
    return Object.fromEntries(this.options(d, a).map((o) => [o.id, [o.id]]))
  },
  answer: (d, a) => `n${visits(d)[visitIndex(a)]}`,
  why(d, a, pick) {
    const i = visitIndex(a)
    const order = visits(d)
    const x = pick.slice(1)
    const other: Order = d.order === 'bfs' ? 'dfs' : 'bfs'
    if (visits(d, other)[i] === x) {
      return d.order === 'bfs'
        ? `That’s depth-first: it dives down from ${order[i - 1]}. Breadth-first finishes every node one step from ${d.start} before it goes further.`
        : `That’s breadth-first: it finishes the near ones first. Depth-first keeps going deeper until it’s stuck, then backs up.`
    }
    const when = `${x} is visited ${ord(order.indexOf(x) + 1)}, not ${ord(i + 1)}.`
    if (d.order === 'bfs') return `${when} Just before, the queue is ${traverse(d)[i - 1]!.waiting.join(', ')}. The front of the queue goes next.`
    return `${when} From ${order[i - 1]}, take its first unvisited neighbour in A to Z order; if there is none, back up.`
  },
  walk(d, a) {
    const i = visitIndex(a)
    const steps = traverse(d)
    const lines =
      d.order === 'bfs'
        ? steps.slice(0, i).map((s) => `Visit ${s.node}. ${s.adds.length ? `Queue its new neighbours: ${s.adds.join(', ')}.` : 'Nothing new to queue.'} Queue now: ${s.waiting.join(', ') || 'empty'}.`)
        : steps.slice(0, i).map((s, k) => {
            const next = steps[k + 1]!
            return next.from === s.node ? `Visit ${s.node}. Its first unvisited neighbour is ${next.node}, so go deeper.` : `Visit ${s.node}. Nothing new here, so back up to ${next.from} and take ${next.node}.`
          })
    return [...lines, `So the ${ord(i + 1)} node visited is ${steps[i]!.node}.`]
  },
  shows: (d, a) => [...visits(d).map((n) => `o${n}`), `n${visits(d)[visitIndex(a)]}`]
}

/** The line under the graph for a `next` question: what's visited so far, then the answer once it's given. */
export function graphReveal(d: GraphData, a: Ask, answered: boolean): Record<string, string> {
  if (a.q !== 'next' || !isInt(at(a))) return {}
  const order = visits(d)
  const i = at(a)!
  return { seq: `${d.order.toUpperCase()} from ${d.start}: ${order.slice(0, i).join(', ')}, then ${answered ? order[i] : '?'}` }
}

/* ── sort: one pass of a sort, traced (Sorting) ─────────── */

export interface SortData { algo: 'bubble' | 'insertion'; nums: number[] }
type Algo = SortData['algo']
const ALGO_NAME: Record<Algo, string> = { bubble: 'Bubble sort', insertion: 'Insertion sort' }
const ALGO_RULE: Record<Algo, string> = {
  bubble: 'Bubble sort walks left to right once per pass, swapping any two neighbours that are out of order, so the biggest drifts to the end.',
  insertion: 'Insertion sort takes the next number and slides it left past everything bigger than it.'
}
interface Swap { pass: number; i: number; vals: [number, number] }
/** Every pass of the sort: the array after it, each swap (with where it happened) and a note per comparison. */
function sortTrace(nums: number[], algo: Algo) {
  const a = [...nums]
  const n = a.length
  const rows: number[][] = []
  const swaps: Swap[] = []
  const notes: string[][] = []
  const swap = (pass: number, j: number) => {
    swaps.push({ pass, i: j, vals: [a[j]!, a[j + 1]!] })
    ;[a[j], a[j + 1]] = [a[j + 1]!, a[j]!]
  }
  for (let p = 1; p < n; p++) {
    const note: string[] = []
    if (algo === 'bubble') {
      for (let j = 0; j < n - p; j++) {
        if (a[j]! > a[j + 1]!) note.push(`${a[j]} > ${a[j + 1]}, swap`), swap(p, j)
        else note.push(`${a[j]} < ${a[j + 1]}, keep`)
      }
    } else {
      let j = p
      while (j > 0 && a[j - 1]! > a[j]!) note.push(`${a[j]} < ${a[j - 1]}, swap`), swap(p, j - 1), j--
      note.push(j > 0 ? `${a[j]} > ${a[j - 1]}, stop` : `${a[j]} reaches the front`)
    }
    rows.push([...a])
    notes.push(note)
  }
  return { rows, swaps, notes }
}
const arrId = (r: number[]) => `a:${r.join(',')}`
const arrWords = (r: number[]) => r.join(', ')
const swapId = (s: Swap) => `s:${s.vals[0]}-${s.vals[1]}`
const swapWords = (s: Swap) => `${s.vals[0]} ↔ ${s.vals[1]}`
const otherAlgo = (a: Algo): Algo => (a === 'bubble' ? 'insertion' : 'bubble')
const sorted = (nums: number[]) => [...nums].sort((x, y) => x - y)

export const sort: Component<SortData> = {
  kind: 'sort',
  name: 'Sort trace',
  questions: ['pass', 'swap'],
  check(d) {
    if (!isObj(d) || !['bubble', 'insertion'].includes(d.algo as string) || !Array.isArray(d.nums)) return ['A sort needs an algorithm (bubble or insertion) and numbers']
    const s = d as unknown as SortData
    if (s.nums.length < 5 || s.nums.length > 7) return ['A sort needs 5 to 7 numbers']
    if (!s.nums.every((v) => isInt(v) && v >= 0 && v <= 99)) return ['Each number is a whole number from 0 to 99']
    if (new Set(s.nums).size !== s.nums.length) return ['Numbers must be different, so every swap reads one way']
    if (s.nums.every((v, i) => !i || v > s.nums[i - 1]!)) return ['The numbers are already sorted, so there is nothing to trace']
    return []
  },
  askErrors(d, a) {
    const k = at(a)
    if (a.q === 'pass' && (!isInt(k) || k < 1 || k > d.nums.length - 1)) return [`Ask about a pass from 1 to ${d.nums.length - 1}`]
    if (a.q === 'swap') {
      const n = sortTrace(d.nums, d.algo).swaps.length
      if (!isInt(k) || k < 1 || k > n) return [`Ask about a swap from 1 to ${n}`]
    }
    return []
  },
  parts(d) {
    const { rows } = sortTrace(d.nums, d.algo)
    const n = d.nums.length
    const rh = Math.min(44, (H - 50) / n)
    const cw = 58
    const x0 = (W - n * cw) / 2 + 30
    const parts: Part[] = [{ id: 'algo', t: 'text', x: W / 2, y: 24, label: ALGO_NAME[d.algo], size: 18 }]
    ;[d.nums, ...rows].forEach((r, k) => {
      const y = 40 + k * rh
      parts.push({ id: `l${k}`, t: 'text', x: x0 - 16, y: y + rh / 2 + 5, label: k ? `pass ${k}` : 'start', size: 15, anchor: 'end', secret: k > 0 })
      r.forEach((v, i) => parts.push({ id: k ? `p${k}_${i}` : `c${i}`, t: 'cell', x: x0 + i * cw, y, w: cw, h: rh, label: String(v), secret: k > 0 }))
    })
    return parts
  },
  options(d, a) {
    const t = sortTrace(d.nums, d.algo)
    const k = at(a)!
    const pick = <T>(xs: (T | undefined)[], id: (x: T) => string, label: (x: T) => string): Option[] => {
      const seen = new Map<string, string>()
      for (const x of xs) if (x !== undefined && seen.size < 4 && !seen.has(id(x))) seen.set(id(x), label(x))
      return [...seen].map(([id, label]) => ({ id, label })).sort((p, q) => byName(p.id, q.id))
    }
    if (a.q === 'pass') {
      const other = sortTrace(d.nums, otherAlgo(d.algo)).rows
      return pick([t.rows[k - 1], other[k - 1], t.rows[k - 2] ?? d.nums, t.rows[k], sorted(d.nums)], arrId, arrWords)
    }
    const s = t.swaps[k - 1]!
    const before = k > 1 ? t.swaps.slice(0, k - 1).reduce((r, w) => (([r[w.i], r[w.i + 1]] = [r[w.i + 1]!, r[w.i]!]), r), [...d.nums]) : [...d.nums]
    const neighbours: Swap[] = before.slice(1).map((v, j) => ({ pass: s.pass, i: j, vals: [before[j]!, v] }))
    return pick([s, sortTrace(d.nums, otherAlgo(d.algo)).swaps[k - 1], t.swaps[k], t.swaps[k - 2], ...neighbours], swapId, swapWords)
  },
  answer(d, a) {
    const t = sortTrace(d.nums, d.algo)
    return a.q === 'pass' ? arrId(t.rows[at(a)! - 1]!) : swapId(t.swaps[at(a)! - 1]!)
  },
  why(d, a, pick) {
    const k = at(a)!
    const t = sortTrace(d.nums, d.algo)
    const other = sortTrace(d.nums, otherAlgo(d.algo))
    if (a.q === 'swap') {
      if (other.swaps[k - 1] && swapId(other.swaps[k - 1]!) === pick) return `That’s what ${ALGO_NAME[otherAlgo(d.algo)].toLowerCase()} would swap. ${ALGO_RULE[d.algo]}`
      return `Go one comparison at a time from the start and count the swaps. The ${ord(k)} swap is ${swapWords(t.swaps[k - 1]!)}.`
    }
    if (pick === arrId(other.rows[k - 1]!)) return `That’s ${ALGO_NAME[otherAlgo(d.algo)].toLowerCase()} after pass ${k}. ${ALGO_RULE[d.algo]}`
    if (pick === arrId(t.rows[k - 2] ?? d.nums)) return k > 1 ? `That’s after pass ${k - 1}. Pass ${k} still has to run.` : 'That’s the array before anything moved. Pass 1 still has to run.'
    if (t.rows[k] && pick === arrId(t.rows[k]!)) return `That’s one pass too many: it’s the array after pass ${k + 1}.`
    if (pick === arrId(sorted(d.nums))) return `One pass doesn’t sort everything. ${ALGO_RULE[d.algo]}`
    return ALGO_RULE[d.algo]
  },
  walk(d, a) {
    const k = at(a)!
    const t = sortTrace(d.nums, d.algo)
    const upTo = a.q === 'pass' ? k : t.swaps[k - 1]!.pass
    const lines = t.notes.slice(0, upTo).map((note, p) => `Pass ${p + 1}: ${note.join('; ')}. Now ${arrWords(t.rows[p]!)}.`)
    return [...lines, a.q === 'pass' ? `After pass ${k}: ${arrWords(t.rows[k - 1]!)}.` : `So the ${ord(k)} swap is ${swapWords(t.swaps[k - 1]!)}.`]
  },
  shows(d, a) {
    const t = sortTrace(d.nums, d.algo)
    const p = a.q === 'pass' ? at(a)! : t.swaps[at(a)! - 1]!.pass
    return [...Array.from({ length: p }, (_, k) => `l${k + 1}`), ...d.nums.map((_, i) => `p${p}_${i}`)]
  }
}

/* ── probtree: a two-stage probability tree (Probability) ── */

export interface ProbTreeData { first: { label: string; p: string }[]; second: { label: string; p: string }[][] }
type Fr = [number, number]
const gcd = (a: number, b: number): number => (b ? gcd(b, a % b) : Math.abs(a))
const fr = (n: number, d: number): Fr => {
  const g = gcd(n, d) || 1
  return [n / g, d / g]
}
const mul = (a: Fr, b: Fr) => fr(a[0] * b[0], a[1] * b[1])
const add = (a: Fr, b: Fr) => fr(a[0] * b[1] + b[0] * a[1], a[1] * b[1])
const frWords = (f: Fr) => (f[1] === 1 ? String(f[0]) : `${f[0]}/${f[1]}`)
const frId = (f: Fr) => `f:${frWords(f)}`
const FRAC = /^(\d{1,2})\/(\d{1,2})$/
function parseFr(s: unknown): Fr | null {
  const m = typeof s === 'string' ? FRAC.exec(s) : null
  if (!m) return null
  const [n, d] = [Number(m[1]), Number(m[2])]
  return n > 0 && d > n && d <= 20 ? fr(n, d) : null
}
const pOf = (b: { p: string }) => parseFr(b.p)!
const pathP = (d: ProbTreeData, i: number, j: number) => mul(pOf(d.first[i]!), pOf(d.second[i]![j]!))
const eventP = (d: ProbTreeData, j: number) => d.first.map((_, i) => pathP(d, i, j)).reduce(add)
const probAnswer = (d: ProbTreeData, a: Ask) => (a.q === 'path' ? pathP(d, at(a)!, at(a, 1)!) : eventP(d, at(a)!))
/** The fractions a known mistake gives: adding along a path, one branch alone, one path alone, an unweighted sum. */
function probTraps(d: ProbTreeData, a: Ask) {
  if (a.q === 'path') {
    const [i, j] = [at(a)!, at(a, 1)!]
    const [p, q] = [pOf(d.first[i]!), pOf(d.second[i]![j]!)]
    return { add: add(p, q), second: q, first: p }
  }
  const j = at(a)!
  const qs = d.second.map((s) => pOf(s[j]!))
  return { one: pathP(d, 0, j), sum: qs.reduce(add), mean: mul(qs.reduce(add), [1, qs.length]) }
}
const okLabel = (v: unknown) => isStr(v, 12)

export const probtree: Component<ProbTreeData> = {
  kind: 'probtree',
  name: 'Probability tree',
  questions: ['path', 'event'],
  check(d) {
    if (!isObj(d) || !Array.isArray(d.first) || !Array.isArray(d.second)) return ['A probability tree needs a first stage and a second stage']
    const t = d as unknown as ProbTreeData
    if (t.first.length < 2 || t.first.length > 3) return ['The first stage needs 2 or 3 branches']
    if (t.second.length !== t.first.length || !t.second.every((s) => Array.isArray(s) && s.length >= 2 && s.length <= 3)) return ['Each first branch needs its own 2 or 3 second branches']
    if (t.second.reduce((n, s) => n + s.length, 0) > 6) return ['At most 6 paths, so the tree fits the board']
    const all = [...t.first, ...t.second.flat()]
    if (!all.every((b) => isObj(b) && okLabel(b.label) && parseFr(b.p))) return ['Each branch needs a short label (12 characters) and a chance like "3/10", with a bottom number up to 20']
    const one = (bs: { p: string }[]) => frWords(bs.map(pOf).reduce(add)) === '1'
    if (!one(t.first) || !t.second.every(one)) return ['The chances out of each point must add up to 1']
    return []
  },
  askErrors(d, a) {
    if (a.q === 'path') {
      const [i, j] = [at(a), at(a, 1)]
      if (!isInt(i) || i < 0 || i >= d.first.length || !isInt(j) || j < 0 || j >= d.second[i]!.length) return ['Say which path: a first branch and a second branch']
      return []
    }
    const j = at(a)
    if (!isInt(j) || j < 0 || !d.second.every((s) => j < s.length)) return ['Say which second-stage outcome to add up']
    if (!d.second.every((s) => s[j]!.label === d.second[0]![j]!.label)) return ['The event needs the same outcome in the same place under every first branch']
    return []
  },
  parts(d) {
    const leaves = d.second.reduce((n, s) => n + s.length, 0)
    const gap = Math.min(60, 330 / leaves)
    const top = 190 - (gap * leaves) / 2
    /* Lines run box edge to box edge; SceneView trims a node's radius (28) off each end, so add it back. */
    const seg = (id: string, x1: number, y1: number, x2: number, y2: number): Part => {
      const len = Math.hypot(x2 - x1, y2 - y1) || 1
      const [ux, uy] = [(x2 - x1) / len, (y2 - y1) / len]
      return { id, t: 'edge', x1: x1 - ux * 28, y1: y1 - uy * 28, x2: x2 + ux * 28, y2: y2 + uy * 28 }
    }
    const parts: Part[] = [{ id: 'root', t: 'cell', x: 16, y: 166, w: 76, h: 48, label: 'Start' }]
    let leaf = 0
    d.first.forEach((f, i) => {
      const ys = d.second[i]!.map((_, j) => top + (leaf + j + 0.5) * gap)
      const yc = (ys[0]! + ys.at(-1)!) / 2
      parts.push(seg(`ea${i}`, 92, 190, 196, yc))
      parts.push({ id: `pa${i}`, t: 'text', x: 144, y: (190 + yc) / 2 - 10, label: f.p, size: 15 })
      parts.push({ id: `a${i}`, t: 'cell', x: 196, y: yc - 22, w: 120, h: 44, label: f.label })
      d.second[i]!.forEach((s, j) => {
        const y = ys[j]!
        parts.push(seg(`eb${i}_${j}`, 316, yc, 404, y))
        parts.push({ id: `pb${i}_${j}`, t: 'text', x: 360, y: (yc + y) / 2 - 10, label: s.p, size: 15 })
        parts.push({ id: `b${i}_${j}`, t: 'cell', x: 404, y: y - 20, w: 112, h: 40, label: s.label })
        parts.push({ id: `pp${i}_${j}`, t: 'text', x: 528, y: y + 5, label: `= ${frWords(pathP(d, i, j))}`, size: 15, anchor: 'start', secret: true })
      })
      leaf += d.second[i]!.length
    })
    return parts
  },
  options(d, a) {
    const ans = probAnswer(d, a)
    const seen = new Map<string, Fr>([[frId(ans), ans]])
    for (const f of Object.values(probTraps(d, a))) if (f[0] < f[1] && seen.size < 4) seen.set(frId(f), f)
    /* Near misses on the answer's own bottom number, kept between 0 and 1. */
    for (let k = 1; seen.size < 4 && k < 20; k++)
      for (const n of [ans[0] + k, ans[0] - k]) {
        const f = fr(n, ans[1])
        if (seen.size < 4 && n > 0 && n < ans[1] && !seen.has(frId(f))) seen.set(frId(f), f)
      }
    return [...seen.values()].sort((x, y) => x[0] / x[1] - y[0] / y[1]).map((f) => ({ id: frId(f), label: frWords(f) }))
  },
  answer: (d, a) => frId(probAnswer(d, a)),
  why(d, a, pick) {
    const t = probTraps(d, a)
    const is = (f: Fr | undefined) => !!f && frId(f) !== frId(probAnswer(d, a)) && frId(f) === pick
    if (a.q === 'path') {
      const [i, j] = [at(a)!, at(a, 1)!]
      const [p, q] = [d.first[i]!, d.second[i]![j]!]
      if (is((t as { add: Fr }).add)) return `That adds along the path. Along a path you multiply: ${p.p} × ${q.p}.`
      if (is((t as { second: Fr }).second)) return `That’s only the second step. ${q.label} has a ${q.p} chance once ${p.label} has happened, so multiply by ${p.p} too.`
      if (is((t as { first: Fr }).first)) return `That’s only the first step. Multiply by the chance of ${q.label} after it, ${q.p}.`
      return `Follow ${p.label} then ${q.label}, and multiply the two chances.`
    }
    const j = at(a)!
    const name = d.second[0]![j]!.label
    if (is((t as { one: Fr }).one)) return `That’s one path. ${name} also happens after ${d.first.slice(1).map((f) => f.label).join(' and ')}; add every path that ends in ${name}.`
    if (is((t as { sum: Fr }).sum) || is((t as { mean: Fr }).mean)) return `That skips the first step. Weight each ${name} chance by its first branch, then add.`
    return `Multiply along each path that ends in ${name}, then add them.`
  },
  walk(d, a) {
    if (a.q === 'path') {
      const [i, j] = [at(a)!, at(a, 1)!]
      const [p, q] = [d.first[i]!, d.second[i]![j]!]
      return [`Start at the root. Take ${p.label} (${p.p}), then ${q.label} (${q.p}).`, `Along a path, multiply: ${p.p} × ${q.p} = ${frWords(pathP(d, i, j))}.`]
    }
    const j = at(a)!
    const name = d.second[0]![j]!.label
    return [
      `${name} sits on ${d.first.length} paths, one under each first branch.`,
      ...d.first.map((f, i) => `${f.label} then ${name}: ${f.p} × ${d.second[i]![j]!.p} = ${frWords(pathP(d, i, j))}.`),
      `Add the paths: ${d.first.map((_, i) => frWords(pathP(d, i, j))).join(' + ')} = ${frWords(eventP(d, j))}.`
    ]
  },
  shows(d, a) {
    if (a.q === 'path') {
      const [i, j] = [at(a)!, at(a, 1)!]
      return [`ea${i}`, `a${i}`, `eb${i}_${j}`, `b${i}_${j}`, `pp${i}_${j}`]
    }
    const j = at(a)!
    return d.first.flatMap((_, i) => [`b${i}_${j}`, `pp${i}_${j}`])
  }
}

/* ── confusion: a 2 × 2 confusion matrix (Evaluating a classifier) ── */

export interface ConfusionData { pos: string; tp: number; fp: number; fn: number; tn: number }
type Metric = 'precision' | 'recall' | 'accuracy'
const total = (d: ConfusionData) => d.tp + d.fp + d.fn + d.tn
const METRIC: Record<Metric, (d: ConfusionData) => number> = {
  precision: (d) => d.tp / (d.tp + d.fp),
  recall: (d) => d.tp / (d.tp + d.fn),
  accuracy: (d) => (d.tp + d.tn) / total(d)
}
const METRIC_SUM: Record<Metric, (d: ConfusionData) => string> = {
  precision: (d) => `Precision = ${d.tp} ÷ (${d.tp} + ${d.fp}) = ${fmt(METRIC.precision(d))}`,
  recall: (d) => `Recall = ${d.tp} ÷ (${d.tp} + ${d.fn}) = ${fmt(METRIC.recall(d))}`,
  accuracy: (d) => `Accuracy = (${d.tp} + ${d.tn}) ÷ ${total(d)} = ${fmt(METRIC.accuracy(d))}`
}
const METRIC_ASKS: Record<Metric, (d: ConfusionData) => string> = {
  precision: (d) => `of everything flagged ${d.pos.toLowerCase()}, how much really was`,
  recall: (d) => `of everything that really was ${d.pos.toLowerCase()}, how much got flagged`,
  accuracy: () => 'of everything, how much was called right'
}
const METRIC_ID: Record<Metric, string> = { precision: 'mp', recall: 'mr', accuracy: 'ma' }
const CELLS: Record<Metric, string[]> = { precision: ['tp', 'fp'], recall: ['tp', 'fn'], accuracy: ['tp', 'tn'] }
const metricOf = (a: Ask) => a.q as Metric
/** The values a known mistake gives, each with what went wrong. */
function confusionTraps(d: ConfusionData, m: Metric): { v: number; why: string }[] {
  const swap: Metric = m === 'recall' ? 'precision' : 'recall'
  const out = [
    { v: METRIC[swap](d), why: `That’s ${swap}: ${METRIC_ASKS[swap](d)}. ${m[0]!.toUpperCase() + m.slice(1)} asks: ${METRIC_ASKS[m](d)}.` },
    { v: d.tp / total(d), why: `That divides the hits by everything. ${m[0]!.toUpperCase() + m.slice(1)} only looks at ${m === 'precision' ? 'what was flagged' : m === 'recall' ? 'what really was ' + d.pos.toLowerCase() : 'every right call, TN included'}.` }
  ]
  if (m !== 'accuracy') out.push({ v: METRIC.accuracy(d), why: `That’s accuracy: it counts the true negatives too. ${m[0]!.toUpperCase() + m.slice(1)} leaves them out.` })
  return out
}
const okCount = (v: unknown) => isInt(v) && v >= 0 && v <= 9999

export const confusion: Component<ConfusionData> = {
  kind: 'confusion',
  name: 'Confusion matrix',
  questions: ['precision', 'recall', 'accuracy'],
  check(d) {
    if (!isObj(d) || !isStr(d.pos, 8) || !okCount(d.tp) || !okCount(d.fp) || !okCount(d.fn) || !okCount(d.tn)) return ['A confusion matrix needs a short name for the positive class (8 characters) and four whole-number counts']
    const c = d as unknown as ConfusionData
    if (c.tp === 0) return ['At least one true positive, or precision and recall are both zero']
    if (total(c) > 9999) return ['Keep the counts under 10,000 so they read at a glance']
    return []
  },
  askErrors: () => [],
  parts(d) {
    const [x0, y0, hw, cw, hh, ch] = [70, 24, 160, 170, 44, 64]
    const pos = d.pos.toLowerCase()
    const cell = (id: string, label: string, c: number, r: number): Part => ({ id, t: 'cell', x: x0 + hw + c * cw, y: y0 + hh + r * ch, w: cw, h: ch, label })
    return [
      { id: 'hp', t: 'cell', x: x0 + hw, y: y0, w: cw, h: hh, label: `Predicted ${pos}`, head: true },
      { id: 'hn', t: 'cell', x: x0 + hw + cw, y: y0, w: cw, h: hh, label: 'Predicted not', head: true },
      { id: 'rp', t: 'cell', x: x0, y: y0 + hh, w: hw, h: ch, label: `Really ${pos}`, head: true },
      { id: 'rn', t: 'cell', x: x0, y: y0 + hh + ch, w: hw, h: ch, label: 'Really not', head: true },
      cell('tp', `TP ${d.tp}`, 0, 0),
      cell('fn', `FN ${d.fn}`, 1, 0),
      cell('fp', `FP ${d.fp}`, 0, 1),
      cell('tn', `TN ${d.tn}`, 1, 1),
      ...(['precision', 'recall', 'accuracy'] as Metric[]).map((m, i): Part => ({ id: METRIC_ID[m], t: 'text', x: W / 2, y: 262 + i * 36, label: METRIC_SUM[m](d), size: 17, secret: true }))
    ]
  },
  options(d, a) {
    const m = metricOf(a)
    return numeric(METRIC[m](d), confusionTraps(d, m).map((t) => t.v), 0.05)
  },
  answer: (d, a) => vid(METRIC[metricOf(a)](d)),
  why(d, a, pick) {
    const m = metricOf(a)
    const hit = confusionTraps(d, m).find((t) => vid(t.v) === pick && vid(t.v) !== vid(METRIC[m](d)))
    return hit ? hit.why : `${m[0]!.toUpperCase() + m.slice(1)} asks ${METRIC_ASKS[m](d)}. ${METRIC_SUM[m](d)}.`
  },
  walk(d, a) {
    const m = metricOf(a)
    const name = m[0]!.toUpperCase() + m.slice(1)
    const below = m === 'precision' ? `Flagged ${d.pos.toLowerCase()}: TP + FP = ${d.tp} + ${d.fp} = ${d.tp + d.fp}.` : m === 'recall' ? `Really ${d.pos.toLowerCase()}: TP + FN = ${d.tp} + ${d.fn} = ${d.tp + d.fn}.` : `Right calls: TP + TN = ${d.tp} + ${d.tn} = ${d.tp + d.tn}, out of ${total(d)}.`
    return [`${name} asks: ${METRIC_ASKS[m](d)}?`, below, `${METRIC_SUM[m](d)}.`]
  },
  shows: (_d, a) => [...CELLS[metricOf(a)], METRIC_ID[metricOf(a)]]
}
