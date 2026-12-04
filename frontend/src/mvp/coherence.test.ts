import { afterEach, describe, expect, it } from 'vitest'
import { journey } from '@/base/journey'
import { SEM_END, phaseOn } from './calendar'
import { log, openChanges, resetAll } from './log'
import { exploring } from './next'
import { prefs } from './prefs'

afterEach(() => {
  resetAll()
  journey.personaId = 'sde'
})

describe('the time machine stays coherent (ADM-04)', () => {
  it('the semester ends after its exams, at the checkpoint (CAL-06)', () => {
    expect(phaseOn(SEM_END)).toBe('end')
    expect(SEM_END).toBeGreaterThan(21)
  })
  it('a sprint proposal leaves Home once the exam is over', () => {
    expect(openChanges().some((c) => c.id === 'os-sprint')).toBe(true)
    log.today = 22
    expect(openChanges().some((c) => c.id === 'os-sprint')).toBe(false)
  })
  it('exploring follows what onboarding recorded', () => {
    expect(exploring()).toBe(true)
    prefs.also = []
    expect(exploring()).toBe(false)
    prefs.also = ['ai']
    expect(exploring()).toBe(false)
  })
  it('reset puts the preferences back too (ADM-05)', () => {
    prefs.voice = 'Strict'
    prefs.also = []
    resetAll()
    expect(prefs.voice).toBe('Warm')
    expect(prefs.also).toEqual(['pm'])
  })
})
