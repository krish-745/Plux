import { describe, expect, it } from 'vitest'
import { spineTitle } from './mastery'

describe('spineTitle: a live book spine reads whole', () => {
  it.each([
    ['Literature: Voices and Culture', 'Literature'],
    ['Introduction to Data Science', 'Data Science'],
    ['Categorical Data Analysis', 'Categorical Data'],
    ['Critical Economic Reading and Seminar', 'Critical Economic'],
    ['Digital Logic and Computer Organization', 'Digital Logic'],
    ['Artificial Intelligence Concepts', 'AI Concepts'],
    ['Product or founder', 'Product or founder'],
    ['Thermodynamics', 'Thermodynamics'],
  ])('%s → %s', (t, want) => expect(spineTitle(t)).toBe(want))
  it('never runs past the spine', () => {
    for (const t of ['Environmental Economics', 'Engineering Materials', 'Quantitative trading and research', 'Optimization Techniques'])
      expect(spineTitle(t).length).toBeLessThanOrEqual(19)
  })
})
