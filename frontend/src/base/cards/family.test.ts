import { describe, expect, it } from 'vitest'
import { courseFamily, topicFamily } from './family'

const S037 = [
  { code: 'CSX06', name: 'Algorithm', feeds: ['Specifying an algorithm: input, output, pseudocode'] },
  { code: 'CSX07', name: 'Digital Logic and Computer Organization', feeds: ['Binary, octal, hexadecimal and base conversion', 'Logic gates and universal gates'] },
  { code: 'CSX08', name: 'Artificial Intelligence Concepts', feeds: ['AI subfields and applications'] },
  { code: 'CSX09', name: 'Discrete Mathematics', feeds: ['Binomial coefficients and identities'] },
  { code: 'CSX10', name: 'Optimization Techniques', feeds: ['Formulating a linear programme'] },
]

describe('a card-less topic draws its subject’s field', () => {
  it('takes a course’s family from its name, then its department code', () => {
    expect(courseFamily({ name: 'Digital Logic and Computer Organization' })).toBe('sys')
    expect(courseFamily({ name: 'Discrete Mathematics' })).toBe('math')
    expect(courseFamily({ name: 'Artificial Intelligence Concepts' })).toBe('code')
    expect(courseFamily({ name: 'Thermodynamics' })).toBe('build')
    expect(courseFamily({ name: 'Principles of Economics' })).toBe('quant')
    expect(courseFamily({ name: 'Literature: Voices and Culture' })).toBe('prod')
    expect(courseFamily({ code: 'EE201', name: 'Core course 3' })).toBe('sys')
    expect(courseFamily({ code: 'XX1', name: 'Course' })).toBeUndefined()
  })
  it('a skill card’s own family wins; else the course that feeds the topic; else the id’s prefix', () => {
    expect(topicFamily({ card: 'probability', name: 'Binary, octal, hexadecimal and base conversion' }, S037)).toBe('math')
    expect(topicFamily({ name: 'Binary, octal, hexadecimal and base conversion' }, S037)).toBe('sys')
    expect(topicFamily({ name: 'AI subfields and applications' }, S037)).toBe('code')
    expect(topicFamily({ name: 'Formulating a linear programme' }, S037)).toBe('math')
    expect(topicFamily({ topic: 'fnd_l2_unit_economics' }, S037)).toBe('prod')
    expect(topicFamily({ name: 'Something no course feeds' }, S037)).toBeUndefined()
  })
})
