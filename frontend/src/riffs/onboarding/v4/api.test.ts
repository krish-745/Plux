import { afterEach, describe, expect, it, vi } from 'vitest'
import { backgroundValue, checkAnswerBody, finishLive, goalsValue, liveGoals, livePrograms, packPicks, sharpenValue, teachCode, toCheckItem, type Options } from './api'
import { GOALS, NOT_SURE, PROGRAMMES, needsSharpen } from './script'

/* The live shapes, trimmed, as GET /api/onboarding/options returned them on 2026-12-05. */
const OPTS: Options = {
  programmes: [
    { name: 'B.Tech in Computer Science and Engineering', covered: true },
    { name: 'B.Tech in Mechanical Engineering', covered: true },
    { name: 'B.Tech in Artificial Intelligence and Data Science', covered: true }
  ],
  goals: [
    { id: 'GOAL_SDE', name: 'Software engineer', plan_mode: 'weekly' },
    { id: 'GOAL_FOUNDER', name: 'Product or founder', plan_mode: 'outside' },
    { id: 'GOAL_AI', name: 'AI engineer', plan_mode: 'weekly' },
    { id: 'GOAL_DESIGNER', name: 'Designer', plan_mode: 'outside' },
    { id: 'GOAL_HIGHER_STUDIES', name: 'Higher studies', plan_mode: 'guidance' },
    { id: 'GOAL_GATE_CS', name: 'GATE Computer Science', plan_mode: 'weekly' },
    { id: 'GOAL_QUANT', name: 'Quantitative trading and research', plan_mode: 'weekly' }
  ],
  mapped_goals: [
    { id: 'GOAL_SDE', name: 'Software engineer' }, { id: 'GOAL_FOUNDER', name: 'Product or founder' }, { id: 'GOAL_AI', name: 'AI engineer' },
    { id: 'GOAL_DESIGNER', name: 'Designer' }, { id: 'GOAL_GATE_CS', name: 'GATE Computer Science' }, { id: 'GOAL_QUANT', name: 'Quantitative trading and research' }
  ]
}
const CORES = [{ code: 'CEX01', name: 'Engineering Graphics' }, { code: 'CSX03', name: 'Data Structure' }]

