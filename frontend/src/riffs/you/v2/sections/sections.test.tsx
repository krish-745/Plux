// @vitest-environment happy-dom
/* You v1's back: every section renders on sample data, and the record's rules hold: a check re-inks only the words
   it changed, a dispute keeps both views, a forget answers only once done, a grade edit gives a replan receipt
   with Undo, the shop says why it can't sell, and an unknown CGPA is asked for. */
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { SECTIONS, backFacts } from '.'
import { BELIEFS } from '../data'
import { blockedReason, buy, cgpa, changed, dispute, finishCheck, forget, pick, nextQ, record, reset, setGrade, startCheck, undoGrade } from '../record'
import { agent } from '@/agent/agent'

afterEach(cleanup)
beforeEach(() => reset())
vi.spyOn(console, 'warn').mockImplementation(() => {})
vi.spyOn(console, 'error').mockImplementation(() => {})

describe('the sections', () => {
  it('lists seven, each with a title and a body', () => {
    expect(SECTIONS.map((s) => s.id)).toEqual(['proof', 'beliefs', 'keeps', 'record', 'rewards', 'shop', 'settings'])
    for (const s of SECTIONS) expect(s.title.length).toBeGreaterThan(0)
  })
  for (const s of SECTIONS) {
    it(`renders ${s.id}`, () => {
      const { container } = render(<s.Body />)
      expect(container.firstElementChild).not.toBeNull()
    })
  }
  it('prints counts for the pass back', () => {
    expect(backFacts()).toHaveLength(3)
  })
})

describe('beliefs', () => {
  it('inks only the changed words after a passed check', () => {
    expect(changed('Proven in August, 2 of 4 since', 'Proven in August, 3 of 5 since, today')).toBe('3 of 5 since, today')
    const b = BELIEFS.find((x) => x.id === 'recursion')!
    startCheck('recursion')
    b.check!.forEach((q) => { pick(q.ok); nextQ() })
    expect(record.check).toBeNull()
    expect(record.beliefs.recursion!.state).toBe('proven')
    expect(record.beliefs.recursion!.inked).toBe('3 of 5 since, today')
    expect(record.beliefs.recursion!.provedOn).toBe('today')
  })
  it('keeps both views when disputed, and a check clears it', () => {
    dispute('graphs')
    expect(record.beliefs.graphs!.disputed?.yours).toBe('I know this')
    startCheck('graphs')
    finishCheck()
    expect(record.beliefs.graphs!.disputed).toBeNull()
  })
  it('asks Plux why in the sidebar, and offers That’s wrong on the row', () => {
    const B = SECTIONS.find((s) => s.id === 'beliefs')!.Body; render(<B />)
    fireEvent.click(screen.getByText('Recursion'))
    expect(agent.open).toBe(true)
    expect(agent.turns.at(-1)?.q).toBe('Why do you think that about Recursion?')
    fireEvent.click(screen.getByText('That’s wrong'))
    expect(screen.getByText('Mark disputed for now')).toBeTruthy()
  })
  it('opens a shop item with its price on Buy', () => {
    const S = SECTIONS.find((s) => s.id === 'shop')!.Body; render(<S />)
    fireEvent.click(screen.getByText('An extra bronze pack'))
    expect(screen.getByText('Buy for 150 points')).toBeTruthy()
  })
})

describe('memory', () => {
  it('says it forgot only after it did', () => {
    expect(record.receipt).toBeNull()
    forget('k2')
    expect(record.kept.some((k) => k.id === 'k2')).toBe(false)
    expect(record.receipt).toContain('Forgot')
  })
})

describe('the record', () => {
  it('answers a grade edit with a replan receipt and undoes it', () => {
    const row = record.rows.find((r) => r.code === 'MA 201')!
    setGrade(row.id, 'BB')
    expect(record.replan?.line).toMatch(/moves/)
    expect(record.rows.find((r) => r.id === row.id)!.revs[0]!.was).toBe('CC')
    undoGrade()
    expect(record.rows.find((r) => r.id === row.id)!.grade).toBe('CC')
    expect(record.replan).toBeNull()
  })
  it('asks for an unknown CGPA instead of assuming one', () => {
    expect(cgpa()).not.toBeNull()
    record.cgpaKnown = false
    expect(cgpa()).toBeNull()
    const B = SECTIONS[3]!.Body; render(<B />)
    expect(screen.getByText('What’s your CGPA so far?')).toBeTruthy()
  })
})

describe('the shop', () => {
  it('says why it can’t sell, and holds its limits', () => {
    expect(blockedReason('character')).toBe('160 more points')
    expect(buy('pack')).toBe(true)
    expect(blockedReason('pack')).toMatch(/One a week/)
    expect(buy('freeze')).toBe(false)
  })
})
