import { describe, expect, it } from 'vitest'
import { confusion, graph, graphReveal, probtree, sort, type ConfusionData, type GraphData, type ProbTreeData, type SortData } from './checked'
import { COMPONENTS } from './components'
import { STOCK } from './stock'
import type { Ask, Scene } from './types'
import { validateScene } from './validate'

const stockOf = (card: string) => STOCK.find((s) => s.card === card)!
/** The stock scene with its one ask claiming a different answer. */
const claiming = (s: Scene, claimed: string): Scene => ({ ...s, beats: s.beats.map((b) => (b.ask ? { ...b, ask: { ...b.ask, claimed } } : b)) })
const rejects = (s: Scene, claimed: string, right: string) => {
  const r = validateScene(claiming(s, claimed))
  expect(r.ok).toBe(false)
  expect(!r.ok && r.errors.join(' ')).toContain(`works out to ${right}`)
}

describe.each([['bfs'], ['sorting'], ['probability'], ['precision']])('stock %s', (card) => {
  it('passes the validator, variant included', () => {
    const r = validateScene(stockOf(card))
    expect(r.ok ? [] : r.errors).toEqual([])
  })
  it('keeps every part inside the 640 × 380 frame', () => {
    const s = stockOf(card)
    for (const data of [s.data, s.variant.data])
      for (const p of COMPONENTS[s.kind].parts(data as never)) {
        const [x, y] = 'x' in p ? [p.x, p.y] : [p.x1, p.y1]
        expect(x, p.id).toBeGreaterThanOrEqual(0)
        expect(x, p.id).toBeLessThanOrEqual(640)
        expect(y, p.id).toBeGreaterThanOrEqual(0)
        expect(y, p.id).toBeLessThanOrEqual(380)
      }
  })
})

describe('graph', () => {
  const d = stockOf('bfs').data as GraphData
  const kth = (k: number): Ask => ({ q: 'kth', prompt: '', at: [k] })
  it('works out breadth-first and depth-first order, neighbours A to Z', () => {
    expect([2, 3, 4, 5, 6].map((k) => graph.answer(d, kth(k)))).toEqual(['nB', 'nC', 'nD', 'nE', 'nF'])
    const dfs = { ...d, order: 'dfs' as const }
    expect([2, 3, 4, 5, 6].map((k) => graph.answer(dfs, kth(k)))).toEqual(['nB', 'nD', 'nG', 'nE', 'nF'])
    expect(graph.answer(d, { q: 'next', prompt: '', at: [2] })).toBe('nC')
  })
  it('names depth-first as the mistake, and offers only unvisited nodes on the drawing', () => {
    const next: Ask = { q: 'next', prompt: '', at: [2] }
    expect(graph.why(d, next, 'nD')).toMatch(/depth-first/)
    expect(graph.options(d, next).map((o) => o.id)).toEqual(['nC', 'nD', 'nE', 'nF', 'nG'])
    expect(graph.points!(d, next)).toMatchObject({ nC: ['nC'] })
    expect(graph.walk(d, next).at(-1)).toBe('So the 3rd node visited is C.')
    expect(graphReveal(d, next, false)).toEqual({ seq: 'BFS from A: A, B, then ?' })
    expect(graphReveal(d, next, true)).toEqual({ seq: 'BFS from A: A, B, then C' })
  })
  it('refuses a disconnected graph, one too deep, and an edge through a node', () => {
    expect(graph.check({ ...d, edges: d.edges.filter(([a, b]) => !(a === 'D' && b === 'G')) })).not.toEqual([])
    const path = { nodes: ['A', 'B', 'C', 'D', 'E', 'F'], edges: [['A', 'B'], ['B', 'C'], ['C', 'D'], ['D', 'E'], ['E', 'F']], start: 'A', order: 'bfs' }
    expect(graph.check(path)[0]).toMatch(/too deep/)
    expect(graph.check({ ...d, edges: [...d.edges, ['D', 'F']] })[0]).toMatch(/run through/)
  })
  it('rejects a scene whose stated answer is wrong', () => rejects(stockOf('bfs'), 'nD', 'nC'))
})

