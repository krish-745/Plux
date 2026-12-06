import { describe, expect, it } from 'vitest'
import { pilotAnswers, pilotChip, pilotOf } from './autopilot'

describe('onboarding autopilot', () => {
  it('only demo students start it from a chip', () => {
    expect(pilotOf(pilotChip('C011'))).toBe('C011')
    expect(pilotOf(pilotChip('S028'))).toBeNull()
    expect(pilotOf('Riya')).toBeNull()
  })

  it('turns a student row into each step’s answer', () => {
    const a = pilotAnswers({ id: 'N01', programme: 'B.Tech Mechanical Engineering', semester: 3, cgpa: 7.4, goal_id: 'GOAL_SDE', weekly_hours: 4, preferences: ['short_video', 'odd'] })
    expect(a.who).toEqual({ v: 'N01', said: 'N01' })
    expect(a.goals!.v).toEqual(['GOAL_SDE', []])
    expect(a.background).toEqual({ v: ['me', 3], said: 'Mechanical, semester 3' })
    expect(a.grades!.v).toEqual(['type', undefined])
    expect(a.cgpa).toEqual({ v: 7.4, said: '7.4' })
    expect(a.time!.v).toEqual([4, 25, ['short_video']])
    expect(a.rapid!.v).toBe(false)
  })

  it('skips grades when the CGPA is unknown, and maps Economics', () => {
    const a = pilotAnswers({ id: 'C011', programme: 'BS Economics', semester: 6, cgpa: null, goal_id: 'GOAL_QUANT', weekly_hours: 5 })
    expect(a.background!.v).toEqual(['econ', 6])
    expect(a.grades!.v).toEqual(['skip', undefined])
  })
})
