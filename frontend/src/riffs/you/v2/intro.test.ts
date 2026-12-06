// @vitest-environment happy-dom
import { describe, expect, it } from 'vitest'
import { servedPass, shortIntro, shortProgramme } from './api-prefs'

describe('shortIntro: the pass quote is one short line, never a bio', () => {
  it('keeps the student’s own words when they fit', () => expect(shortIntro('Wants to build the thing.', 'BS Economics', 'Quant')).toBe('Wants to build the thing.'))
  it('says the switch from programme to goal when the words run long', () => {
    const bio = 'Second-year B.Tech Mechanical Engineering student, heading for software engineer.'
    expect(shortIntro(bio, 'B.Tech Mechanical Engineering', 'Software engineer')).toBe('Mechanical today, software engineer next.')
    expect(shortIntro(undefined, 'BS Economics', 'Quantitative trading and research')).toBe('Economics today, quantitative trading and research next.')
    expect(shortIntro(undefined, 'B.Tech Computer Science and Engineering', 'Product or founder')).toBe('Computer Science today, product or founder next.')
  })
  it('stays within 60 characters', () => expect(shortIntro(undefined, 'B.Tech Electronics and Communication Engineering', 'Machine learning engineer at a research lab').length).toBeLessThanOrEqual(60))
})

describe('shortProgramme: the course chip leaves room for the year chip', () => {
  it('says the branch the way students do', () => {
    expect(shortProgramme('B.Tech Computer Science and Engineering')).toBe('B.Tech CSE')
    expect(shortProgramme('B.Tech Mechanical Engineering')).toBe('B.Tech Mechanical')
    expect(shortProgramme('BS Economics')).toBe('BS Economics')
    expect(shortProgramme('B.Tech Electronics and Communication Engineering')).toBe('B.Tech ECE')
  })
})

describe('servedPass: Into and Can teach from the server', () => {
  it('Into is the interests by name; a proven teach card draws its art', () => {
    const v = servedPass({ interests: [{ card: 'arrays', name: 'Arrays' }, { card: 'recursion', name: 'Recursion' }], teach: { card: 'arrays', name: 'Arrays', topic: 'Arrays', proven: true } })
    expect(v.tags).toEqual(['Arrays', 'Recursion'])
    expect(v.teach).toMatchObject({ topic: 'Arrays', proven: true, art: '/assets/cards/skills/arrays.webp' })
  })
  it('no teach line when the server says null', () => {
    expect(servedPass({ interests: [], teach: null }).teach.topic).toBe('')
  })
})
