import { describe, expect, it } from 'vitest'
import { ApiError } from '@/api/client'
import { blockedOf, demoIds, planDiff, type Snapshot } from './adminDemoApi'

const snap = (o: Partial<Snapshot> & { plan?: Snapshot['plan'] }): Snapshot => ({ student_id: 'N01', version: 1, weekly_hours: 8, plan: {}, ...o })

describe('admin demo helpers', () => {
  it('reads demo ids from any shape the route may send', () => {
    expect(demoIds(['N01', 'C011'])).toEqual(['N01', 'C011'])
    expect(demoIds({ students: [{ id: 'S037' }, { student_id: 'N01' }] })).toEqual(['S037', 'N01'])
    expect(demoIds({ detail: 'Not Found' })).toEqual([])
  })

  it('reads the blocked shape from a 409 body', () => {
    const body = JSON.stringify({ error: 'blocked', detail: { blocked_by: 'REMAINING_CREDITS', rule_text: 'Not possible', nearest: '120 remaining credits' } })
    expect(blockedOf(new ApiError(409, '/x', body))).toEqual({ by: 'REMAINING_CREDITS', rule: 'Not possible', nearest: '120 remaining credits' })
    expect(blockedOf(new ApiError(409, '/x', JSON.stringify({ detail: { error: 'blocked', detail: { blocked_by: 'A', rule_text: 'r', nearest: 'n' } } })))).toEqual({ by: 'A', rule: 'r', nearest: 'n' })
    expect(blockedOf(new ApiError(422, '/x', '{"detail":"no"}'))).toBeNull()
  })

  it('says what moved between two plans', () => {
    const a = snap({ plan: { goal_id: 'GOAL_SDE', semesters: { '5': ['CSX19', 'CSX20'] }, week: { minutes: 480, blocks: [{ micro: 'a' }, { micro: 'b' }] } } })
    const b = snap({ version: 2, weekly_hours: 4, plan: { goal_id: 'GOAL_SDE', semesters: { '5': ['CSX20'], '6': ['CSX19'] }, week: { minutes: 240, blocks: [{ micro: 'a' }] } } })
    expect(planDiff(a, b)).toEqual([
      'Plan version 1 → 2', 'Hours a week 8 → 4', 'This week 480 min in 2 blocks → 240 min in 1 block', '1 topic moved out of this week, 1 stay', 'Sem 5: −CSX19', 'Sem 6: +CSX19',
    ])
    expect(planDiff(a, a)).toEqual([])
  })
})
