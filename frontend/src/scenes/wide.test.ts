import { describe, expect, it } from 'vitest'
import type { Ask } from './types'
import { argument, cases, chart, code, codeLines, flow, quote, timeline, type CasesData, type CodeData, type FlowData } from './wide'

const ask = (q: string, at?: number[]): Ask => ({ q, prompt: '', at })

describe('BRD-21: the wider library computes its own answers', () => {
  const tl = { events: [{ label: 'Red build', date: '2026-03-14' }, { label: 'Runner bump', date: '2026-03-11' }, { label: 'Refactor', date: '2026-03-13' }] }
  it('timeline: just before by date, not list order; gap counts days between', () => {
    expect(timeline.answer(tl, ask('before', [0]))).toBe('e2')
    expect(timeline.answer(tl, ask('gap', [0, 1]))).toBe('v:3')
    expect(timeline.askErrors(tl, ask('before', [1]))).toEqual(['Nothing comes before the first event'])
    expect(timeline.check({ events: [...tl.events].sort((a, b) => a.date.localeCompare(b.date)) })[0]).toMatch(/already in date order/)
    expect(timeline.why(tl, ask('before', [0]), 'e1')).toMatch(/not just before/)
  })
  it('quote: the one pain line; two pains are rejected', () => {
    const d = { who: 'x', lines: [{ text: 'a', kind: 'wish' as const }, { text: 'b', kind: 'pain' as const }, { text: 'c', kind: 'fact' as const }] }
    expect(quote.answer(d, ask('problem'))).toBe('q1')
    expect(quote.check({ ...d, lines: [...d.lines, { text: 'd', kind: 'pain' }] })[0]).toMatch(/Exactly one/)
    expect(quote.why(d, ask('problem'), 'q0')).toMatch(/wish/)
  })
  it('argument: weakest and strongest by backing, ties rejected', () => {
    const d = { claim: 'c', reasons: [{ text: 'a', backing: 'x', kind: 'survey' as const }, { text: 'b', backing: 'y', kind: 'none' as const }, { text: 'c', backing: 'z', kind: 'data' as const }] }
    expect(argument.answer(d, ask('weakest'))).toBe('r1')
    expect(argument.answer(d, ask('strongest'))).toBe('r2')
    expect(argument.askErrors({ ...d, reasons: [...d.reasons, { text: 'd', backing: 'w', kind: 'none' }] }, ask('weakest'))).toHaveLength(1)
  })
  it('cases: cut on the must-have, then the best; a must-have that changes nothing is rejected', () => {
    const d: CasesData = { cols: [{ name: 'People' }, { name: 'Pays', unit: '₹' }], cases: [{ name: 'A', v: [100, 1] }, { name: 'B', v: [50, 9] }, { name: 'C', v: [10, 9] }], must: { col: 1, op: '>=', value: 5 }, best: { col: 0, by: 'max' } }
    expect(cases.answer(d, ask('pick'))).toBe('h1')
    expect(cases.why(d, ask('pick'), 'h0')).toMatch(/fails the must-have/)
    expect(cases.check({ ...d, must: { col: 1, op: '>=', value: 0 } })[0]).toMatch(/tests nothing/)
  })
  it('flow: stops at the first yes', () => {
    const d: FlowData = { input: { label: 'n', value: 40 }, checks: [{ op: '>=', value: 100, then: 'A' }, { op: '>=', value: 20, then: 'B' }, { op: '>=', value: 10, then: 'C' }], otherwise: 'D' }
    expect(flow.answer(d, ask('end'))).toBe('o1')
    expect(flow.answer({ ...d, input: { label: 'n', value: 5 } }, ask('end'))).toBe('o3')
    expect(flow.why(d, ask('end'), 'o2')).toMatch(/first yes/)
  })
  it('chart: the biggest rise, not the tallest column; average with a median trap', () => {
    const d = { title: 't', points: [{ label: 'a', v: 40 }, { label: 'b', v: 55 }, { label: 'c', v: 140 }, { label: 'd', v: 150 }, { label: 'e', v: 175 }] }
    expect(chart.answer(d, ask('rise'))).toBe('r2')
    expect(chart.answer(d, ask('avg'))).toBe('v:112')
    expect(chart.options(d, ask('avg')).map((o) => o.label)).toContain('140')
    expect(chart.why(d, ask('rise'), 'r4')).toMatch(/highest point/)
  })
  it('code: range excludes its end, the filter skips; traps are the inclusive and unfiltered totals', () => {
    const d: CodeData = { acc: 0, from: 1, to: 6, step: 1, only: 'even', op: '+', term: 'i*i' }
    expect(code.answer(d, ask('output'))).toBe('v:20')
    expect(code.options(d, ask('output')).map((o) => o.label)).toEqual(expect.arrayContaining(['20', '56', '55']))
    expect(codeLines(d)).toEqual(['total = 0', 'for i in range(1, 6):', '    if i % 2 == 0:', '        total += i * i', 'print(total)'])
    expect(code.why(d, ask('output'), 'v:56')).toMatch(/stops before 6/)
    expect(code.check({ ...d, op: '*' })[0]).toMatch(/stays 0/)
  })
})
