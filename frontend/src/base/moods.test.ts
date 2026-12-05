import { describe, expect, it } from 'vitest'
import { EXPRESSIONS } from '@/bot/expressions'
import { STATES } from '@/bot/states'
import { MOODS, type Mood } from './moods'

import { CUT as CUT_SET } from '@/funda/register'
const CUT: string[] = [...CUT_SET]
const all = Object.values(MOODS) as Mood[]

describe('moods', () => {
  it('uses every state the product lead kept', () => {
    const used = new Set(all.map((m) => m.state))
    for (const s of STATES) if (!CUT.includes(s.id)) expect(used, s.id).toContain(s.id)
  })
  it('never plays a state the product lead cut', () => {
    for (const m of all) expect(CUT).not.toContain(m.state)
  })
  it('uses every expression except the resting one', () => {
    const used = new Set(all.map((m) => m.expression))
    for (const e of EXPRESSIONS) if (e.id !== 'neutre') expect(used, e.id).toContain(e.id)
  })
  it('only sets expressions on the idle state, the one state that shows them', () => {
    for (const m of all) if (m.expression) expect(m.state).toBe('idle')
  })
  it('gives every mood a reason', () => {
    for (const m of all) expect(m.why.length).toBeGreaterThan(10)
  })
  it('never looks angry, sad or scared at a wrong answer', () => {
    for (const id of ['notYet', 'recheck'] as const) expect(['triste', 'colere', 'effraye']).not.toContain((MOODS[id] as Mood).expression)
  })
  it('holds long enough for a state to finish', () => {
    for (const m of all) {
      const min = STATES.find((s) => s.id === m.state)?.minDuration
      if (min && m.hold) expect(m.hold).toBeGreaterThanOrEqual(min * 1000)
    }
  })
})