describe('onboarding v4 adapters make the bodies the live curl run accepted', () => {
  it('every sample goal id is a live goal id', () => {
    for (const g of GOALS) expect(OPTS.goals.map((x) => x.id)).toContain(g.id)
  })
  it('goals', () => {
    expect(goalsValue('GOAL_SDE', [], OPTS)).toEqual({ lead: 'GOAL_SDE', others: [] })
    expect(goalsValue(NOT_SURE, [], OPTS)).toEqual({ lead: 'not_sure', others: [] })
    expect(goalsValue('software engineer', ['GOAL_AI', 'nope'], OPTS)).toEqual({ lead: 'GOAL_SDE', others: ['GOAL_AI'] })
    expect(goalsValue('nope', [], OPTS).lead).toBe(NOT_SURE)
  })
  it('sharpen only sends a goal Funda can plan', () => {
    expect(sharpenValue('GOAL_AI', OPTS)).toEqual({ choice: 'GOAL_AI' })
    expect(sharpenValue('GOAL_HIGHER_STUDIES', OPTS)).toBeNull()
  })
  it('background: the programme name, then codes only', () => {
    const cse = PROGRAMMES.find((p) => p.id === 'cse')!.name
    expect(backgroundValue(cse, 3, [], null, OPTS)).toEqual({ programme: 'B.Tech in Computer Science and Engineering', semester: 3, not_passed: [] })
    expect(backgroundValue(cse, 3, ['CEX01'], CORES, OPTS)).toEqual({ programme: 'B.Tech in Computer Science and Engineering', semester: 3, not_passed: ['CEX01'] })
    // sample course names (backend down) are never sent as codes
    expect(backgroundValue(cse, 3, ['Calculus'], null, OPTS).not_passed).toEqual([])
  })
  it('MCQ answers send the option index', () => {
    const item = toCheckItem({ item_id: 'q1', format: 'mcq', text: 'Pick one', options: ['A', 'B', 'C'] }, 'Data Structure')!
    expect(item.subject).toBe('Data Structure')
    expect(checkAnswerBody(item, 'C', false, 3)).toEqual({ item_id: 'q1', response: 2, dont_know: false, seconds: 3 })
    expect(checkAnswerBody(item, 'Don’t know', true)).toEqual({ item_id: 'q1', response: null, dont_know: true, seconds: 0 })
    expect(() => checkAnswerBody(item, 'Z', false)).toThrow()
    expect(checkAnswerBody(item, 'A', false, 99999).seconds).toBe(3600)
    expect(toCheckItem({ item_id: 'q4', format: 'essay', text: 'Explain', options: null })).toBeNull()
  })
  it('numeric answers send the typed text', () => {
    const item = toCheckItem({ item_id: 'q2', format: 'numeric', text: 'Give an exact integer.', options: null })!
    expect(item.format).toBe('numeric')
    expect(checkAnswerBody(item, ' 42 ', false, 5)).toEqual({ item_id: 'q2', response: '42', dont_know: false, seconds: 5 })
    expect(() => checkAnswerBody(item, '  ', false)).toThrow()
  })
  it('msq answers send the sorted option indexes', () => {
    const item = toCheckItem({ item_id: 'q3', format: 'msq', text: 'Pick all', options: ['A', 'B', 'C'] })!
    expect(checkAnswerBody(item, packPicks(['C', 'A']), false, 2)).toEqual({ item_id: 'q3', response: [0, 2], dont_know: false, seconds: 2 })
    expect(() => checkAnswerBody(item, packPicks([]), false)).toThrow()
  })
  it('a typed CGPA rides the background step, only when it is a number in range', () => {
    const cse = PROGRAMMES.find((p) => p.id === 'cse')!.name
    expect((backgroundValue(cse, 3, [], null, OPTS, 8.2) as { cgpa?: number }).cgpa).toBe(8.2)
    expect('cgpa' in backgroundValue(cse, 3, [], null, OPTS, null)).toBe(false)
    expect('cgpa' in backgroundValue(cse, 3, [], null, OPTS, 11)).toBe(false)
  })
  it('the pickers draw every live goal and programme, the samples only offline', () => {
    const live: Options = { ...OPTS,
      goals: [...OPTS.goals, { id: 'GOAL_CIVIL_SERVICES', name: 'Civil services', plan_mode: 'guidance', mapped: false }],
      programmes: [...OPTS.programmes, { name: 'BS in Economics', covered: false }, { name: 'B.Tech in Chemical Engineering', covered: false }, { name: 'M.Tech', covered: false }] }
    const goals = liveGoals(live)
    expect(goals.map((g) => g.id)).toEqual(live.goals.map((g) => g.id))
    expect(goals.find((g) => g.id === 'GOAL_SDE')).toMatchObject({ short: 'software', mapped: true, planMode: 'weekly' })
    const civil = goals.find((g) => g.id === 'GOAL_CIVIL_SERVICES')!
    expect(civil.mapped).toBe(false)
    expect(needsSharpen(civil)).toBe(true)
    expect(needsSharpen(goals.find((g) => g.id === 'GOAL_DESIGNER')!)).toBe(false) // outside study is planned
    const progs = livePrograms(live)
    expect(progs.map((p) => [p.id, p.short, p.covered])).toEqual([
      ['cse', 'CSE', true], ['me', 'Mechanical', true], ['aids', 'AI & DS', true], ['econ', 'Economics', false],
      ['B.Tech in Chemical Engineering', 'Chemical', false], ['M.Tech', 'M.Tech', false]])
    expect(liveGoals(null)).toBe(GOALS)
    expect(livePrograms(null)).toBe(PROGRAMMES)
  })
  it('a sample topic finds its live teachable code', () => {
    expect(teachCode('Data Structures', [{ code: 'CSX03', name: 'Data Structure' }])).toBe('CSX03')
    expect(teachCode('Metrics', [{ code: 'CSX03', name: 'Data Structure' }])).toBeNull()
  })
})

describe('finishLive', () => {
  afterEach(() => vi.unstubAllGlobals())
  const stub = (draft: Record<string, unknown>) => {
    const calls: string[] = []
    vi.stubGlobal('fetch', vi.fn(async (path: string, init?: RequestInit) => {
      calls.push(`${init?.method ?? 'GET'} ${path}`)
      const body = path.endsWith('/finish') ? { student_id: 'U0009' } : path.endsWith('/check/skip') ? { done: true } : draft
      return new Response(JSON.stringify(body), { status: 200 })
    }))
    return calls
  }
  it('skips the check only when it is what is left', async () => {
    const calls = stub({ id: 'd1', student_id: null, next_step: 'check' })
    expect(await finishLive('d1')).toEqual({ student_id: 'U0009' })
    expect(calls).toEqual(['GET /api/onboarding/d1', 'POST /api/onboarding/d1/check/skip', 'POST /api/onboarding/d1/finish'])
  })
  it('a completed check is not marked skipped', async () => {
    const calls = stub({ id: 'd1', student_id: null, next_step: 'finish' })
    await finishLive('d1')
    expect(calls).toEqual(['GET /api/onboarding/d1', 'POST /api/onboarding/d1/finish'])
  })
})