describe('sort', () => {
  const d = stockOf('sorting').data as SortData
  const pass = (k: number): Ask => ({ q: 'pass', prompt: '', at: [k] })
  it('traces bubble and insertion passes', () => {
    expect(sort.answer(d, pass(1))).toBe('a:2,5,1,8,3,9')
    expect(sort.answer(d, pass(2))).toBe('a:2,1,5,3,8,9')
    expect(sort.answer({ ...d, algo: 'insertion' }, pass(1))).toBe('a:2,5,8,1,9,3')
    expect(sort.answer({ ...d, algo: 'insertion' }, pass(3))).toBe('a:1,2,5,8,9,3')
  })
  it('knows each swap, and why a wrong array is wrong', () => {
    expect(sort.answer(d, { q: 'swap', prompt: '', at: [1] })).toBe('s:5-2')
    expect(sort.answer(d, { q: 'swap', prompt: '', at: [2] })).toBe('s:8-1')
    expect(sort.why(d, pass(1), 'a:2,5,8,1,9,3')).toMatch(/insertion sort/)
    expect(sort.why(d, pass(1), 'a:1,2,3,5,8,9')).toMatch(/One pass doesn’t sort everything/)
    expect(sort.options(d, pass(1)).length).toBeGreaterThanOrEqual(2)
  })
  it('refuses sorted, repeated or too many numbers', () => {
    expect(sort.check({ algo: 'bubble', nums: [1, 2, 3, 4, 5] })).not.toEqual([])
    expect(sort.check({ algo: 'bubble', nums: [3, 3, 1, 2, 5] })).not.toEqual([])
    expect(sort.check({ algo: 'bubble', nums: [8, 7, 6, 5, 4, 3, 2, 1] })).not.toEqual([])
  })
  it('rejects a scene whose stated answer is wrong', () => rejects(stockOf('sorting'), 'a:2,5,8,1,9,3', 'a:2,5,1,8,3,9'))
})

describe('probtree', () => {
  const d = stockOf('probability').data as ProbTreeData
  it('multiplies along a path and adds across paths, as exact fractions', () => {
    expect(probtree.answer(d, { q: 'path', prompt: '', at: [0, 0] })).toBe('f:3/20')
    expect(probtree.answer(d, { q: 'path', prompt: '', at: [1, 1] })).toBe('f:14/25')
    expect(probtree.answer(d, { q: 'event', prompt: '', at: [0] })).toBe('f:29/100')
  })
  it('names the classic slips', () => {
    const event: Ask = { q: 'event', prompt: '', at: [0] }
    const ids = probtree.options(d, event).map((o) => o.id)
    expect(ids).toContain('f:3/20')
    expect(probtree.why(d, event, 'f:3/20')).toMatch(/one path/)
    expect(probtree.why(d, { q: 'path', prompt: '', at: [0, 0] }, 'f:4/5')).toMatch(/multiply/)
  })
  it('refuses chances that don’t add to 1, and an event with mismatched outcomes', () => {
    expect(probtree.check({ ...d, first: [{ label: 'Rain', p: '3/10' }, { label: 'Dry', p: '6/10' }] })).not.toEqual([])
    const swapped = { ...d, second: [d.second[0]!, [...d.second[1]!].reverse()] }
    expect(probtree.check(swapped)).toEqual([])
    expect(probtree.askErrors(swapped, { q: 'event', prompt: '', at: [0] })).not.toEqual([])
  })
  it('rejects a scene whose stated answer is wrong', () => rejects(stockOf('probability'), 'f:3/20', 'f:29/100'))
})

describe('confusion', () => {
  const d = stockOf('precision').data as ConfusionData
  it('works out precision, recall and accuracy', () => {
    expect(confusion.answer(d, { q: 'precision', prompt: '' })).toBe('v:0.8')
    expect(confusion.answer(d, { q: 'recall', prompt: '' })).toBe('v:0.67')
    expect(confusion.answer(d, { q: 'accuracy', prompt: '' })).toBe('v:0.85')
  })
  it('offers recall as the trap for precision, and says so', () => {
    const ask: Ask = { q: 'precision', prompt: '' }
    expect(confusion.options(d, ask).map((o) => o.id)).toContain('v:0.67')
    expect(confusion.why(d, ask, 'v:0.67')).toMatch(/That’s recall/)
  })
  it('refuses a matrix with no true positives', () => {
    expect(confusion.check({ ...d, tp: 0 })).not.toEqual([])
  })
  it('rejects a scene whose stated answer is wrong', () => rejects(stockOf('precision'), 'v:0.67', 'v:0.8'))
})
