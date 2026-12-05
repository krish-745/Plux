import { describe, expect, it } from 'vitest'
import { VENTURES, pitchChecks, questions, readPitch, spoken } from './pitch-data'

const v = VENTURES.backend

describe('the seed pitch', () => {
  it('the sample pitch passes every pitch check', () => {
    const c = pitchChecks(v.sample, v.answers, v)
    expect(c.map((x) => [x.id, x.pass])).toEqual([['time', true], ['cust', true], ['market', true], ['ask', true], ['answers', true]])
  })
  it('finds the customer, the market number and the money in the ask', () => {
    const r = readPitch(v.sample, v)
    expect(r.cust?.text.toLowerCase()).toBe('clubs')
    expect(r.market?.text).toMatch(/40,000 colleges/)
    expect(r.money).toBe('₹25 lakh')
  })
  it('asks for what the pitch left out', () => {
    const qs = questions(readPitch('We make a chat app that people like a lot and it is good.', v), v)
    expect(qs[0]!.say).toMatch(/didn’t size/)
    expect(qs[1]!.say).toMatch(/didn’t hear a customer/)
    expect(qs[2]!.say).toMatch(/what you’re raising/)
  })
  it('brings a number the student said back at them', () => {
    const qs = questions(readPitch(v.sample, v), v)
    expect(qs[0]!.say).toContain('40,000 colleges')
    expect(qs[2]!.say.startsWith('₹25 lakh')).toBe(true)
  })
  it('times a typed pitch as if said, and fails a long one', () => {
    expect(spoken(Array(150).fill('word').join(' '))).toBe(60)
    const long = Array(500).fill('clubs ₹20 lakh raising').join(' ')
    expect(pitchChecks(long, [], v)[0]!.pass).toBe(false)
  })
  it('a one-word answer is not an answer', () => {
    const c = pitchChecks(v.sample, ['Yes.', ...v.answers.slice(1)], v)
    expect(c.at(-1)!.pass).toBe(false)
  })
})
