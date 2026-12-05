import { describe, expect, it } from 'vitest'
import { PAD_QS, feedback, padReport, roles } from './pad-read'

const q = PAD_QS.backend
const fill = (n: number) => Array.from({ length: n }, () => 'word').join(' ')

describe('pad roles', () => {
  it('reads the opening, both sides and the decision', () => {
    const t = 'Four people, one product.\n\nMicroservices help each part scale and deploy alone.\n\nHowever they cost a lot of overhead for four people.\n\nSo I would start with one service and split later.'
    expect(roles(t)).toEqual(['opening', 'for', 'against', 'decision'])
  })
  it('a last paragraph without a call is a close', () => {
    expect(roles('A.\n\nIt helps.\n\nThe end.')).toEqual(['opening', 'for', 'close'])
  })
})

describe('pad checks', () => {
  it('nothing written: every check untried and failing', () => {
    const c = padReport('', q)
    expect(c.every((x) => !x.pass && !x.tried)).toBe(true)
  })
  it('a full answer in the limit passes all five', () => {
    const t = `${fill(30)}\n\nIt helps because ${fill(30)}\n\nHowever it costs ${fill(30)}\n\nSo I would ${fill(37)}`
    const c = padReport(t, q)
    expect(c.map((x) => x.pass)).toEqual([true, true, true, true, true])
  })
  it('over the limit fails the count and says how many', () => {
    const c = padReport(fill(160), q)
    expect(c[0]!.pass).toBe(false)
    expect(c[0]!.note).toBe('160 words')
  })
  it('feedback comes after the score and is practised', () => {
    const t = 'One.\n\nIt helps.\n\nSo I would.'
    const f = feedback(t, padReport(t, q))
    expect(f.every((x) => x.practised)).toBe(true)
  })
})
