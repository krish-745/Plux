import { beforeEach, describe, expect, it } from 'vitest'
import { SLOTS } from '@/base/lesson'
import { COMPONENTS, contrast, evaluate, funnel, matrix, ratio, schedule, stack, table, tree } from './components'
import { clearSceneCache, isCached, loadScene, prewarm } from './source'
import { STOCK } from './stock'
import type { Ask } from './types'
import { gradeSayBack, validateScene } from './validate'

const place: Ask = { q: 'place', prompt: '' }

describe('every stock scene', () => {
  it.each(STOCK.map((s) => [s.card, s]))('%s passes the validator', (_, s) => {
    const r = validateScene(s)
    expect(r.ok ? [] : r.errors).toEqual([])
  })
  it('covers twenty-one cards, each once, with every component used', () => {
    expect(new Set(STOCK.map((s) => s.card)).size).toBe(21)
    expect(new Set(STOCK.map((s) => s.kind)).size).toBe(Object.keys(COMPONENTS).length)
  })
  it('lays every part inside the board', () => {
    for (const s of [...STOCK, ...STOCK.map((x) => ({ ...x, data: x.variant.data }))]) {
      const c = COMPONENTS[s.kind]
      for (const p of c.parts(s.data as never)) {
        const x = 'x' in p ? p.x : p.x1
        expect(x, `${s.card} ${p.id}`).toBeGreaterThanOrEqual(0)
        expect(x, `${s.card} ${p.id}`).toBeLessThanOrEqual(640)
      }
    }
  })
})

describe('tree', () => {
  const d = { keys: [8, 3, 10, 1, 6], insert: 7 }
  it('offers the same four spots as the hand-made lesson, and knows the right one', () => {
    const opts = tree.options(d, place).map((o) => o.label).sort()
    expect(opts).toEqual(SLOTS.map((s) => s.label).sort())
    const right = tree.options(d, place).find((o) => o.id === tree.answer(d, place))!
    expect(right.label).toBe(SLOTS.find((s) => s.right)!.label)
  })
  it('names the node where a wrong pick turned the wrong way', () => {
    expect(tree.why(d, place, 's1R')).toBe('At 3 you turned left, but 7 is bigger than 3.')
    expect(tree.why(d, place, 's10L')).toBe('At 8 you turned right, but 7 is smaller than 8.')
  })
  it('refuses a key that is already there, or a tree too deep for the board', () => {
    expect(tree.check({ keys: [8, 3, 10], insert: 3 })).not.toEqual([])
    expect(tree.check({ keys: [1, 2, 3, 4, 5], insert: 6 })).not.toEqual([])
  })
})

describe('the other components compute their answers', () => {
  it('funnel: the worst share, not the biggest drop', () => {
    const d = { stages: [{ label: 'a', n: 1000 }, { label: 'b', n: 300 }, { label: 'c', n: 30 }] }
    expect(funnel.answer(d, { q: 'leak', prompt: '' })).toBe('t1')
  })
  it('stack: factorial, sum and power', () => {
    expect(stack.answer({ fn: 'factorial', args: [5] }, { q: 'value', prompt: '' })).toBe('v:120')
    expect(stack.answer({ fn: 'sum', args: [4] }, { q: 'value', prompt: '' })).toBe('v:10')
    expect(stack.answer({ fn: 'power', args: [2, 5] }, { q: 'value', prompt: '' })).toBe('v:32')
    expect(stack.answer({ fn: 'factorial', args: [3] }, { q: 'depth', prompt: '' })).toBe('v:3')
  })
  it('table: >= counts the edge and > does not', () => {
    const d = { name: 't', cols: ['n', 'x'], rows: [['a', 1], ['b', 2], ['c', 3]], where: { col: 'x', op: '>=' as const, value: 2 } }
    expect(table.answer(d, { q: 'count', prompt: '' })).toBe('v:2')
    expect(table.answer({ ...d, where: { ...d.where, op: '>' as const } }, { q: 'count', prompt: '' })).toBe('v:1')
  })
  it('equation: a small parser with precedence and brackets, and no eval', () => {
    expect(evaluate('a + b * c', { a: 1, b: 2, c: 3 })).toBe(7)
    expect(evaluate('(a + b) * c', { a: 1, b: 2, c: 3 })).toBe(9)
    expect(() => evaluate('alert(1)', {})).toThrow()
    expect(() => evaluate('a; b', { a: 1, b: 2 })).toThrow()
  })
  it('contrast: the WCAG ratio', () => {
    expect(ratio('#000000', '#ffffff')).toBeCloseTo(21, 5)
    expect(contrast.answer({ fg: '#767676', bg: '#ffffff', size: 'body', sample: 'x' }, { q: 'pass', prompt: '' })).toBe('pass')
  })
  it('schedule: SJF average wait', () => {
    const d = { procs: [{ id: 'A', arrive: 0, burst: 3 }, { id: 'B', arrive: 0, burst: 1 }, { id: 'C', arrive: 0, burst: 2 }], policy: 'sjf' as const }
    expect(schedule.answer(d, { q: 'wait', prompt: '' })).toBe('v:1.33')
    expect(schedule.answer(d, { q: 'first', prompt: '' })).toBe('B')
  })
  it('matrix: row times column', () => {
    expect(matrix.answer({ a: [[1, 2]], b: [[3], [4]] }, { q: 'cell', at: [0, 0], prompt: '' })).toBe('v:11')
  })
})

