import { describe, expect, it } from 'vitest'
import { deltas, graphChanges, planChanges, settingChanges, wordDiff, type GraphSnapshot, type RunSnapshot } from './compare'

const base: RunSnapshot = {
  model: 'openrouter/a/one',
  system: 'sys',
  user: 'explain recursion',
  text: 'Recursion is a function calling itself.',
  latency_ms: 1000,
  input_tokens: 20,
  output_tokens: 10,
  cost_usd: 0.002
}

describe('deltas', () => {
  it('marks slower and costlier runs as worse', () => {
    const d = deltas(base, { ...base, latency_ms: 1500, cost_usd: 0.001 })
    const time = d.find((x) => x.label === 'Time (ms)')!
    const cost = d.find((x) => x.label === 'Cost (USD)')!
    expect(time.change).toBe('+50%')
    expect(time.worse).toBe(true)
    expect(cost.worse).toBe(false)
  })

  it('shows a dash when a number is unknown', () => {
    const d = deltas(base, { ...base, cost_usd: null })
    expect(d.find((x) => x.label === 'Cost (USD)')!.change).toBe('—')
  })

  it('says same when nothing moved', () => {
    expect(deltas(base, base).every((x) => x.change === 'same')).toBe(true)
  })
})

describe('settingChanges', () => {
  it('names a model switch and prompt edits', () => {
    const c = settingChanges(base, { ...base, model: 'openrouter/b/two', user: 'explain loops' })
    expect(c).toEqual(['Model: openrouter/a/one → openrouter/b/two', 'Prompt changed'])
  })
})

describe('wordDiff', () => {
  it('finds the changed word and keeps the rest', () => {
    const parts = wordDiff('a function calling itself', 'a function that calls itself')
    expect(parts.filter((p) => p.kind === 'removed').map((p) => p.text.trim())).toEqual(['calling'])
    expect(parts.filter((p) => p.kind === 'added').map((p) => p.text.trim()).join(' ')).toContain('calls')
    expect(parts.map((p) => (p.kind === 'removed' ? '' : p.text)).join('')).toBe('a function that calls itself')
  })

  it('returns only same parts for identical text', () => {
    expect(wordDiff('same text', 'same text')).toEqual([{ kind: 'same', text: 'same text' }])
  })
})

describe('graphChanges', () => {
  const ref: GraphSnapshot = { programme: 'cse', id: 'g', label: 'G', lists: { skills: ['a', 'b', 'c'], notes: ['n1'] } }

  it('reports counts, additions and removals per list', () => {
    const now = { ...ref, lists: { skills: ['a', 'c', 'd'], notes: ['n1'] } }
    expect(graphChanges(ref, now)).toEqual([
      { list: 'skills', before: 3, after: 3, added: ['d'], removed: ['b'] },
      { list: 'notes', before: 1, after: 1, added: [], removed: [] }
    ])
  })

  it('marks lists that appeared or disappeared', () => {
    const now = { ...ref, lists: { skills: ['a', 'b', 'c'], questions: ['q1'] } }
    const out = graphChanges(ref, now)
    expect(out.find((c) => c.list === 'notes')).toEqual({ list: 'notes', before: 1, after: null, added: [], removed: ['n1'] })
    expect(out.find((c) => c.list === 'questions')).toEqual({ list: 'questions', before: null, after: 1, added: ['q1'], removed: [] })
  })
})

describe('planChanges', () => {
  it('marks each step same or changed, and a longer or shorter plan', () => {
    const ref = { inputs: 'x', steps: ['learn:a', 'learn:b'] }
    const now = { inputs: 'x', steps: ['learn:a', 'test_out:b', 'learn:c'] }
    expect(planChanges(ref, now)).toEqual([
      { n: 1, before: 'learn:a', after: 'learn:a', same: true },
      { n: 2, before: 'learn:b', after: 'test_out:b', same: false },
      { n: 3, before: null, after: 'learn:c', same: false }
    ])
    expect(planChanges(now, ref)[2]).toEqual({ n: 3, before: 'learn:c', after: null, same: false })
  })
})