describe('the validator', () => {
  const good = STOCK[0]!
  it('rejects a scene whose stated answer disagrees with the code', () => {
    const bad = { ...good, beats: good.beats.map((b) => (b.ask ? { ...b, ask: { ...b.ask, claimed: 's6L' } } : b)) }
    const r = validateScene(bad)
    expect(r.ok).toBe(false)
    expect(!r.ok && r.errors.join(' ')).toMatch(/works out to s6R/)
  })
  it('rejects unknown components, missing parts and a variant that repeats the lesson', () => {
    expect(validateScene({ ...good, kind: 'video' }).ok).toBe(false)
    expect(validateScene({ ...good, beats: [{ say: 'x', draw: ['n99'] }, ...good.beats] }).ok).toBe(false)
    expect(validateScene({ ...good, variant: { ...good.variant, data: good.data } }).ok).toBe(false)
  })
  it('keeps the rule to one short chalk line with its key terms underlined (review B4)', () => {
    expect(validateScene({ ...good, rule: 'Smaller goes left, bigger goes right, at every node on the way down.' }).ok).toBe(false)
    expect(validateScene({ ...good, rule: 'Smaller goes left. Bigger goes right.' }).ok).toBe(false)
    expect(validateScene({ ...good, rule: 'Smaller goes *left*. Bigger goes *right*.' }).ok).toBe(true)
  })
  it('rejects a trap that gives the right answer', () => {
    const unit = STOCK.find((s) => s.card === 'unit')!
    const d = unit.data as { traps: { expr: string; why: string }[] }
    expect(validateScene({ ...unit, data: { ...d, traps: [{ expr: 'price * margin * months / cac', why: 'same' }] } }).ok).toBe(false)
  })
})

describe('loading a lesson', () => {
  const student = { goal: 'SDE', level: 'practising' as const, mistakes: [] }
  beforeEach(() => clearSceneCache())
  it('uses a live scene that validates', async () => {
    const live = { ...STOCK[0]!, title: 'Live one' }
    const r = await loadScene('bst', student, async () => live)
    expect(r?.origin).toBe('live')
  })
  it('falls back to stock after two bad tries, and never shows an error', async () => {
    let calls = 0
    const r = await loadScene('bst', student, async () => (calls++, { v: 1, kind: 'tree' }))
    expect(calls).toBe(2)
    expect(r?.origin).toBe('stock')
    expect(r?.errors.length).toBeGreaterThan(0)
  })
  it('BRD-20: names each step it takes: write, check, one repair, then the checked lesson', async () => {
    const steps: string[] = []
    await loadScene('bst', student, async () => ({ v: 1, kind: 'tree' }), (s) => steps.push(s))
    expect(steps).toEqual(['write', 'check', 'repair', 'check', 'fallback'])
  })
  it('falls back when the generator throws', async () => {
    const r = await loadScene('metrics', student, async () => { throw new Error('timeout') })
    expect(r?.origin).toBe('stock')
  })
  it('BRD-20: a second visit replays the cached scene exactly, without writing again', async () => {
    let calls = 0
    const live = { ...STOCK[0]!, title: 'Live one' }
    await loadScene('bst', student, async () => (calls++, live))
    const again = await loadScene('bst', student, async () => (calls++, { ...live, title: 'Different' }))
    expect(calls).toBe(1)
    expect(again?.cached).toBe(true)
    expect(again?.scene.title).toBe('Live one')
    expect(isCached('bst', { ...student, level: 'review' })).toBe(false)
  })
  it('a stock fallback is not cached, so the next visit tries the writer again', async () => {
    await loadScene('metrics', student, async () => { throw new Error('timeout') })
    expect(isCached('metrics', student)).toBe(false)
  })
  it('R-139: pre-writes the next two cards only', async () => {
    const asked: string[] = []
    const done = await prewarm(['bst', 'metrics', 'recursion'], student, async (card) => (asked.push(card), STOCK.find((s) => s.card === card)))
    expect(done).toEqual(['bst', 'metrics'])
    expect(asked).toEqual(['bst', 'metrics'])
    expect(isCached('recursion', student)).toBe(false)
  })
})

describe('say it back', () => {
  it('checks the answer against the checklist', () => {
    const g = gradeSayBack(STOCK[0]!, 'Compare at each node: smaller goes left, bigger right, until an empty spot.')
    expect(g.met).toBe(3)
    expect(gradeSayBack(STOCK[0]!, 'no idea').met).toBe(0)
  })
})

describe('answers on the drawing (review B1)', () => {
  it('tree spots, funnel bars, table rows and timeline columns take the tap; numbers stay text choices', () => {
    const where = (card: string) => {
      const s = STOCK.find((x) => x.card === card)!
      const ask = s.beats.find((b) => b.ask)!.ask!
      const c = COMPONENTS[s.kind]
      return (c as { points?: (d: never, a: Ask) => Record<string, string[]> | null }).points?.(s.data as never, ask) ?? null
    }
    expect(Object.values(where('bst')!).every((p) => p.length === 1)).toBe(true)
    expect(where('metrics')).not.toBeNull()
    expect(where('priority')).not.toBeNull()
    expect(where('sched')).toBeNull() // it asks for the average wait, a number
    const d = { procs: [{ id: 'P1', arrive: 0, burst: 5 }, { id: 'P2', arrive: 0, burst: 2 }], policy: 'sjf' as const }
    expect(schedule.points!(d, { q: 'first', prompt: '' })).toEqual({ P1: ['p0', 'p0_1', 'p0_2'], P2: ['p1', 'p1_1', 'p1_2'] })
    expect(where('recursion')).toBeNull()
    expect(where('unit')).toBeNull()
  })
})
